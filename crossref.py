"""Cross-reference (compare) two registers. Never change the original observations."""
import csv
import html
import io
import json
import math
import re
import time
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlparse

import requests

# Change the search radius here. A smaller number hides distant leads, not old records.
MILES = 25
MIN_SCORE = 0.94
DAY = datetime.now(timezone.utc).date().isoformat()
DATA = Path("data")
ICE = DATA / "ice"
OUT = DATA / "crossref"
GAZ = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_place_national.zip"
LABELS = {1: "Documented", 2: "Posting names facility", 3: "Same place", 4: "Nearby"}
CAVEAT = "These are leads: even a food contract or a job in the same town does not establish whose meals Aramark prepared or whether anyone in ICE custody ate them."
# State names sometimes replace postal codes. Keep different states separate.
STATES = dict(zip(
    "alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new hampshire|new jersey|new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|west virginia|wisconsin|wyoming|district of columbia|puerto rico|guam|northern mariana islands".split("|"),
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR GU MP".split()))


def read(path, default=None):
    # Missing inputs are different from empty results. Do not replace a good run.
    if not path.exists():
        if default is not None:
            return default
        phase = "1: python scraper.py" if path == DATA/"jobs.json" else "2: python ice_scraper.py"
        raise ValueError(f"Missing {path}. First run Phase {phase}")
    try:
        return json.loads(path.read_text(encoding="utf8"))
    except ValueError as error:
        raise ValueError(f"Check the commas and quotes in {path}: {error}") from error


def norm(value):
    # Normalizing makes a comparison copy. Keep the original spelling for readers.
    words = re.findall(r"\w+", (value or "").casefold().replace("’", "").replace("'", ""))
    return " ".join({"st": "saint", "ft": "fort", "mt": "mount"}.get(w, w) for w in words)


def place(row):
    # A join is like pairing two address books by their shared town and state columns.
    state = norm(row["state"])
    code = STATES.get(state, state.upper())
    city = norm(row["city"])
    # Expand only a known town in its own state, not every similar word.
    # This changes the comparison, never the spelling saved with a job.
    city = city.removesuffix(" "+code.lower())
    return CITY_NAMES.get((city,code),city), code


# New towns must be checked against the public address before adding them.
CITY_NAMES = {("council blfs","IA"):"council bluffs", ("decater","AL"):"decatur"}


def city_key(row):
    # A cache is a saved answer. Prefix town keys so they cannot replace street keys.
    return "city:" + "|".join(place(row))


def centers(jobs, cache):
    # Use one Census download instead of calling an API (a service programs ask
    # for data) once per job. Census internal points approximate city centers.
    wanted = {city_key(j) for j in jobs if city_key(j) not in cache and all(place(j))}
    if not wanted:
        return
    time.sleep(1.2)
    response = requests.get(GAZ, timeout=90)
    response.raise_for_status()
    places = defaultdict(list)
    # A ZIP holds compressed text. Read it directly without extracting any files.
    with zipfile.ZipFile(io.BytesIO(response.content)) as book:
        lines = book.read(book.namelist()[0]).decode("latin1").splitlines()
        for item in csv.DictReader(lines, delimiter="|"):
            city = re.sub(r" (city and borough|unified government|consolidated government|municipality|borough|city|CDP|town|village|metropolitan government)( \(balance\))?$", "", item["NAME"])
            # Boise City is the Census name for Boise, Idaho.
            if item["USPS"]=="ID" and city=="Boise City":
                city="Boise"
            key = "city:" + norm(city) + "|" + item["USPS"]
            if key in wanted:
                places[key].append(item)
    # Ambiguous names get no invented coordinates. Keep a dated negative result.
    if not places and len(wanted) > 20:
        raise ValueError("Check the Census place file before rebuilding nearby leads.")
    for key in sorted(wanted):
        hit = dict(provider=GAZ, date=DAY, geocode_status="unresolved")
        if len(places[key]) == 1:
            p = places[key][0]
            hit.update(latitude=float(p["INTPTLAT"]), longitude=float(p["INTPTLONG"]),
                       geocode_status="matched", name=p["NAME"], geoid=p["GEOID"])
        cache[key] = hit


def distance(a, b):
    # Geodistance means miles over Earth's surface. Haversine turns the two
    # differences in angle into a distance along a sphere, not a driving route.
    if any(r.get(k) is None for r in (a, b) for k in ("latitude", "longitude")):
        return None
    x, y = map(math.radians, (a["latitude"], b["latitude"]))
    d = math.radians(b["longitude"] - a["longitude"])
    h = math.sin((x-y)/2)**2 + math.cos(x)*math.cos(y)*math.sin(d/2)**2
    return 7917.6 * math.asin(math.sqrt(min(1, h)))


def contracts(rows, facilities):
    # People check the passage in context. Code checks the form, not its truth.
    result = defaultdict(list)
    for n, row in enumerate(rows, 1):
        try:
            for field in "facility_id contractor document_title publisher date url short_excerpt retrieved added_by".split():
                if not isinstance(row[field], str) or not row[field].strip():
                    raise ValueError(field)
            if row["facility_id"] not in facilities or "aramark" not in norm(row["contractor"]):
                raise ValueError("unknown facility or contractor")
            url = urlparse(row["url"])
            if url.scheme not in ("http", "https") or not url.hostname:
                raise ValueError("use a public web URL")
            # A monthly report may not give a day. Never invent one for display.
            date.fromisoformat(row["retrieved"])
            if len(row["date"])==7:
                datetime.strptime(row["date"],"%Y-%m")
            else:
                date.fromisoformat(row["date"])
            result[row["facility_id"]].append(row)
        except (KeyError, ValueError, TypeError) as error:
            raise ValueError(f"Check documented_contracts.json record {n}: {error}") from error
    return result


def aliases(f, agencies):
    # Generic headings like Main Jail and Adult Detention are not unique names.
    name = norm(re.sub(r"\s*\([^()]+\)$", "", f["name"]))
    names = set()
    # Observed variants belong to one site, not all correctional centers.
    names.update({
        # Both spellings occur in the archive. Job 682596 includes "of".
        "4cc8415ac0639e18":["correction center northwest ohio","correction center of northwest ohio"],
        "54e6755282be233d":["clinton county correctional"],
        "77a4e89f5ce55671":["james crabtree correctional facility"],
        "58080e4371793f2a":["eddie warrior correctional center"],
    }.get(f["facility_id"], []))
    # Some titles insert a parenthesized state before Jail, e.g. Orange County (NY) Jail.
    if name.endswith(" county jail"):
        names.add(name[:-5]+" "+place(f)[1].lower()+" jail")
    if name not in {"adult detention center", "adult detention", "detention center", "main jail",
                    "regional jail", "county jail", "sheriffs office and jail", "jail division"} and len(name) >= 9:
        names.add(name)
    # Only shorten a county jail name, not a similarly named private prison.
    county = norm(f.get("county"))
    if county.endswith(" county") and ("287(g) jail" in f["source_type"]) and (
            name.startswith(county+" ") or name in {"adult detention center", "adult detention", "main jail"}
            or name == county[:-7] + " detention facility"):
        names.add(county + " jail")
    if name.endswith(" county jail detention center"):
        names.add(name.removesuffix(" detention center"))
    if name.endswith(" correctional institution"):
        names.add(name.removesuffix("correctional institution") + "ci")
    if name.endswith(" community based facility"):
        names.add(name.removesuffix("community based facility") + "cbf")
    # A sheriff can oversee several sites. Require local corroboration for this alias.
    for agency in [f["operator_name"], *agencies]:
        if re.fullmatch(r".+ (county|parish) sheriffs (office|department)", norm(agency)):
            names.add(norm(agency))
    return sorted(names, key=lambda x: (-len(x), x))


def editions(jobs):
    # A snapshot is one saved version. A job can move, so never combine an
    # older description with the latest city. Keep the original job unchanged.
    for job in jobs:
        for snap in reversed(job.get("snapshots") or [job]):
            item = dict(job, edition=snap)
            for key in ("job_title","city","state","posting_url"):
                if key in snap:
                    item[key]=snap[key]
            item["capture_date"]=snap.get("date",job["first_seen"])
            item["capture_source"]=snap.get("source","live scrape" if snap is not job else job.get("origin","live scrape"))
            yield item


def snapshot(job):
    # Older callers still get the latest version. During comparison, read
    # the selected version and keep the original spelling for quotations.
    snap = job.get("edition") or (job.get("snapshots") or [job])[-1]
    path = snap.get("html_path", "")
    text = job["job_title"]
    if snap.get("page_looks_like_error"):
        # Keep the archive link for inspection, but never match a wall's words.
        text = ""
    elif path and Path(path).is_file():
        raw = Path(path).read_text(encoding="utf8")
        # Ignore the footer URL. Hyphenated web addresses can drop possessives
        # and turn Women's Eastern into an apparent match for Eastern.
        body = raw.split("<body>")[-1].split("</article>")[0]
        text = re.sub(r"https?://\S+", "", html.unescape(re.sub("<[^>]+>", " ", body)))
    else:
        path = ""
    text = " ".join(text.split())
    tokens = list(re.finditer(r"[\w’']+", text))
    words = [norm(m[0]) for m in tokens]
    positions = defaultdict(list)
    for i, word in enumerate(words):
        positions[word].append(i)
    return path, snap.get("pdf_path", ""), text, tokens, words, positions


def named(page, names, local):
    # Exact phrases win. Fuzzy matching accepts small spelling differences, but
    # a false positive (a convincing wrong site) can arise from a shared suffix.
    # Require the same first and last words, length, local area and one typo.
    path, pdf, text, tokens, words, positions = page
    for fuzzy in (False, True):
        for name in names:
            parts = name.split()
            agency = "sheriff" in name
            if (agency or fuzzy or len(parts) < 3) and not local:
                continue
            for i in positions.get(parts[0], []):
                end = i + len(parts)
                sample = words[i:end]
                if sample[-1] != parts[-1] or len(sample) != len(parts):
                    continue
                if fuzzy:
                    different = [(a,b) for a,b in zip(parts,sample) if a != b]
                    if len(parts)<3 or len(different)!=1 or min(map(len,different[0]))<5:
                        continue
                    score = SequenceMatcher(None, name, " ".join(sample)).ratio()
                    if score < MIN_SCORE or SequenceMatcher(None,*different[0]).ratio()<0.8:
                        continue
                elif sample != parts:
                    continue
                # Do not match a shorter institution inside another one's title.
                if i and words[i-1] in {"womens","mens","juvenile","north","south","east","west"}:
                    continue
                quote = text[tokens[i].start():tokens[end-1].end()]
                return quote, (f"fuzzy {score:.3f}" if fuzzy else "agency" if agency else "exact phrase")
    return "", ""


def identified(j):
    # An empty method or an unidentified site supports geography only.
    # The unexpected "In job description." is not a permitted upgrade.
    return (j.get("researcher_facility_type")!="unidentified" and
            norm(j.get("researcher_facility_name")) not in ("","unidentified facility") and
            j.get("legacy_how_known") in {"In job title.","In job posting.","Only facility in job location."})


def review_names(walk, jobs, facilities, register):
    # The original import is a historical record. Work on a copy, so a
    # later review can always be compared with that first decision.
    current = {key:dict(row) for key,row in walk.items()}
    towns = defaultdict(list)
    states = defaultdict(list)
    for f in facilities.values():
        if f["status"]=="listed":
            towns[place(f)].append(f)
            states[place(f)[1]].append(f)

    # Check each translation before using it. A moved or renamed building
    # needs another review. A repeated alias must not pick a winner by order.
    approved = {}
    local_names = defaultdict(dict)
    for a in register:
        f = facilities.get(a["facility_id"])
        key = a["legacy_facility_id"]
        # A county alone or a generic label must never become a site name.
        phrase=norm(a["alias"])
        if (phrase.endswith(" county") or phrase in ("","county jail","main jail","adult detention","unidentified facility")
                or not a["reason"].strip() or not a["source_url"].startswith("https://") or not date.fromisoformat(a["verified_on"])):
            raise ValueError("Check the public evidence for "+key)
        if key in approved or norm(a["alias"]) in local_names[place(a)]:
            raise ValueError("Conflicting reviewed names: "+key)
        if not f or place(f)!=place(a) or f["name"]!=a["official_name"]:
            raise ValueError("Recheck the facility name and town for "+key)
        if key in walk and (walk[key]["researcher_facility_name"]!=a["alias"] or walk[key]["type"]!=a["type"]
                            or walk[key]["matched_facility_id"] not in (None,a["facility_id"])):
            raise ValueError("Do not replace a different imported identity: "+key)
        approved[key]=a
        if f["status"]=="listed":
            local_names[place(a)][norm(a["alias"])]=a

    # A common institutional word cannot distinguish two jails. Use the
    # remaining words to propose leads, never to establish a relationship.
    generic=set("jail county sheriffs sheriff office center centre detention facility correctional corrections prison institution state department of and the adult city commissary food agency work release juvenile community annex main unit ci cc doc aldoc okdoc usg uscs".split())
    def distinctive(name):
        return {x for x in norm(name).split() if len(x)>2 and x not in generic}
    review=[]
    for key,row in current.items():
        if row["matched_facility_id"]:
            continue
        # Use the town from the original spreadsheet, even if a later
        # posting under this job number has moved to another city.
        locations=set()
        for job_id in row["job_ids"]:
            job=jobs[job_id]
            source=next((s for s in job.get("sources",[]) if s["source"]=="researcher spreadsheet"),job)
            locations.add(place(source))
        name=row["researcher_facility_name"]
        unknown=row["type"]=="unidentified" or norm(name) in ("","unidentified facility")
        local={f["facility_id"]:f for p in locations for f in towns[p]}
        candidates=[]
        words=distinctive(name)
        # Look throughout each state for strong spelling leads. Also list
        # local institutions, but label place alone as insufficient evidence.
        for state in sorted({s for town,s in locations}):
            for f in states[state]:
                if unknown:
                    continue
                same=f["facility_id"] in local
                common=words & distinctive(f["name"])
                related=words & distinctive(f.get("county","")+" "+f["operator_name"])
                close=bool(words and common and SequenceMatcher(None,norm(name),norm(f["name"])).ratio()>=0.82)
                # A short distinctive spelling can survive a change of
                # suffix or a nearby mailing town. Flag it, do not accept it.
                shared_name=bool(words and words<=common and max(map(len,words))>=6)
                if not same and not (close or shared_name):
                    continue
                why=("Similar name in a different town" if not same else
                     "Shared name words: "+", ".join(sorted(common)) if common else
                     "County or operator overlap only" if related else "Same town only")
                candidates.append(dict(facility_id=f["facility_id"],name=f["name"],city=f["city"],
                    reason=why,url=f["ice_facility_page_url"] or f["source_url"]))
        # A verified spelling is scoped to one state, town and type. If
        # the group spans towns, keep all possibilities out of the totals.
        a=approved.get(key)
        if a and locations=={place(a)} and a["facility_id"] in local and not unknown:
            status="Verified alias"
            why=a["reason"]
            row.update(matched_facility_id=a["facility_id"],match_method="verified alias",
                       verification_note=why,alias_record=a,needs_review=len(local)>1)
        elif unknown:
            status,why="Insufficient evidence","The researcher did not identify a facility."
        elif candidates or a:
            status="Needs review"
            why=("The jobs use different locations. Check individual saved copies." if a else
                 ("Multiple facilities share the town. " if len(local)>1 else "")+"No approved translation for this place. Do not infer a building from geography.")
            row.update(needs_review=True,verification_note=why)
        else:
            status,why="No candidate in register","No listed site in the town or close same-state name. Not proof of absence."
        review.append(dict(legacy_facility_id=key,name=name,locations=sorted(t+", "+s for t,s in locations),
            status=status,needs_review=row["needs_review"],reason=why,job_ids=row["job_ids"],
            matched_facility_id=row["matched_facility_id"],candidates=candidates))
    return current,review,local_names


def worksite(job, page):
    # A title may name a building that isn't in either government list.
    # Read the title even without a saved page. Only use such a clue to
    # rule out guesses, never as a quotation or a new positive match.
    title=job["job_title"].strip()
    text=page[2] if page[0] else ""
    clues=[]
    # Look for the employer's worksite label and ordinary sentences such
    # as "The Food Service Worker at ... supervises inmates". Stop before
    # the pay, duties or boilerplate rather than treating them as names.
    for hit in re.finditer(
        r"\b(?:facility location\s*:|work(?:site| location)\s*:|"
        r"(?:worker|manager|supervisor|director|cook|lead|driver|position|role) (?:is (?:based |located )?)?(?:at|for))\s+"
        r"(.{3,105}?)(?=\s+(?:supervises|oversees|provides|will|is |works|manages|performs|leads|assists|responsible|job responsibilities|candidates|salary|pay rate)|\s*\$|[;!]|$)",
        text,re.I):
        phrase=hit[1].strip(" ,.-")
        if phrase and norm(phrase) not in {"aramark","aramark correctional services","correctional services","the position"}:
            clues.append(("Saved description",phrase))
    # A named institution in running text can lack the labels above.
    # Require a proper name, not the generic words "correctional facility".
    for hit in re.finditer(
        r"\b(?:[A-Z][\w’'.-]* ){1,6}(?:County Jail|State Penitentiary|Justice Complex|"
        r"Correction(?:al|s)? (?:Center|Complex|Institution|Facility)|Detention (?:Center|Facility)|"
        r"Regional Jail|State Prison|Reformatory)\b",text):
        if norm(hit[0]).split()[0] not in {"a","the","our","secure","in","at","this","industry"}:
            clues.append(("Saved wording",hit[0]))
    # A suffix after the role often names a client, a corrections system
    # or a unit. Do not turn that employer into every jail in the town.
    suffix=re.split(r"\s+[-–]\s*|\s*[-–]\s+",title,maxsplit=1)
    if len(suffix)>1 and norm(suffix[1]) not in ("corrections","aramark corrections","full time","part time","day shift","night shift","weekends"):
        clues.append(("Title",suffix[1].strip()))
    elif re.search(r"\b(?:jail|prison|penitentiary|detention|justice complex|correctional (?:center|facility|institution)|reformatory|ASPC|ALDOC|OKDOC)\b",title,re.I):
        clues.append(("Title",title))
    # A corporate or distribution job is not a request to hire staff at
    # the local jail. Specific saved worksite evidence still takes priority.
    if re.search(r"\b(?:warehouse|business development|vice president|regional director|district manager|field marketing|marketing analyst|field sales|strategic partnerships|strategic sourcing|supply chain|logistics|culinary development|business analyst|accounting|accountant|remote|menu analyst|multi.site|reserve food service|IN2WORK|union supply)\b",title,re.I):
        return "Non-site or regional role: "+title, []
    # A location printed in the description can be a remote assignment
    # or a delivery office. Do not substitute a jail in that city.
    location=re.search(r"\bLocation:\s*(\d+ [^,]{3,55}|[^.]{1,50}\bremote\b)",text,re.I)
    if location:
        clues.append(("Saved workplace",location[1]))
    # A researcher's unconfirmed name can prevent a misleading geography
    # match. Even a blank identification method cannot promote that name.
    label=job.get("researcher_facility_name","")
    if not clues and norm(label) not in ("","unidentified facility"):
        clues.append(("Researcher label only",label))
    if not clues:
        return "",[]
    return "; ".join(dict.fromkeys(source+": "+s for source,s in clues)),[norm(s) for _,s in clues]


def compatible_place(f, phrases, names, same, target):
    # This check can keep an existing place lead, never create one.
    # A verified site ID or an exact named site can constrain an otherwise
    # unverified title. A county alone must agree with the local agency.
    if not same or not phrases:
        return False
    if target and f["facility_id"]!=target:
        return False
    for wording in phrases:
        if wording in names or wording==norm(f["name"]) or wording==norm(f["address_line"]):
            continue
        county=re.fullmatch(r"(.+ county)(?: [a-z]{2})?",wording)
        if county and any((" "+county[1]+" ") in (" "+norm(f.get(k))+" ") for k in ("name","operator_name","county")):
            continue
        return False
    return True


def compare(jobs, facilities, links, agreements, docs, cache, walk=None, local_names=None, excluded=None):
    # Connect an agency to a site only through a source link, never its county alone.
    agency = {a["agency_id"]:a["raw_agency_name"] for a in agreements}
    by_site = defaultdict(list)
    for link in links:
        by_site[link["facility_id"]].append(dict(name=agency[link["agency_id"]],
            models=link["models"], url=link["source_url"]))
    sites = {}
    # A street in a town column is not a town. Check that address only
    # for reviewed sites, and only alongside their full alias in a copy.
    streets=defaultdict(dict)
    for (_,state),entries in (local_names or {}).items():
        for phrase,a in entries.items():
            street=norm(facilities[a["facility_id"]]["address_line"])
            if re.match(r"^\d+ ",street):
                streets[street,state][phrase]=a
    cities = Counter(place(f) for f in facilities.values() if f["status"]=="listed")
    for fid, f in facilities.items():
        sites[fid] = aliases(f, [a["name"] for a in by_site[fid]])
    # Each evidence tier is a strength category. Start with geography, then
    # replace it only when stronger evidence identifies this particular site.
    for j in editions(jobs):
        city, state = place(j)
        point = cache.get(city_key(j), {})
        page = snapshot(j)
        # Read each version independently, including titles for jobs
        # without an archive. Never treat an unrecognized name as blank.
        signal,phrases=worksite(j,page)
        # A spreadsheet title is not an archived page. Keep independent
        # evidence from earlier captures even when a spreadsheet disagrees.
        record=(walk or {}).get(j.get("legacy_facility_id"),{})
        target=record.get("matched_facility_id")
        uncopied=not (page[0] or page[1])
        specific=uncopied and identified(j)
        # Do not carry a translation into a later edition in another town.
        if record.get("alias_record") and place(record["alias_record"])!=(city,state):
            target=None
        # The import may have established a spelling, but it cannot
        # override a different name in the actual title or saved body.
        translation=norm(record.get("researcher_facility_name"))
        if specific and not target:
            continue
        # Search actual saved text for complete approved phrases, not
        # partial words or approximate spellings. Never use a bare county.
        verified={}
        if page[0]:
            choices={**(local_names or {}).get((city,state),{}),**streets.get((city,state),{})}
            for phrase,a in choices.items():
                text,kind=named(page,[phrase],True)
                if text and kind=="exact phrase":
                    verified[a["facility_id"]]=(text,a)
        for fid, f in facilities.items():
            if specific and fid!=target:
                continue
            town, region = place(f)
            same = bool(city and state and (city,state)==(town,region))
            county = norm(j.get("county"))
            shared = bool(city and state and county and county not in {"n a","unknown"} and state==region and county==norm(f.get("county")))
            quote, kind = named(page, sites[fid], same or shared) if page[0] and state and state==region else ("","")
            # An alias is evidence of identity, not a contract. Its own
            # wording can support Tier 2 at most. Keep independent proof.
            alias=record.get("alias_record") if fid==target else None
            if fid in verified and not quote:
                quote,alias=verified[fid]
                kind="verified facility alias"
            # Link to a note only through the crosswalk, never through its
            # ICE flag. A shared place is not a named worksite.
            note=j.get("legacy_how_known","") if fid==target and identified(j) else ""
            by_note=specific and note in {"In job title.","In job posting."}
            miles = None
            if by_note:
                tier,reason,snippet=2,"researcher note","Researcher's note: "+note+" "+j["researcher_facility_name"]
            elif quote:
                tier, reason, snippet = 2, kind, quote
            elif same or shared:
                tier, reason = 3, "same city" if same else "same county"
                snippet = f"{reason}: {j['city'] if same else j['county']}, {state}"
            else:
                miles = distance(point, f) if city and state else None
                if miles is None or miles > MILES:
                    continue
                tier, reason = 4, "city point to facility"
                snippet = f"{miles:.2f} miles from {j['city']}, {state} to {town}, {region}"
            # If another named site, client or role contradicts the place
            # guess, keep the explanation for the old record and skip it.
            permitted=sites[fid]+([translation] if target==fid and translation else [])
            if tier>=3 and signal and not compatible_place(f,phrases,permitted,same,target):
                if excluded is not None:
                    excluded.setdefault(j["job_id"]+":"+fid,signal)
                continue
            # A contract proves a site relationship, not that a particular job
            # belongs there. Do not upgrade proximity alone or a conflicting title.
            review = []
            # The headline includes same-place leads. Make their remaining
            # uncertainty explicit even in a town with just one listed site.
            if tier==3 and "ICE list" in f["source_type"]:
                review.append("Place alone does not identify this ICE-listed workplace")
            if alias and (norm(j["city"]),state) in CITY_NAMES:
                review.append("Check corrected town spelling: "+j["city"]+" / "+f["city"])
            if alias and not same and city==norm(f["address_line"]):
                review.append("The job town field contains the facility's street address")
            if tier==3 and fid!=target and record.get("needs_review") and not target:
                review.append("Unresolved researcher name. This is not a verified building match.")
            if same and norm(j["city"])=="council blfs" and state=="IA" and tier==3:
                review.append("Council Blfs means Council Bluffs. The title names a county, not a jail.")
            if alias and not quote and not by_note and tier>=3:
                review.append("Facility name reviewed; this job is linked by location only")
            if by_note and re.search(r"commissary|delivery",j["job_title"],re.I):
                review.append("Delivery or commissary work does not establish meal service")
            # Geography must not hide a conflicting title or a researcher
            # claim that the selected archived edition cannot confirm.
            if note in ("In job title.","In job posting.") and not uncopied and not quote:
                review.append("Saved edition does not confirm the researcher's full name match")
            if uncopied and tier==3 and j.get("researcher_facility_name") and not note and j.get("researcher_facility_type")!="unidentified":
                review.append("Location only; check the researcher-supplied site or role")
            if note and record.get("needs_review") and not alias:
                review.append("Check researcher facility: "+record["match_method"]+" name match or town difference")
            # The posting names ASPC - Yuma, not the ICE site in San Luis.
            # Retain the place lead under the same rule, but warn readers.
            if tier==3 and re.search(r"\bASPC\b",j["job_title"],re.I):
                review.append("Posting names "+j["job_title"].split(" - ",1)[-1]+", not this facility")
            if cities[town, region]>1:
                review.append("Multiple facilities in the same city")
            if kind.startswith("fuzzy") or kind=="agency":
                review.append("Check spelling or agency coverage")
            if tier==2 and not same:
                review.append("Posting town differs")
            if tier==3 and re.search(r"jail|prison|commissary|detention|correctional|juvenile|\bCI\b|\bDOC\b",j["job_title"],re.I) or (tier==3 and re.search(r"facility location:| at .{2,35}correctional center",page[2],re.I)):
                review.append("Check for a different institution or role")
            # Prefer the dated reading copy. A legacy job without any copy
            # can still supply a place lead, never a dead external evidence link.
            legacy = j["capture_source"]=="legacy import" or j.get("origin")=="legacy import"
            evidence = page[0] or page[1] or ("data/legacy/import_log.json" if legacy else j["posting_url"])
            basis = snippet
            # Keep both sources: dated contract and posting, even for a removed job.
            documents = docs.get(fid, [])
            if not legacy and documents and kind=="exact phrase" and ("ICE list" in f["source_type"] or by_site[fid]):
                doc = max(documents, key=lambda d:d["date"])
                tier, snippet, evidence = 1, doc["short_excerpt"], doc["url"]
                reason = "facility food service document; job link: " + reason
            yield dict(match_id=str(j["job_id"])+":"+fid,job_id=j["job_id"],job_title=j["job_title"],
                evidence_basis="researcher note" if by_note else "archived posting text" if quote else "location only",
                researcher_note=note,researcher_facility_name=j.get("researcher_facility_name","") if note else "",
                observation_date="2026-10-22" if "legacy_facility_id" in j else "",
                job_origin=j.get("origin","live scrape"),snapshot_date=j["capture_date"],snapshot_source=j["capture_source"],
                job_city=j["city"],job_state=state,posting_url=j["posting_url"],job_status=j["status"],
                html_path=page[0],pdf_path=page[1],facility_id=fid,facility_name=f["name"],
                facility_operator=f["operator_name"],facility_city=f["city"],facility_state=region,
                facility_status=f["status"],facility_source_type="both" if len(f["source_type"])>1 else f["source_type"][0],
                on_ice_list="ICE list" in f["source_type"] and f["status"]=="listed",
                facility_url=f["ice_facility_page_url"] or f["source_url"],agencies_287g=by_site[fid],
                evidence_tier=tier,evidence_label=LABELS[tier],evidence_text=snippet,evidence_url=evidence,
                reason=reason,posting_basis=basis,document=doc if tier==1 else None,
                distance_miles=round(miles,2) if tier==4 else None,needs_review=bool(review),
                review_reasons=review,reviewer_notes="",current=True,
                **({"alias_record":alias} if alias else {}))


def screen(rows, facilities):
    # A posting may have several editions. Only compare conclusions about
    # the same dated copy, so an old worksite cannot leak into a new job.
    named_sites = defaultdict(set)
    towns = Counter(place(f) for f in facilities.values() if f["status"]=="listed")
    def copy_key(r):
        return r["job_id"],r["snapshot_date"],r["html_path"]
    for r in rows:
        if r["html_path"] and r["evidence_tier"]<=2 and r["reason"]!="agency" and not r["reason"].startswith("fuzzy"):
            named_sites[copy_key(r)].add(r["facility_name"])

    # These notes describe the automatic check. They are not a human
    # sign-off and never promote a lead or remove a required warning.
    for r in rows:
        if not r["needs_review"]:
            continue
        tier=r["evidence_tier"]
        other=sorted(named_sites[copy_key(r)]-{r["facility_name"]})
        lines=["Archive check (automated), copy dated "+r["snapshot_date"]+"." if r["snapshot_date"] else "Archive check (automated): no dated copy."]
        if not r["html_path"]:
            lines.append("No readable HTML copy to check. Inspect the original evidence.")
        elif tier==1:
            lines.append("The posting matches “"+r["posting_basis"]+"”. The cited document covers the site, not this specific job.")
        elif r["reason"]=="agency":
            lines.append("The posting says “"+r["posting_basis"]+"”. The office is linked to this jail, but the wording does not identify the building.")
        elif tier==2:
            lines.append("Posting wording: “"+r["posting_basis"]+"”. This is posting evidence, not a contract.")
            if "Posting town differs" in r["review_reasons"]:
                lines.append("The listing uses "+r["job_city"]+"; the facility record uses "+r["facility_city"]+". The name, not the town, supports this lead.")
        elif other:
            lines.append("The same copy points to "+", ".join(other)+". Do not attribute that evidence to "+r["facility_name"]+".")
        elif tier==4:
            lines.append("Only the distance from the job town supports this lead. It is excluded from the ICE count.")
        else:
            lines.append("No qualifying name match for "+r["facility_name"]+". The shared place alone cannot identify the worksite.")
        if re.search(r"commissary|warehouse",r["job_title"],re.I):
            lines.append("This role does not establish meal service.")
        count=towns[place(facilities[r["facility_id"]])]
        if count>1:
            lines.append(str(count)+" listed facilities share this town.")
        r["reviewer_notes"]=" ".join(lines)


def merge(old, fresh, jobs, facilities, excluded=None):
    # Research depends on timing: a posting might first appear just as a jail
    # opens. Preserve the earlier values, not just the latest conclusion.
    # Several editions can support the same pair. Keep the strongest, then
    # prefer independent live evidence and the newest date on equal strength.
    rows = {}
    def ranking(r):
        return (-r["evidence_tier"],r.get("snapshot_source")=="live scrape",r.get("snapshot_date",""))
    for candidate in fresh:
        key=candidate["match_id"]
        if key not in rows or ranking(candidate)>ranking(rows[key]):
            rows[key]=candidate
    # Older copies sometimes omit the site now visible in another edition.
    # Preserve every independent named match but never use a generic edition
    # to add competing buildings for the same job. Retain the original row
    # in the historical section below, with the reason for the correction.
    excluded=excluded if excluded is not None else {}
    named_jobs=defaultdict(set)
    for r in rows.values():
        if r["evidence_tier"]<=2:
            named_jobs[r["job_id"]].add(r["facility_name"])
    eligible={}
    for key,r in rows.items():
        named_elsewhere=named_jobs.get(r["job_id"])
        if r["evidence_tier"]>=3 and (named_elsewhere or key in excluded):
            if named_elsewhere:
                excluded[key]="Named evidence points to "+", ".join(sorted(named_elsewhere))
            continue
        eligible[key]=r
    rows=eligible
    screen(rows.values(),facilities)
    for prev in old:
        key = prev["match_id"]
        job, site = jobs.get(prev["job_id"]), facilities.get(prev["facility_id"])
        row = rows.setdefault(key, dict(prev, current=False, on_ice_list=False))
        # A retired lead is not a finding. Leave the original place,
        # evidence, dates and reviewer notes intact for an audit.
        if not row["current"] and key in excluded:
            row["exclusion_reason"]=excluded[key]
        # Earlier-only rows may predate the addition of the origin columns.
        row.setdefault("job_origin",(job or {}).get("origin","live scrape"))
        row.setdefault("snapshot_source",row["job_origin"])
        row.setdefault("snapshot_date",prev["last_seen"])
        # Historical-only pairs predate the evidence labels.
        row.setdefault("evidence_basis","archived posting text" if row["evidence_tier"]<=2 else "location only")
        row.setdefault("researcher_note","")
        row.setdefault("researcher_facility_name","")
        row.setdefault("observation_date","")
        # Keep hand-written notes. Recompute only our automatic notes when
        # the winning copy changes; the old wording stays in history.
        if prev["reviewer_notes"] and not prev["reviewer_notes"].startswith("Archive check (automated)"):
            row["reviewer_notes"] = prev["reviewer_notes"]
        row["job_status"] = job["status"] if job else "no longer listed"
        row["facility_status"] = site["status"] if site else "no longer listed"
        row["on_ice_list"] = bool(site and site["status"]=="listed" and "ICE list" in site["source_type"])
        row.update(first_seen=prev["first_seen"],last_seen=prev["last_seen"],history=list(prev["history"]))
        changes = {k:prev[k] for k in row if k not in {"history","same_day_revisions"} and k in prev and prev[k]!=row[k]}
        # Preserve the original entry even if two research passes take
        # place on one day. Only actual differences enter the second log.
        row["same_day_revisions"]=list(prev.get("same_day_revisions",[]))
        if changes:
            log="same_day_revisions" if any(h["date"]==DAY for h in row["history"]) else "history"
            row[log].append(dict(date=DAY,previous=changes))
    for row in rows.values():
        row.setdefault("first_seen",DAY)
        # Use the same field order on the first and all later runs so even
        # the spreadsheet header stays byte-for-byte identical on a repeat.
        row.setdefault("last_seen",DAY)
        row.setdefault("history",[])
        row.setdefault("same_day_revisions",[])
        if row["current"]:
            row["last_seen"]=DAY
    return sorted(rows.values(),key=lambda r:r["match_id"])


def summarize(rows, facilities):
    # Group the current comparisons by building. Archived jobs still count;
    # the listed count answers a different question about current hiring.
    grouped = defaultdict(list)
    for r in rows:
        if r["current"]:
            grouped[r["facility_id"]].append(r)
    result = []
    for fid, group in grouped.items():
        f = facilities[fid]
        best = min(group,key=lambda r:(r["evidence_tier"],r["needs_review"],r["match_id"]))
        result.append(dict(facility_id=fid,name=f["name"],operator_name=f["operator_name"],city=f["city"],
            state=best["facility_state"],source_type=f["source_type"],status=f["status"],
            on_ice_list=best["on_ice_list"],best_tier=best["evidence_tier"],evidence_label=best["evidence_label"],
            posting_count=len(group),listed_count=sum(r["job_status"]=="listed" for r in group),
            job_ids=[r["job_id"] for r in group],evidence_url=best["evidence_url"],needs_review=best["needs_review"],
            legacy_only=all(r["snapshot_source"]=="legacy import" for r in group),
            evidence_basis=best["evidence_basis"],researcher_note=best["researcher_note"],
            no_copy=not any(r["html_path"] or r["pdf_path"] for r in group),
            notes_only=all(r["evidence_basis"]=="researcher note" for r in group),
            review_reasons=best["review_reasons"],
            legacy_count=sum(r["snapshot_source"]=="legacy import" for r in group),
            snapshot_date=best["snapshot_date"],snapshot_source=best["snapshot_source"],
            latitude=f["latitude"],longitude=f["longitude"]))
    return sorted(result,key=lambda f:(f["best_tier"],f["state"],f["name"]))


def card(summary, facilities, dates):
    # Two tests: active on ICE's list AND at least one non-nearby link.
    listed = [f for f in facilities.values() if "ICE list" in f["source_type"] and f["status"]=="listed"]
    sites = [s for s in summary if s["on_ice_list"] and s["best_tier"]<=3]
    states = Counter(s["state"] for s in sites)
    return dict(total_ice_listed_facilities=len(listed),aramark_sites_count=len(sites),
        no_copy_count=sum(s["no_copy"] for s in sites),notes_only_count=sum(s["notes_only"] for s in sites),
        counts_by_tier={str(t):sum(s["best_tier"]==t for s in sites) for t in (1,2,3)},
        counts_by_state=dict(sorted(states.items())),states=sorted(states),sites=sites,
        share=round(100*len(sites)/len(listed)) if listed else 0,last_updated=DAY,
        ice_updated=max((f["ice_list_updated"] for f in listed),default="unknown"),
        jobs_retrieved=dates["Jobs"],ice_retrieved=dates["ICE list"],needs_review_count=sum(s["needs_review"] for s in sites),
        legacy_only_count=sum(s["legacy_only"] for s in sites),caveat=CAVEAT)


def put(path, value):
    # Write only changed bytes. A temporary file prevents half-written JSON.
    data = value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)+"\n"
    if path.exists() and path.read_bytes()==data.encode():
        return
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_bytes(data.encode())
    tmp.replace(path)


def sheet(rows):
    # CSV puts one record per spreadsheet row. Nested lists remain readable JSON.
    buf=io.StringIO()
    if rows:
        # Some pairs have additional evidence. Include those columns even
        # when the first record in the spreadsheet has no reviewed alias.
        writer=csv.DictWriter(buf,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})
    return buf.getvalue()


def main():
    global DAY
    # Read history before anything else. A missing input must not empty an export.
    old=read(OUT/"matches.json",[])
    history=read(OUT/"ice_list_summary_history.json",[])
    jobs={j["job_id"]:j for j in read(DATA/"jobs.json")}
    # The one-time import uses the project's Zurich date. During the hour
    # before UTC midnight, do not backdate its effects into yesterday's log.
    DAY=max([DAY]+[j.get("imported_on","") for j in jobs.values()])
    facilities={f["facility_id"]:f for f in read(ICE/"facilities.json")}
    links=read(ICE/"agency_facility_links.json")
    agreements=read(ICE/"287g_agreements.json")
    if not jobs or not facilities or not agreements:
        raise ValueError("Empty source. Run Phase 1 (python scraper.py) and Phase 2 (python ice_scraper.py) first.")
    # A new project can start with no documents. A missing register on a
    # later run is a possible accident, not permission to downgrade every row.
    if (OUT/"facility_summary.json").exists() and (not old or not history):
        raise ValueError("Restore matches.json and ice_list_summary_history.json from the last good commit")
    docs=contracts(read(OUT/"documented_contracts.json",None if old else []),facilities)
    cache=read(ICE/"geocode_cache.json",{})
    centers(list(editions(jobs.values())),cache)
    # Load the saved translation table even in the weekly temporary folder.
    walk={x["legacy_facility_id"]:x for x in read(DATA/"legacy/facility_crosswalk.json",[])}
    if any(j.get("legacy_facility_id") and j["legacy_facility_id"] not in walk for j in jobs.values()):
        raise ValueError("Missing researcher facility crosswalk")
    # The weekly job copies this whole folder. A missing register after
    # the first review is an error, not permission to discard decisions.
    register=read(OUT/"facility_aliases.json",None if (OUT/"alias_review.json").exists() else {"aliases":[]})
    walk,review,local_names=review_names(walk,jobs,facilities,register["aliases"])
    excluded={}
    fresh=compare(jobs.values(),facilities,links,agreements,docs,cache,walk,local_names,excluded)
    rows=merge(old,fresh,jobs,facilities,excluded)
    summary=summarize(rows,facilities)
    # Dates come from the underlying records, not the computer viewing the page.
    dates={"Jobs":max(j["last_seen"] for j in jobs.values()),
           "Job copies":sorted({s["date"] for j in jobs.values() for s in j["snapshots"]}),
           "ICE list":read(ICE/"source_check.json",{}).get("retrieved") or max(f["last_seen"] for f in facilities.values()),
           "287(g) workbook":max(a["source_retrieved"] for a in agreements),
           "Agency links":sorted({a["retrieved"] for a in links}),
           "Contract sources":sorted({d["retrieved"] for group in docs.values() for d in group}),
           "Census places":sorted({v["date"] for k,v in cache.items() if k.startswith("city:")}),
           "Facility coordinates":sorted({b["date"] for f in facilities.values() for b in f["buildings"] if b.get("date")})}
    # Even at a qualifying site, do not count a nearby job in the card.
    top=card(summarize([r for r in rows if r["evidence_tier"]<=3],facilities),facilities,dates)
    # Freeze the first count each day. Comparing IDs reveals who joined or left.
    # The first daily count is frozen. A one-time import on the same
    # date is a separate event, never a second scheduled observation.
    imported=bool(walk) and not any(h.get("event")=="researcher import" for h in history)
    if imported or not any(day["date"]==DAY for day in history):
        ids=[s["facility_id"] for s in top["sites"]]
        previous=set(history[-1]["facility_ids"]) if history else set()
        history.append(dict(date=DAY,event="researcher import" if imported else "daily",
                            no_copy_count=top["no_copy_count"],notes_only_count=top["notes_only_count"],
                            removed_facility_ids=sorted(previous-set(ids)),
                            count=top["aramark_sites_count"],counts_by_tier=top["counts_by_tier"],
                            facility_ids=ids,new_facility_ids=sorted(set(ids)-previous),
                            legacy_only_count=top["legacy_only_count"]))
    # GeoJSON describes map shapes. Keep one point per pair, longitude first;
    # missing coordinates stay null rather than pointing at an invented place.
    features=[]
    for r in rows:
        f=facilities.get(r["facility_id"],{})
        # Keep the feature ID for audit but do not pin a rejected lead.
        coords=[f.get("longitude"),f.get("latitude")] if r["current"] else [None,None]
        features.append(dict(type="Feature",geometry=None if None in coords else dict(type="Point",coordinates=coords),
            properties={k:r[k] for k in ("match_id","job_id","job_origin","snapshot_date","snapshot_source","facility_id","facility_name","evidence_tier","evidence_basis","researcher_note","evidence_url","current","on_ice_list","alias_record","exclusion_reason") if k in r}))
    # Reconcile both sides, including places where no result could be mapped.
    matched={r["job_id"] for r in rows if r["current"]}
    linked={f["facility_id"] for f in summary}
    # Missing places do not mean a job was outside the search radius.
    # Explain missing links without implying that the job was deleted.
    conflicts={key.split(":")[0]:why for key,why in excluded.items()}
    missing_jobs=[dict(j,unmatched_reason="Geography excluded. "+conflicts[k] if k in conflicts else
        "No verified facility translation; see alias review" if identified(j) and not walk.get(j["legacy_facility_id"],{}).get("matched_facility_id") else
        "Missing city or state" if not all(place(j)) else
        "No name or place match; no unique town point" if cache.get(city_key(j),{}).get("latitude") is None
        else "No qualifying name, place or nearby facility") for k,j in jobs.items() if k not in matched]
    missing_sites=[f for k,f in facilities.items() if k not in linked]
    gaps=dict(dates=dates,updated=DAY,radius=MILES,unmatched_jobs=len(missing_jobs),unmatched_facilities=len(missing_sites),
        job_origins=dict(Counter(j.get("origin","live scrape") for j in jobs.values())),
        no_ice_posting=[f["name"] for f in missing_sites if f["status"]=="listed" and "ICE list" in f["source_type"]],
        no_city_point=sorted({j["city"]+", "+j["state"] for j in jobs.values() if cache.get(city_key(j),{}).get("latitude") is None}),
        no_contract=[f["name"]+" ("+f["state"]+")" for f in summary if f["facility_id"] not in docs],
        no_pin=sum(s["latitude"] is None for s in summary),documents=sum(map(len,docs.values())))
    OUT.mkdir(parents=True,exist_ok=True)
    # Keep the import snapshot unchanged. Publish today's decisions and
    # all rejected or uncertain candidates separately from job evidence.
    put(OUT/"reviewed_crosswalk.json",list(walk.values()))
    put(OUT/"alias_review.json",review)
    put(OUT/"alias_review.csv",sheet(review))
    if not (OUT/"documented_contracts.json").exists():
        put(OUT/"documented_contracts.json",[])
    for name,items in [("matches",rows),("facility_summary",summary)]:
        put(OUT/(name+".json"),items)
        put(OUT/(name+".csv"),sheet(items))
    # Offer a ready-to-use spreadsheet without requiring a researcher
    # to filter the complete append-only history by hand.
    put(OUT/"current_matches.csv",sheet([r for r in rows if r["current"]]))
    put(OUT/"excluded_matches.csv",sheet([dict(job_id=r["job_id"],job_title=r["job_title"],
        original_facility=r["facility_name"],original_tier=r["evidence_tier"],
        reason=r["exclusion_reason"],copy=r["html_path"],facility_source=r["facility_url"],
        match_id=r["match_id"]) for r in rows if not r["current"] and r.get("exclusion_reason")]))
    for name,items in [("unmatched_jobs",missing_jobs),("unmatched_facilities",missing_sites),
                       ("ice_list_summary",top),("ice_list_summary_history",history),("gaps",gaps)]:
        put(OUT/(name+".json"),items)
    put(OUT/"matches.geojson",dict(type="FeatureCollection",features=features))
    put(ICE/"geocode_cache.json",cache)
    print(sum(r["current"] for r in rows),"current pairs;",len(summary),"sites;",top["aramark_sites_count"],"on card;",len(missing_jobs),"jobs without matches")


if __name__=="__main__":
    # Exit with a clear error so automation can restore the last good edition.
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Cross-reference stopped: {error}. Check the inputs and run python crossref.py again.")
