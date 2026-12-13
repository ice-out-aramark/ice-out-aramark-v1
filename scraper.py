"""Record what Aramark lists, not a claim that a facility has a contract."""
import csv
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright

# Work beside this file even when the terminal is in a different folder.
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
JOBS = DATA / "jobs.json"
URL = "https://careers.aramark.com/jobs?filter%5Blob%5D%5B%5D=Correctional+Facilities"

# A selector is a description of an element on a page. Right-click a title,
# choose Inspect in Chrome's developer tools, then move up to the enclosing
# li (list item). Its class is result; the dot below means "has this class".
CARD = "li.result[id^='result-']"


def today():
    # UTC is one shared clock, so computers in different countries agree.
    return datetime.now(timezone.utc).date().isoformat()


def save(records):
    # JSON is a text format for nested data. CSV is a table separated by
    # commas. Write temporary copies first so an interruption can't truncate
    # the master file. These indexes change; the evidence files never do.
    rows = list(records.values())
    temp = JOBS.with_suffix(".tmp")
    temp.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    temp.replace(JOBS)
    fields = list(rows[0])
    with (DATA / "csv.tmp").open("w", newline="", encoding="utf8") as out:
        table = csv.DictWriter(out, fieldnames=fields)
        table.writeheader()
        for row in rows:
            # Preserve complete histories in one cell each, including commas.
            table.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list)
                            else v for k, v in row.items()})
    (DATA / "csv.tmp").replace(DATA / "jobs.csv")


def visit(page, url, read):
    # Wait before each new request, including retries. Never mistake an
    # error message for a posting. A third failure goes back to the caller.
    for attempt in range(1, 4):
        time.sleep(10)
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
            if not response or not response.ok:
                raise ValueError(f"HTTP {response.status if response else 'no response'}")
            return read(page)
        except Exception as error:
            print(url, "attempt", attempt, str(error)[:200])
            if attempt == 3:
                raise


def listing(page):
    # The number next to "jobs found" is an independent completeness check.
    cards = page.locator(CARD)
    cards.first.wait_for()
    expected = int(page.locator(".totresultsspan").first.inner_text().replace(",", ""))
    previous = cards.count()
    quiet = 0
    for step in range(1, 101):
        # Moving away from the bottom first makes a new scroll event possible.
        page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight - 2800)")
        page.wait_for_timeout(500)
        # The footer can be taller than the screen. Stop at the bottom of
        # the results so the site's automatic loading marker actually enters
        # view. There is no need to find or click a button.
        page.evaluate("""() => {
            const end = document.querySelector('#loadmore:not(.is-hidden)');
            if (end) end.scrollIntoView({block:'center',behavior:'instant'});
            else window.scrollTo(0, document.documentElement.scrollHeight);
        }""")
        page.wait_for_timeout(10000)
        count = cards.count()
        print(f"Scroll {step}: {count} of {expected} cards")
        # Three pauses tolerate slow responses. The cap prevents endless loops.
        quiet = quiet + 1 if count == previous else 0
        previous = count
        if quiet == 3:
            break
    if quiet != 3 or not count:
        raise ValueError("Incomplete listing; no jobs marked missing")

    # The main search can stop at 500 cards even when it advertises more.
    # In that case use the site's own two Job Type filters, not a guess
    # about which jobs disappeared. Never split a filtered page again.
    if count != expected and "job_type" not in page.url:
        source = page.content()
        kinds = page.locator("#filterjob_type option").evaluate_all(
            "options => options.map(o => o.value).filter(Boolean)")
        groups = {}
        for kind in kinds:
            url = URL + "&filter%5Bjob_type%5D%5B%5D=" + quote_plus(kind)
            subset, rendered = visit(page, url, listing)
            if groups.keys() & subset.keys():
                raise ValueError("Job types overlap; check the live search")
            groups.update(subset)
            # Keep each supporting page so readers can audit the combined total.
            suffix = re.sub("[^a-z0-9]+", "-", kind.lower())
            path = ROOT / f"archive/listing/{today()}_{suffix}.html"
            if not path.exists():
                with path.open("x", encoding="utf8") as out:
                    out.write(rendered)
        if len(groups) != expected:
            raise ValueError("Combined count does not match; no removals")
        return groups, source
    if count != expected:
        raise ValueError("Incomplete filtered results")

    # Inspect each paragraph on a card. The vertical bar divides two labels.
    # Reading all cards in one browser call avoids hundreds of round trips.
    raw = cards.evaluate_all("""items => items.map(e => [
        e.id.slice(7), e.querySelector('h3').textContent.trim(),
        e.querySelector('a').href, e.querySelector('.location').textContent,
        e.querySelector('.career-area').textContent
    ])""")
    return parse(raw, expected), page.content()


def parse(raw, expected):
    # Split on the last comma so a comma inside a city name stays intact.
    found = {}
    for key, title, url, place, tags in raw:
        city, _, state = place.split("|")[0].strip().rpartition(",")
        industry, _, area = tags.partition("|")
        if not (key.isdigit() and title and industry.strip() == "Correctional Facilities"
                and url.startswith("https://careers.aramark.com/job/") and key in url):
            raise ValueError(f"Unexpected card: {key} {tags}")
        found[key] = dict(job_id=key, job_title=title, posting_url=url,
                          city=city.strip() if city else state.strip(),
                          state=state.strip() if city else "", industry=industry.strip(),
                          career_area=area.strip())
    if len(found) != expected:
        raise ValueError("Duplicate or missing IDs; keeping the old register")
    return found


def merge(records, found, day):
    # Append-only history lets a researcher reconstruct earlier observations.
    # Absence means only "not listed", never "contract ended" or "job filled".
    for key, card in found.items():
        if key not in records:
            records[key] = dict(**card, first_seen=day, last_seen=day, status="listed",
                                removed_on="", html_path="", pdf_path="", snapshots=[],
                                history=[], error="")
        row = records[key]
        if not row["history"] or row["status"] != "listed" or any(
                row[k] != v for k, v in card.items()):
            row["history"].append(dict(**card, date=day, status="listed"))
        row.update(card, last_seen=day, status="listed", removed_on="")
    for key, row in records.items():
        if key not in found and row["status"] == "listed":
            row.update(status="no longer listed", removed_on=day)
            row["history"].append(dict(date=day, status=row["status"], last_seen=row["last_seen"]))


def posting(page):
    # Inspect the description and the desktop sidebar. Ignore rotating
    # recommendations and menus; their changes aren't edits to this job.
    body = page.locator(".Desc__copy").first
    body.wait_for()
    details = page.locator(".Desc__aside .Desc__info").first.inner_text()
    title = page.locator("h1.Desc__title").last.inner_text().strip()
    text = body.inner_text().strip()
    if len(text) < 100 or not title:
        raise ValueError("Missing job description")
    return title, details, text


def snapshot(page, row, parts, day):
    title, details, text = parts
    if not re.search(r"\b" + row["job_id"] + r"\b", details):
        raise ValueError("Posting ID does not match card")
    # A hash is a short fingerprint. Compare with the last version only:
    # even a change back to earlier wording is historically significant.
    fingerprint = hashlib.sha256(" ".join("\n".join(parts).split()).encode()).hexdigest()
    versions = row["snapshots"]
    if versions and fingerprint == versions[-1]["hash"]:
        return False

    # Rebuild the rendered posting as an offline reading copy. Escape converts
    # angle brackets to literal text. No scripts, trackers, remote images or
    # live forms survive. Embedded styles work in a frame and on paper.
    document = f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
    <title>{escape(title)}</title><style>
    /* Keep paragraph breaks and let long words wrap on narrow screens. */
    body{{font:16px/1.55 Arial,sans-serif;margin:5%;max-width:78ch;color:#152535}}
    h1{{font-size:1.8em;line-height:1.2;border-top:6px solid #c8102e;padding-top:1em}}
    aside,article{{white-space:pre-line;overflow-wrap:anywhere}}
    aside{{background:#eef2f4;padding:1em;line-height:1.25}}
    @media print{{body{{margin:0;font-size:11pt}}}}
    </style><body><header>ARAMARK / Careers · Archived {day}</header>
    <h1>{escape(title)}</h1><aside>{escape(details)}</aside>
    <article>{escape(text)}</article><p>{escape(row['posting_url'])}</p></body></html>"""
    # Print the same reading copy so the PDF never contains a cookie banner.
    page.set_content(document)
    pdf = page.pdf(print_background=True, format="Letter",
                   margin={edge: "0.55in" for edge in ("top", "bottom", "left", "right")})
    # A genuine second change today gets a suffix. Exclusive mode ("x")
    # refuses to replace evidence, even after an interrupted earlier write.
    stem = f"{row['job_id']}_{day}"
    number = 1
    while True:
        name = stem if number == 1 else f"{stem}_{number}"
        html_path, pdf_path = f"archive/html/{name}.html", f"archive/pdf/{name}.pdf"
        if not (ROOT / html_path).exists() and not (ROOT / pdf_path).exists():
            break
        number += 1
    with (ROOT / html_path).open("x", encoding="utf8") as out:
        out.write(document)
    with (ROOT / pdf_path).open("xb") as out:
        out.write(pdf)
    row.update(html_path=html_path, pdf_path=pdf_path)
    versions.append(dict(date=day, hash=fingerprint, html_path=html_path, pdf_path=pdf_path))
    return True


def run():
    # Load the master before contacting the site. Never silently reset bad data.
    rows = json.loads(JOBS.read_text(encoding="utf8")) if JOBS.exists() else []
    records = {row["job_id"]: row for row in rows}
    if len(records) != len(rows):
        raise ValueError("Repeated ID in master")
    for folder in ("data", "archive/listing", "archive/html", "archive/pdf"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    day = today()
    with sync_playwright() as engine:
        # Headless means a real browser with no window on the screen.
        browser = engine.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        found, source = visit(page, URL, listing)
        path = ROOT / f"archive/listing/{day}.html"
        # Keep the first rendered listing for each day, not a moving target.
        if not path.exists():
            with path.open("x", encoding="utf8") as out:
                out.write(source)
        merge(records, found, day)
        save(records)
        failed = []
        # Give missing copies priority so a restarted run fills gaps first.
        for i, key in enumerate(sorted(found, key=lambda k: bool(records[k]["snapshots"])), 1):
            row = records[key]
            try:
                parts = visit(page, row["posting_url"], posting)
                changed = snapshot(page, row, parts, day)
                row["error"] = ""
                print(i, key, "saved" if changed else "unchanged")
            except Exception as error:
                row["error"] = "Capture failed"
                failed.append(key)
                print(i, key, "failed", str(error)[:160])
            # Save progress regularly, even if the network fails later.
            if i % 10 == 0:
                save(records)
        save(records)
        browser.close()
        print(len(found), "listed;", len(records), "total; failures:", failed)
        if failed:
            raise SystemExit(1)


if __name__ == "__main__":
    # Importing these functions for a test should not start a live crawl.
    run()
