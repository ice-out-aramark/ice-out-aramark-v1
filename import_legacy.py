"""Import (add) legacy (earlier project) postings without requesting any live page."""
import argparse
import csv
import hashlib
import io
import json
import re
import tempfile
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

import scraper
# Read the saved heading and description for the archive's facility column.
from posting_names import identify
from playwright.sync_api import sync_playwright

# Keep the zip file (a bundle of compressed files) and unedited originals
# on this computer. Only the reading copies and safe facts belong on Pages.
BASE = Path("data/legacy")
RAW = BASE / "raw"
LOG = BASE / "import_log.json"
MASTER = Path("data/jobs.json")
LEGACY = "legacy import"
LIVE = "live scrape"
# Record this project's local calendar day for the import event. Capture dates
# use New York, not the computer's clock. Both use the scraper's YYYY-MM-DD.
DAY = datetime.now(ZoneInfo("Europe/Zurich")).date().isoformat()


def digest(data):
    # A hash is a short fingerprint. Identical bytes give the same fingerprint.
    return hashlib.sha256(data).hexdigest()


def write_once(path, data):
    # Exclusive creation means "only if absent". A collision is never permission
    # to replace an old copy, even if an earlier attempt was interrupted.
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Different evidence already exists: {path}")
        return
    with path.open("xb") as output:
        output.write(data)


def inventory():
    # Publish fingerprints rather than active web pages or a private index.
    # Relative names let the owner verify the raw folder on another computer.
    names = sorted(p for p in RAW.rglob("*") if p.is_file() and p.name!="SHA256SUMS")
    lines = [digest(p.read_bytes())+"  "+p.relative_to(RAW).as_posix()+"\n" for p in names]
    write_once(RAW/"SHA256SUMS","".join(lines).encode())


def encode(value):
    # JSON stores named fields and lists. Keep accents readable in the text file.
    return (json.dumps(value, ensure_ascii=False, indent=2)+"\n").encode()


def save(records):
    # A spreadsheet needs the union of all column names, not just the first
    # job's keys. Nested objects stay valid JSON inside one quoted cell.
    rows = list(records.values())
    # The prior-postings import and weekly collector share this writer.
    # A status describes actual saved files, not the mere presence of a URL.
    for row in rows:
        html=any(s.get("html_path") for s in row["snapshots"]) or bool(row["html_path"])
        pdf=any(s.get("pdf_path") for s in row["snapshots"]) or bool(row["pdf_path"])
        row["archive_status"]="HTML + PDF" if html and pdf else "HTML only" if html else "PDF only" if pdf else "no archived copy"
        # A negative observation never replaces a later positive sighting.
        dates=[x["date"] for x in row.get("listing_observations",[]) if x["observation"]=="listed"]
        row["last_observed_listed"]=max([row["last_seen"],*dates])
        # Refresh the name when a new capture arrives. Earlier observations
        # and source files are read only, never edited by this step.
        identify(row)
    fields = list(dict.fromkeys(k for row in rows for k in row))
    # Preserve every existing column in order, including the earlier origin
    # column. Append new headings once, not once per kind of job.
    path=MASTER.with_suffix(".csv")
    if path.exists():
        with path.open(encoding="utf-8-sig",newline="") as previous:
            fields=list(dict.fromkeys([*next(csv.reader(previous)),*fields]))
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({k:json.dumps(v, ensure_ascii=False) if isinstance(v,(list,dict))
                         else v for k,v in row.items()})
    # Only the two working indexes change. Build both before replacing either.
    for path, data in [(MASTER.with_suffix(".csv"),buf.getvalue().encode()), (MASTER,encode(rows))]:
        if path.exists() and path.read_bytes()==data:
            continue
        temp = path.with_suffix(".tmp")
        temp.write_bytes(data)
        temp.replace(path)


def clean_url(value):
    # Keep only genuine posting addresses. Tracking text after ? or # and
    # trailing slash differences must not split one posting into multiple jobs.
    try:
        url = urlsplit(str(value))
    except ValueError:
        return ""
    if url.netloc.lower()!="careers.aramark.com" or url.scheme not in ("https","http"):
        return ""
    if not re.fullmatch(r"/job/[^/\\]+/[^/\\]+/[0-9]+/*",url.path):
        return ""
    return "https://careers.aramark.com"+url.path.rstrip("/")+"/"


def slug(url):
    # A slug is a readable part of a web address, with dashes instead of spaces.
    # Use the final dash so names such as salt-lake-city keep every word.
    if not url:
        return {}, ""
    _,title,town,key = url.strip("/").rsplit("/",3)
    city,sep,state = town.rpartition("-")
    words = lambda s: unquote(s).replace("-"," ").strip().title()
    return dict(job_title=words(title),city=words(city) if sep else "",
                state=state.upper() if re.fullmatch("[A-Za-z]{2}",state) else ""),key


def unpack(bundle):
    # Read members by their actual names, never an index's computer-specific
    # paths. Ignore computer housekeeping files, folders and unsafe names.
    files = defaultdict(lambda:defaultdict(list))
    index = []
    problems = []
    for info in bundle.infolist():
        path = Path(info.filename)
        ext = path.suffix.lower()[1:]
        if info.is_dir() or "__MACOSX" in path.parts or ext not in ("html","pdf","json"):
            continue
        if path.is_absolute() or ".." in path.parts or "\\" in info.filename or ":" in info.filename:
            problems.append("Unsafe member name ignored")
            continue
        try:
            data = bundle.read(info)
            write_once(RAW/path, data)
            if ext=="json":
                # Keep repeated keys, if any, rather than silently dropping a row.
                items = json.loads(data.decode("utf-8-sig"),object_pairs_hook=list)
                index.extend((k,dict(v)) for k,v in items)
            elif re.fullmatch("[0-9]+",path.stem):
                files[path.stem][ext].append(info)
            else:
                problems.append("Non-numeric "+ext+" filename")
        except (OSError,zipfile.BadZipFile,UnicodeError,TypeError,ValueError,RuntimeError) as exc:
            problems.append("Unreadable "+ext+": "+type(exc).__name__)
    return index,files,problems


def decode(data):
    # An encoding tells the computer how bytes represent letters. Try modern
    # UTF-8 first, then the spelling declared in the page's own meta tag.
    try:
        return data.decode("utf-8-sig")
    except UnicodeError:
        name = re.search(br'''<meta[^>]*charset\s*=\s*["']?\s*([\w.-]+)''',data,re.I)
        if not name:
            raise
        return data.decode(name[1].decode("ascii"))


# Parsing means finding the parts of a document. Use the same title, sidebar
# and description selectors as scraper.posting. A detached document is not
# the displayed page. Copy only text and simple layout, never code, URLs,
# handlers, remote styles or original attributes. No network is available.
PARSE = r"""raw => {
  const doc = new DOMParser().parseFromString(raw,"text/html");
  const one = sel => doc.querySelector(sel);
  const canonical = one('link[rel="canonical"]')?.getAttribute("href");
  const social = one('meta[property="og:url"]')?.getAttribute("content");
  const missing = doc.querySelectorAll('img[src],link[rel="stylesheet"][href]').length;
  // Ignore navigation, hidden controls and a second invitation to sign up.
  doc.querySelectorAll("script,style,template,noscript,iframe,object,embed,svg,form,nav,footer,.Cta,[hidden],[style*='display:none'],[style*='display: none']").forEach(e=>e.remove());
  const side = one(".Desc__aside .Desc__info");
  const body = one(".Desc__copy");
  const title = [...doc.querySelectorAll("h1.Desc__title")].pop() || one("li.result h3") || one("h1");
  // Rebuild plain paragraphs so the browser supplies visible line breaks.
  function text(node) {
    if (!node) return "";
    const box = document.createElement("div");
    function copy(from,parent) {
      if (from.nodeType===3) {parent.append(from.data);return;}
      if (from.nodeType!==1) return;
      const tag = /^(P|DIV|H[1-6]|LI|BR|UL|OL|SECTION|ARTICLE|TR)$/.test(from.tagName) ? from.tagName : "span";
      const next=document.createElement(tag);
      if (from.classList.contains("Desc__applybutton")) next.style.textTransform="uppercase";
      if (from.classList.contains("sr-only")) next.style.display="block";
      parent.append(next);
      for (const child of from.childNodes) copy(child,next);
    }
    copy(node,box);
    document.body.replaceChildren(box);
    return box.innerText.trim();
  }
  const fields={};
  for (const item of side?.querySelectorAll(".Desc__summary__item")||[]) {
    const label=item.querySelector(".Desc__summary__label")?.textContent.trim().toLowerCase();
    fields[label]=text(item.querySelector(".Desc__summary__info"));
  }
  const tags=text(one("li.result .career-area")).split("|");
  return {canonical,social,missing,title:text(title),details:text(side),body:text(body),
    location:fields.location||text(one("li.result .location")),industry:fields.industry||tags[0],
    area:fields["career area"]||tags[1]||"",fallback:text(one("main")||doc.body),heading:doc.title};
}"""


def inspect_page(page,data):
    # Error messages are historical evidence of a page, not job descriptions.
    raw = decode(data)
    if not re.search(r"<(?:html|body|main|article|h1|div|head|title|p)\b",raw,re.I):
        raise ValueError("Empty or non-HTML file")
    info = page.evaluate(PARSE,raw)
    warning = re.compile(r"not (?:found|available)|no longer (?:available|open|accepting)|job (?:closed|expired)|access denied|sign in|log in|login required|accept (?:all )?cookies|enable cookies|404\b|forbidden|error\b",re.I)
    suspect = bool(warning.search(info["heading"]+" "+info["title"]) or
                   (not info["body"] and warning.search(info["fallback"][:800])))
    city,_,state = info["location"].split("|")[0].strip().rpartition(",")
    fields = dict(job_title=info["title"],city=city.strip() or state.strip(),
                  state=state.strip() if city else "",industry=info["industry"].strip(),career_area=info["area"].strip())
    parts = (info["title"],info["details"],info["body"] or info["fallback"])
    if suspect:
        fields = {}
        parts = ("Possible unavailable page","Not used for matching",info["fallback"])
    if not any(parts):
        raise ValueError("No readable HTML")
    return fields,parts,suspect,info["missing"],clean_url(info["canonical"]) or clean_url(info["social"])


class ReadingCopy:
    # scraper.snapshot normally prints a PDF. Here we only borrow its escaped,
    # script-free HTML layout. The real uploaded PDF must stay byte for byte.
    def set_content(self,document):
        self.document = document

    def pdf(self,**options):
        # This empty temporary print is discarded, never used as evidence.
        return b""


def reading(key,url,day,parts,missing):
    # Let the existing cleaner work in a scratch folder, not the real archive.
    # If a partial page lacks its ID, use the index for the layout check only.
    printer = ReadingCopy()
    original = scraper.ROOT
    title,details,body = parts
    suffix = "" if re.search(r"\b"+key+r"\b",details) else "\nIndex ID: "+key
    try:
        with tempfile.TemporaryDirectory() as folder:
            scraper.ROOT = Path(folder)
            for kind in ("html","pdf"):
                (scraper.ROOT/"archive"/kind).mkdir(parents=True)
            scraper.snapshot(printer,dict(job_id=key,posting_url=url,snapshots=[]),
                             (title,details+suffix,body),day)
    finally:
        scraper.ROOT = original
    # A visible note replaces absent images and styles, not a broken image.
    note = "<p>Legacy import. Original images and site styling were not supplied. Text-only reading copy.</p>" if missing else "<p>Legacy import. Offline reading copy.</p>"
    return printer.document.replace("</article>","</article>"+note).encode()


def copies(key,day,html,pdf):
    # Keep dated names, with a number if that day already has different bytes.
    # Reuse identical files left by an interrupted run rather than duplicating.
    n = 1
    while True:
        stem = key+"_"+day+("_"+str(n) if n>1 else "")
        paths = [Path("archive")/ext/(stem+"."+ext) for ext in ("html","pdf")]
        if all(not p.exists() or p.read_bytes()==data for p,data in zip(paths,(html,pdf))):
            break
        n += 1
    for p,data in zip(paths,(html,pdf)):
        if data:
            write_once(p,data)
    return str(paths[0].as_posix()) if html else "",str(paths[1].as_posix()) if pdf else ""


def items(index,files):
    # Use the JSON ID even if the address disagrees. Group orphan files by
    # filename; each pair without an entry is still one historical capture.
    grouped = defaultdict(list)
    for number,(url,item) in enumerate(index,1):
        key = str(item.get("jobId","")).strip()
        grouped[key].append((number,clean_url(item.get("url")) or clean_url(url),item))
    for key in sorted(set(grouped)|set(files)):
        entries = sorted(grouped[key],key=lambda e:str(e[2].get("capturedAt","")))
        versions = files[key]
        for versions_for_type in versions.values():
            versions_for_type.sort(key=lambda f:f.date_time)
        for i in range(max(len(entries),len(versions["html"]),len(versions["pdf"]))):
            number,url,item = entries[i] if i<len(entries) else (None,"",{})
            files_for_item = {}
            for ext,arr in versions.items():
                if i<len(arr):
                    files_for_item[ext]=arr[i]
                elif len(arr)==1 and number:
                    files_for_item[ext]=arr[0]
            yield key,number,url,item,files_for_item


def process(page,records,key,number,url,item,files,log):
    # Record every decision. Do not copy unrelated metadata into the register.
    if not re.fullmatch("[0-9]+",key):
        raise ValueError("Missing or invalid numeric ID")
    flags = log["notes"]
    try:
        # UTC is a shared clock. New York's calendar can still say yesterday.
        stamp = datetime.fromisoformat(item["capturedAt"].replace("Z","+00:00"))
        day = stamp.astimezone(ZoneInfo("America/New_York")).date().isoformat()
        source = "capturedAt"
    except (KeyError,TypeError,AttributeError,ValueError,OverflowError):
        if not files:
            raise ValueError("No capture date or file time")
        # ZIP modification times have no time zone. Keep their calendar date.
        day = datetime(*min(f.date_time for f in files.values())).date().isoformat()
        source = "file modified time"
        flags.append(source)
    log.update(date=day)
    fields,parts,suspect,missing = {},None,False,0
    pdf = None
    for ext in ("html","pdf"):
        if ext not in files:
            flags.append("missing "+ext)
            continue
        data = (RAW/files[ext].filename).read_bytes()
        log[ext+"_sha256"] = digest(data)
        if ext=="pdf":
            if not data.startswith(b"%PDF") or len(data)<=4:
                flags.append("invalid pdf")
            else:
                pdf = data
        else:
            try:
                fields,parts,suspect,missing,canonical = inspect_page(page,data)
                url = url or canonical
            except Exception as exc:
                flags.append("invalid html: "+type(exc).__name__)
    if files and not parts and not pdf and not number:
        raise ValueError("No usable file or index")
    guesses,other = slug(url)
    if other and other!=key:
        flags.append("URL ID differs")
    if suspect:
        flags.append("possible error page")
    if missing:
        log["omitted_assets"]=missing
    # Mark each field separately. A blank value means neither source supplied it.
    sources = {"first_seen":source,"last_seen":source}
    values = {}
    for name in ("job_title","city","state","industry","career_area"):
        values[name]=fields.get(name) or guesses.get(name,"")
        sources[name]="html" if fields.get(name) else "url slug" if values[name] else ""
    if all(fields.get(k) and guesses.get(k) for k in ("city","state")):
        plain = lambda s: re.sub(r"[^a-z0-9]","",s.lower())
        log["location_agrees"]=all(plain(fields[k])==plain(guesses[k]) for k in ("city","state"))
        if not log["location_agrees"]:
            log["locations"]=[fields["city"]+", "+fields["state"],guesses["city"]+", "+guesses["state"]]
    log["field_sources"]=sources
    # Use exactly the scraper's title + sidebar + description whitespace rule.
    # A PDF-only capture gets a byte fingerprint rather than fictitious text.
    fingerprint = digest(" ".join("\n".join(parts).split()).encode()) if parts else digest(pdf) if pdf else ""
    log["hash"]=fingerprint
    new = key not in records
    if new:
        records[key]=dict(job_id=key,job_title=values["job_title"],posting_url=url,
            city=values["city"],state=values["state"],industry=values["industry"],career_area=values["career_area"],
            first_seen=day,last_seen=day,status="no longer listed",removed_on=DAY,
            html_path="",pdf_path="",snapshots=[],history=[],error="",origin=LEGACY,
            field_sources=sources,status_note="not re-checked against the live site during import",
            page_looks_like_error=suspect,live_seen=False,imported_on=DAY)
    row=records[key]
    # Keep all current fields on overlapping jobs. Record the old date before
    # extending the observation window. No change is evidence of a removal.
    if not new and day<row["first_seen"]:
        row["history"].append(dict(date=DAY,source=LEGACY,previous_first_seen=row["first_seen"],first_seen=day))
        row["first_seen"]=day
        log["earlier_first_seen"]=True
    duplicate = any(s["hash"]==fingerprint for s in row["snapshots"])
    if duplicate:
        flags.append("duplicate content")
    if fingerprint and not duplicate:
        html = reading(key,url,day,parts,missing) if parts else None
        hp,pp=copies(key,day,html,pdf)
        snap=dict(date=day,hash=fingerprint,html_path=hp,pdf_path=pp,source=LEGACY,
                  page_looks_like_error=suspect,field_sources=sources,posting_url=url,**values)
        if not parts:
            snap["hash_basis"]="PDF bytes"
        # Keep the latest snapshot last so the unmodified scraper compares
        # with the live version, not the oldest copy from this import.
        row["snapshots"].append(snap)
        row["snapshots"].sort(key=lambda s:(s["date"],s.get("source")!=LEGACY))
        if new:
            row.update(html_path=hp,pdf_path=pp)
        log.update(html_path=hp,pdf_path=pp)
    log["action"]="added" if new else "snapshot" if fingerprint and not duplicate else "skipped"
    if not fingerprint and not new:
        flags.append("no usable new copy")


def totals():
    # Freeze the comparison before the import so a later run cannot silently
    # substitute the "after" numbers for the starting point.
    folder=Path("data/crossref")
    if not all((folder/name).is_file() for name in ("matches.json","ice_list_summary.json")):
        return {}
    rows=[r for r in json.loads((folder/"matches.json").read_text(encoding="utf8")) if r["current"]]
    card=json.loads((folder/"ice_list_summary.json").read_text(encoding="utf8"))
    counts={"Jobs with a match":len({r["job_id"] for r in rows})}
    for t in range(1,5):
        counts["Tier "+str(t)+" pairs"]=sum(r["evidence_tier"]==t for r in rows)
    counts["ICE card sites"]=card["aramark_sites_count"]
    return counts


def report(log,verification,before,after):
    # Produce a first report on a blank project. Never replace a reviewed
    # report, or store the old verification labels on individual jobs.
    path=BASE/"IMPORT_REPORT.md"
    if path.exists():
        return
    entries=log["items"]
    indexed=[i for i in entries if i["entry"]]
    actions=Counter(i["action"] for i in indexed)
    def ids(test):
        return ", ".join(i["job_id"] or "unknown ID" for i in entries if test(i)) or "none"
    lines=["# Legacy import · "+log["date"],"",
           "Legacy means earlier. Import means add the saved postings without asking the live site.",
           "Dates use New York for captures. File times are used only if the capture time is absent.",
           "Missing online styling and images are replaced by a visible note. Raw copies stay local.","",
           f"Index: {len(indexed)} entries. HTML files: {log['html']}. PDF files: {log['pdf']}.",
           "Index entries with at least one matching file: "+str(sum('html_sha256' in i or 'pdf_sha256' in i for i in indexed)),
           f"New: {actions['added']}. Extra snapshots: {actions['snapshot']}. Skipped: {actions['skipped']}. Failures: {actions['failed']}.",
           "Original verification counts (not independently tested): "+str(dict(verification)),"",
           "## Items to check","",
           "- Missing files: "+ids(lambda i:any(n.startswith("missing ") for n in i["notes"])),
           "- Files without an index entry: "+ids(lambda i:not i["entry"]),
           "- Possible error pages: "+ids(lambda i:"possible error page" in i["notes"]),
           "- City or state read from the address: "+ids(lambda i:any(i.get("field_sources",{}).get(k)=="url slug" for k in ("city","state"))),
           "- Earlier first observation: "+ids(lambda i:i.get("earlier_first_seen")),
           "- Duplicate content: "+ids(lambda i:"duplicate content" in i["notes"]),
           "- Missing visual assets: "+str(sum(bool(i.get("omitted_assets")) for i in entries))+" pages."]
    for item in entries:
        if item["notes"] or item.get("reason"):
            lines.append("- "+item["job_id"]+": "+", ".join(item["notes"]+[item.get("reason",item["action"])]))
    lines.extend(log["problems"])
    lines.extend(["","## Comparison","","| Measure | Before | After |","|---|---:|---:|"])
    for name in dict.fromkeys([*before,*after]):
        lines.append(f"| {name} | {before.get(name,'not available')} | {after.get(name,'not rebuilt')} |")
    lines.append("\nA place match is a lead, not proof of a contract or of who received meals.")
    write_once(path,("\n".join(lines)+"\n").encode())


def run(path,compare=False):
    # Idempotent means repeating the import has no extra effect. A completed
    # ledger also lets a public checkout verify the import without private data.
    if LOG.exists():
        prior=json.loads(LOG.read_text(encoding="utf8"))
        if path.exists() and digest(path.read_bytes())!=prior["bundle_sha256"]:
            raise SystemExit("Different bundle: keep this ledger and review a separate import.")
        rows={j["job_id"]:j for j in json.loads(MASTER.read_text(encoding="utf8"))}
        for item in prior["items"]:
            if item["action"]=="failed":
                continue
            row=rows[item["job_id"]]
            if item["hash"] and not any(s["hash"]==item["hash"] for s in row["snapshots"]):
                raise SystemExit("Restore missing snapshot for "+item["job_id"])
            for key in ("html_path","pdf_path"):
                if item.get(key) and not Path(item[key]).is_file():
                    raise SystemExit("Restore "+item[key])
        print("Already imported. Verified job IDs and hashes. 0 changes.")
        return
    if not path.is_file():
        raise SystemExit("Put legacy.zip in data/legacy/raw or pass its filename.")
    RAW.mkdir(parents=True,exist_ok=True)
    if path.resolve()!=(RAW/"legacy.zip").resolve():
        write_once(RAW/"legacy.zip",path.read_bytes())
    # A log is a list of actions. Count the old verification field for the
    # report only: it never influences a job, a match or a decision.
    rows=json.loads(MASTER.read_text(encoding="utf8") or "[]") if MASTER.exists() else []
    records={j["job_id"]:j for j in rows}
    if len(rows)!=len(records):
        raise SystemExit("Duplicate job IDs in existing register")
    for j in rows:
        j.setdefault("origin",LIVE)
    with zipfile.ZipFile(path) as bundle:
        index,files,problems=unpack(bundle)
    inventory()
    verification=Counter(str(v.get("verifyStatus","missing")) for _,v in index)
    print("Verification for report:",verification)
    before=totals()
    log=dict(date=DAY,bundle_sha256=digest(path.read_bytes()),entries=len(index),
        html=sum(len(v["html"]) for v in files.values()),pdf=sum(len(v["pdf"]) for v in files.values()),
        problems=problems,items=[])
    # Chromium has no network and page scripts are disabled. The parser runs
    # our fixed instructions only; the uploaded text is never executable code.
    with sync_playwright() as engine:
        browser=engine.chromium.launch()
        page=browser.new_page(java_script_enabled=False,offline=True,service_workers="block")
        page.route("**/*",lambda route:route.abort())
        page.set_content("""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><body></body>""")
        for key,number,url,item,selected in items(index,files):
            entry=dict(job_id=key if re.fullmatch("[0-9]+",key) else "",entry=number,notes=[])
            log["items"].append(entry)
            try:
                process(page,records,key,number,url,item,selected,entry)
            except (ValueError,OSError,UnicodeError) as exc:
                entry.update(action="failed",reason=str(exc))
        browser.close()
    # The original scraper derives its CSV headings from the first record.
    # Put a complete imported row first without changing any live field.
    records=dict(sorted(records.items(),key=lambda pair:pair[1]["origin"]!=LEGACY))
    print(Counter(e["action"] for e in log["items"]),len(records),"total jobs")
    save(records)
    write_once(LOG,encode(log))
    # A fresh local build can request the comparison immediately. The weekly
    # workflow instead checks it in a separate, isolated folder.
    if compare:
        import crossref
        crossref.main()
    report(log,verification,before,totals() if compare else {})


if __name__=="__main__":
    # Specify another bundle location only when setting up a fresh copy.
    parser=argparse.ArgumentParser()
    parser.add_argument("bundle",nargs="?",type=Path,default=RAW/"legacy.zip")
    parser.add_argument("--compare",action="store_true",help="Rebuild an existing comparison on first import")
    options=parser.parse_args()
    run(options.bundle,options.compare)
