// A short helper finds a control by the unique name (id) in index.html.
const byId = id => document.getElementById(id);
const columns = {
  job_id:"Job ID", job_title:"Title", detention_center:"Detention center", origin:"Origin", city:"City", state:"State",
  industry:"Industry", career_area:"Career area", status:"Status",
  archive_status:"Archive", last_observed_listed:"Last observed listed",
  first_seen:"First seen", last_seen:"Last seen", removed_on:"Removed on"
};
let jobs = [], sortKey = "job_title", direction = 1, current, format = "html";

// Use textContent, not HTML, so a title can never insert code into the page.
function make(tag, text, parent, cls = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = cls;
  parent.append(node);
  return node;
}

// Each heading contains a button so Enter and Space work as well as a click.
function headings() {
  byId("head").replaceChildren();
  for (const [key,name] of Object.entries(columns)) {
    const th = make("th","",byId("head"));
    th.scope = "col";
    const button = make("button",name,th);
    if (key === sortKey) {
      th.setAttribute("aria-sort",direction === 1 ? "ascending" : "descending");
      button.textContent += direction === 1 ? " ↑" : " ↓";
    } else button.textContent += " ↕";
    button.onclick = () => {
      direction = key === sortKey ? -direction : 1;
      sortKey = key;
      draw();
      byId("head").querySelector("[aria-sort] button").focus();
    };
  }
  make("th","Links",byId("head")).scope = "col";
}

// Filter a copy of the register. Sorting the view cannot change the saved files.
function draw() {
  headings();
  const query = byId("query").value.toLowerCase().trim();
  // One posting can supply both a title and a description. Either filter
  // should find it, but the job must still appear only once.
  const named=byId("named").value;
  const visible = jobs.filter(j =>
    (!named || (named==="yes" ? !!j.detention_center : named==="no" ? !j.detention_center :
      j.detention_center_evidence.some(e=>e.source.toLowerCase().includes(named)))) &&
    (!byId("state").value || j.state === byId("state").value) &&
    (!byId("origin").value || j.origin === byId("origin").value) &&
    (!byId("archive").value || j.archive_status === byId("archive").value) &&
    (!byId("status").value || j.status === byId("status").value) &&
    [...Object.keys(columns).map(k=>j[k]),...j.detention_center_evidence.map(e=>e.name),j.researcher_facility_name,j.legacy_how_known].join(" ").toLowerCase().includes(query));
  // Keep unnamed jobs after the names when sorting in either direction.
  visible.sort((a,b)=>sortKey==="detention_center" && (!a[sortKey] || !b[sortKey]) ?
    Number(!a[sortKey])-Number(!b[sortKey]) : direction * a[sortKey].localeCompare(b[sortKey],"en",{numeric:true}));
  // Count each job once, even when it has both live and imported copies.
  // Count from the same choices readers see, including zero-count formats.
  const counts=(id,key)=>Array.from(byId(id).options).slice(1).map(option=>
    jobs.filter(j=>j[key]===option.value).length+" "+option.value).join(", ");
  byId("count").textContent = visible.length + " of " + jobs.length + " jobs (" +
    counts("origin","origin")+") · Archive totals: "+counts("archive","archive_status");
  byId("rows").replaceChildren();
  for (const job of visible) {
    const tr = make("tr","",byId("rows"));
    for (const key of Object.keys(columns)) {
      const td = make("td","",tr);
      if (key === "job_title") {
        make("button",job[key] || "Job "+job.job_id,td,"job").onclick = () => view(job);
      } else if (key==="detention_center") {
        // Use a text label, not a color, to distinguish unarchived titles.
        td.className="facilityName";
        if (job[key]) {
          make("strong",job[key],td);
          make("small",job.detention_center_source,td);
        }
      } else if (key==="origin") {
        make("span",job.origin,td,"chip");
        if (job.live_seen) td.append(" Also seen live");
      } else if (["industry","career_area","archive_status"].includes(key) && job[key]) {
        make("span",job[key],td,"chip");
      } else {
        td.textContent = job[key] || "–";
        if (key==="status" && job.origin==="researcher list") make("div",job.status_note,td);
        if (job[key] === "no longer listed") td.className = "flag";
      }
    }
    // Only offer real archive links; a failed capture is not a missing job.
    const links = make("td","",tr);
    const original=job.origin!=="live scrape"?"original link (may be offline)":"Original";
    for (const [name,path] of [["HTML",job.html_path],["PDF",job.pdf_path],[original,job.posting_url]]) {
      if (!path) continue;
      const a = make("a",name,links);
      a.href = path;
      a.target = "_blank";
      a.rel = "noopener";
      links.append(" ");
    }
    if (job.error) links.append(job.error);
  }
}

// A saved page can use a fuller name than the heading. Keep the exact
// words from each source separate and never substitute the researcher's guess.
function workplace(job,path) {
  const box=byId("workplace");
  box.replaceChildren();
  for (const e of job.detention_center_evidence) {
    if (e.html_path!==path && e.source!=="Recorded title") continue;
    const line=make("div","",box);
    make("strong","Detention center ("+e.source+"): ",line);
    line.append(e.name);
  }
  if (!box.childElementCount) box.textContent="No detention center name identified in this version.";
}

// Offer the newest version first. Index numbers distinguish same-day revisions.
function view(job) {
  current = job;
  format = "html";
  byId("title").textContent = job.job_title || "Job "+job.job_id;
  byId("version").replaceChildren();
  // Keep researcher statements separate from the original page text.
  // Replace the previous job's details before opening the dialog again.
  const info=byId("provenance");
  info.replaceChildren();
  if (job.listing_observations) {
    make("h3","From the researcher's list",info);
    make("p","Facility: "+job.researcher_facility_name+" · Type: "+job.researcher_facility_type+
      " · How known: "+(job.legacy_how_known||"not supplied"),info);
    make("p","Source: "+job.legacy_source+" · 287(g) note: "+job.researcher_287g_note+
      " · Researcher's ICE flag: "+job.researcher_ice_listed+" (not an official tag)",info);
    if (job.legacy_comment) make("p",job.legacy_comment,info);
    for (const o of job.listing_observations) make("div",o.date+" · "+o.observation+" · "+o.source,info);
  }
  // With no file, hide every file control, including the document frame.
  const absent=!job.snapshots.length;
  byId("copyControls").hidden=byId("frame").hidden=absent;
  if (absent) {
    workplace(job,"");
    byId("missingCopy").textContent="No archived copy. The original page may no longer be online.";
    if (job.posting_url) make("a","Original link (may be offline)",info).href=job.posting_url;
    byId("viewer").showModal();
    return;
  }
  // Sort a copy of the indexes so the selected value still addresses the original.
  job.snapshots.map((s,i)=>i).sort((a,b)=>job.snapshots[b].date.localeCompare(job.snapshots[a].date)||b-a)
    .forEach(i=>{
      const s=job.snapshots[i];
      byId("version").add(new Option(s.date+" · "+(s.source||"live scrape")+" · #"+(i+1),i));
    });
  byId("version").selectedIndex = 0;
  show();
  byId("viewer").showModal();
}

// Keep the new-tab link and download matched to the selected date.
function show() {
  const snap = current.snapshots[byId("version").value];
  workplace(current,snap.html_path||"");
  // A single-format capture can still be read. Do not offer a dead control.
  if (!snap[format+"_path"]) format=snap.html_path?"html":"pdf";
  byId("html").hidden=!snap.html_path;
  byId("pdf").hidden=byId("download").hidden=!snap.pdf_path;
  byId("missingCopy").textContent=(!snap.html_path?"HTML: no archived copy. ":"")+
    (!snap.pdf_path?"PDF: no archived copy. ":"")+(snap.page_looks_like_error?"Possible error page.":"");
  const path = snap[format + "_path"];
  byId("frame").src = byId("open").href = path;
  byId("download").href = snap.pdf_path;
  for (const type of ["html","pdf"]) byId(type).setAttribute("aria-pressed",type === format);
}
byId("version").onchange = show;
for (const type of ["html","pdf"]) byId(type).onclick = () => {format = type; show();};
byId("close").onclick = () => byId("viewer").close();
byId("viewer").onclose = () => byId("frame").removeAttribute("src");
for (const id of ["query","state","status","origin","archive","named"]) byId(id).oninput = draw;
byId("reset").onclick = () => {
  for (const id of ["query","state","status","origin","archive","named"]) byId(id).value = "";
  draw();
};

// Fetch asks the web server for JSON. Relative paths also work in a repository subfolder.
async function start() {
  const response = await fetch("data/jobs.json",{cache:"no-store"});
  if (!response.ok) throw Error("Missing register");
  jobs = await response.json();
  // Older copies of the register predate the origin field.
  // An older download may not yet carry the two summary fields.
  jobs.forEach(j=>{
    // An older local download can still display jobs without these columns.
    j.detention_center ||= "";
    j.detention_center_evidence ||= [];
    j.origin ||= "live scrape";
    j.last_observed_listed ||= j.last_seen||"";
    j.archive_status ||= j.html_path?(j.pdf_path?"HTML + PDF":"HTML only"):(j.pdf_path?"PDF only":"no archived copy");
  });
  const states = new Set(jobs.map(j=>j.state).filter(Boolean));
  for (const state of [...states].sort()) byId("state").add(new Option(state,state));
  byId("date").textContent = "Last updated: " + (jobs.flatMap(j=>[j.last_seen,j.removed_on,j.imported_on,
    ...j.history.map(h=>h.date)]).filter(Boolean).sort().pop() || "Not collected yet");
  draw();
}
start().catch(()=>byId("date").textContent = "Register unavailable. Run the scraper and open the site through a web server.");
