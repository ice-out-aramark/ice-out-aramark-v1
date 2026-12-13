"""Read names from the job itself, independently of ICE and location guesses.

From the project folder run python posting_names.py to update both downloads.
It prints the number of jobs with a name. Repeating it uses the same saved
copies and leaves unchanged files alone. No job website is contacted.
"""
import html
import json
import re
from functools import lru_cache
from pathlib import Path


# These words identify kinds of correctional sites. A county, sheriff,
# food-service department or city by itself is not a detention center.
SITE = re.compile(
    r"\b(?:jail|prison|penitentiary|reformatory|detention|justice (?:complex|center|ctr|facility)|"
    r"cor{2,3}ectional|corrections (?:center|centre|ctr|facility|institution)|"
    r"special needs facility|maximum security institution|alternative sentencing facility|"
    r"reception and diagnostic center|Marion Multi County Corrections|"
    r"correction (?:center|facility|reception)|industrial complex|work (?:release|center)|"
    r"training center|youth (?:center|intervention)|juvenile (?:ctr|center|facility)|"
    r"reintegration center|rehabilitation center|reception center|forestry camp|"
    r"adjustment center|diagnostic and cc|transition(?:al)? (?:center|facility)|"
    r"house of corrections|treatment center|re-entry|re entry|CI|WC|CRC|JRDC|ORCC|"
    r"RCCC|CBCF|CCC|SFRC|CFRC|NWFRC|ASPC|ALDOC|OKDOC)\b",re.I)


def clean(value):
    # Keep the original spelling, including abbreviations. Drop attached
    # shift labels, numeric unit codes and role words after the site.
    value=re.sub(r"\s+"," ",value).strip(" ,;.")
    value=re.sub(r"^Overnight Shift \([^)]*\)\s*","",value,flags=re.I)
    value=re.sub(r"\s*(?:-\s*)?\(\s*\d+[\d /]*\)$","",value)
    value=re.sub(r"\s+-\s+(?:PA|Ohio DRC)$| \(OH DRC\)$","",value)
    value=re.sub(r"(?<=Jail) (?:Commissary|Food(?: MS)?)$|(?<=Northwest Ohio) Commissary$","",value)
    value=re.sub(r"^(?:USG - USCS - |USCS - )(?=MESA VERDE$)","",value,flags=re.I)
    # A handful of distinctive short labels are printed without a suffix.
    # Do not expand them into official names the posting never used.
    if re.fullmatch(r"Mesa Verde|Alameda County[- ]Santa Rita|Multnomah/ ?Inverness|"
                    r"(?:Apalachee|Gulf|Quincy) - (?:Annex|East Unit)|"
                    r"WV Mount Olive DOC|South Correctional Entity|Metro - GA DOC|Franklin Medical Center",value,re.I):
        return value
    if not SITE.search(value) or len(value.split())>14:
        return ""
    if re.fullmatch(r"(?:a |the |Aramark )?(?:county jail|jail|prison|detention center|correctional (?:facility|facilities|services)|Arizona State Prison Complex)",value,re.I):
        return ""
    return value


def title_name(title):
    # A hyphen usually separates the role and the worksite. Split once:
    # internal hyphens in labels such as ASPC - Eyman are meaningful.
    parts=re.split(r"\s+[-–]\s*|(?<=Worker)-|(?<=Manager)-|(?<=Cook)-",title,maxsplit=1)
    if len(parts)==2:
        return clean(parts[1])
    # Also accept plain sentences without a separating dash.
    hit=re.search(r"\s+(?:at|for) (?:the )?(.+)$",title,re.I)
    return clean(hit[1]) if hit else ""


@lru_cache(maxsize=4096)
def saved_names(path):
    # A cache remembers answers during weekly progress saves. Each saved
    # copy has a unique path; the collector never overwrites that file.
    raw=Path(path).read_text(encoding="utf8")
    def section(tag):
        # Read only the heading and article, never the web address, style
        # instructions or links at the bottom of the page.
        match=re.search(fr"<{tag}\b[^>]*>(.*?)</{tag}>",raw,re.I|re.S)
        return html.unescape(re.sub("<[^>]+>"," ",match[1])) if match else ""
    title=title_name(section("h1").strip())
    article=section("article")
    names=[]
    # The line break matters. An empty label is sometimes followed by
    # pay and benefits, not a facility name.
    for match in re.finditer(r"(?im)^[ \t]*(?:(?:Facility|Job|Work) )?Location:[ \t]*([^\n\r]+)",article):
        name=clean(match[1])
        if name:
            names.append(name)
    # Read the name between the job role and the first describing verb.
    # This catches generic titles such as Kitchen Supervisor.
    text=" ".join(article.split())
    for match in re.finditer(
        r"\b(?:worker|lead|manager|supervisor|cook|director|owner|driver|position|role) "
        r"(?:is (?:based |located )?)?(?:at|for) (?:the )?(.{3,100}?)"
        r"(?=, you\b| (?:oversees|supervises|is |will |manages|works|assists|performs|provides)\b)",text,re.I):
        name=clean(match[1])
        if name:
            names.append(name)
    # A worksite sentence can stand alone or give two alternatives with
    # street addresses in parentheses. Only keep names present in the text.
    for match in re.finditer(
        r"(?:\bat:?\s+(?:either )?|\bor\s+the\s+)(?:the )?"
        r"((?:[A-Z][\w’'.-]* ){1,7}(?:Jail|Prison|Penitentiary|Reformatory|"
        r"Correctional (?:Center|Institution|Facility|Complex)|Detention (?:Center|Facility)|"
        r"Alternative Sentencing Facility))(?= |[.,;]|$)",text):
        name=clean(match[1])
        if name and not any(name in longer for longer in names):
            names.append(name)
    return title,tuple(dict.fromkeys(names))


def identify(job):
    # Store the evidence separately from the immutable snapshots. A
    # changed title must not silently relabel all older copies of a job.
    results=[]
    def record(name,source,path):
        if name:
            results.append(dict(name=name,source=source,html_path=path))
    for snap in job["snapshots"]:
        path=snap.get("html_path","")
        if not path or snap.get("page_looks_like_error"):
            continue
        title,names=saved_names(path)
        record(title,"Title",path)
        for name in names:
            record(name,"Posting",path)
    # A recorded title is still readable when there is no original file.
    # Never convert a researcher identification or a nearby site into text.
    title=title_name(job["job_title"])
    # Differences in spacing around slashes do not identify new sites.
    def key(name):
        return re.sub(r"[^a-z0-9]","",name.lower())
    if title and not any(key(r["name"])==key(title) and r["source"]=="Title" for r in results):
        record(title,"Recorded title" if job["snapshots"] else "Title · no archived copy","")
    # Prefer the full description over short title codes. Preserve both
    # original phrases in the viewer. Keep distinct alternatives together.
    display={}
    for r in results:
        name=r["name"]
        # Separate versions can give a short heading and spell the site
        # out in the body. Don't present two spellings as two institutions.
        if r["source"]=="Title":
            body=[item["name"] for item in results if item["source"]=="Posting"]
            if body and not any(key(b) in key(name) and len(key(b))<len(key(name)) for b in body):
                continue
        display.setdefault(key(name),name)
    job["detention_center"]="; ".join(n for k,n in display.items()
                                      if not any(k!=other and other.startswith(k) for other in display))
    job["detention_center_source"]=" + ".join(dict.fromkeys(r["source"] for r in results))
    job["detention_center_evidence"]=results


if __name__=="__main__":
    # Use the same writer as weekly collection so CSV and JSON always agree.
    from import_legacy import MASTER,save
    jobs=json.loads(MASTER.read_text(encoding="utf8"))
    records={j["job_id"]:j for j in jobs}
    if len(records)!=len(jobs):
        raise ValueError("Duplicate job numbers. No records written.")
    save(records)
    print(sum(bool(j["detention_center"]) for j in jobs),"of",len(jobs),"jobs name a facility.")
