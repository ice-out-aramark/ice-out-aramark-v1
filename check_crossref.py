"""Run from the project folder. These five checks only read saved files."""
import csv
from collections import Counter
from pathlib import Path
from crossref import DATA, ICE, OUT, read, place, MILES, snapshot, editions, worksite, compatible_place, norm


# An assertion stops the test at the first broken rule. Never run with python -O,
# an option which skips assertions. Use real IDs rather than fixed weekly counts.
def check():
    jobs = {j["job_id"]: j for j in read(DATA/"jobs.json")}
    facilities = {f["facility_id"]: f for f in read(ICE/"facilities.json")}
    rows = read(OUT/"matches.json")
    active = [r for r in rows if r["current"]]
    sites = read(OUT/"facility_summary.json")
    card = read(OUT/"ice_list_summary.json")
    history = read(OUT/"ice_list_summary_history.json")
    # The import snapshot is permanent. Every previously missing name
    # must have a review, and no candidate alone can fill a blank ID.
    original=read(DATA/"legacy/facility_crosswalk.json",[])
    effective={r["legacy_facility_id"]:r for r in read(OUT/"reviewed_crosswalk.json")}
    audit=read(OUT/"alias_review.json")
    approved=read(OUT/"facility_aliases.json",{"aliases":[]})["aliases"]
    assert len(effective)==len(original)
    missing={r["legacy_facility_id"] for r in original if not r["matched_facility_id"]}
    assert len(audit)==len(missing) and missing=={r["legacy_facility_id"] for r in audit}
    for r in original:
        if r["matched_facility_id"]:
            assert effective[r["legacy_facility_id"]]==r
    for entry in audit:
        resolved=effective[entry["legacy_facility_id"]]
        assert entry["matched_facility_id"]==resolved["matched_facility_id"]
        if entry["matched_facility_id"]:
            assert resolved["alias_record"] in approved and entry["status"]=="Verified alias"
            assert entry["matched_facility_id"]==resolved["alias_record"]["facility_id"]
        elif entry["candidates"]:
            assert entry["needs_review"]

    # Count each pair once. A day can appear only once in the card log.
    assert len(rows) == len({(r["job_id"], r["facility_id"]) for r in rows})
    # The prior import may follow a frozen daily count on the same date.
    assert len(history) == len({(r["date"],r.get("event","daily")) for r in history})
    assert sum(h.get("event")=="researcher import" for h in history)<=1
    assert len(sites) == len({r["facility_id"] for r in sites})
    print("1. Current pairs, retained pairs, facilities and card records:", len(active),len(rows),len(sites),len(history))
    # Test both kinds of mistake without creating any fake archive files.
    # A title without a copy must rule out an unrelated same-town site.
    title={"job_title":"Food Service Worker - Arapahoe Justice Complex"}
    signal,phrases=worksite(title,("","",""))
    for facility in facilities.values():
        if facility["name"]=="Denver Contract Detention Facility (Aurora)":
            assert signal and not compatible_place(facility,phrases,[],True,None)
    # Named evidence in any saved edition rules out competing town leads.
    named_jobs={r["job_id"] for r in active if r["evidence_tier"]<=2}
    assert not any(r["job_id"] in named_jobs and r["evidence_tier"]>=3 for r in active)
    # Exercise the saved description even when the title just says Kitchen Supervisor.
    for r in rows:
        if r["job_id"]=="691177" and r["snapshot_date"]=="2026-12-12" and r["html_path"]:
            item=next(x for x in editions([jobs["691177"]]) if x["capture_date"]==r["snapshot_date"])
            assert "Everglades Correctional Institution" in worksite(item,snapshot(item))[0]
        if r.get("exclusion_reason"):
            assert not r["current"] and r["evidence_tier"]>=3

    # The two piles must cover each input exactly, with no overlap.
    for key, source, name in [("job_id", jobs, "jobs"), ("facility_id", facilities, "facilities")]:
        matched = {r[key] for r in active}
        other = [r[key] for r in read(OUT/("unmatched_"+name+".json"))]
        assert not matched.intersection(other) and matched.union(other) == set(source)
        assert len(other) == len(set(other))
        print("2.", name, len(matched), "linked +", len(other), "unmatched =", len(source))

    # Check original text and review flags. This cannot decide whether a
    # quotation really supports a claim, so also open documents by hand.
    cities = Counter(place(f) for f in facilities.values() if f["status"] == "listed")
    documents = read(OUT/"documented_contracts.json")
    for r in active:
        t = r["evidence_tier"]
        f = facilities[r["facility_id"]]
        j = jobs[r["job_id"]]
        # A reviewed name never acts as a contract. If the archive was
        # used, the quotation must contain the complete approved wording.
        if r.get("alias_record"):
            a=r["alias_record"]
            assert a in approved and a["facility_id"]==r["facility_id"]
            if r["reason"]=="verified facility alias":
                assert t==2 and norm(r["posting_basis"])==norm(a["alias"])
                assert r["job_state"]==a["state"]
                assert place(dict(city=r["job_city"],state=r["job_state"]))==place(a) or norm(r["job_city"])==norm(f["address_line"])
        assert t in (1,2,3,4) and r["reason"] and r["evidence_text"]
        assert r["job_status"] == j["status"] and r["facility_status"] == f["status"]
        assert cities[place(f)] <= 1 or r["needs_review"]
        # A warning and a review note are complementary, not alternatives.
        if r["needs_review"]:
            assert r["reviewer_notes"].strip(), r["match_id"]
        assert len({h["date"] for h in r["history"]})==len(r["history"])
        # An unindexed imported file may have no original public address.
        # It still needs a local copy and a supported facility.
        assert r["posting_url"].startswith("http") or (r["job_origin"]=="legacy import" and (r["html_path"] or r["pdf_path"]))
        assert r["facility_url"].startswith("http")
        for key in ("html_path","pdf_path","evidence_url"):
            if r[key] and not r[key].startswith("http"):
                assert Path(r[key]).is_file(), r[key]
        # Trust the government's list, never a yes/no spreadsheet flag.
        assert r["on_ice_list"]==("ICE list" in f["source_type"] and f["status"]=="listed")
        assert r["facility_id"]!=j.get("legacy_facility_id")
        if r["evidence_basis"]=="researcher note":
            assert t==2 and not (r["html_path"] or r["pdf_path"])
            assert r["researcher_note"] in ("In job title.","In job posting.")
            assert r["researcher_note"] in r["evidence_text"] and not r["document"]
        elif t <= 2:
            assert r["evidence_basis"]=="archived posting text"
            # Check the particular saved edition, not whichever one was newest.
            assert any(v["capture_date"]==r["snapshot_date"] and snapshot(v)[0]==r["html_path"]
                       and r["posting_basis"] in snapshot(v)[2] for v in editions([j])), r["match_id"]
        if t == 1:
            assert r["job_origin"]!= "legacy import" and r["snapshot_source"]!="legacy import"
            d = r["document"]
            assert d in documents and d["facility_id"] == f["facility_id"]
            assert d["short_excerpt"] == r["evidence_text"] and d["url"] == r["evidence_url"]
        if t == 4:
            assert 0 <= r["distance_miles"] <= MILES
        if t>=3:
            assert r["evidence_basis"]=="location only"
    print("3. Evidence and flags checked. Pairs per tier:", Counter(r["evidence_tier"] for r in active))

    # Independently count ICE IDs, excluding nearby leads even at qualifying sites.
    listed = {k for k,f in facilities.items() if f["status"] == "listed" and "ICE list" in f["source_type"]}
    expected = {s["facility_id"] for s in sites if s["best_tier"] <= 3 and s["facility_id"] in listed}
    shown = card["sites"]
    # Independently check the no-copy line against qualifying pairs only.
    assert card["no_copy_count"]==sum(s["no_copy"] for s in shown)
    assert card["legacy_only_count"] == sum(s["legacy_only"] for s in shown)
    assert expected == {s["facility_id"] for s in shown}
    assert len(shown) == len(expected) == card["aramark_sites_count"]
    assert len(listed) == card["total_ice_listed_facilities"]
    assert card["share"] == (round(100*len(expected)/len(listed)) if listed else 0)
    assert Counter(s["state"] for s in shown) == Counter(card["counts_by_state"])
    assert Counter(str(s["best_tier"]) for s in shown) == Counter(card["counts_by_tier"])
    for s in sites:
        group = [r for r in active if r["facility_id"] == s["facility_id"]]
        assert s["posting_count"] == len(group) and s["best_tier"] == min(r["evidence_tier"] for r in group)
    for s in shown:
        assert sorted(s["job_ids"]) == sorted(r["job_id"] for r in active
               if r["facility_id"] == s["facility_id"] and r["evidence_tier"] <= 3)
        assert s["posting_count"] == len(s["job_ids"])
        assert s["no_copy"]==not_any_copy(active,s["facility_id"])
    print("4. ICE card:", len(expected), "of", len(listed), card["counts_by_tier"])

    # Compare row identifiers so a dropped line in a spreadsheet cannot go unnoticed.
    for name, records, key in [("matches",rows,"match_id"),("facility_summary",sites,"facility_id")]:
        with (OUT/(name+".csv")).open(encoding="utf8", newline="") as file:
            assert [r[key] for r in csv.DictReader(file)] == [r[key] for r in records]
    features = read(OUT/"matches.geojson")["features"]
    assert [p["properties"]["match_id"] for p in features] == [r["match_id"] for r in rows]
    # Keep withdrawn IDs for audit without plotting or counting them.
    assert all(p["geometry"] is None for p in features if not p["properties"]["current"])
    for name,group in [("current_matches",active),("excluded_matches",[r for r in rows if r.get("exclusion_reason")])]:
        with (OUT/(name+".csv")).open(encoding="utf8",newline="") as file:
            assert [r["match_id"] for r in csv.DictReader(file)]==[r["match_id"] for r in group]
    print("5. Spreadsheet and map identifiers agree.")


def not_any_copy(rows,fid):
    # Nearby postings cannot supply a copy for a stronger card entry.
    return not any(r["html_path"] or r["pdf_path"] for r in rows
                   if r["facility_id"]==fid and r["evidence_tier"]<=3)


# Importing this file from another lesson should not start the checks.
if __name__ == "__main__":
    check()
