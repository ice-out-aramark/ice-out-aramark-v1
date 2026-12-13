# Aramark jobs and ICE detention facilities

## Public website

- [Aramark jobs: searchable table and archive viewer](https://ice-out-aramark.github.io/ice-out-aramark-v1/)
- [ICE detention facilities: map, searchable table and unmatched agencies](https://ice-out-aramark.github.io/ice-out-aramark-v1/facilities.html)
- [Where Aramark may be serving people detained by ICE](https://ice-out-aramark.github.io/ice-out-aramark-v1/crossref.html) · [Downloads](https://ice-out-aramark.github.io/ice-out-aramark-v1/crossref.html#downloads) · [Build the comparison](https://ice-out-aramark.github.io/ice-out-aramark-v1/how-to.html#comparison)
- [How to build this: beginner course and complete code](https://ice-out-aramark.github.io/ice-out-aramark-v1/how-to.html)
- [ICE downloads and dated source files](https://ice-out-aramark.github.io/ice-out-aramark-v1/facilities.html#downloads)

The [first comparison](data/crossref/matching_notes.md) found leads at 22 of 163 active ICE-listed facilities. Six had dated food-service documentation and a named posting, one had a named posting alone and 15 shared a place. None of those tests establishes who received meals. Across both facility lists, 266 of 297 linked sites lacked a qualifying document. See [citation records](data/crossref/documented_contracts.json) and [coverage gaps](data/crossref/gaps.json).

**Public data:** Aramark [CSV](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/jobs.csv) · [JSON](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/jobs.json) | Facilities [CSV](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/ice/facilities.csv) · [JSON](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/ice/facilities.json) · [GeoJSON](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/ice/facilities.geojson) | Agreements [CSV](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/ice/287g_agreements.csv) · [JSON](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/ice/287g_agreements.json)

A static website (files served as written) and a Python collector for [Aramark's filtered careers page](https://careers.aramark.com/jobs?filter%5Blob%5D%5B%5D=Correctional+Facilities). A posting is not proof of a current contract or of a filled position.

## Start here

Open [How to build this](how-to.html) for the complete beginner lesson, code, setup for all three operating systems and publication instructions. To get a working copy, choose **Code → Download ZIP** on GitHub and extract it. The entire archive is inside the archive folder. Open the extracted folder in VS Code and select Terminal → New Terminal.

Install Python 3.12 or newer. On macOS or Ubuntu:

```sh
python3 -m venv .venv
source .venv/bin/activate
```

On Windows (Command Prompt):

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
```

Then on all systems:

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -u scraper.py
python -m http.server 8000 --bind 127.0.0.1
```

On Linux use `python -m playwright install --with-deps chromium` instead of the browser install line. To view existing data without collecting, run only the server command after activation. Visit [the local website](http://127.0.0.1:8000/). Double-clicking index.html opens a local file, where browsers commonly block the request for jobs.json. Stop the server with Ctrl+C.

## What changes

- data/jobs.json is the master list. jobs.csv is its spreadsheet copy. Each job keeps its first and last observation, changes of card details or status, and dated snapshots. A blank removal date means listed. Missing links mean no successful copy yet. A capture error can coexist with an older readable copy.
- archive/listing contains the first complete rendered search page each UTC day. It can contain live third-party scripts; inspect as text. archive/html and archive/pdf contain script-free reading copies of the rendered posting and matching prints, not replicas of navigation, branding or photographs.
- Three stable scrolls and agreement with the displayed total are required before removals. Each request waits ten seconds. Allow hours. Never run two collectors on the same checkout. A failed run can still have saved useful progress. Review the log and rerun. No cleanup removes old evidence.
- GitHub Pages serves the root layout through GitHub Actions, not a second docs tree. In a public repository select Settings → Pages → Source → GitHub Actions. Under Actions → Weekly archive → Run workflow, tick publish_only to publish existing data, or leave it unchecked to collect too. Mondays at 04:17 UTC run automatically. A last-run timestamp in data records collection attempts, not successful coverage. Check Actions for disabled schedules after 60 days of inactivity and watch repository and Pages size as snapshots accumulate. See [Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).
- See [GitHub's scheduled events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) and [Playwright installation](https://playwright.dev/python/docs/intro). The team's permission is project-specific; do not assume it transfers to another publisher.

## Part 0 · One-time setup from a blank computer

### 0.1 Install programs

On Windows use the [Python installer](https://www.python.org/downloads/windows/) with Add to PATH and [Git for Windows](https://git-scm.com/downloads). On Mac install [Python](https://www.python.org/downloads/macos/) and run `xcode-select --install` to get Git. Install [VS Code](https://code.visualstudio.com/) and [GitHub CLI](https://cli.github.com/) on both. On Ubuntu 24.04 open the VS Code .deb in App Center, then run:

```
sudo apt update
sudo apt install -y python3 python3-venv git gh
```

Check with `git --version`, `gh --version` and `python3 --version` (Windows: `py -3 --version`). Expect version numbers including Python 3.12 or higher; reopen the terminal if a command is missing.

### 0.2 Create an account, repository and folder

At [GitHub](https://github.com/) choose Sign up and verify email. Click + → New repository → aramark-archive → Public only if authorized → leave initialization options empty → Create repository. Expect Quick setup. If files already exist, choose a fresh name. Make an empty aramark-archive folder under Documents, open it with VS Code → File → Open Folder → Terminal → New Terminal. Use Command Prompt on Windows. Expect the folder name in the prompt; otherwise reopen the correct folder.

### 0.3 Install the project tools

Use the environment and install commands in Start here, stopping before the scraper. A virtual environment is a private copy of the project's Python tools. For a blank build copy .gitignore and requirements.txt from the [complete lesson](https://ice-out-aramark.github.io/ice-out-aramark-v1/how-to.html) first. Use VS Code → New File → type the filename → paste the exact code → Save. Expect (.venv), installation messages for Playwright, requests and openpyxl, and the browser download. If absent, reactivate the environment. The lesson displays the exact code for each file named below. Open a file heading and use Copy code. A file path with slashes means make the folders first.

## Phase 1 · Aramark jobs

### 1.1 Create the folder structure

Make space for the register and the dated evidence. A path with a slash means a folder inside another folder.

```
python -c "from pathlib import Path; [Path(p).mkdir(parents=True,exist_ok=True) for p in ['data','archive/listing','archive/html','archive/pdf']]; print('Folders ready')"
```

**What you should see:** Folders ready and four folders in VS Code.

**If it didn’t work:** Reopen your project folder rather than a protected system folder.

### 1.2 Write the scroller

Create scraper.py from the complete block, then print its listing function. A function is a reusable set of instructions. Indentation groups lines. Comments start with #. The program waits ten seconds at the bottom of the results, repeats until three counts agree, and caps the loop. [scraper.py](scraper.py)

```
python -c "import inspect,scraper; print(inspect.getsource(scraper.listing))"
```

**What you should see:** The scroll loop, including a check against the advertised count and the Job Type fallback for results capped at 500.

**If it didn’t work:** Check that the file ends in .py, not .txt. Do not remove leading spaces.

### 1.3 Find the job fields

Open https://careers.aramark.com/jobs?filter%5Blob%5D%5B%5D=Correctional+Facilities in Chrome. Right-click a title → Inspect. A selector is a description that locates part of a page. Look up to li.result and expand h3, .location and .career-area. A dot means a class name shared by similar elements.

```
python -c "import inspect,scraper; print(scraper.CARD); print(inspect.getsource(scraper.parse))"
```

**What you should see:** The selector and the code splitting location and labels around a vertical bar.

**If it didn’t work:** Inspect the rendered page after it loads, not just View Source.

### 1.4 Archive HTML and PDF

Inspect how the script converts rendered text into an offline HTML reading copy and prints the same copy as a PDF. HTML supplies structure; a PDF preserves pages for printing.

```
python -c "import inspect,scraper; print(inspect.getsource(scraper.snapshot))"
```

**What you should see:** An embedded style, escaped text, a print command and exclusive file writes.

**If it didn’t work:** If importing Playwright fails, reactivate the environment and reinstall requirements.

### 1.5 Preserve changes

Read how job IDs connect observations. A hash is a fingerprint of the words. Unchanged text needs no new copy; changed text gets another date or numbered suffix.

```
python -c "import inspect,scraper; print(inspect.getsource(scraper.merge))"
```

**What you should see:** First seen, last seen and dated history. Absence means no longer listed, not a confirmed closure.

**If it didn’t work:** If history is missing, make sure you copied the entire script.

### 1.6 Run and check the collection

Run the program, then count the IDs in JSON, a text format with fields and lists. Allow several hours. CSV is a table of comma-separated values for spreadsheets.

```
python -u scraper.py
python -c "import json,pathlib; a=json.loads(pathlib.Path('data/jobs.json').read_text(encoding='utf8')); print(len(a),len({r['job_id'] for r in a}),sum(bool(r['snapshots']) for r in a))"
```

**What you should see:** Scroll progress followed by saved or unchanged. The initial run had 531 records, 531 unique IDs and 531 saved pairs. Live counts can change.

**If it didn’t work:** Read the last error. An incomplete listing must not cause removals. Do not erase the master file.

### 1.7 Build the table and viewer

Save these three files. HTML defines the table, CSS controls its appearance and JavaScript handles searches. An iframe is a window onto the selected document. Download this lesson itself using the link after this step. [index.html](index.html) · [style.css](style.css) · [app.js](app.js)

```
python -c "from pathlib import Path; print([p.name for p in Path('.').glob('*') if p.is_file()])"
```

**What you should see:** index.html, style.css and app.js alongside the Python files.

**If it didn’t work:** If a file is missing, check VS Code’s left panel and use Save As.

### 1.8 Preview the archive

Start a local web server. Double-clicking index.html uses a file address, where browsers usually block JavaScript requests for jobs.json.

```
python -m http.server 8000 --bind 127.0.0.1
```

**What you should see:** Serving HTTP. Open http://127.0.0.1:8000/ and try a title, HTML, PDF and Escape. Press Ctrl+C in the terminal to stop the server.

**If it didn’t work:** If port 8000 is occupied, use python -m http.server 8001 --bind 127.0.0.1 and open http://127.0.0.1:8001/.

### 1.9 Send the files to GitHub and choose Pages

Replace YOURNAME and YOUR-EMAIL with your GitHub username and verified or GitHub no-reply address. Run each line separately. Choose GitHub.com → HTTPS → sign in with browser. Git records a commit (a saved version), then pushes it to your online copy. Inspect git status before committing. Publish only with permission.

```
gh auth login
gh auth setup-git
git init -b main
git config user.name "YOURNAME"
git config user.email "YOUR-EMAIL"
git add .gitignore scraper.py requirements.txt data archive index.html style.css app.js how-to.html README.md
git status
git commit -m "Start the job archive"
git remote add origin https://github.com/YOURNAME/aramark-archive.git
git push -u origin main
```

**What you should see:** An upload and a main branch on GitHub. Select repository → Settings → Pages → Build and deployment → Source → GitHub Actions. Publication waits for Phase 4. The site uses the root layout so both collectors and the browser share relative paths.

**If it didn’t work:** If README.md is missing, copy it from step 1.7. Check the repository name and authentication. Never force a push.

## Phase 2 · ICE facilities

### 2.1 Trace the nine pages

Open https://www.ice.gov/detention-facilities and click 2 in the pager, the row of page links at the bottom. Pagination means dividing results between pages. Save ice_scraper.py from the complete example, then check the starting address. [ice_scraper.py](ice_scraper.py)

```
python -c "import ice_scraper as s; print(s.LIST)"
```

**What you should see:** The first address has no query. The second ends in ?page=1, and Last goes to ?page=8. Python creates data/ice and both archive folders.

**If it didn’t work:** If clicking changes content without changing the address, right-click 2 → Copy link address.

### 2.2 Inspect a card

Right-click Adelanto → Inspect. Move up to li.grid, the repeating list item. Expand p.address and compare the spans (short pieces of text) with the extraction code.

```
python -c "import ice_scraper as s,inspect; print(inspect.getsource(s.cards))"
```

**What you should see:** Title, field office, phone, address-line1, locality, administrative-area, postal-code and a link.

**If it didn’t work:** Avoid the outer duplicate link. If ICE renamed a class update the corresponding selector.

### 2.3 Print the first page

Test just one page in headless Chromium before collecting everything.

```
python -u ice_scraper.py first
```

**What you should see:** Pager: 9, Page 1 20 and named fields including both Adelanto buildings.

**If it didn’t work:** A 403 means access refused. Stop and check with the site owner rather than bypassing it.

### 2.4 Follow the pager

Read all available pages, logging duplicate names at the same address and stopping on empty cards.

```
python -u ice_scraper.py list
```

**What you should see:** On 12 December 2026: eight pages of 20 cards plus three on the ninth, 163 unique sites.

**If it didn’t work:** If the pager changed, inspect Last and the new pages. Only after checking use python -u ice_scraper.py list --accept-pages.

### 2.5 Inspect the dated HTML

Check that the rendered originals were saved. UTC is a world clock used for filenames.

```
python -c "from pathlib import Path; print(sorted(p.name for p in Path('archive/ice_listing').glob('*.html')))"
```

**What you should see:** Each filename has a date and page number. Open in a text editor because original HTML may contain live scripts.

**If it didn’t work:** Check the final page log. Keep earlier dates and numbered revisions.

### 2.6 Collect individual profiles

Visit each facility with a 1.2-second minimum pause and up to two retries. A cache is saved work the next run can reuse.

```
python -u ice_scraper.py details
```

**What you should see:** Numbered OK messages or a quiet return for previously checked pages today. The initial 163 pages all opened.

**If it didn’t work:** Read failed URLs in detail_cache.json and retry later. Do not assign a standard from a generic footer link.

### 2.7 Download the workbook

A spreadsheet stores a table in cells. XLSX is Excel’s workbook format. Download directly from https://www.ice.gov/doclib/about/offices/ero/287g/participatingAgencies.xlsx with requests, the Python file-transfer package.

```
python -c "import ice_scraper as s; print(s.workbook())"
```

**What you should see:** A dated file under data/ice/raw. In Excel select File → Open. In Google Sheets use File → Import → Upload on a copy of the public workbook.

**If it didn’t work:** If browser fallback also fails, open the official link, choose Save As and put participatingAgencies_YYYY-MM-DD.xlsx under data/ice/raw using today’s UTC date. Never resave the raw original from Excel.

### 2.8 Print the first spreadsheet rows

Use openpyxl to read Excel cells, including the hidden links behind displayed words.

```
python ice_scraper.py book
```

**What you should see:** A row count and three sample agreements. The workbook includes COUNTY and ADDENDUM alongside the six expected columns.

**If it didn’t work:** Check the header row and worksheet name. A file starting with HTML is not an Excel workbook.

### 2.9 Normalize comparison keys

Normalize means create a consistent comparison copy. Skip blank rows, trim spaces, replace curly apostrophes, collapse repeated spaces and use state codes. Keep the original spelling separately.

```
python -c "import ice_scraper as s; a=s.parse_book(s.workbook()); print(len(a),len({x['agency_id'] for x in a.values()}))"
```

**What you should see:** 2,864 agreements and 2,469 distinct agencies at launch. A repeated agency with another model remains a separate agreement.

**If it didn’t work:** Check for missing state names, changed model spellings or duplicate agency-model keys before proceeding.

### 2.10 Check ICE’s public totals

Read https://www.ice.gov/identify-and-arrest/287g manually. Do not scrape it. Check the date, model counts and workbook link. Save the comparison file in data/ice and change only values verified on that page. JEM means Jail Enforcement Model; WSO means Warrant Service Officer; TFM means Task Force Model. [data/ice/published_totals.json](data/ice/published_totals.json)

```
python -c "import ice_scraper as s; print(s.Counter(x['model'] for x in s.parse_book(s.workbook()).values())); print(s.read('published_totals.json',{}))"
```

**What you should see:** 185 JEM, 583 WSO and 2,096 TFM on both sources at launch. Workbook signatures ran from 2019-04-24 through 2026-12-12. ICE’s summary did not publish that range.

**If it didn’t work:** If the download moved, verify its destination and update B in ice_scraper.py. Record the discrepancy rather than adding hypothetical rows.

### 2.11 Verify agency links

Save the reviewed evidence file and matching notes in data/ice. Use one entry per verified relationship. MOA means memorandum of agreement. A link pending cell is not a document. Never infer booking destinations from county alone. [data/ice/verified_links.json](data/ice/verified_links.json) · [data/ice/matching_notes.md](data/ice/matching_notes.md)

```
python -c "import ice_scraper as s; print(s.read('verified_links.json',[])[0])"
```

**What you should see:** An agency, facility, exact evidence URL and date. A sheriff needs its jail; a named jail uses that site. Municipal police need official booking information. Use verified state corrections facilities, not administrative offices. Other state agencies require explicit evidence.

**If it didn’t work:** Compare name, city, state and street with the ICE list. Use the exact ICE name for a verified overlap. A jail can serve multiple agencies and an agency can use multiple sites.

### 2.12 Separate unmatched agencies

Read the matching function. It checks every agency against reviewed evidence in batches of 100. Its cache does not perform independent national web research.

Save [unmatched reasons](data/ice/unmatched_reasons.json) and [agency excerpts](data/ice/link_evidence.json) in data/ice.

```
python -c "import inspect,ice_scraper as s; print(inspect.getsource(s.match))"
```

**What you should see:** A reason for an unverified agency and a separate list of verified links.

**If it didn’t work:** If an entry is unexpectedly unmatched, compare the normalized agency and state. Never count a missing link as proof that no facility exists.

### 2.13 Record operator evidence

Save operator_evidence.json in data/ice. Use operator labels on ICE pages first, then verified facility or agency directories. An unknown operator stays blank. [data/ice/operator_evidence.json](data/ice/operator_evidence.json)

```
python -c "import ice_scraper as s; print([x['name'] for x in s.read('operator_evidence.json',[])])"
```

**What you should see:** The reviewed federal and contractor directories. Their exact URLs are also in the register.

**If it didn’t work:** Do not select an operator merely because a company appears in visitation instructions.

### 2.14 Geocode buildings

Geocoding turns a street address into coordinates. An API is a way for programs to exchange data. The Census API accepts batches. The fallback uses OpenStreetMap Nominatim one address at a time. A rate limit caps requests per second.

```
python -c "import inspect,ice_scraper as s; print(inspect.getsource(s.geocode))"
```

**What you should see:** One lookup key per building, with longitude and latitude saved to geocode_cache.json. The next step runs it.

**If it didn’t work:** Leave uncertain points off the map. Check the physical address rather than sending a mailing box or city centre.

### 2.15 Write the downloads

Build from the files already saved. GeoJSON is a geographic text file. A point lists longitude then latitude; the map reverses that order.

```
python -u ice_scraper.py build
```

**What you should see:** Facilities and agreements in JSON and CSV, facilities.geojson, source_check.json and linking files.

**If it didn’t work:** Check the workbook date and the three evidence inputs. Do not build from a previous day’s listing as if it were current.

### 2.16 Understand history

Compare facility IDs based on normalized name, city and state, and agreement IDs based on state, agency and model. Inspect how the prior values are retained.

```
python -c "import inspect,ice_scraper as s; print(inspect.getsource(s.merge))"
```

**What you should see:** New records have first_seen. Changes append earlier values. A missing record stays with a removal date.

**If it didn’t work:** Check old IDs before treating a renamed facility as new. Do not delete history or the original inputs.

### 2.17 Run the complete collector twice

Check stable counts and compare five records by hand: Adelanto, Lake County Jail in Florida, Flagler, Orient Road and Okmulgee. Open the address and match links, check city and street, and compare model, signature and MOA to the workbook.

```
python -u ice_scraper.py
python -u ice_scraper.py
python -c "import ice_scraper as s; print(s.read('source_check.json',{})['reconciliation'])"
```

**What you should see:** Current totals (2026-12-12): 1,008 rows, 871 markers, 2,864 agreements, 621 matched agencies and 1,848 unverified. Launch baseline was 181 rows and 17 matched. The same-day repeat uses the cache.

**If it didn’t work:** If totals differ, compare the dated listing and workbook. The source audit groups matched and unmatched by model.

### 2.18 Build the Leaflet map

Save facilities.html and facilities.js beside index.html. Leaflet places markers (building symbols) on a tile layer (small pieces of map imagery). The CDN, a network of file servers, delivers Leaflet and the extension that groups nearby symbols. [facilities.html](facilities.html) · [facilities.js](facilities.js)

```
python -c "from pathlib import Path; print(Path('facilities.html').is_file(),Path('facilities.js').is_file())"
```

**What you should see:** True True. The I, J and B symbols mean ICE list, 287(g) jail and both.

**If it didn’t work:** Confirm that the two source examples were copied as plain text. Leave OpenStreetMap attribution visible.

### 2.19 Connect the searchable table

Check that the table and map read the same records and that the filters and downloads are present. The navigation is already included in the source examples.

```
python -c "from pathlib import Path; print('function draw()' in Path('facilities.js').read_text(encoding='utf8'))"
```

**What you should see:** True. The draw function rebuilds the table when filters change.

**If it didn’t work:** Use the full style.css from step 1.7 and keep the data folder alongside the site.

### 2.20 Preview locally

Serve the project at a local web address.

```
python -m http.server 8000 --bind 127.0.0.1
```

**What you should see:** Visit http://127.0.0.1:8000/facilities.html. Select TFM, try a linked title, click a marker and use the unmatched panel. Press Ctrl+C to stop.

**If it didn’t work:** If the register fails, check http://127.0.0.1:8000/data/ice/facilities.json and rerun step 2.17.

### 2.21 Push the new register

Stage only project sources and public records, check the file list and push to the main branch.

```
git add ice_scraper.py facilities.html facilities.js style.css index.html how-to.html requirements.txt README.md data/ice archive/ice_listing archive/ice_facilities
git status
git commit -m "Add public ICE facilities and agency evidence"
git push
```

**What you should see:** Git reports an upload. Phase 4 turns these files into the public website.

**If it didn’t work:** If the online branch changed, stop and compare versions before continuing. Do not force-push.

## Phase 3 · Where Aramark may be serving people detained by ICE

### 3.1 Define the question

Compare two registers without claiming that a meal was served. A cross-reference looks for shared facts. An evidence tier ranks the support for a connection, not its probability. Save crossref.py beside scraper.py. Create data/crossref and save the two reading guides there. [crossref.py](crossref.py) · [data/crossref/README.txt](data/crossref/README.txt) · [data/crossref/matching_notes.md](data/crossref/matching_notes.md)

```
python -c "from pathlib import Path; Path('data/crossref').mkdir(parents=True,exist_ok=True)"
python -c "import crossref as c; print(c.LABELS,c.CAVEAT)"
```

**What you should see:** Four levels and a warning. A posting shows hiring in a place, not who eats there.

**If it didn’t work:** Check the spelling of crossref.py, activate the environment and install requirements as in 0.3.

### 3.2 Inspect both lists

Identify the fields before comparing them. Run each line in the project terminal. An ID is a stable label that distinguishes records even when names coincide.

```
python -c "import crossref as c; print(c.read(c.DATA/'jobs.json')[0].keys())"
python -c "import crossref as c; print(c.read(c.ICE/'facilities.json')[0].keys())"
```

**What you should see:** job_id and facility_id, plus city, state and status. Check the actual rows in the editor.

**If it didn’t work:** Run 1.6 or 2.17 if a file is missing. Do not make a blank substitute.

### 3.3 Normalize a place

Normalize, or simplify a copy of a name, so capitalization and periods do not hide matches. Original spellings remain in the source.

```
python -c "import crossref as c; print(c.place(dict(city='St. Louis',state='Missouri')))"
```

**What you should see:** ('saint louis', 'MO').

**If it didn’t work:** Check both quotes around each value. Keep state codes to avoid merging towns in different states.

### 3.4 Join by town and state

Make a join, meaning a pair formed by equal values. Print five candidates without changing either input. County is an alternative only when both inputs supply it.

```
python -c "import crossref as c; j=c.read(c.DATA/'jobs.json'); f=c.read(c.ICE/'facilities.json'); print([(a['job_id'],b['name']) for a in j for b in f if c.place(a)==c.place(b)][:5])"
```

**What you should see:** Up to five pairs. One job may fit several sites. Same place alone is Tier 3.

**If it didn’t work:** If empty, compare actual cities and states from step 3.2. Never relax the state check to get more results.

### 3.5 Find names inside saved pages

Look for a name in the saved description, not just the title. Fuzzy matching permits small spelling differences. A false positive is a convincing but incorrect match. Read named to see why it rejects short, generic or conflicting phrases.

```
python -c "import crossref as c,inspect; print(c.snapshot(c.read(c.DATA/'jobs.json')[0])[2][:500]); print(inspect.getsource(c.named))"
```

**What you should see:** Posting words followed by the matching rules. A locally supported alias or close spelling can reach Tier 2, not a documented agreement.

**If it didn’t work:** If only a title appears, check the latest snapshot path. Open its HTML and search the facility name yourself.

### 3.6 Measure nearby leads

Measure geodistance, the distance along Earth’s surface. A cache stores earlier answers. Rather than ask a remote API (a service programs can query) once per town, centers downloads a Census file for new towns and keeps city: keys in the shared cache.

```
python -c "import crossref as c; print(c.MILES,round(c.distance(dict(latitude=0,longitude=0),dict(latitude=0,longitude=1)),1))"
```

**What you should see:** 25 and about 69.1 miles. The sample points are a calculation test only. Change MILES at the top of crossref.py to test another radius in a separate copy.

**If it didn’t work:** If a real point is missing, check Census spelling and the facility address. Unknown is not zero miles.

### 3.7 Verify documents by hand

Save the supplied documented_contracts.json in data/crossref. For a new citation, search the site name with Aramark food service and inspection or signed agreement. Open the full record and check parties, site, dates, meal scope and any cancellation. Append a comma and a copy of the first object before the final ] and replace every value with verified facts. Use a short exact excerpt, public URL, actual retrieval date and your credit. Do not add an unsigned bid. [data/crossref/documented_contracts.json](data/crossref/documented_contracts.json)

```
python -c "import crossref as c; d=c.read(c.OUT/'documented_contracts.json'); print(d[0]); print(len(c.contracts(d,{f['facility_id']:f for f in c.read(c.ICE/'facilities.json')})))"
```

**What you should see:** One real example and the number of distinct cited facilities. One agreement may cover several sites.

**If it didn’t work:** Read the record number in the error. Check straight double quotes, commas, date and facility ID against step 3.2. If unsure, leave out the new claim.

### 3.8 Rank evidence

Trace how the strongest supported tier wins for each pair. Compare the normalized phrase with the document’s facility ID. A separate facility contract never upgrades a town-only job.

```
python -c "import inspect,crossref as c; print(inspect.getsource(c.compare))"
```

**What you should see:** Tier 4 for proximity, 3 for place, 2 for a name, 1 for an exact site phrase plus a dated food-service record. Multiple sites in town trigger review.

**If it didn’t work:** If a lead looks too strong, open both sources and inspect aliases. Correct the rule, not the exported number.

### 3.9 Keep earlier observations

Read merge to see how job ID and facility ID preserve the pair. Dates help distinguish hiring before a policy change from later evidence. A removed listing is not proof that a contract ended.

```
python -c "import inspect,crossref as c; print(inspect.getsource(c.merge))"
```

**What you should see:** A first date, a last date, a list of previous values, carried statuses and reviewer notes. A pair that stops qualifying becomes an earlier link.

**If it didn’t work:** If earlier observations vanish, stop and compare matches.json with the last Git version before rebuilding.

### 3.10 Count the ICE subset

Check both tests: the facility is listed by ICE now and at least one pair is Tier 1, 2 or 3. Count facility IDs once, even with two source tags or multiple jobs. Use all active ICE entries as the denominator.

```
python -c "import inspect,crossref as c; print(inspect.getsource(c.card))"
```

**What you should see:** A percentage, counts by best tier and state, dates and sites. The first run each UTC day adds one immutable history entry with the IDs.

**If it didn’t work:** If counts differ, exclude nearby pairs and 287(g)-only sites. A full facility export includes nearby jobs; this card does not.

### 3.11 Build the downloads

Run the comparison from the root folder. JSON retains lists, CSV opens in spreadsheets, and GeoJSON stores points for maps.

```
python crossref.py
python -c "import crossref as c; print(sorted(p.name for p in c.OUT.iterdir()))"
```

**What you should see:** Pair and site totals, matches in three formats, facility summaries, the ICE card and history, unmatched lists and gaps. Open README.txt for all columns.

**If it didn’t work:** If the Census download fails, keep the previous output and retry later. Read the first error before changing anything.

### 3.12 Repeat and run five checks

Save check_crossref.py beside crossref.py. Repeat the build, then check unique IDs and days, complete coverage, evidence, the ICE subset and exports. Open five records per tier using the review guide and compare the cited words, dates and location by hand. [check_crossref.py](check_crossref.py)

```
python crossref.py
python check_crossref.py
python -c "import crossref as c; print(c.read(c.OUT/'ice_list_summary_history.json')[-1])"
```

**What you should see:** Five numbered checks and only one entry for today. On December 12, 2026 the card had 22 of 163 sites: 6 documented, 1 named, 15 same place. Later counts can change.

**If it didn’t work:** An AssertionError means a rule failed. Read its line, compare both source IDs and do not publish until resolved.

### 3.13 Build the headline card

Save crossref.html and crossref.js beside index.html. Use the shared style.css from 1.7. Read showCard: buttons apply a filter, ordinary links open evidence and the Show all button reports whether extra rows are visible. [crossref.html](crossref.html) · [crossref.js](crossref.js)

```
python -c "from pathlib import Path; print('aria-live' in Path('crossref.html').read_text(encoding='utf8'),'aria-expanded' in Path('crossref.js').read_text(encoding='utf8'))"
```

**What you should see:** True True. A live region is text that screen readers can announce when it changes.

**If it didn’t work:** If either is False, recopy the complete files, not just part of a function.

### 3.14 Connect tables and map

Follow draw from job pairs to one row per facility. Leaflet draws the map; clusters combine close points until you zoom. The number and shape indicate evidence, a black outline an ICE listing.

```
python -c "from pathlib import Path; print([s for s in Path('crossref.js').read_text(encoding='utf8').splitlines() if s.startswith('function ')])"
```

**What you should see:** Functions including table, draw, markers and locate. Selecting a row opens a map popup and a pin highlights its row.

**If it didn’t work:** If a function is missing, save the complete JavaScript again. Missing points must still appear in tables.

### 3.15 Check filters, limits and downloads

Check the seven controls, the separate Nearby view, explanation, gaps and download boxes. Filters work on pairs first, so a site’s strongest visible tier can change.

```
python -c "import crossref as c; g=c.read(c.OUT/'gaps.json'); print(g['dates'],g['unmatched_jobs'],len(g['no_ice_posting']))"
```

**What you should see:** Source dates, unmatched jobs and ICE sites with no lead at any distance. Compare them with Limits and gaps in the next step.

**If it didn’t work:** If totals look different, clear filters. Do not confuse an unmatched job with a site missing coordinates.

### 3.16 Preview by keyboard

Start the server. Visit http://127.0.0.1:8000/crossref.html. Tab to Show all and press Space twice. Use Enter on a tier, a state, then a site name. With Narrator (Windows Ctrl+Windows+Enter) or VoiceOver (Mac Command+F5), listen for the filter and count. Try search, sorting, the map and both older pages. Download the card CSV and compare all IDs with sites in ice_list_summary.json.

```
python -m http.server 8000 --bind 127.0.0.1
```

**What you should see:** Ten initial rows when available, a full CSV even when collapsed, matching filtered tables, focus on the selected row and a spoken status with a screen reader. Stop with Ctrl+C.

**If it didn’t work:** If blank, check the server address and open data/crossref/ice_list_summary.json through that server. If tiles fail, test the table separately.

### 3.17 Publish the comparison

Stage only the reviewed files. Read the status before committing. Phase 4 installs publication if this is your first build.

```
git add crossref.py check_crossref.py crossref.html crossref.js style.css index.html facilities.html how-to.html README.md requirements.txt data/crossref data/ice/geocode_cache.json
git status --short
git commit -m "Compare job postings with detention records"
git push
```

**What you should see:** Git reports an upload. After 4.2, open the Pages site and follow the third navigation link.

**If it didn’t work:** If Git rejects the push, compare remote changes first. Do not force a push or replace newer evidence.

## Phase 4 · Weekly automation

### 4.1 Install the workflow

A workflow is a recipe GitHub runs on a temporary computer. Make .github/workflows/weekly.yml using the example. YAML uses indentation to organize settings. A cron schedule names the time to run it. [.github/workflows/weekly.yml](.github/workflows/weekly.yml)

```
git add .github/workflows/weekly.yml
git commit -m "Schedule weekly collection and Pages deployment"
git push
```

**What you should see:** Weekly archive appears in Actions. One public Linux job runs both collectors, then compares their results in a temporary folder before accepting them. An ICE error gives a warning rather than cancelling the job archive.

**If it didn’t work:** Confirm the filename starts inside .github and that the default branch is main.

### 4.2 Test manually

Select Actions → Weekly archive → Run workflow → main → Publish existing data without collecting → Run workflow. The command below lists runs; it does not start another. Leave the box unchecked to test a full collection later.

```
gh run list --limit 3
```

**What you should see:** A queued or running workflow, then a green check. In Settings → Pages choose Visit site.

**If it didn’t work:** If disabled, enable Actions in repository settings. Check Pages uses GitHub Actions, not branch deployment.

### 4.3 Read the logs

Open Actions → latest run → archive. Replace RUN_ID with the number shown in the list.

```
gh run view RUN_ID --log
```

**What you should see:** Separate job, ICE and comparison steps. A publish-only run skips all three. A failed collector or comparison keeps the last comparison and logs a warning.

**If it didn’t work:** Open the first red or warning step. Confirm actual data dates even if the run is green.

### 4.4 Maintain the schedule

Check the last collection attempt and the dated source audit. Mondays at 04:17 UTC the workflow commits data and archive only.

```
git pull --ff-only origin main
python -c "from pathlib import Path; print(Path('data/last-run.txt').read_text())"
```

**What you should see:** A timestamp after the first full automated run. This activity helps prevent the 60-day idle cutoff.

**If it didn’t work:** If disabled, select Actions → Weekly archive → Enable workflow. Resolve divergent edits before pulling and monitor Pages size.

## Phase 5 · Troubleshooting

| Symptom | Command | Expected | If it fails |
|---|---|---|---|
| Missing input | python crossref.py | Names missing phase and file | Run 1.6 or 2.17; restore lost history from Git. |
| No leads or too many | python check_crossref.py | Pair totals by tier | Review place, aliases, MILES and ambiguous towns. |
| Bad citation | python -m json.tool data/crossref/documented_contracts.json | Formatted records | Fix syntax, then check dates, source passage and ID in 3.7. |
| Card shows zero or wrong total | python check_crossref.py | Check 4 agrees | Check active ICE tags, deduplication and best tiers. Zero can be valid. |
| Card will not load | python -m http.server 8000 --bind 127.0.0.1 | JSON opens at the path in 3.16 | Run 3.11, then check the deployed data folder and reload. |
| Comparison timeout | python crossref.py | Cached places reused | Check Census availability, cache and workflow logs. Keep previous data. |
| Zero cards | python ice_scraper.py first | A nonempty list | Inspect li.grid and the inner title link. Keep old records. |
| Pager changed | python ice_scraper.py list | All numbered pages | Check Last manually, then use python ice_scraper.py list --accept-pages. |
| 403 or blocked file | python ice_scraper.py book | A real workbook | Stop repeated requests. Try the manual download in 2.7 if permitted. |
| Workbook moved | python -c "import ice_scraper as s; print(s.B)" | Current official download URL | Check ICE’s 287(g) page and edit B after verifying the new file. |
| Changed columns | python -c "import ice_scraper as s; print([c.value for c in s.load_workbook(s.workbook()).active[1]])" | Headers including MOA | Compare meanings before updating parse_book. |
| Geocoding failure | python ice_scraper.py build | Known points and flagged failures | Inspect the cache and address. Never substitute a ZIP centre. |
| Grey map tiles | python -m http.server 8000 --bind 127.0.0.1 | Map and attribution | Check internet, zoom, tile server availability and stylesheet. Use the table if blocked. |
| Matching timeout | python ice_scraper.py build | Saved batches reused | Review the last error, rerun with complete inputs and keep match_cache.json. |
| Missing browser | python -m playwright install chromium | Browser installed | On Linux use python -m playwright install --with-deps chromium. |
| Incomplete job search | python -u scraper.py | Counts agree including both job types | Check Aramark’s live totals. Never remove the count check. |
| Local file blocks JSON | python -m http.server 8000 --bind 127.0.0.1 | Serving HTTP | Visit http://127.0.0.1:8000/ rather than double-clicking a file. |

# How we link agencies and facilities

A 287(g) memorandum of agreement (MOA) is between ICE and an agency. It is not a facility roster. It does not establish that an arrestee, an ICE detainee or an Aramark employee was at a particular building.

## Inclusion and evidence

1. Keep every card on [ICE's detention list](https://www.ice.gov/detention-facilities), even with no usable address. Keep the exact original name and street. An empty field is not a negative finding.
2. Preserve all models from the [participating agencies workbook](https://www.ice.gov/doclib/about/offices/ero/287g/participatingAgencies.xlsx). JEM means Jail Enforcement Model, WSO means Warrant Service Officer and TFM means Task Force Model. A date records a signature, not continued participation.
3. A county sheriff needs documentation connecting the office to the county jail or jails. For an agency already named for a facility, use the identical institution, not another of that county's buildings. City police require published booking information. For state corrections departments, use verified institutions, not headquarters. Highway patrol, investigators, wildlife agencies and attorneys general require explicit destinations. A county field is not booking evidence.
4. Prefer the agency, jail or corrections department. Next try state directories and the [BJS Census of Jails](https://bjs.ojp.gov/data-collection/census-jails-coj). Check licensing before using any third-party directory. No guessed or proximity-based matches are published.
5. Compare state, normalized name, street and city first. If the ICE site is the same, use the exact ICE name without alternate address fields in verified_links.json. Examples: Lake County Jail is also called Lake County Detention Center at 551 West Main, Tavares; Flagler's sheriff gives the alternate jail name at 1002 Justice Lane. ICE spells the Grayson location Leachfield; the facility uses Leitchfield at the same numbered street. The main jail uses the ICE row, and the two additional addresses are separate records. A shared building can have several agreements. Multiple models on one agency do not create additional jails.
6. Record a separate evidence entry per link. The cache is a lookup against this reviewed file, not a national search engine. A negative result means not yet verified, not that no jail exists. The review is partial; even a matched agency may have more facilities. Distinct agency counts use state and the normalized name, not county. This may conflate genuinely different same-name agencies in one state.
7. Use the dated linked agency evidence in verified_links.json and operator_evidence.json. These are research inputs. Links added on 2026-12-12 were proposed by a model reading official pages and kept only when the quoted sentences match the page text exactly; the quotes are in link_evidence.json. For a new jail copy an entry with a street, city, state and ZIP. Omit the ZIP if unknown. Use an empty operator unless the source establishes the operator. Give the exact source URL and the date you checked it. For a shared facility repeat the same site for another agency. Keep prior evidence in Git and the facility history.

## Current limitations

All initial sources were reviewed on 2026-12-12. The current counts and directory URLs are in [the source audit](https://ice-out-aramark.github.io/ice-out-aramark-v1/data/ice/source_check.json). The web summary is manually checked, not scraped. If it changes, update published_totals.json with the new date and review the official download link. On the review date the web summary gave totals but not a first-to-last signature range. No agreement links are treated as signed if the cell only says pending. Profiles may mention detention standards for one particular procedure; those are not automatically assigned to the whole facility. No geocoded point is proof of an entrance or building boundary.

## Limits and gaps · updated 2026-12-12

The [ICE list](https://www.ice.gov/detention-facilities) showed Updated: 03/23/2026. Nine pages contained 20, 20, 20, 20, 20, 20, 20, 20 and 3 cards. All 163 profiles opened. Launch baseline: 181 facilities, 17 linked agencies, 2,452 unmatched. After the 2026-12-12 booking review: 1,008 facilities (163 from ICE's list and 845 jails or state prisons from official agency pages; 32 of the ICE sites are also 287(g) jails). 621 agencies are linked through 915 link rows, and 1,848 remain unmatched. Counts by model: JEM 131 matched + 54 unmatched; WSO 378 + 205; TFM 367 + 1,729. The 2,864 total agrees with the dated ICE summary. Agencies can sign more than one model. This is still not a nationwide booking crosswalk. [Unmatched reasons](data/ice/287g_unmatched_agencies.json) describe missing evidence, not negative findings. 777 link rows are rule-based, for example a sheriff's own jail page that names the facility, or a corrections department roster. They are labelled in [the matching notes](data/ice/matching_notes.md), and every quote is in [link_evidence.json](data/ice/link_evidence.json).

Of 1,008 facilities, 28 lack a verified operator (23 of them ICE-listed) and 138 have no accepted coordinates yet. The US Census geocoder did not match those addresses. The OpenStreetMap fallback runs on the next scheduled update. [Expand the named lists](https://ice-out-aramark.github.io/ice-out-aramark-v1/facilities.html#limits). Adelanto has two markers. Dilley's blank ICE street was supplemented from CoreCivic. The Guantanamo card lacks a usable street address. Coordinates are estimates; the map is not a survey. Operators taken from older inspection reports may have changed; each one's document date is in the matching notes. ICE does not consistently state capacity, operator, applicable standard, booking destinations or gender. The comparison date is manual. The links within MOA cells are retained, not a guarantee of availability.

## Public sources and retrieval dates

The ICE register uses these public sources:

- [ICE facility list and linked individual profiles](https://www.ice.gov/detention-facilities), retrieved 2026-12-12. Individual URLs and snapshot paths are in [facilities.json](data/ice/facilities.json).
- [ICE participating agencies](https://www.ice.gov/doclib/about/offices/ero/287g/participatingAgencies.xlsx) and [published summary](https://www.ice.gov/identify-and-arrest/287g), retrieved 2026-12-12. The summary pointed to the same file. COUNTY and ADDENDUM are additional columns.
- [US Census Geocoder](https://geocoding.geo.census.gov/) and [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/), queried 2026-12-12. Map tiles and fallback data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Do not use bulk tile downloads.
- [acso.us](https://acso.us/), retrieved 2026-12-12.
- [doc.alaska.gov](https://doc.alaska.gov/institutions/), retrieved 2026-12-12.
- [doc.arkansas.gov](https://doc.arkansas.gov/correction/facilities/), retrieved 2026-12-12.
- [flaglersheriff.com](https://flaglersheriff.com/divisions/court-and-detention/), retrieved 2026-12-12.
- [gcdetention.com](https://gcdetention.com/), retrieved 2026-12-12.
- [jacksoncountyfl.gov](https://jacksoncountyfl.gov/services/correctional-facility/), retrieved 2026-12-12.
- [libertycountysheriff.org](https://libertycountysheriff.org/jail/), retrieved 2026-12-12.
- [miamidade.gov](https://miamidade.gov/global/corrections/contact.page), retrieved 2026-12-12.
- [occjajail.org](https://occjajail.org/contact), retrieved 2026-12-12.
- [teamhcso.com](https://teamhcso.com/Home/Locations), retrieved 2026-12-12.
- [www.alamancecountync.gov](https://www.alamancecountync.gov/public_safety/sheriffs_office/detention_center/index.php), retrieved 2026-12-12.
- [www.bop.gov](https://www.bop.gov/locations/list.jsp), retrieved 2026-12-12.
- [www.corecivic.com](https://www.corecivic.com/facilities), retrieved 2026-12-12.
- [www.ice.gov](https://www.ice.gov/detain/detention-facilities/oldham-county-detention-center), retrieved 2026-12-12.
- [www.ice.gov](https://www.ice.gov/doclib/about/offices/ero/287g/participatingAgencies.xlsx), retrieved 2026-12-12.
- [www.lcso.org](https://www.lcso.org/bureaus/corrections_operations/), retrieved 2026-12-12.
- [www.osceola.org](https://www.osceola.org/Government/Agencies-and-Departments-Directory/Corrections-Department/Corrections-Department-Contact-Information), retrieved 2026-12-12.
- [www.pinellassheriff.gov](https://www.pinellassheriff.gov/InmateInfo), retrieved 2026-12-12.
- [www.polksheriff.org](https://www.polksheriff.org/about/departments/department-of-detention/Security-Division), retrieved 2026-12-12.
