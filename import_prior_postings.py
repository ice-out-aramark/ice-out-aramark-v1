"""Import means adding another list to our register. Never visit a job URL here."""
import csv
import io
import json
import os
import re
import shutil
import tempfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import crossref as cr
from import_legacy import BASE, DAY, MASTER, RAW, save, write_once, encode

# CSV means comma-separated values, a table saved as plain text. These paths
# work from the project folder on any computer. The date is not a capture.
INPUT = BASE/"prior_postings.csv"
LOG = BASE/"prior_postings_import_log.json"
WALK = BASE/"facility_crosswalk.json"
REPORT = BASE/"PRIOR_POSTINGS_REPORT.md"
OBS = "2026-10-22"
ORIGIN = "researcher list"
SOURCE = "researcher spreadsheet"
HEADERS = "job_id title city state facility facility_id type status_287g ice_detention_facility live_on_2026_10_22 source how_known comment url".split()


def table(raw):
    # UTF-8 is a way of encoding letters as bytes. Try Windows text if it
    # fails. The CSV reader handles quoted commas, line endings and BOM
    # (an invisible encoding marker at the beginning of some spreadsheets).
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    rows = csv.reader(io.StringIO(text,newline=""),strict=True)
    if next(rows)!=HEADERS:
        raise ValueError("Check the spreadsheet column headings before importing.")
    for number, cells in enumerate(rows,2):
        row = dict(zip(HEADERS,cells))
        key = row.get("job_id","").strip()
        row["job_id"] = key
        # A primary key is the unique label used to look up a record. Keep
        # it as text and check the last part of the web address independently.
        problem = ""
        if not any(cells):
            problem = "blank row"
        elif len(cells)!=len(HEADERS):
            problem = "wrong column count"
        elif not key.isdigit() or not row["url"].startswith("https://careers.aramark.com/job/") or urlsplit(row["url"]).path.rstrip("/").split("/")[-1]!=key:
            problem = "job ID or URL mismatch"
        elif any(row[k] not in ("True","False") for k in ("ice_detention_facility","live_on_2026_10_22")):
            problem = "invalid yes/no value"
        yield number,row,problem


def name(text,state):
    # Compare names without punctuation. Never turn an office into a jail,
    # or discard terms like annex, juvenile, north, or women.
    # Drop a trailing acronym only when its letters spell out the initials
    # of the full name. Parentheses can otherwise identify a specific unit.
    suffix=re.fullmatch(r"(.+?)\s+\(([A-Z]{3,})\)",text)
    if suffix and "".join(w[0] for w in suffix[1].split() if w.lower()!="of").upper()==suffix[2]:
        text=suffix[1]
    words = cr.norm(text).split()
    if words[-2:]==[state.lower(),"jail"]:
        words.pop(-2)
    # This spelling is also a verified alias in the existing comparison.
    if words==["correction","center","northwest","ohio"] and state=="OH":
        words="corrections center of northwest ohio".split()
    if words and words[-1]==state.lower():
        words.pop()
    expand = {"co":"county","corr":"correctional","ctr":"center","inst":"institution",
              "fac":"facility","ci":"correctional institution","dept":"department",
              "sheriff":"sheriffs","det":"detention"}
    return " ".join(expand.get(w,w) for w in words)


def crosswalk(groups):
    # A crosswalk connects two different numbering systems. The spreadsheet
    # ID groups rows here, but can never replace the register's facility ID.
    sites = cr.read(cr.ICE/"facilities.json")
    agencies = {a["agency_id"]:a for a in cr.read(cr.ICE/"287g_agreements.json") if a["status"]=="listed"}
    linked = defaultdict(set)
    for link in cr.read(cr.ICE/"agency_facility_links.json"):
        if link["agency_id"] in agencies:
            linked[link["facility_id"]].add(agencies[link["agency_id"]]["raw_agency_name"].strip())
    by_state = defaultdict(list)
    for f in sites:
        if f["status"]=="listed":
            by_state[f["state"]].append((f,name(f["name"],f["state"])))
    output = []
    for key,group in sorted(groups.items()):
        r = group[0]
        towns = {cr.place(x) for x in group}
        states = {state for city,state in towns}
        target = name(r["facility"],cr.place(r)[1])
        # Fuzzy means similar but not identical. Require a street-independent
        # name check AND the same town and state for a near spelling.
        candidates = []
        best = 0
        unknown = r["type"]=="unidentified" or target in ("","unidentified facility")
        conflict = len(states)!=1 or len({(x["facility"],x["type"]) for x in group})!=1
        if not unknown and not conflict:
            for f,site in by_state[next(iter(states))]:
                local = cr.place(f) in towns and bool(f["city"])
                score = SequenceMatcher(None,target,site,autojunk=False).ratio()
                best = max(best,score)
                # A similar suffix is not sufficient. Do not change the
                # first word, omit a unit, or accept a generic jail name.
                exact = target==site and target not in ("main jail","county jail","detention center","adult detention")
                close = local and score>=0.94 and target.split()[:1]==site.split()[:1] and len(target.split())==len(site.split())
                if exact or close:
                    candidates.append((exact,local,score,f))
        candidates.sort(key=lambda x:x[:3],reverse=True)
        # Equal candidates require inspection rather than an arbitrary choice.
        ambiguous = len(candidates)>1 and candidates[0][:2]==candidates[1][:2]
        item = dict(legacy_facility_id=key,researcher_facility_name=r["facility"],type=r["type"],
                    matched_facility_id=None,match_method="none",name_score=round(best,5),
                    needs_review=ambiguous or conflict,verification_note="No qualifying name in the same state.",
                    job_ids=sorted({x["job_id"] for x in group}))
        if unknown:
            item["verification_note"]="Unidentified facility; no name to verify."
        elif ambiguous or conflict:
            item["verification_note"]="Multiple candidates or inconsistent spreadsheet group. No choice made."
        elif candidates:
            exact,local,score,f=candidates[0]
            # Check actual agreement names, not the spreadsheet's jurisdiction
            # claim. A police department is not a county sheriff.
            names=sorted(linked[f["facility_id"]])
            types=set()
            for agency in names:
                label=cr.norm(agency)
                if "sheriff" in label:
                    types.add("county_sheriff")
                elif "correction" in label and "county" not in label and "parish" not in label:
                    types.add("state_doc")
                else:
                    types.add("other_agency")
            item.update(matched_facility_id=f["facility_id"],match_method="exact" if exact else "fuzzy",
                        name_score=round(score,5),needs_review=not exact or not local,
                        verification_note=f["name"]+", "+f["city"]+", "+f["state"]+
                        (". Town agrees." if local else ". Town differs; check the posting.")+
                        " Operator: "+(f["operator_name"] or "unverified"),agencies=names,
                        agreement_types=sorted(types),ice_listed="ICE list" in f["source_type"],source_url=f["source_url"])
        output.append(item)
    return output


def enrich(job,r,number):
    # Provenance means who supplied a fact and how they knew it. Preserve
    # spelling, punctuation and blank notes, including the original comment.
    values=dict(researcher_facility_name=r["facility"],researcher_facility_type=r["type"],
                legacy_facility_id=r["facility_id"],researcher_287g_note=r["status_287g"],
                researcher_ice_listed=r["ice_detention_facility"]=="True",legacy_source=r["source"],
                legacy_how_known=r["how_known"],legacy_comment=r["comment"])
    for key,value in values.items():
        if job.get(key) in (None,""):
            job[key]=value
    # The spreadsheet says what was seen on one date, not what is live now.
    seen = r["live_on_2026_10_22"]=="True"
    observation=dict(date=OBS,observation="listed" if seen else "not listed",source=SOURCE)
    if observation not in job.setdefault("listing_observations",[]):
        job["listing_observations"].append(observation)
    entry=dict(source=SOURCE,path=INPUT.as_posix(),row=number,date=OBS,
               job_title=r["title"],city=r["city"],state=r["state"],posting_url=r["url"])
    if entry not in job.setdefault("sources",[]):
        job["sources"].append(entry)
    # Keep a dated account of additions without rewriting an earlier event.
    job["history"].append(dict(date=DAY,source=SOURCE,row=number,added_fields=list(values)))
    for key in values:
        job.setdefault("field_sources",{}).setdefault(key,ORIGIN)


def add_row(r):
    # Empty strings mean we have no capture or removal date. The only
    # status we can display for a new job is the dated spreadsheet check.
    live=r["live_on_2026_10_22"]=="True"
    job=dict(job_id=r["job_id"],job_title=r["title"].strip(),posting_url=r["url"],
             city=r["city"].strip(),state=cr.place(r)[1],industry="",career_area="",
             first_seen="",last_seen="",status="listed" if live else "no longer listed",
             removed_on="",html_path="",pdf_path="",snapshots=[],history=[],error="",
             origin=ORIGIN,status_note="Last checked on "+OBS+" by the researcher, not a current check.",
             imported_on=DAY,live_seen=False)
    job["field_sources"]={key:ORIGIN for key in ("job_id","job_title","posting_url","city","state","status","origin","listing_observations")}
    return job


def totals():
    # Count job/site pairs separately from sites: one jail may have many jobs.
    rows=cr.read(cr.OUT/"matches.json")
    card=cr.read(cr.OUT/"ice_list_summary.json")
    return {**{"Tier "+str(t):sum(x["current"] and x["evidence_tier"]==t for x in rows) for t in range(1,5)},
            "Top-card sites":len(card["sites"]),"Top-card sites without a copy":card.get("no_copy_count",0),
            "Top-card sites supported only by researcher notes":card.get("notes_only_count",0)}


def run():
    # Idempotent means running twice gives the same result. Pin the original
    # input by its hash (digital fingerprint) so a replacement cannot silently
    # change an earlier audit. Stop if any saved evidence has gone missing.
    if not INPUT.is_file():
        raise SystemExit("Missing data/legacy/prior_postings.csv. No changes made.")
    raw=INPUT.read_bytes()
    fingerprint=sha256(raw).hexdigest()
    jobs=cr.read(MASTER)
    records={j["job_id"]:j for j in jobs}
    if len(records)!=len(jobs):
        raise ValueError("Duplicate job ID in the existing register.")
    if LOG.exists():
        audit=cr.read(LOG)
        if audit["sha256"]!=fingerprint or not REPORT.exists() or not WALK.exists():
            raise ValueError("Changed spreadsheet or incomplete import. Check the previous files first.")
        for line in audit["items"]:
            if line["action"]!="skipped":
                job=records[line["job_id"]]
                assert any(s.get("row")==line["row"] and s["source"]==SOURCE for s in job["sources"])
        print("Already imported. Verified",len(audit["items"]),"rows. No changes.")
        return
    # The private zip is not available on every computer. Check the earlier
    # ledger as well as local files, and reuse only registered reading copies.
    before=totals()
    previous=cr.read(BASE/"import_log.json",{}).get("items",[])
    known={x["job_id"] for x in previous if x.get("hash")}
    local={p.stem for p in RAW.rglob("*") if p.suffix.lower() in (".html",".pdf")}
    items=[]
    groups=defaultdict(list)
    unique={}
    for number,r,problem in table(raw):
        key=r["job_id"]
        line=dict(row=number,job_id=key,action="skipped",reason=problem,conflicts=[])
        items.append(line)
        if problem:
            continue
        if key in known|local and not records.get(key,{}).get("snapshots"):
            raise ValueError("Check earlier archive files before importing job "+key)
        # Merge means combine facts about one ID. The first nonempty value
        # wins; the untouched CSV and log keep both sides of every conflict.
        if key in unique:
            old=unique[key]
            line["duplicate"]=True
            line["conflicts"]={k:[old[k],v] for k,v in r.items() if v and old[k] and old[k]!=v}
            for k,v in r.items():
                if not old[k]:
                    old[k]=v
        else:
            unique[key]=r.copy()
        line["action"]="merged" if key in records else "added"
        if key not in records:
            records[key]=add_row(r)
        enrich(records[key],r,number)
    for r in unique.values():
        # Corporate jobs with no ID are genuine jobs, not a single site.
        if r["facility_id"]:
            groups[r["facility_id"]].append(r)
    walk=crosswalk(groups)
    # Validate every path before writing anything. The shared writer also
    # computes last observed dates and archive labels for the weekly run.
    for j in records.values():
        for version in [j,*j["snapshots"]]:
            for field in ("html_path","pdf_path"):
                if version.get(field) and not Path(version[field]).is_file():
                    raise ValueError("Missing file: "+version[field])
    audit=dict(date=DAY,sha256=fingerprint,before=before,items=items,
               previous_legacy_jobs=sum(j["origin"]=="legacy import" for j in jobs),
               raw_jobs=len(local & unique.keys()),bundle_jobs=len(known & unique.keys()))
    # Try the entire comparison in a temporary workspace. A failed town
    # download or missing document must not leave a half-imported register.
    # Share the archive read-only in practice: the comparison never writes it.
    from check_crossref import check
    root=Path.cwd()
    with tempfile.TemporaryDirectory() as scratch:
        work=Path(scratch)
        shutil.copytree("data",work/"data",ignore=shutil.ignore_patterns("raw"))
        try:
            (work/"archive").symlink_to(root/"archive",target_is_directory=True)
        except OSError:
            # Windows may not allow a folder shortcut. A temporary copy
            # works too; it is not a new observation or a new archive file.
            shutil.copytree("archive",work/"archive")
        try:
            os.chdir(work)
            write_once(WALK,encode(walk))
            save(records)
            cr.main()
            check()
            audit["after"]=totals()
            text=report(audit,unique,records,walk)
        finally:
            os.chdir(root)
        # Only completed working tables may change. The old archives, raw
        # spreadsheet and existing reports never enter the replacement list.
        write_once(WALK,encode(walk))
        for path in [MASTER,MASTER.with_suffix(".csv"),cr.ICE/"geocode_cache.json",*cr.OUT.glob("*")]:
            if path.is_file() and path.suffix in (".json",".csv",".geojson") and (work/path).read_bytes()!=path.read_bytes():
                temp=path.with_suffix(".tmp")
                shutil.copyfile(work/path,temp)
                temp.replace(path)
    write_once(REPORT,text.encode())
    write_once(LOG,encode(audit))
    print("Rows:",len(items),dict(Counter(i["action"] for i in items)),"Jobs:",len(records))


# The report is built from decisions, not hand-entered totals.
def report(audit,unique,records,walk):
    # Compare government records with what the researcher wrote. Missing
    # coverage is not proof that no agreement exists in the wider county.
    index={w["legacy_facility_id"]:w for w in walk}
    ice=[]
    agreements=[]
    uncertain=[]
    for key,r in unique.items():
        w=index.get(r["facility_id"],{"matched_facility_id":None})
        label=key+" · "+r["facility_id"]+" · "+r["facility"]
        flag=r["ice_detention_facility"]=="True"
        if flag!=w.get("ice_listed",False):
            ice.append(label+f": spreadsheet {flag}; register "+(str(w["ice_listed"]) if "ice_listed" in w else "no verified match"))
        claim=r["status_287g"]
        actual=w.get("agreement_types",[])
        if not w["matched_facility_id"] or claim in ("unknown","not_applicable","ice_facility"):
            uncertain.append(label+": "+claim+"; "+("no matched site" if not w["matched_facility_id"] else "no comparable jurisdiction claim"))
        elif (claim=="none" and actual) or (claim!="none" and claim not in actual):
            agreements.append(label+": "+claim+"; register: "+(", ".join(actual) or "no linked agreement")+" ("+"; ".join(w["agencies"])+")")
    # Count distinct jobs separately from rows. Blank methods are included.
    lines=audit["items"]
    actions=Counter(i["action"] for i in lines)
    how=Counter(r["how_known"] for _,r,_ in table(INPUT.read_bytes()) if "how_known" in r)
    kinds=Counter(x["match_method"] for x in walk)
    checked=sum(r["live_on_2026_10_22"]=="True" for r in unique.values())
    copied=sum(records[k]["archive_status"]!="no archived copy" for k in unique)
    all_copied=sum(j["archive_status"]!="no archived copy" for j in records.values())
    output=[f"""# Earlier Aramark job postings | {DAY}

The [original spreadsheet](prior_postings.csv) supplied {len(lines)} rows. Added **{actions['added']}**, merged **{actions['merged']}** and skipped **{actions['skipped']}**. Merge means adding the researcher's facts to an existing job, not replacing the job. The [row log](prior_postings_import_log.json) records every action.

The register now has {len(records)} jobs: {all_copied} with saved copies and {len(records)-all_copied} without. Among the {len(unique)} spreadsheet jobs, {copied} have copies, {len(unique)-copied} do not and {checked} were reported listed on {OBS}. These are historical observations, not a live check. No posting page was requested.

The earlier import already contributed {audit['previous_legacy_jobs']} jobs with origin “legacy import”. {audit['bundle_jobs']} spreadsheet IDs occur in the earlier bundle log and {audit['raw_jobs']} have local originals. Their registered copies were reused. No new HTML or PDF was created.

## How to run this from the project folder

Use the project with its existing Python installation, register, ICE data and archive. Save the unchanged comma-separated table (CSV) as data/legacy/prior_postings.csv. In the terminal, the window where you type commands, enter each line and press Enter:

1. `python -m pip install -r requirements.txt` installs the libraries. Expect “Successfully installed” or “Requirement already satisfied”.
2. `python import_prior_postings.py` adds the rows and rebuilds the comparison using local copies and, if needed, public Census town coordinates. Expect {len(lines)} rows and {len(records)} jobs on first import, or “Already imported” in a checkout with this report.
3. `python import_prior_postings.py` a second time should say “No changes.” This is called idempotent: repeating the command adds nothing.
4. `python check_crossref.py` checks the totals. Expect five numbered checks ending with agreement between the spreadsheet and map.
5. `python -m http.server 8000` starts a local web server. Expect “Serving HTTP”. Open localhost:8000 in your browser, select researcher list and no archived copy, then choose a title. You should see its source and observation, not an empty document. Press Ctrl+C in the terminal to stop.

## What each column means

- job_id is the primary key, the unique text label. Its number must end the url, saved as posting_url, which may now be offline.
- title, city and state supply the job title and place. Trim outer spaces and standardize state codes. Keep existing values and dates. Missing first_seen means no capture date.
- facility and type are researcher_facility_name and researcher_facility_type, not facts read from Aramark. facility_id becomes legacy_facility_id only. It groups spreadsheet rows, never government records.
- status_287g becomes researcher_287g_note. Compare to [active agreements](../ice/287g_agreements.json) through [documented facility links](../ice/agency_facility_links.json). Compare ice_detention_facility, saved as researcher_ice_listed, only with the [official-source register](../ice/facilities.json). Neither note assigns an ICE tag.
- live_on_2026_10_22 is a listed or not-listed observation on {OBS}. For a job without a later check the status reflects that date only. Last observed listed means the latest positive sighting, never a guessed removal date.
- source, how_known and comment are copied unchanged into legacy_source, legacy_how_known and legacy_comment. This is provenance: who supplied each claim and why.

## Facility comparisons

{len(walk)} distinct spreadsheet site IDs, including placeholders. {len(walk)-kinds['none']} matched: {kinds['exact']} exact and {kinds['fuzzy']} approximate. {sum(w['needs_review'] for w in walk)} groups need review, including {sum(w['needs_review'] and bool(w['matched_facility_id']) for w in walk)} accepted matches. {kinds['none']} have no match. In the [crosswalk](facility_crosswalk.json), null means no accepted identifier. The {sum(not r['facility_id'] for r in unique.values())} corporate rows without a site ID remain jobs, not a fabricated site.

Ignore punctuation and case and expand common abbreviations. Require the same state and a unique normalized name, preferring the same town. An approximate match needs the same town, first word and word count, plus at least 94% similarity using Python's SequenceMatcher (shared letter sequences). Flag every approximate match. Check the named operator and linked agencies separately. A sheriff or prison department alone cannot identify a particular building.

Title and posting notes can support Tier 2 only through a matched site. A copy must itself confirm the name to be called posting evidence. Location alone is Tier 3; nearby places are Tier 4. Blank, unidentified and unrecognized methods supply no name evidence. “In job description.” was not one of the approved methods. Existing archived evidence remains independent. A spreadsheet cannot establish a contract.

## Before and after

A separate, dated researcher import event follows the existing daily entry in the [card history](../crossref/ice_list_summary_history.json). The original daily count remains unchanged. Sites without a copy include location-only leads. The narrower notes-only count excludes location evidence.

| Measure | Before | After |
|---|---:|---:|"""]
    for key,value in audit["before"].items():
        output.append(f"| {key} | {value} | {audit['after'][key]} |")
    # Make each exception traceable by job ID, without hiding missing data.
    def section(title,items):
        output.append(f"\n## {title} ({len(items)})\n")
        output.extend(["- "+x for x in items] or ["None."])
    section("How known, all distinct values",[f"{k or '(blank)'}: {v}" for k,v in how.items()])
    section("Skipped rows",[f"Row {x['row']}: {x['reason']}" for x in lines if x["reason"]])
    section("Duplicate IDs and conflicts",[f"Row {x['row']} · {x['job_id']}: {x['conflicts'] or 'no conflicts'}" for x in lines if x.get("duplicate")])
    section("ICE disagreements or positive flags without confirmation",ice)
    section("287(g) differences at matched sites, not proof of countywide absence",agreements)
    section("Accepted matches to review",[w["legacy_facility_id"]+" · "+w["researcher_facility_name"]+" · "+w["verification_note"] for w in walk if w["needs_review"]])
    section("Posting notes not confirmed by a full name in the selected copy; location lead only",
            [x["job_id"]+" · "+x["researcher_facility_name"] for x in cr.read(cr.OUT/"matches.json")
             if x["current"] and x["html_path"] and x["evidence_tier"]>=3 and x["researcher_note"] in ("In job title.","In job posting.")])
    section("287(g) comparisons not possible",uncertain)
    section("Researcher facilities with no ICE/287(g) match",[w["legacy_facility_id"]+" · "+w["researcher_facility_name"]+" · "+w["verification_note"] for w in walk if not w["matched_facility_id"]])
    # Select examples across methods, archive availability and outcomes.
    linked={x["job_id"] for x in cr.read(cr.OUT/"matches.json") if x["current"]}
    examples={}
    for key,r in unique.items():
        j=records[key]
        group=(r["how_known"],r["live_on_2026_10_22"],key in linked,bool(j["snapshots"]))
        examples.setdefault(group,key)
    output.append("\n## Spot checks against the original rows\n\nJob | Researcher site | How known | Listed Oct 22 | Copy | Job lead | Check\n---|---|---|---|---|---|---")
    for key in list(dict.fromkeys([*examples.values(),*unique]))[:max(20,len(examples))]:
        r=unique[key]
        j=records[key]
        assert (j["researcher_facility_name"],j["legacy_how_known"],j["legacy_comment"],j["legacy_source"])==(r["facility"],r["how_known"],r["comment"],r["source"])
        assert any(o["date"]==OBS and (o["observation"]=="listed")==(r["live_on_2026_10_22"]=="True") for o in j["listing_observations"])
        output.append(f"{key} | {r['facility']} | {r['how_known'] or 'blank'} | {r['live_on_2026_10_22']} | {j['archive_status']} | {'yes' if key in linked else 'no'} | pass")
    return "\n".join(output)+"\n"


# Reading this file in a test should not start an import.
if __name__=="__main__":
    run()
