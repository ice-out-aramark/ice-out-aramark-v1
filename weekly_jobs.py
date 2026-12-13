"""Run the original collector with support for old and new records together."""
import scraper
from import_legacy import LEGACY, LIVE, save

# Keep references to the collector's own functions. A wrapper is an extra
# layer around a function: the original still does all the collection.
original_merge = scraper.merge
original_snapshot = scraper.snapshot


def merge(records, found, day):
    # Only a complete listing may change status. The original function already
    # records a dated return and ignores repeated absences. Add provenance
    # (where the record came from) without relabelling a returning import.
    # Keep the old spreadsheet values before the collector fills real
    # industry, title and location fields for the first time.
    previous={k:{field:records[k][field] for field in card if records[k][field]!=card[field]}
              for k,card in found.items() if k in records and records[k].get("origin")=="researcher list"}
    original_merge(records, found, day)
    for key, row in records.items():
        row.setdefault("origin", LIVE)
        if row["origin"] == LEGACY and key in found:
            row["live_seen"] = True
        # Record each positive observation once. Absence is a change only
        # the first time, not another event every week a job stays absent.
        if row["origin"]=="researcher list" and (key in found or row["removed_on"]==day):
            obs=dict(date=day,source=LIVE,observation="listed" if key in found else "not listed")
            if obs not in row["listing_observations"]:
                row["listing_observations"].append(obs)
            row["status_note"]="Checked on "+day+" against the complete live listing."
            row["field_sources"]["status"]=LIVE
            if key in found:
                row["live_seen"]=True
                if not row["first_seen"]:
                    row["first_seen"]=day
                    row["field_sources"]["first_seen"]=LIVE
                if previous[key]:
                    row["history"][-1]["previous"]=previous[key]
                    row["field_sources"].update({field:LIVE for field in previous[key]})


def snapshot(page, row, parts, day):
    # New live snapshots carry their own place, since a posting can move.
    # No change means no new copy and no edits to an earlier observation.
    changed = original_snapshot(page, row, parts, day)
    if changed:
        snap = row["snapshots"][-1]
        snap.update(source=LIVE, city=row["city"], state=row["state"],
                    job_title=row["job_title"], posting_url=row["posting_url"])
    return changed


def run():
    # Use the mixed-column writer at every checkpoint, even after a timeout.
    # Restore the original functions so offline tests can run independently.
    previous_save = scraper.save
    try:
        scraper.merge, scraper.snapshot, scraper.save = merge, snapshot, save
        scraper.run()
    finally:
        scraper.merge, scraper.snapshot, scraper.save = original_merge, original_snapshot, previous_save


if __name__ == "__main__":
    # Importing the module for a test must never start a live collection.
    run()
