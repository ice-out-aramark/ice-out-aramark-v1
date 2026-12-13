# Earlier Aramark postings: import report

On December 13, 2026 (Zurich calendar date), the register grew from 531 to **986 distinct jobs**. The earlier collection added 455 job IDs and 25 additional versions of existing jobs. No live Aramark listing or posting was requested. The original December 12 register is preserved in [the previous revision](https://github.com/ice-out-aramark/ice-out-aramark-v1/tree/a9f95948bd16acae47f5b88e78649ac4d4eb5d77ac0efb0a7e2c06b498dc0f65).

**The one additional ICE-list lead is especially weak.** [Job 679349](../../archive/html/679349_2026-10-04.html) says “Corrections Oversight Worker - ASPC - Yuma” and gives San Luis, Arizona as the town. It does not name [San Luis Regional Detention Center](https://www.ice.gov/detain/detention-facilities/san-luis-regional-detention-center). These may be different institutions. The city-and-state rule includes facility 4711e0f6ab44adf1 as a flagged Tier 3 lead, not proof of a relationship. No imported copy was used to assign Tier 1.

## What came in

Legacy means saved by an earlier project. An import adds those saved observations to the current register. A zip file bundles files together; this one contains a JSON index (a text list of named facts), web pages in HTML and printable PDF documents. A job ID is the posting number. A snapshot is one dated copy of that posting.

| Check | Result |
|---|---:|
| Index entries / distinct job IDs | 512 / 512 |
| Original HTML / PDF files | 512 / 512 |
| Index entries matched to both files by numeric filename | 512 |
| New jobs | 455 |
| Existing jobs | 57 |
| Existing jobs with different text: extra snapshots | 25 |
| Existing jobs with identical text: skipped copies | 32 |
| Failed entries | 0 |
| New archive HTML / PDF files | 480 / 480 |
| Final jobs / dated snapshots | 986 / 1,011 |

The four mutually exclusive actions reconcile: **455 added + 25 merged as snapshots + 32 skipped as duplicates + 0 failed = 512**. The [action log](import_log.json) has one row per input. A hash is a fingerprint used to compare content. The job ID plus a hash of title, sidebar and description, with repeated spacing reduced, identifies a duplicate. A visually different page can have identical readable text.

- **Earlier dates:** all 57 existing jobs kept their live origin, listing status, main fields, original file paths and existing snapshots. Each got a history entry preserving its previous first date. The other 474 existing records gained only their origin label.
- **Capture times:** 351 observations on October 3 and 161 on October 4, 2026. Each UTC time was converted to America/New_York before taking its calendar date. The date format is year-month-day as in the live scraper. The live scraper still uses UTC. The import event uses December 13 in Zurich, not a fabricated second December 12 observation. The prior ICE card entry is unchanged.
- **Listing status:** 531 live-scrape jobs were listed in the December 12 register. The 455 new IDs are marked “no longer listed” as of import, with “not re-checked against the live site during import”. This is not a known removal date or proof that a position was filled. A weekly return will keep the original origin, record the date and mark live_seen true.
- **Verification:** the index's verifyStatus counts were ok: 512, other or missing: 0. These labels were not independently verified, do not appear on job records and had no bearing on inclusion or tier.

### Versions retained and skipped

**25 new snapshots on existing records:** 672142, 673294, 674224, 676765, 676779, 676790, 676798, 676806, 678408, 679331, 679437, 679439, 681209, 681321, 681477, 681480, 681592, 681971, 681976, 681979, 682137, 682139, 682158, 682392, 682500.

**32 duplicate copies skipped:** 658579, 674471, 674543, 674919, 674998, 675578, 676129, 676577, 676668, 678087, 678155, 678244, 678392, 678571, 679087, 679136, 679394, 679421, 679988, 680565, 681022, 681199, 681235, 681324, 681463, 681872, 681989, 682133, 682326, 682394, 682913, 682989.

### Exceptions and source quality

| Issue | Count and IDs |
|---|---|
| Missing files, including one format only | 0, none |
| Files without an index entry | 0, none |
| Empty, damaged or invalid posting files | 0, none |
| Possible unavailable, sign-in, cookie or error pages | 0, none flagged |
| Job ID and address disagree | 0, none |
| City or state inferred from the address | 0, none |
| City/state mismatches after ignoring case, separators and punctuation | 0 of 512, none |
| Failures or unaccounted IDs | 0, none |
| Missing visual assets | All 512 pages referenced images or styles outside the bundle; 14 references per page |

Parsing means reading the parts of a page separately. All five descriptive fields came from the saved HTML. The slug is the readable, dash-separated part of a posting address. Its location agreed with the HTML for all 512 jobs. The comparison is between the same capture and its address, not a later posting with the same ID.

The offline reader reuses the live scraper’s text-only layout. A visible note replaces missing visuals. It never runs the supplied page as a website. Raw images, active scripts, clickable forms, third-party requests and tracking code are not carried over. PDF copies are unchanged. The original design is not reproduced in the HTML.

## Comparison before and after

A cross-reference connects records using shared facts. One job may produce several pairs. A facility is counted only once by its strongest evidence tier (level of support). A job that appears in both collections remains one job.

| Measure | Before | After |
|---|---:|---:|
| Jobs in register | 531 | 986 |
| Jobs with at least one match, including nearby | 292 | 577 |
| Jobs without a match | 239 | 409 |
| Job and facility pairs | 734 | 1,536 |
| Tier 1: documented food service plus named live posting | 33 | 33 |
| Tier 2: facility name or accepted alias | 61 | 119 |
| Tier 3: same place | 201 | 444 |
| Tier 4: nearby only | 439 | 940 |
| Facilities with any lead | 297 | 357 |
| Facilities by strongest tier, 1 / 2 / 3 / 4 | 24 / 52 / 92 / 129 | 24 / 75 / 113 / 145 |
| Active facilities on ICE list | 163 | 163 |
| ICE card sites, excluding nearby-only leads | 22 (13%) | 23 (14%) |
| ICE card by strongest tier, 1 / 2 / 3 | 6 / 1 / 15 | 6 / 1 / 16 |
| ICE card linked only by earlier postings | 0 | 1 |

All 734 original pairs remained, without demotion. A total of 803 pairs use an earlier copy: 58 Tier 2, 244 Tier 3 and 501 Tier 4. Of these, 800 belong to new job IDs and three use earlier versions of live-origin jobs. The increased Tier 2 count includes [job 682158](../../archive/html/682158_2026-10-04.html), where “Tomoka - CI” appeared in the older version. The earlier place-only reason remains in the pair history. Jobs 674224 and 681976 had different locations across versions. Each imported version carries its own location. The best source, capture date and excerpt are shown instead of counting the same pair twice.

The ICE card requires an active ICE listing and at least one Tier 1, 2 or 3 pair. It excludes 287(g)-only facilities and all nearby pairs. A historical posting does not establish who received meals. This exercise added no food-service documents. A live-origin job and its selected snapshot can have different sources.

The existing [Census places file](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_place_national.zip) supplied town points for the distance test, not job information. There are 46 current job locations without a unique saved town point. No point was invented. See [unmatched jobs and reasons](../crossref/unmatched_jobs.json), [coverage gaps](../crossref/gaps.json) and [card history](../crossref/ice_list_summary_history.json).

## Evidence and privacy

The untouched zip, its index and original file pairs are kept locally under data/legacy/raw/. The 167 MB bundle is too large for an ordinary single GitHub file. It also contains private machine paths and unrelated service metadata. Neither the private index nor the active original pages are published. Keep the original upload: a public checkout alone cannot reconstruct every raw byte. [SHA256SUMS](raw/SHA256SUMS) in the repository records fingerprints for the bundle, index and 1,024 originals. The two operating-system housekeeping entries are preserved in the bundle only.

The public [job register](../jobs.json), [CSV spreadsheet](../jobs.csv) and [log](import_log.json) use relative archive paths. External source citations and original posting addresses remain web addresses. The zip fingerprint is f91234c53edfadefa6c99406a760409bf3dd6d4bbd21e2a0cb290a759954ba58.

## How to repeat the work

Use the existing beginner setup to install Python and open a terminal in the project folder with its Python environment activated. A terminal is the window where you enter commands. Run each line separately. The current checkout already contains the results.

### Prepare the tools

Install the required packages and Chromium, the browser used here only to read local text.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Expect installed or already satisfied packages. If Python cannot find a package, activate the project environment and repeat both lines. On Linux, if Chromium needs system packages, run `python -m playwright install --with-deps chromium`.

### Import or verify

For a first import into an unimported copy with the existing registers, put the original legacy.zip beside import_legacy.py. Do not upload it to the public repository. Run:

```sh
python import_legacy.py legacy.zip --compare
```

Expect 455 added, 25 extra snapshots and 32 skipped for this starting register. The option rebuilds the comparison and makes a first report. For an already imported checkout, use:

```sh
python import_legacy.py
```

Expect “Already imported. Verified job IDs and hashes. 0 changes.” Idempotent means running again has no extra effect. If the log and jobs disagree, stop and restore the matching revision. Never delete history to force a repeat. On GitHub, Actions → Weekly archive → Run workflow → Import earlier jobs uses the same check on the public copy. Leave publish-only unchecked for this option. The import checkbox defaults to off. The scheduled job uses weekly_jobs.py to run the unchanged scraper with origin tracking.

### Rebuild and check the comparison

Use saved postings and the facility register, without requesting job pages.

```sh
python crossref.py
python check_crossref.py
```

For this edition expect 1,536 pairs, 357 facilities, 23 on the card and 409 unmatched jobs, then five numbered checks. A later calendar day adds its own observation, not another copy of this one. If a check stops, inspect the named file and compare with the last good revision before publishing.

### Check the viewer

Run the local server, then open [the job table](http://127.0.0.1:8000/index.html) and [the comparison](http://127.0.0.1:8000/crossref.html). A server lets the browser load the data alongside the pages.

```sh
python -m http.server 8000 --bind 127.0.0.1
```

Expect 986 jobs, including 455 under Origin → legacy import. Clear the filter, search 682158 and select the October and December snapshots. If the page is empty, check the folder and address rather than double-clicking an HTML file. Stop the server with Ctrl+C.

## Quality checks and limits

- **Repeat runs:** compared contents, file lists and modification times across data and archive. Neither repeat changed the files. A separate clean build using the earlier register and saved place lookups reproduced the same job JSON, CSV, import log, archive files and ICE card.
- **Preservation:** all 1,237 previous archive files matched their Git fingerprints. All 531 old job records were checked field by field, including every original snapshot and prior history item. The two working indexes necessarily changed to add the requested metadata and jobs.
- **Copies:** all 1,011 HTML and 1,011 PDF paths opened locally. All PDFs had readable pages; all 480 imported PDF copies matched the supplied bytes. No active HTML scripts or remote resources appeared in the reading copies. The published paths had no local computer prefixes or excluded service links.
- **Viewer:** opened both formats for 646808, 652839, 655503, 657949, 658354, 658621, 658973, 661958, 662532, 664371 and 682158. All 11 pairs rendered. The browser made no additional requests from the HTML copies. No broken examples were observed.
- **Access:** keyboard activation, sorting, origin selection, focus return, labels, narrow-screen layout and text alternatives to color were checked. Automated accessibility scans in the tested viewer and comparison states reported no violations after transitions settled. This was not a full screen-reader audit.
- **Collector:** offline replay of the saved listing and descriptions completed with 531 listed, 986 total and zero capture failures. A simulated return retained the legacy origin, set live_seen and wrote a dated change. Repeated absence did not create extra history. Synthetic tests also covered missing and unindexed files, inconsistent IDs, alternate encodings, invalid files, duplicate addresses and unavailable pages.
- **Not verified:** no live availability, actual removal dates, continuing food-service contracts or service to people in ICE custody were established. No live scraper requests were made.
