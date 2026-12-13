"""Build a public-source register, keeping observations separate from conclusions."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

# Everything is relative to this file, not the folder you typed the command in.
ROOT = Path(__file__).resolve().parent
D = ROOT / "data/ice"
DAY = datetime.now(timezone.utc).date().isoformat()
LIST = "https://www.ice.gov/detention-facilities"
B = "https://www.ice.gov/doclib/about/offices/ero/287g/participatingAgencies.xlsx"
TOTALS = "https://www.ice.gov/identify-and-arrest/287g"
AGENT = "PublicFacilitiesResearch/1.0 (+https://github.com/ice-out-aramark/ice-out-aramark-v1)"
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": AGENT})
for folder in [D/"raw", ROOT/"archive/ice_listing", ROOT/"archive/ice_facilities"]:
    folder.mkdir(exist_ok=True, parents=True)


def read(file, default):
    # JSON is text that can hold lists and named fields. Never ignore damaged files.
    path = D/file
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else default


def write(file, value):
    # A temporary file prevents a half-written index. Skip identical bytes entirely.
    path = D/file
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)+"\n"
    if not path.exists() or path.read_text(encoding="utf8") != text:
        temp = path.with_suffix(".tmp")
        temp.write_text(text, encoding="utf8")
        temp.replace(path)


def keep(path, content):
    # Exclusive creation never replaces a snapshot, even for a second edit today.
    candidate = path
    n = 1
    while candidate.exists():
        if candidate.read_bytes() == content:
            return candidate.relative_to(ROOT).as_posix()
        n += 1
        candidate = path.with_name(f"{path.stem}_{n}{path.suffix}")
    with candidate.open("xb") as out:
        out.write(content)
    return candidate.relative_to(ROOT).as_posix()


def norm(value):
    # Normalizing means making a comparison copy; preserve the source spelling too.
    return " ".join(str(value or "").replace("’", "'").replace("‘", "'").split()).casefold()


def digest(text):
    # A hash is a fingerprint. A short portion gives a repeatable record label.
    return hashlib.sha256(text.encode()).hexdigest()


def identity(name, city, state):
    return digest("|".join(map(norm, [name, city, state])))[:16]


def visit(page, url, headers=None):
    # A rate limit is a speed limit for requests. Wait even before a retry.
    for attempt in range(3):
        time.sleep(1.2)
        try:
            page.set_extra_http_headers(headers or {})
            response = page.goto(url, wait_until="domcontentloaded", timeout=35000)
            if response and response.status == 304:
                return None
            if not response or not response.ok:
                raise ValueError(f"HTTP {response.status if response else 'missing'}")
            if not page.locator("main").count() or len(page.locator("main").first.inner_text()) < 100:
                raise ValueError("No usable main section")
            return response
        except Exception as error:
            print("Attempt", attempt+1, url, str(error)[:120])
            if attempt == 2:
                raise


def cards(page):
    # A selector describes an element. Right-click a facility, choose Inspect,
    # then move up to li.grid. Inspect the spans inside p.address for each part.
    # Read the inner title link only; the outer card also links to the same page.
    return page.locator(".view-page-detention-facilities li.grid").evaluate_all("""items =>
      items.map(e => {
        const get = s => e.querySelector(s)?.textContent.trim() || '';
        return {name:get('.views-field-title'),ice_field_office:get('.views-field-field-field-office-name'),
          address_line:[get('.address-line1'),get('.address-line2')].filter(Boolean).join(' '),
          city:get('.locality'),state:get('.administrative-area'),zip:get('.postal-code'),
          phone:get('.views-field-field-phone-number'),
          ice_facility_page_url:e.querySelector('.views-field-title-1 a')?.href || ''};
      })""")


def collect(page, first=False):
    # Pagination means splitting a list across pages. Inspect the link marked 2:
    # its address ends in ?page=1. Last reveals the final zero-based index.
    visit(page, LIST)
    anchors = page.locator("main a[href*='page=']").evaluate_all("a=>a.map(x=>x.href)")
    total = 1 + max(int(re.search(r"[?&]page=(\d+)", a)[1]) for a in anchors)
    print("Pager:", total)
    if total != 9:
        print("ERROR: pager changed from nine. Following the new count; review before publishing.")
    updated = re.search(r"Updated:\s*([\d/]+)", page.locator("main").first.inner_text())
    if not updated:
        raise ValueError("Missing ICE update date")
    standards = page.locator("a").evaluate_all("""a=>Object.fromEntries(a.filter(e=>
        ['Family Residential Standards','2019 NDS','2011 PBNDS'].includes(e.textContent.trim()))
        .map(e=>[e.textContent.trim(),e.href]))""")
    report = dict(pages_scraped=total, cards_per_page=[], listing_files=[], retrieved=DAY,
                  ice_list_updated=updated[1], standards=standards, duplicates=[])
    found = {}
    for number in range(1, total+1):
        if number > 1:
            visit(page, LIST+"?page="+str(number-1))
        rows = cards(page)
        if not rows:
            raise ValueError(f"Zero cards on page {number}; refusing to mark removals")
        print("Page", number, len(rows), rows[0]["name"])
        if first:
            print(json.dumps(rows, indent=2))
            return
        report["cards_per_page"].append(len(rows))
        path = ROOT/f"archive/ice_listing/{DAY}_page-{number}.html"
        report["listing_files"].append(keep(path, page.content().encode()))
        for row in rows:
            key = identity(row["name"],row["city"],row["state"])
            if not row["name"] or not row["ice_facility_page_url"].startswith("https://www.ice.gov/"):
                raise ValueError(f"Check title and URL: {row}")
            if key in found:
                if norm(found[key]["address_line"]) != norm(row["address_line"]):
                    raise ValueError(f"ID collision: {row}")
                report["duplicates"].append(row["name"])
                print("Duplicate",row["name"])
                continue
            row.update(facility_id=key, ice_list_name=row["name"], source_type=["ICE list"],
                       address_source="ICE detention facilities page", source_retrieved=DAY,
                       source_url=page.url, ice_list_updated=updated[1])
            found[key] = row
    report["total_ice_facilities"] = len(found)
    # A cache is a saved result that lets the next step resume after an interruption.
    write("listing_cache.json", dict(report=report, rows=found))
    if total != 9 and "--accept-pages" not in sys.argv:
        raise ValueError("Check the new page count, then run with --accept-pages")


def details(page, found):
    # Save only meaningful changes in the main page text, not changes to scripts.
    cache = read("detail_cache.json", {})
    for i,(key,row) in enumerate(found.items(),1):
        previous = cache.get(key,{})
        url = row["ice_facility_page_url"]
        if previous.get("checked") == DAY and previous.get("url") == url and not previous.get("error"):
            continue
        try:
            # When supported, ask the server to send content only if changed.
            headers = {}
            if previous.get("etag") and previous.get("url")==url:
                headers["If-None-Match"] = previous["etag"]
            response = visit(page,url,headers)
            if response:
                text = page.locator("main").first.text_content()
                fingerprint = digest(" ".join(text.split()))
                if fingerprint != previous.get("hash"):
                    file = keep(ROOT/f"archive/ice_facilities/{key}_{DAY}.html", page.content().encode())
                    previous.setdefault("snapshots",[]).append(dict(date=DAY, path=file, hash=fingerprint))
                previous.update(hash=fingerprint,etag=response.headers.get("etag",""),url=url)
            previous.update(checked=DAY,error="")
            print(i, row["name"], "OK")
        except Exception as exc:
            previous.update(error=str(exc)[:140],attempted=DAY)
            print("Failed",url,previous["error"])
        cache[key]=previous
        write("detail_cache.json",cache)


def browser_task(mode):
    # Headless means Chromium runs without showing a window. Skip third-party
    # media; the archive still contains the HTML, including original image URLs.
    with sync_playwright() as engine:
        browser = engine.chromium.launch(headless=True)
        page = browser.new_page(user_agent=AGENT)
        page.route("**/*",lambda r:r.abort() if r.request.resource_type in
                   ("font","image","media") or urlparse(r.request.url).hostname not in
                   ("ice.gov","www.ice.gov") else r.continue_())
        if mode in ("first","list","all"):
            collect(page,mode=="first")
        if mode in ("details","all"):
            details(page,read("listing_cache.json",{})["rows"])
        browser.close()


# Use postal codes even when a spreadsheet uses capitals or extra spaces.
STATES = """AL Alabama|AK Alaska|AZ Arizona|AR Arkansas|CA California|CO Colorado|CT Connecticut|DE Delaware|DC District of Columbia|FL Florida|GA Georgia|HI Hawaii|ID Idaho|IL Illinois|IN Indiana|IA Iowa|KS Kansas|KY Kentucky|LA Louisiana|ME Maine|MD Maryland|MA Massachusetts|MI Michigan|MN Minnesota|MS Mississippi|MO Missouri|MT Montana|NE Nebraska|NV Nevada|NH New Hampshire|NJ New Jersey|NM New Mexico|NY New York|NC North Carolina|ND North Dakota|OH Ohio|OK Oklahoma|OR Oregon|PA Pennsylvania|RI Rhode Island|SC South Carolina|SD South Dakota|TN Tennessee|TX Texas|UT Utah|VT Vermont|VA Virginia|WA Washington|WV West Virginia|WI Wisconsin|WY Wyoming|GU Guam|MP Northern Mariana Islands|PR Puerto Rico|VI Virgin Islands"""
CODES = {norm(x[3:]):x[:2] for x in STATES.split("|")}
MODELS = {"task force model":"TFM","jail enforcement model":"JEM","warrant service officer":"WSO"}
CENSUS = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"
OSM = "https://nominatim.openstreetmap.org/search"


def street_words(street):
    # A house number alone is not enough. Compare the distinctive street
    # words, allowing ordinary differences like "North" versus "N.".
    short={"north":"n","south":"s","east":"e","west":"w","road":"rd",
           "avenue":"ave","street":"st","drive":"dr","highway":"hwy",
           "lane":"ln","boulevard":"blvd","interstate":"ih","circle":"cir"}
    words=re.findall(r"[a-z0-9]+",street.split(",")[0].lower().replace(".",""))
    return [short.get(w,w) for w in words]


def geocode(rows):
    # Geocoding converts a postal address into latitude and longitude. An API
    # is an agreed way for programs to ask another service for data.
    cache = read("geocode_cache.json",{})
    wanted = {}
    for row in rows:
        row["buildings"]=[]
        for original in row["address_line"].split("|"):
            # Preserve East/West labels but send only the street to Census.
            street = re.sub(r"^Adelanto (East|West) ","",original.strip())
            address = [street,row["city"],row["state"],row["zip"][:5]]
            key = norm(", ".join(address))
            row["buildings"].append(dict(label=original.strip(),address=street,key=key))
            if key not in cache and all(address[:3]):
                wanted[key] = address
    # Send small batches instead of requesting each Census result separately.
    keys = sorted(wanted)
    for start in range(0,len(keys),150):
        batch = keys[start:start+150]
        buf = io.StringIO()
        writer = csv.writer(buf)
        for i,k in enumerate(batch):
            writer.writerow([i,*wanted[k]])
        time.sleep(1.2)
        answer = HTTP.post(CENSUS,files={"addressFile":("batch.csv",buf.getvalue())},
                           data={"benchmark":"Public_AR_Current"},timeout=120)
        answer.raise_for_status()
        for result in csv.reader(io.StringIO(answer.content.decode("utf-8-sig"))):
            if not result or len(result)<6 or result[2]!="Match":
                continue
            k = batch[int(result[0])]
            # Reject a different state or street number, even if the service says Match.
            matched = result[4].split(",")
            if len(matched)<3 or matched[-2].strip()!=wanted[k][2]:
                continue
            if street_words(matched[0]) != street_words(wanted[k][0]):
                continue
            lon,lat = map(float,result[5].split(","))
            cache[k]=dict(latitude=lat,longitude=lon,geocode_status="matched",
                          provider="US Census",matched_address=result[4],date=DAY)
        write("geocode_cache.json",cache)
        print("Census cache:",len(cache))
    # Nominatim is the OpenStreetMap address search. One request at a time;
    # no autocomplete, no repeated queries, no city-centre substitutes.
    for k in keys:
        if k in cache:
            continue
        street,city,state,zipcode=wanted[k]
        item=dict(latitude=None,longitude=None,geocode_status="failed",date=DAY,provider="Nominatim")
        time.sleep(1.2)
        try:
            response=HTTP.get(OSM,params=dict(street=street,city=city,state=state,
                postalcode=zipcode,countrycodes="us",format="jsonv2",addressdetails=1,limit=1),timeout=15)
            response.raise_for_status()
            for hit in response.json():
                a=hit["address"]
                if (a.get("ISO3166-2-lvl4")=="US-"+state and a.get("house_number")==street.split()[0]
                        and street_words(a.get("road",""))==street_words(street)[1:]):
                    item.update(latitude=float(hit["lat"]),longitude=float(hit["lon"]),
                                matched_address=hit["display_name"],geocode_status="matched")
        except requests.RequestException as error:
            item["error"]=str(error)[:120]
            print("Fallback unavailable:",item["error"])
            if getattr(error.response,"status_code",None) in (403,429):
                cache[k]=item
                write("geocode_cache.json",cache)
                break
        cache[k]=item
        write("geocode_cache.json",cache)
    for row in rows:
        good=[]
        for b in row["buildings"]:
            b.update(cache.get(b.pop("key"),dict(latitude=None,longitude=None,geocode_status="failed")))
            if b["latitude"] is not None:
                good.append(b)
        row["latitude"]=good[0]["latitude"] if good else None
        row["longitude"]=good[0]["longitude"] if good else None
        row["geocode_status"]="failed" if not good else "matched" if len(good)==len(row["buildings"]) else "partial"


def workbook():
    # XLSX is Excel's spreadsheet format: cells arranged in rows and columns.
    # Download the binary file directly. The 287(g) web page is NOT scraped.
    path=D/f"raw/participatingAgencies_{DAY}.xlsx"
    if path.exists():
        return path
    for attempt in range(3):
        try:
            time.sleep(1.2)
            answer=HTTP.get(B,timeout=60)
            answer.raise_for_status()
            load_workbook(io.BytesIO(answer.content),read_only=True).close()
            keep(path,answer.content)
            return path
        except Exception as exc:
            print("Workbook download",attempt+1,exc)
    # A browser may receive a download rather than an ordinary page.
    with sync_playwright() as engine:
        browser=engine.chromium.launch()
        page=browser.new_page(user_agent=AGENT)
        with page.expect_download(timeout=45000) as download:
            page.set_content(f'<a href="{B}">Download</a>')
            page.locator("a").click()
        raw=download.value.path().read_bytes()
        load_workbook(io.BytesIO(raw),read_only=True).close()
        keep(path,raw)
        browser.close()
    return path


def parse_book(path):
    # Do not use values_only: a cell can display "link" but hide a URL.
    sheet=load_workbook(path).active
    header={str(cell.value).strip().upper():cell.column-1 for cell in sheet[1]}
    required={"LAW ENFORCEMENT AGENCY","STATE","TYPE","SUPPORT TYPE","SIGNED","MOA"}
    if required-header.keys():
        raise ValueError(f"Missing spreadsheet headings: {required-header.keys()}")
    records={}
    for cells in sheet.iter_rows(min_row=2):
        if not any(str(c.value or "").strip() for c in cells):
            continue
        def value(key):
            return cells[header[key]].value if key in header else None
        raw=value("LAW ENFORCEMENT AGENCY")
        if not raw:
            raise ValueError(f"Missing agency on row {cells[0].row}")
        state=CODES[norm(value("STATE"))]
        name=norm(raw)
        model=MODELS[norm(value("SUPPORT TYPE"))]
        signed=value("SIGNED")
        signed=signed.date().isoformat() if isinstance(signed,datetime) else str(signed or "")
        links=[]
        # ICE now includes a separate ADDENDUM column. Keep both destinations.
        for col in ("MOA","ADDENDUM"):
            if col not in header:
                continue
            cell=cells[header[col]]
            if cell.hyperlink and cell.hyperlink.target:
                links.append(urljoin(B,cell.hyperlink.target))
            links.extend(re.findall(r'https?://[^\s"]+',str(cell.value or "")))
        agency=state+"|"+name
        key=agency+"|"+model
        if key in records:
            raise ValueError(f"Duplicate model key on row {cells[0].row}: {key}")
        records[key]=dict(agreement_id=key,agency_id=agency,raw_agency_name=raw,
           normalized_agency_name=name,state=state,agency_type=str(value("TYPE") or "").strip(),
           support_type=value("SUPPORT TYPE").strip(),model=model,signed=signed,
           moa_status=value("MOA") or "",moa_urls=list(dict.fromkeys(links)),
           addendum_status=value("ADDENDUM") or "",county=value("COUNTY") or "",
           source_url=B,source_retrieved=DAY)
    if not records:
        raise ValueError("Empty spreadsheet; retaining previous records")
    return records


def merge(old, fresh, field):
    # Preserve earlier evidence. A disappearance means only "not on this
    # list", not closure. A reappearance is a change worth recording too.
    previous={r[field]:r for r in old}
    if len(previous)!=len(old):
        raise ValueError("Duplicate IDs in existing data")
    out=[]
    for key in dict.fromkeys([*previous,*fresh]):
        before=previous.get(key,{})
        row=dict(fresh.get(key,before))
        present=key in fresh
        row.update(status="listed" if present else "no longer listed",
                   removed_on="" if present else before.get("removed_on") or DAY,
                   first_seen=before.get("first_seen",DAY),
                   last_seen=DAY if present else before["last_seen"],
                   history=list(before.get("history",[])))
        # Ignore bookkeeping dates when deciding whether the facts changed.
        ignored={"source_retrieved","last_seen","history","first_seen","same_day_revisions"}
        if "same_day_revisions" in before:
            row["same_day_revisions"]=list(before["same_day_revisions"])
        changed={k:before.get(k) for k in sorted(set(before)|set(row))
                 if k not in ignored and before.get(k)!=row.get(k)}
        if before and changed:
            # Keep the first observation intact. Later changes on that
            # date go in a separate log instead of creating a second day.
            log="same_day_revisions" if any(h["date"]==DAY for h in row["history"]) else "history"
            row.setdefault(log,[]).append(dict(date=DAY,previous=changed))
        out.append(row)
    return out


def export(name, rows):
    # CSV means comma-separated values. Encode nested lists as JSON inside cells.
    buffer=io.StringIO(newline="")
    fields=list(dict.fromkeys(k for r in rows for k in r))
    writer=csv.DictWriter(buffer,fieldnames=fields,lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v
                         for k,v in row.items()})
    write(name+".csv",buffer.getvalue())
    write(name+".json",rows)


def enrich(row, cache):
    # Only use explicit labels, not names mentioned in visitor directions.
    # A standards link in site navigation is not proof it applies to this jail.
    row.update(operator_name="",operator_type="",operator_source="",operator_url="",
               detention_standards="",population="",hours="",contact="",capacity="",
               facility_type="",county="",agreements_287g=[],match_source=[],snapshots=cache.get("snapshots",[]))
    if not row["snapshots"]:
        return
    from html import unescape
    html=(ROOT/row["snapshots"][-1]["path"]).read_text(encoding="utf8")
    main=re.search(r"<main\b[^>]*>(.*?)</main>",html,re.S|re.I)
    if not main:
        return
    text=unescape(re.sub(r"<[^>]*>","\n",main[1]))
    lines=[" ".join(x.split()) for x in text.splitlines() if x.strip()]
    # Read the last copy of the tab (the first is the menu). Capture the
    # original words rather than turning legal visits into general hours.
    for title,field in [("Hours of Visitation","hours"),("Contacting a Detainee","contact")]:
        sections=re.split(r'<span class="tabs-title">\s*'+title+r'\s*</span>',main[1],flags=re.I)
        if len(sections)>1:
            panel=sections[-1].split('<span class="tabs-title">')[0]
            paragraphs=re.findall(r"<(?:p|h[2-5]|li)\b[^>]*>(.*?)</(?:p|h[2-5]|li)>",panel,re.S)
            clean=[" ".join(unescape(re.sub("<[^>]*>"," ",p)).split()) for p in paragraphs]
            row[field]="\n".join(clean[:1] if field=="contact" else clean).strip()
    for line in lines:
        for field,label in {"operator_name":"Operator|Operated by|Contractor",
             "facility_type":"Facility Type","population":"Gender|Population Served",
             "detention_standards":"Detention Standards","capacity":"Capacity",
             "hours":"Visiting Hours|Visitation Hours","contact":"Contact|Phone"}.items():
            match=re.fullmatch(r"(?:"+label+r"):\s*(.{1,180})",line,re.I)
            if match and not row[field]:
                row[field]=match[1]
    if row["operator_name"]:
        row.update(operator_source="ICE facility page",operator_url=row["ice_facility_page_url"])


def match(found, agreements):
    # The evidence file is a review queue, not a guess based on proximity.
    # Each row binds one agency to one verified facility. Repeated rows
    # represent one-to-many or many-to-one relationships.
    evidence=read("verified_links.json",[])
    groups={}
    for item in agreements.values():
        groups.setdefault(item["agency_id"],[]).append(item)
    refs={}
    for item in evidence:
        refs.setdefault(item["state"]+"|"+norm(item["agency"]),[]).append(item)
    # Reviewed, agency-specific explanations for agencies that stay unmatched.
    notes=read("unmatched_reasons.json",{})
    cache=read("match_cache.json",{})
    links=[]
    missing=[]
    # Save every 100 decisions. Reuse only if evidence and agreement inputs agree.
    for i,(agency,group) in enumerate(groups.items(),1):
        a=group[0]
        candidates=refs.get(agency,[])
        signature=digest(json.dumps([candidates,a["agency_type"],a["county"],[x["model"] for x in group],notes.get(agency,"")]))
        if cache.get(agency,{}).get("signature")!=signature:
            reason="No verified jail relationship in reviewed sources"
            if norm(a["agency_type"])=="municipality":
                reason="No official booking destination verified"
            elif norm(a["agency_type"])=="state agency":
                reason="No verified facility roster or named booking destination"
            # A reviewed note replaces the generic reason when one exists.
            reason=notes.get(agency,reason)
            cache[agency]=dict(signature=signature,checked=DAY,evidence=candidates,
                              reason="" if candidates else reason)
        if i%100==0:
            write("match_cache.json",cache)
        if not candidates:
            missing.append(dict(agency_id=agency,agency=a["raw_agency_name"].strip(),state=a["state"],
                agency_type=a["agency_type"],models=[r["model"] for r in group],reason=cache[agency]["reason"]))
        for ref in cache[agency]["evidence"]:
            # Check the named ICE record, then compare name, city and street.
            existing=[r for r in found.values() if r["state"]==a["state"] and
                norm(r["name"])==norm(ref["name"]) and
                (not ref.get("city") or (norm(r["city"])==norm(ref["city"]) and
                norm(r["address_line"])==norm(ref["address_line"])))]
            if len(existing)>1:
                raise ValueError("Ambiguous facility "+ref["name"])
            if existing:
                row=existing[0]
            elif ref.get("city"):
                key=identity(ref["name"],ref["city"],a["state"])
                if key in found:
                    raise ValueError("Check address conflict for "+ref["name"])
                row=dict(facility_id=key,name=ref["name"],address_line=ref["address_line"],
                    city=ref["city"],state=a["state"],zip=ref.get("zip",""),phone="",
                    source_type=[],ice_field_office="",ice_list_name="",ice_facility_page_url="",
                    ice_list_updated="",address_source=ref.get("address_source","Agency website"),
                    source_url=ref.get("address_url",ref["url"]),source_retrieved=ref["retrieved"])
                enrich(row,{})
                found[key]=row
            else:
                # Do not silently drop a known jail when it leaves ICE's list.
                raise ValueError("Review former ICE cross-reference: "+ref["name"])
            if "287(g) jail" not in row["source_type"]:
                row["source_type"].append("287(g) jail")
            if not row["operator_name"] and ref.get("operator"):
                row.update(operator_name=ref["operator"],operator_type=ref.get("operator_type","Local government"),
                    operator_source="Agency website" if ref.get("operator_url") else ref.get("address_source","Agency website"),
                    operator_url=ref.get("operator_url",ref["url"]))
            if ref.get("county"):
                row["county"]=ref["county"]
            row["match_source"].append(ref["url"])
            links.append(dict(agency_id=agency,facility_id=row["facility_id"],source_url=ref["url"],
                         retrieved=ref["retrieved"],models=[x["model"] for x in group]))
            for x in group:
                row["agreements_287g"].append(dict(agency=x["raw_agency_name"].strip(),
                    agency_type=x["agency_type"],model=x["model"],date_signed=x["signed"],
                    moa_status=x["moa_status"],moa_urls=x["moa_urls"],match_source=ref["url"]))
                # One page may name the jail while another documents who uses it.
                if ref.get("supporting_urls"):
                    row["agreements_287g"][-1]["supporting_urls"]=ref["supporting_urls"]
    write("match_cache.json",cache)
    return links,missing


def build(old, earlier, path):
    # Rebuild the public tables only after both primary inputs pass their checks.
    source=read("listing_cache.json",{})
    report=source["report"]
    # Never turn yesterday's cached rows into an observation dated today.
    if report["retrieved"]!=DAY:
        raise ValueError("Run the list step today before building")
    if report["pages_scraped"]!=9 and "--accept-pages" not in sys.argv:
        raise ValueError("Review the new pager and pass --accept-pages")
    found=source["rows"]
    detail=read("detail_cache.json",{})
    failures=[]
    for key,row in found.items():
        info=detail.get(key,{})
        if info.get("error") or not info.get("snapshots"):
            failures.append(row["ice_facility_page_url"])
        enrich(row,info)
        # Source C is a dated, reviewed directory, never a keyword guess.
        for source in read("operator_evidence.json",[]):
            # Older entries name facilities; newer ones also pin the ICE ID,
            # because two different facilities can share a name.
            ids=source.get("facility_ids")
            hit=key in ids if ids else row["name"] in source["facilities"]
            if hit and not row["operator_name"]:
                row.update(operator_name=source["name"],operator_type=source["type"],
                           operator_source="Agency website",operator_url=source["url"],
                           operator_retrieved=source["retrieved"])
                # Keep the original ICE ID when adding an absent address.
                if row["name"]=="Dilley Immigration Processing Center" and not row["address_line"]:
                    row.update(address_line="300 El Rancho Way",city="Dilley",state="TX",zip="78017",
                               source_url=source["url"],address_source="Agency website",
                               source_retrieved=source["retrieved"])
    # Do not replace working exports with a partial scrape. The next run
    # can reuse the successful downloads and retry only unfinished profiles.
    if old and (failures or any(detail.get(k,{}).get("checked")!=DAY for k in found)):
        raise ValueError(f"Incomplete profiles; old tables retained. Retry details. Failures: {failures}")
    current=parse_book(path)
    links,missing=match(found,current)
    # Agency-only buildings do not exist until match runs. Use the exact
    # identifier so a jail with the same name in another state cannot inherit
    # this evidence. Never replace an operator already supplied by a source.
    for evidence in read("operator_evidence.json",[]):
        for key in evidence.get("facility_ids",[]):
            row=found.get(key)
            if row and not row["operator_name"]:
                row.update(operator_name=evidence["name"],operator_type=evidence["type"],
                           operator_source="Agency website",operator_url=evidence["url"],
                           operator_retrieved=evidence["retrieved"])
    geocode(list(found.values()))
    facilities=merge(old,found,"facility_id")
    agreements=merge(earlier,current,"agreement_id")
    # GeoJSON is a standard map file. Points use longitude first, unlike Leaflet.
    points=[]
    for row in facilities:
        for building in row["buildings"]:
            if building["latitude"] is not None:
                points.append(dict(type="Feature",properties=dict(facility_id=row["facility_id"],
                    label=building["label"],name=row["name"],source_url=row["source_url"]),
                    geometry=dict(type="Point",coordinates=[building["longitude"],building["latitude"]])))
    # Keep the human-read 287(g) totals dated. Never imply a fresh web check.
    reference=read("published_totals.json",{})
    counts=Counter(r["model"] for r in current.values())
    dates=sorted(r["signed"] for r in current.values() if r["signed"])
    report.update(last_updated=DAY,facility_page_failures=failures,workbook=path.relative_to(ROOT).as_posix(),
        workbook_url=B,workbook_retrieved=DAY,spreadsheet_rows=len(current),by_model=counts,
        distinct_agencies=len({x["agency_id"] for x in current.values()}),date_range=[dates[0],dates[-1]],
        published=reference,unmatched=len(missing),matched=len({x["agency_id"] for x in links}),
        map_points=len(points),source_c=sorted({(x["source_url"],x["retrieved"]) for x in links} |
            {(x["url"],x["retrieved"]) for x in read("operator_evidence.json",[])}),
        differences={m:counts[m]-reference[m] for m in MODELS.values()},
        reconciliation={m:dict(matched=len({x["agency_id"] for x in links if m in x["models"]}),
                            unmatched=sum(m in x["models"] for x in missing)) for m in MODELS.values()})
    for m,totals in report["reconciliation"].items():
        if sum(totals.values())!=counts[m]:
            raise ValueError("Unreconciled agency count: "+m)
    if report["matched"]+len(missing)!=report["distinct_agencies"]:
        raise ValueError("Unreconciled agency count")
    export("facilities",facilities)
    export("287g_agreements",agreements)
    write("facilities.geojson",dict(type="FeatureCollection",features=points))
    write("agency_facility_links.json",links)
    write("287g_unmatched_agencies.json",missing)
    write("source_check.json",report)
    keep(D/f"raw/source_check_{DAY}.json",json.dumps(report,indent=2).encode())
    print(len(facilities),"facilities;",len(points),"markers;",len(current),"agreements;",len(missing),"unmatched")
    if any(report["differences"].values()):
        print("::warning::Counts differ from dated ICE summary; manually check its figures and download URL")


def main():
    # Load history before making any request. Modes let beginners inspect one stage.
    old=read("facilities.json",[])
    earlier=read("287g_agreements.json",[])
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",nargs="?",default="all",choices=["all","first","list","details","book","build"])
    parser.add_argument("--accept-pages",action="store_true")
    mode=parser.parse_args().mode
    if mode=="book":
        rows=parse_book(workbook())
        print(len(rows),list(rows.values())[:3])
        return
    if mode!="build":
        # Resume a completed same-day collection rather than duplicating HTML.
        if mode=="all" and read("listing_cache.json",{}).get("report",{}).get("retrieved")==DAY:
            if read("listing_cache.json",{})["report"]["pages_scraped"]!=9 and "--accept-pages" not in sys.argv:
                raise ValueError("Review changed page count")
            browser_task("details")
        else:
            browser_task(mode)
    if mode in ("all","build"):
        build(old,earlier,workbook())


if __name__=="__main__":
    main()
