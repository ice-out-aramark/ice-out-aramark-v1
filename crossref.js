// A cross-reference connects two lists. Keep each posting's own evidence beside it.
"use strict";
const el = id => document.getElementById(id);
const labels = ["","Documented","Posting names facility","Same place","Nearby"];
const folder = "data/crossref/";
const fields = ["state","tier","source","model","status","review"];
let pairs = [], summary = [], card, gaps, view = "mainView", ready = false;
let map, group, pins = new Map();
const sorts = {sites:[0,1], pairs:[0,1]};

// Build real elements, not executable HTML made from outside text.
function add(parent, tag, text="", cls="") {
  const item = document.createElement(tag);
  item.textContent = text;
  item.className = cls;
  parent.append(item);
  return item;
}
// A relative link works under a project name as well as on a local computer.
function link(parent, label, url, cls="") {
  const a = add(parent,"a",label,cls);
  a.href = url;
  return a;
}
// Buttons do work on this page. Links lead to another record.
function button(parent, text, action, cls="") {
  const b = add(parent,"button",text,cls);
  b.onclick = action;
  return b;
}
// Load errors must be different from a successful search with zero results.
async function load(name) {
  const response = await fetch(folder+name+".json");
  if (!response.ok) throw Error(name);
  return response.json();
}
// Label chips with text and a number so color is never the only clue.
function chip(box, t, url) {
  return link(box,t+" · "+labels[t],url,"chip t"+t);
}
// The job's origin and the selected copy can differ. Mark both cases so
// readers can identify older evidence even on a currently listed job.
function legacy(r) {
  return r.job_origin==="legacy import" || r.snapshot_source==="legacy import";
}
function jobLink(box,r,title) {
  // Prefer a local copy. Do not send a reader to a dead posting by surprise.
  const path=r.html_path||r.pdf_path;
  if (path) link(box,title,path);
  else {
    add(box,"span",title+" · no archived copy ");
    if (r.posting_url) link(box,"original link (may be offline)",r.posting_url);
  }
  if (legacy(r)) add(box,"span","legacy import","chip");
  if (r.job_origin==="researcher list") add(box,"span","researcher list","chip");
}
// A basis explains what supports the tier. Location alone remains location
// evidence even when a posting exists. Never call a spreadsheet a capture.
function basis(box,r) {
  const label=r.evidence_basis==="researcher note"?"researcher note, no archived copy":
    r.evidence_basis==="archived posting text"?"archived posting":"location only";
  add(box,"span",label,"chip basis");
  if (r.researcher_note) add(box,"div","Researcher's note: "+r.researcher_note+
    (r.researcher_facility_name?" "+r.researcher_facility_name:""));
}
function dateLabel(r) {
  return r.snapshot_date?"Captured "+r.snapshot_date:
    r.observation_date?"No archived copy · checked "+r.observation_date:"No archived copy";
}
// The download and the full table use exactly the same sites.
// Quote cells so a comma in an operator's name stays inside one column.
function exportCard() {
  const fields = Object.keys(card.sites[0]||{name:0,operator_name:0,city:0,state:0,evidence_label:0,posting_count:0});
  const records = card.sites.map(site => fields.map(k=>Array.isArray(site[k])?JSON.stringify(site[k]):site[k]));
  const quote = v => '"'+String(v??"").replaceAll('"','""')+'"';
  const csv = [fields,...records].map(row=>row.map(quote).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  const a = link(document.body,"Save CSV",url);
  a.download = "ice-list-sites.csv";
  a.click();
  a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
// Move focus as well as scrolling, so keyboard readers reach the filtered rows.
function choose(field,value) {
  if (!ready) {
    el("notice").textContent="Tables are not ready. Wait for the data or reload.";
    return;
  }
  reset();
  el("source").value="ICE list";
  el(field).value=String(value);
  // A tier on the card means the site's strongest tier, not any weaker pair.
  if (field==="tier") el("tier").dataset.best="yes";
  draw();
  el("results").focus();
  el("notice").textContent="ICE list · "+(field==="tier"?labels[value]:value)+". "+el("count").textContent;
}
// Each card link restores the main view before finding its row.
function jump(id) {
  if (!ready) return;
  reset();
  draw();
  selectRow(id,true);
}
// Use the generated summary, not a second browser estimate of the headline.
function showCard(data) {
  card=data;
  const box=el("card");
  box.replaceChildren();
  const lead=add(box,"div","","headline");
  add(lead,"span",data.aramark_sites_count,"big");
  add(lead,"span","of "+data.total_ice_listed_facilities+" ICE-listed facilities have posting leads ("+data.share+"%).");
  // Name the geographic subset before readers interpret the total.
  add(box,"p",data.counts_by_tier["3"]+" sites have location evidence only. A shared city or county does not establish the workplace.");
  // Only qualifying pairs count here, not nearby evidence for the same site.
  add(box,"p","Includes "+data.legacy_only_count+(data.legacy_only_count===1?" site":" sites")+" linked only through archived (legacy) postings.");
  // Count once per site, excluding nearby jobs from this test.
  add(box,"p",data.no_copy_count+" of these sites rest only on researcher notes or location, with no archived copy of the posting.");
  add(box,"p",data.caveat+" Only tiers 1 to 3 count here, including archived postings. Nearby jobs and 287(g)-only facilities are excluded.");
  const levels=add(box,"div","","line");
  for (const t of [1,2,3]) {
    button(levels,labels[t]+": "+data.counts_by_tier[t],()=>choose("tier",t),"chip t"+t);
  }
  add(levels,"span",data.needs_review_count+" best links need review","flag");
  // Site and state shortcuts use the same filters as the tables.
  const states=add(box,"div","","line");
  add(states,"b","States");
  for (const s of data.states) button(states,s+" ("+data.counts_by_state[s]+")",()=>choose("state",s),"state");
  const wrap=add(box,"div","","scroll");
  wrap.tabIndex=0;
  wrap.setAttribute("role","region");
  wrap.setAttribute("aria-label","ICE-listed sites with posting leads");
  const table=add(wrap,"table");
  const header=table.createTHead().insertRow();
  for (const name of ["Site","Operator","City","State","Best evidence","Postings"]) add(header,"th",name).scope="col";
  const body=table.createTBody();
  body.id="shortlist";
  // Show the entire list so readers can scan or print every qualifying site.
  for (const s of data.sites) {
    const tr=body.insertRow();
    const a=link(tr.insertCell(),s.name,"#site-"+s.facility_id);
    if (s.no_copy) add(a.parentElement,"span","no archived copy","chip");
    if (s.legacy_only) {
      add(a.parentElement,"span","legacy import only","chip");
    }
    // Warnings apply to every source, not just the earlier archive.
    if (s.needs_review) add(a.parentElement,"p","Needs review: "+s.review_reasons.join("; "),"flag");
    a.onclick=e=>{e.preventDefault();jump(s.facility_id);};
    for (const v of [s.operator_name,s.city,s.state]) tr.insertCell().textContent=v||"Not verified";
    const best=tr.insertCell();
    chip(best,s.best_tier,s.evidence_url);
    basis(best,s);
    add(best,"div",dateLabel(s));
    tr.insertCell().textContent=s.posting_count;
  }
  const actions=add(box,"div","","line");
  button(actions,"Download this list (CSV)",exportCard);
  add(actions,"small","All "+data.sites.length+" sites shown.");
  add(box,"p","ICE list updated "+data.ice_updated+" · ICE retrieved "+data.ice_retrieved+
    " · Jobs retrieved "+data.jobs_retrieved+" · Page updated "+data.last_updated);
}
// Explain both halves of each join, including local archive alternatives.
function evidence(box,r) {
  // Explain a withdrawn comparison before the old evidence can be
  // mistaken for an active lead. The archived posting remains available.
  if (r.exclusion_reason) add(box,"p","Excluded from current results. "+r.exclusion_reason,"flag");
  const p=add(box,"p");
  jobLink(p,r,r.job_title+" ("+r.job_id+")");
  p.append(" · "+dateLabel(r)+" · "+r.snapshot_source);
  p.append(" · "+r.job_status+" · ");
  if (r.html_path) link(p,"HTML",r.html_path);
  if (r.pdf_path) link(p," · PDF",r.pdf_path);
  const line=add(box,"p");
  basis(box,r);
  // A government page confirms the site's identity, not the job itself.
  if (r.alias_record) {
    const a=r.alias_record;
    const explanation=add(box,"p","Reviewed name: "+a.alias+". "+a.reason+" ");
    link(explanation,"Facility identity source ("+a.verified_on+")",a.source_url);
  }
  chip(line,r.evidence_tier,r.evidence_url);
  if (r.evidence_basis!=="researcher note") line.append(" "+r.reason+": "+r.posting_basis);
  // Only the highest tier can display a contract passage.
  if (r.evidence_tier===1) {
    const d=r.document;
    const cite=add(box,"p","“"+d.short_excerpt+"” ");
    link(cite,d.document_title,d.url);
    cite.append(" · "+d.publisher+" · "+d.date+" (historical evidence)");
  }
  const sources=add(box,"p");
  link(sources,"Facility source",r.facility_url);
  for (const a of r.agencies_287g) link(sources," · "+a.name+" ("+a.models.join(", ")+")",a.url);
  if (r.evidence_tier===4) link(sources," · Census place data","https://www.census.gov/geographies/reference-files/2025/geo/gazetter-file.html");
  if (r.needs_review) add(box,"p","Needs review: "+r.review_reasons.join("; "),"flag");
  if (r.reviewer_notes) add(box,"p",r.reviewer_notes);
  if (!r.current) add(box,"p","Earlier link only. Last matched "+r.last_seen);
  if (r.history.length || r.same_day_revisions?.length) {
    const log=add(box,"details");
    add(log,"summary","Earlier observations");
    add(log,"pre",JSON.stringify(r.history,null,2));
    // A correction can happen after the day's first observation.
    if (r.same_day_revisions?.length) {
      add(log,"p","Additional changes on the same day");
      add(log,"pre",JSON.stringify(r.same_day_revisions,null,2));
    }
  }
}
// Leaflet draws the map; clustering groups crowded points until readers zoom.
function initMap() {
  const key=el("key");
  for (let t=1;t<=4;t++) {
    add(key,"span",t,"pin t"+t);
    add(key,"span",labels[t]);
  }
  add(key,"b","Black outline: active ICE listing");
  if (!window.L || !L.markerClusterGroup) {
    el("map").hidden=true;
    el("mapnote").textContent="Map library unavailable. The tables and downloads still work.";
    return;
  }
  map=L.map("map",{scrollWheelZoom:false}).setView([38,-96],4);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{
    maxZoom:19, attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
  }).on("tileerror",()=>{el("mapnote").textContent="Some map tiles could not load. Try the tables instead.";}).addTo(map);
  group=L.markerClusterGroup({showCoverageOnHover:false}).addTo(map);
}
// Highlighting is shared by map clicks and card links.
function selectRow(id, focus) {
  document.querySelectorAll("#sites .selected").forEach(r=>r.classList.remove("selected"));
  const row=el("site-"+id);
  if (!row) return;
  row.classList.add("selected");
  if (focus) row.querySelector("button").focus({preventScroll:true});
  row.scrollIntoView({block:"center"});
}
// Zoom out of a cluster if needed. A missing point never becomes a guessed pin.
function locate(id) {
  const pin=pins.get(id);
  if (!pin) {
    el("notice").textContent="No available map point for this facility.";
    el("mapnote").textContent=el("notice").textContent;
    return;
  }
  el("map").scrollIntoView({block:"center"});
  map.setView(pin.getLatLng(),15,{animate:false});
  group.zoomToShowLayer(pin,()=>pin.openPopup());
}
// Use the strongest visible pair for each marker so it matches the row.
function markers(rows) {
  if (!map) return;
  group.clearLayers();
  pins.clear();
  for (const s of rows) {
    if (s.latitude==null || s.longitude==null) continue;
    const t=s.best_tier;
    const label=s.name+", "+labels[t];
    const icon=L.divIcon({className:"pin t"+t+(s.on_ice_list?" listed":""),html:String(t),iconSize:[28,28]});
    const pin=L.marker([s.latitude,s.longitude],{icon,title:label,alt:label});
    pin.on("add",()=>pin.getElement().setAttribute("aria-label",label));
    const popup=document.createElement("div");
    add(popup,"b",s.name);
    add(popup,"p",(s.operator_name||"Operator not verified")+" · "+s.posting_count+" posting(s)");
    // Show the date for the evidence link and label mixed groups too.
    if (s.rows.some(legacy)) add(popup,"span","legacy import","chip");
    basis(popup,s.rows[0]);
    add(popup,"p",dateLabel(s.rows[0]));
    if (s.rows[0].needs_review) add(popup,"p",s.rows[0].review_reasons.join("; "),"flag");
    link(popup,s.rows[0].html_path||s.rows[0].pdf_path?labels[t]+" · evidence":"original link (may be offline)",s.evidence_url);
    pin.bindPopup(popup).on("click",()=>selectRow(s.facility_id,false));
    pins.set(s.facility_id,pin);
  }
  group.addLayers([...pins.values()]);
  if (pins.size) map.fitBounds(group.getBounds(),{padding:[24,24],maxZoom:12,animate:false});
  el("mapnote").textContent=pins.size+" mapped · "+(rows.length-pins.size)+" without coordinates. Pins estimate addresses, not entrances.";
}
// A column pairs its visible heading with the value used for sorting.
const columns={
  sites:[["Facility","name"],["Operator","operator_name"],["City","city"],["State","state"],["Source","tags"],["Postings","posting_count"],["Best evidence","best_tier"],["Linked jobs","posting_count"]],
  pairs:[["Job","job_title"],["Job location","job_city"],["Facility","facility_name"],["State","facility_state"],["Source","facility_source_type"],["Tier","evidence_tier"],["Review","needs_review"],["Evidence and archives","evidence_text"]]
};
// Build header controls once so the keyboard does not lose focus after sorting.
function headings(id) {
  const row=el(id).tHead.insertRow();
  columns[id].forEach(([title],i)=>{
    const th=add(row,"th");
    th.scope="col";
    button(th,title,()=>{
      const [prev,order]=sort(id);
      sorts[id]=[i,prev===i?-order:1];
      draw();
    });
  });
}
function sort(id) { return sorts[id]; }
// Render text safely. Native disclosure controls open all linked job citations.
function table(id,rows) {
  const [index,order]=sorts[id];
  const key=columns[id][index][1];
  [...el(id).tHead.rows[0].cells].forEach((cell,i)=>{
    cell.removeAttribute("aria-sort");
    cell.firstChild.textContent=columns[id][i][0]+(i===index?(order===1?" ↑":" ↓"):"");
    if (i===index) cell.setAttribute("aria-sort",order===1?"ascending":"descending");
  });
  rows.sort((a,b)=>order*String(a[key]).localeCompare(String(b[key]),"en",{numeric:true}));
  const body=el(id).tBodies[0];
  body.replaceChildren();
  for (const r of rows) {
    const tr=body.insertRow();
    const fid=r.facility_id;
    tr.onclick=e=>{if(view!=="past" && !e.target.closest("button,a,details")) locate(fid);};
    const cell=text=>{const c=tr.insertCell(); c.textContent=text; return c;};
    const site=name=>view==="past"?cell(name):button(tr.insertCell(),name,()=>locate(fid),"job");
    if (id==="sites") {
      tr.id="site-"+fid;
      site(r.name);
      cell(r.operator_name||"Not verified");
      cell(r.city);
      cell(r.state);
      const tags=tr.insertCell();
      for (const tag of r.source_type) add(tags,"span",tag,"chip");
      if (r.status!=="listed") add(tags,"p",r.status,"flag");
      cell(r.posting_count);
      const strength=tr.insertCell();
      chip(strength,r.best_tier,r.evidence_url);
      basis(strength,r.rows[0]);
      add(strength,"div",dateLabel(r.rows[0]));
      if (r.rows.some(legacy)) add(strength,"span","legacy import","chip");
      if (r.rows.some(pair=>pair.needs_review)) add(strength,"p","Needs review","flag");
      const d=add(tr.insertCell(),"details");
      add(d,"summary","View "+r.posting_count+" posting(s)");
      for (const pair of r.rows) evidence(d,pair);
    } else {
      jobLink(tr.insertCell(),r,r.job_title||r.job_id);
      cell(r.job_city+", "+r.job_state);
      site(r.facility_name+" · "+r.facility_city);
      cell(r.facility_state);
      cell(r.facility_source_type+" · "+r.facility_status);
      chip(tr.insertCell(),r.evidence_tier,r.evidence_url);
      cell(!r.current?"Excluded":r.needs_review?"Needs review":"Not flagged");
      evidence(tr.insertCell(),r);
    }
  }
}
// Filter pairs first. Rebuild the facility counts and map from that exact set.
function draw() {
  const [state,tier,source,model,status,review]=fields.map(k=>el(k).value);
  const q=el("query").value.trim().toLowerCase();
  const bestOnly=el("tier").dataset.best==="yes";
  const bestIds=new Set(summary.filter(s=>s.best_tier===Number(tier)).map(s=>s.facility_id));
  const rows=pairs.filter(r=>
    (view==="past"?!r.current:r.current && (view==="near")===(r.evidence_tier===4)) &&
    (!state || state===r.facility_state) && (!tier || (+tier===r.evidence_tier && (!bestOnly||bestIds.has(r.facility_id)))) &&
    (!source || source===r.facility_source_type || (source==="ICE list" && r.on_ice_list) ||
      (source==="287(g) jail" && r.facility_source_type==="both")) &&
    !(source==="ICE list" && !r.on_ice_list) &&
    (!model||r.agencies_287g.some(a=>a.models.includes(model))) &&
    (!status||r.job_status===status) && (!review||r.needs_review===(review==="Yes")) &&
    (!q||[r.job_id,r.job_title,r.job_origin,r.snapshot_source,r.snapshot_date,r.job_city,r.job_state,r.facility_city,r.facility_operator,r.facility_name,
      r.evidence_text,r.exclusion_reason,r.alias_record?.alias,...r.agencies_287g.map(a=>a.name)].join(" ").toLowerCase().includes(q)));
  const grouped=new Map();
  for (const r of rows) {
    if (!grouped.has(r.facility_id)) grouped.set(r.facility_id,[]);
    grouped.get(r.facility_id).push(r);
  }
  const sites=[];
  for (const [fid,list] of grouped) {
    list.sort((a,b)=>a.evidence_tier-b.evidence_tier||Number(a.needs_review)-Number(b.needs_review));
    const r=list[0];
    const s=summary.find(item=>item.facility_id===fid);
    const tags=r.facility_source_type==="both"?["ICE list","287(g) jail"]:[r.facility_source_type];
    sites.push({...s,facility_id:fid,name:r.facility_name,operator_name:r.facility_operator,
      state:r.facility_state,city:r.facility_city,status:r.facility_status,on_ice_list:r.on_ice_list,
      source_type:tags,tags:tags.join(", "),posting_count:list.length,best_tier:r.evidence_tier,evidence_url:r.evidence_url,rows:list});
  }
  // Read the result naturally even when just one row survives the filters.
  el("count").textContent=sites.length+(sites.length===1?" facility":" facilities")+" · "+rows.length+
    (rows.length===1?" pair":" pairs")+" · Needs review: "+rows.filter(r=>r.needs_review).length+
    (bestOnly?" · Best tier only":"")+(rows.length?"":". Try clearing the filters.");
  table("sites",sites);
  table("pairs",rows);
  // Old place guesses are available for audit, not map pins.
  markers(view==="past"?[]:sites);
  el("map").hidden=view==="past"||!map;
  if (map && view!=="past") map.invalidateSize();
  el("historyNotice").hidden=view!=="past";
}
// A separate view prevents nearby-only pairs from silently changing the headline.
function reset(next="mainView") {
  view=next;
  for (const key of [...fields,"query"]) el(key).value="";
  delete el("tier").dataset.best;
  for (const id of ["mainView","near","past"]) el(id).setAttribute("aria-pressed",String(id===view));
  el("notice").textContent="";
}
// Show coverage across all facilities, separately from the changing filter counts.
function context() {
  const metric=(value,name)=>{
    const box=add(el("metrics"),"div");
    add(box,"b",value);
    box.append(name);
  };
  for (let t=1;t<=4;t++) metric(summary.filter(s=>s.best_tier===t).length,labels[t]);
  metric(pairs.filter(r=>r.current&&r.needs_review).length,"Pairs needing review");
  metric(gaps.updated,"Updated");
  el("near").textContent="Nearby · Tier 4 (within "+gaps.radius+" miles)";
  el("past").hidden=!pairs.some(r=>!r.current);
  const box=el("gaps");
  // These totals refer to all inputs, not to pairs or just the visible map.
  const live=gaps.job_origins["live scrape"]||0, old=gaps.job_origins["legacy import"]||0;
  const prior=gaps.job_origins["researcher list"]||0;
  add(box,"p",(live+old+prior)+" jobs ("+live+" live scrape, "+old+" legacy import, "+prior+" researcher list).");
  for (const [name,dates] of Object.entries(gaps.dates)) add(box,"div",name+" retrieved: "+([dates].flat().join(", ")||"not available"));
  add(box,"p",gaps.documents+" facility document records, including sites without a named posting. No qualifying document means unverified, not absent. "+gaps.no_pin+" linked sites lack a map point.");
  for (const [title,list] of [["ICE-listed sites without any posting, even nearby",gaps.no_ice_posting],["ICE-listed sites with nearby leads only",summary.filter(s=>s.on_ice_list&&s.best_tier===4).map(s=>s.name+", "+s.state)],["Linked sites without verified Tier 1 documents",gaps.no_contract],["Job locations without a unique Census point",gaps.no_city_point]]) {
    const d=add(box,"details");
    add(d,"summary",title+" ("+list.length+")");
    const ul=add(d,"ul");
    for (const item of list) add(ul,"li",item);
  }
  link(box,gaps.unmatched_jobs+" unmatched jobs",folder+"unmatched_jobs.json");
  link(box," · "+gaps.unmatched_facilities+" unmatched facilities",folder+"unmatched_facilities.json");
}
// Fetch the name review only when opened. A failure here should never
// prevent readers from exploring the main comparison or the map.
el("aliasPanel").addEventListener("toggle",async function openReview(){
  if (!this.open) return;
  this.removeEventListener("toggle",openReview);
  try {
    const entries=await load("alias_review");
    function showDecisions(){
      const q=el("aliasQuery").value.trim().toLowerCase();
      const status=el("aliasStatus").value;
      const body=el("aliasTable").tBodies[0];
      body.replaceChildren();
      // Search both sets of names, including original job identifiers.
      for (const r of entries) {
        if (status && r.status!==status) continue;
        const terms=[r.name,r.legacy_facility_id,...r.locations,...r.job_ids,...r.candidates.map(c=>c.name+" "+c.city)];
        if (q && !terms.join(" ").toLowerCase().includes(q)) continue;
        const tr=body.insertRow();
        const name=tr.insertCell();
        add(name,"b",r.name+" ("+r.legacy_facility_id+")");
        add(name,"div",r.locations.join("; "));
        add(name,"div","Jobs: "+r.job_ids.join(", "));
        const decision=tr.insertCell();
        add(decision,"b",r.status);
        add(decision,"div",r.reason);
        if (r.needs_review && r.matched_facility_id) add(decision,"div","Needs review: more than one facility in town.","flag");
        // Only a matching permanent identifier earns the approved label.
        const sources=tr.insertCell();
        if (!r.candidates.length) sources.textContent="No candidate recorded";
        for (const c of r.candidates) {
          const line=add(sources,"p");
          link(line,c.name+" ("+c.city+")",c.url);
          line.append(c.facility_id===r.matched_facility_id?" · Verified name":" · Not accepted: "+c.reason);
        }
      }
      el("aliasCount").textContent=body.rows.length+" of "+entries.length+" original facility groups";
    }
    el("aliasStatus").onchange=showDecisions;
    el("aliasQuery").oninput=showDecisions;
    showDecisions();
  } catch {
    el("aliasCount").textContent="Could not load decisions. Try the CSV download.";
  }
});
// Keep the reviewed table distinct from the earlier import snapshot.
for (const file of ["facility_aliases.json","reviewed_crosswalk.json","alias_review.json","alias_review.csv","ALIAS_REVIEW.md"]) {
  link(el("downloads"),file,folder+file).download=file;
}
// Direct downloads remain useful if JavaScript cannot load one of the summaries.
for (const file of ["current_matches.csv","excluded_matches.csv","matches.csv","matches.json","matches.geojson","facility_summary.csv","facility_summary.json","ice_list_summary.json","ice_list_summary_history.json","documented_contracts.json","gaps.json","unmatched_jobs.json","unmatched_facilities.json","matching_notes.md","README.txt"]) {
  link(el("downloads"),file,folder+file).download=file;
}
load("ice_list_summary").then(showCard).catch(()=>{
  el("card").textContent="The ICE summary could not load. Try reloading or use the facility table below.";
});
// Start the controls only after their inputs arrive. The card has its own error path.
Promise.all(["matches","facility_summary","gaps"].map(load)).then(data=>{
  [pairs,summary,gaps]=data;
  context();
  const options=[...new Set(pairs.map(r=>r.facility_state))].filter(Boolean).sort();
  const choices=[options,labels.slice(1),["ICE list","287(g) jail","both"],["JEM","WSO","TFM"],[...new Set(pairs.map(r=>r.job_status))],["Yes","No"]];
  fields.forEach((key,i)=>{
    el(key).add(new Option("All",""));
    choices[i].forEach((label,j)=>el(key).add(new Option(label,key==="tier"?String(j+1):label)));
    el(key).onchange=()=>{
      if (key==="tier") delete el("tier").dataset.best;
      if (key==="tier" && view!=="past") {
        view=el(key).value==="4"?"near":"mainView";
        for (const id of ["mainView","near"]) el(id).setAttribute("aria-pressed",String(id===view));
      }
      draw();
    };
  });
  el("query").oninput=draw;
  for (const id of ["mainView","near","past","reset"]) el(id).onclick=()=>{reset(id==="reset"?"mainView":id);draw();};
  headings("sites");
  headings("pairs");
  initMap();
  ready=true;
  draw();
}).catch(error=>{
  el("failure").textContent="Could not build the tables. Open through a web server, check data/crossref and reload. "+error.message;
});
