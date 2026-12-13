// A record is one row. The same records feed the map and the table.
const el = id => document.getElementById(id);
let all = [], unmatched = [], geo, map, group, showingMissing = false;
let key = "name", order = 1, active = "", markers = new Map();
const fields = {name:"Facility",source_type:"Source type",state:"State",city:"City",
  address_line:"Street",zip:"ZIP",operator_name:"Operator",operator_type:"Operator type",
  ice_field_office:"ICE field office",agreements_287g:"Agencies & models",address_source:"Address source",
  latitude:"Latitude",longitude:"Longitude",geocode_status:"Map status",status:"Status",
  first_seen:"First seen",last_seen:"Last seen",removed_on:"Removed on",phone:"Phone",
  county:"County",facility_type:"Type",capacity:"Capacity",detention_standards:"Standards"};
const agencyFields = {agency:"Agency",state:"State",agency_type:"Type",models:"Models",reason:"Reason"};

// Use plain text for all external content, not executable HTML.
function node(parent,tag,text="",cls="") {
  const n = document.createElement(tag);
  n.textContent = text;
  n.className = cls;
  parent.append(n);
  return n;
}
function link(parent,name,url,download=false) {
  if (!url || !/^(https?:\/\/|archive\/|data\/)/i.test(url)) return;
  parent.append(" ");
  const a=node(parent,"a",name);
  a.href=url;
  if (download) a.download="";
  else {a.target="_blank";a.rel="noopener";}
}

// A marker is a map symbol for a building. Letter codes also work without color.
function symbol(r) {
  return r.source_type.length===2 ? "B" : r.source_type[0]==="ICE list" ? "I" : "J";
}
function values(r,k) {
  if (k==="model") return r.models || r.agreements_287g.map(a=>a.model);
  if (k==="source_type" && r.source_type.length===2) return [...r.source_type,"Both"];
  return [].concat(r[k] || []);
}

// Rebuild the menus when switching tabs. Each option comes from the actual data.
function filters() {
  el("filters").replaceChildren();
  const keys=showingMissing ? ["state","agency_type","model"] :
    ["state","ice_field_office","operator_type","source_type","model","address_source","status"];
  const records=showingMissing ? unmatched : all;
  for (const k of keys) {
    const label=node(el("filters"),"label",fields[k] || agencyFields[k] || "287(g) model");
    const menu=node(label,"select");
    menu.id="filter-"+k;
    label.htmlFor=menu.id;
    menu.dataset.key=k;
    menu.add(new Option("All",""));
    for (const item of [...new Set(records.flatMap(r=>values(r,k)))].filter(Boolean).sort())
      menu.add(new Option(item,item));
    menu.onchange=draw;
  }
}

// Both the popup and the table use this list so no model or addendum gets lost.
function agencies(parent,r) {
  if (!r.agreements_287g.length) {parent.append("None verified");return;}
  const list=node(parent,"ul");
  for (const a of r.agreements_287g) {
    const li=node(list,"li",a.agency+" · "+a.agency_type+" · "+a.model+" · "+a.date_signed);
    link(li,"Evidence",a.match_source);
    // Keep the second source accessible when address and relationship differ.
    for (const u of a.supporting_urls || []) if (u!==a.match_source) link(li,new URL(u).hostname,u);
    a.moa_urls.forEach((url,i)=>link(li,i?"Addendum":"MOA",url));
    if (!a.moa_urls.length) li.append(" · "+(a.moa_status || "No link published"));
  }
}
function sources(parent,r) {
  node(parent,"span",r.address_source,"chip");
  link(parent,"Address source",r.source_url);
  link(parent,"ICE profile",r.ice_facility_page_url);
  link(parent,"Operator source",r.operator_url);
  node(parent,"div","Retrieved "+r.source_retrieved);
}

// A popup is a small card anchored to the selected marker.
function popup(r,b) {
  const box=document.createElement("div");
  node(box,"strong",r.name);
  node(box,"p",[b.label,r.city,r.state,r.zip].filter(Boolean).join(", "));
  node(box,"div","Field office: "+(r.ice_field_office||"Not stated"));
  node(box,"div","Operator: "+(r.operator_name||"Not verified"));
  agencies(box,r);
  sources(box,r);
  node(box,"p","First seen "+r.first_seen+" · Last seen "+r.last_seen);
  return box;
}

// A tile layer is a grid of small map images. Keep the map maker's credit visible.
function initMap() {
  if (!window.L || !L.markerClusterGroup) {
    el("map").hidden=true;
    el("mapnote").textContent="Map unavailable. Use the complete table below.";
    return;
  }
  map=L.map("map",{scrollWheelZoom:false,zoomAnimation:false}).setView([38,-96],4);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{
    maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
  }).addTo(map);
  // Clustering groups close markers until the reader zooms in.
  group=L.markerClusterGroup({showCoverageOnHover:false,animate:false,disableClusteringAtZoom:16}).addTo(map);
}
function highlight(id) {
  el("body").querySelector(".selected")?.classList.remove("selected");
  active=id;
  const tr=el("row-"+id);
  if (tr) {
    tr.classList.add("selected");
    el("results").scrollTop=tr.offsetTop-el("body").offsetTop;
  }
}
function mapRows(rows) {
  if (!map || showingMissing) return;
  map.invalidateSize();
  group.clearLayers();
  markers.clear();
  const records=new Map(rows.map(r=>[r.facility_id,r]));
  for (const point of geo.features) {
    const r=records.get(point.properties.facility_id);
    if (!r) continue;
    const code=symbol(r);
    // GeoJSON stores east/west first; Leaflet expects north/south first.
    const [lon,lat]=point.geometry.coordinates;
    const marker=L.marker([lat,lon],{title:r.name,alt:r.name,
      icon:L.divIcon({className:"pin "+code,html:code,iconSize:[28,28]})});
    marker.bindPopup(()=>popup(r,point.properties),{maxHeight:275});
    marker.on("popupopen",()=>highlight(r.facility_id));
    group.addLayer(marker);
    if (!markers.has(r.facility_id)) markers.set(r.facility_id,marker);
  }
  if (group.getLayers().length) map.fitBounds(group.getBounds(),{padding:[32,32],maxZoom:12,animate:false});
}

// A real button inside the row gives keyboard users the same map controls.
function locate(r) {
  highlight(r.facility_id);
  const marker=markers.get(r.facility_id);
  if (!marker) return;
  el("map").scrollIntoView({block:"center"});
  // At this zoom even overlapping clusters release their individual markers.
  map.setView(marker.getLatLng(),16,{animate:false});
  marker.openPopup();
}
function cell(td,k,r) {
  if (k==="name") {
    if (map && r.latitude!=null) node(td,"button",r.name,"job").onclick=()=>locate(r);
    else node(td,"strong",r.name);
    // Display every building, even when the geocoder could match only one.
    const more=node(td,"details");
    node(more,"summary","Details");
    // A historical point locates a site, not its operator or booking policy.
    for (const b of r.buildings) {
      const line=node(more,"p",(b.label||"No address supplied")+" · "+
        (b.latitude==null?"Not mapped":b.latitude+", "+b.longitude));
      if (b.coordinate_url) link(line," · "+b.provider+" · "+b.date,b.coordinate_url);
    }
    for (const field of ["population","hours","contact"]) if(r[field]) node(more,"p",field+": "+r[field]);
    for (const snap of r.snapshots) link(more,"HTML "+snap.date,snap.path,true);
  } else if (k==="address_source") sources(td,r);
  else if (k==="agreements_287g") agencies(td,r);
  else if (Array.isArray(r[k])) for (const item of r[k]) node(td,"span",item,"chip");
  else {
    td.textContent=r[k]===0?"0":r[k]||"Not stated";
    if (r[k]==="no longer listed") td.className="flag";
  }
}

// Sort on a copy. Nothing here writes back to the research files.
function draw() {
  const source=showingMissing?unmatched:all;
  const q=el("find").value.trim().toLowerCase();
  const menus=[...el("filters").querySelectorAll("select")];
  const rows=source.filter(r=>
    (!q || [r.name,r.city,r.state,r.zip,r.address_line,r.ice_field_office,r.operator_name,
      r.agency,r.county,r.reason,...(r.agreements_287g||[]).map(a=>a.agency)].join(" ").toLowerCase().includes(q))
    && menus.every(m=>!m.value || values(r,m.dataset.key).includes(m.value)));
  const value=r=>key==="agreements_287g"?r[key].map(a=>a.agency).join():String(r[key]??"");
  rows.sort((a,b)=>order*value(a).localeCompare(value(b),"en",{numeric:true}));
  el("summary").textContent=rows.length+" of "+source.length+(showingMissing?" unmatched agencies":
    " facilities · "+rows.filter(r=>r.latitude!=null).length+" mapped");
  el("columns").replaceChildren();
  el("body").replaceChildren();
  el("caption").textContent=showingMissing?"No verified jail link yet.":"Choose a linked facility name to locate it. Scroll across for sources and dates.";
  for (const [k,label] of Object.entries(showingMissing?agencyFields:fields)) {
    const th=node(el("columns"),"th");
    th.scope="col";
    if(k===key) th.setAttribute("aria-sort",order===1?"ascending":"descending");
    node(th,"button",label+(k===key?(order===1?" ↑":" ↓"):" ↕")).onclick=()=>{
      order=key===k?-order:1;key=k;draw();el("columns").querySelector("[aria-sort] button").focus();
    };
  }
  for (const r of rows) {
    const tr=node(el("body"),"tr");
    if (!showingMissing) {
      tr.id="row-"+r.facility_id;
      tr.onclick=e=>{if(!e.target.closest("a,button,details"))locate(r);};
    }
    for (const k of Object.keys(showingMissing?agencyFields:fields)) cell(node(tr,"td"),k,r);
  }
  el("results").scrollTop=0;
  mapRows(rows);
}

// The count audit explicitly separates complete agreements from partial jail coverage.
function audit(s) {
  const p=s.published;
  el("updated").textContent="Last updated: "+s.last_updated+" · ICE list updated: "+s.ice_list_updated;
  const check=el("check");
  node(check,"p",s.pages_scraped+" pages · "+s.cards_per_page.join(" + ")+" cards · "+s.total_ice_facilities+" unique ICE facilities.");
  node(check,"p",s.spreadsheet_rows+" workbook agreements ("+s.date_range.join(" to ")+") · "+
    s.distinct_agencies+" agencies · "+s.matched+" matched · "+s.unmatched+" unmatched.");
  node(el("updated"),"strong"," · Verified jail links for "+s.matched+" of "+s.distinct_agencies+" agencies");
  node(check,"p","ICE published "+p.total+" agreements as of "+p.as_of+". ICE did not give a signing-date range in that summary.");
  for(const m of ["JEM","WSO","TFM"]) {
    const a=s.reconciliation[m];
    node(check,"div",m+": "+s.by_model[m]+" workbook / "+p[m]+" published · "+a.matched+" matched + "+a.unmatched+" unmatched.",s.differences[m]?"flag":"");
  }
  const mismatch=s.spreadsheet_rows!==p.total||Object.values(s.differences).some(Boolean);
  node(check,"p",mismatch?"Counts differ. No rows have been invented to bridge the gap.":"All model totals agree with the dated comparison.",mismatch?"flag":"");
  node(check,"p","JEM: Jail Enforcement Model · WSO: Warrant Service Officer · TFM: Task Force Model. MOA means memorandum of agreement.");
  // List the gaps by name instead of burying failures in a count.
  const limit=el("limits");
  node(limit,"p","Partial matching only. The unmatched tab gives the reason for each agency. Rule-based matches (for example a sheriff's own jail page naming the facility) are labelled in the matching notes. An operator, capacity, phone or standard may be unknown. Map points are address estimates, not verified entrances.");
  for (const [label,items] of [["Unmapped buildings",all.flatMap(r=>r.buildings.filter(b=>!b.latitude).map(b=>r.name+" · "+(b.label||"Address absent")))],
      ["Operator not verified",all.filter(r=>!r.operator_name).map(r=>r.name)],["Profile failures",s.facility_page_failures]]) {
    const box=node(limit,"details");
    node(box,"summary",label+" ("+items.length+")");
    for(const name of items) node(box,"div",name);
  }
  const raw=el("raw");
  node(raw,"strong","Archived ICE pages (HTML): ");
  s.listing_files.forEach((path,i)=>link(raw,String(i+1),path,true));
  link(raw,"Original workbook · "+s.workbook_retrieved,s.workbook,true);
  node(raw,"p","Read downloaded HTML as text; the original pages can contain third-party scripts.");
  node(raw,"strong","ICE standards links, not facility assignments:");
  for(const [name,url] of Object.entries(s.standards)) link(raw,name,url);
  const foot=el("credits");
  link(foot,"ICE facility list and profiles · "+s.retrieved,"https://www.ice.gov/detention-facilities");
  link(foot,"ICE participating agencies · "+s.workbook_retrieved,s.workbook_url);
  link(foot,"ICE comparison · "+p.retrieved,p.url);
  const box=node(foot,"details");
  node(box,"summary","Agency directories and geocoding sources");
  link(box,"Historical prison points (ArcGIS) · location only","https://services.arcgis.com/XG15cJAlne2vxtgt/ArcGIS/rest/services/Prison_Points/FeatureServer/0");
  for(const [url,date] of s.source_c) link(node(box,"div"),new URL(url).hostname+" · "+date,url);
  for(const provider of ["US Census","Nominatim"]) {
    const dates=[...new Set(all.flatMap(r=>r.buildings.filter(b=>b.provider===provider).map(b=>b.date)))];
    link(box,provider+" · "+dates.join(", "),provider==="US Census"?"https://geocoding.geo.census.gov/":"https://www.openstreetmap.org/copyright");
  }
}

// Fetch asks the server for a relative file, so project subfolders work too.
async function start() {
  const load=async name=>{
    const response=await fetch("data/ice/"+name);
    if(!response.ok) throw Error(name);
    return response.json();
  };
  const s=await load("source_check.json");
  [all,unmatched,geo]=await Promise.all(["facilities.json","287g_unmatched_agencies.json","facilities.geojson"].map(load));
  audit(s);initMap();filters();draw();
  el("find").oninput=draw;
  el("clear").onclick=()=>{el("find").value="";filters();draw();};
  for(const id of ["sites","missing"]) el(id).onclick=()=>{
    showingMissing=id==="missing";
    el("atlas").hidden=showingMissing;
    el("sites").setAttribute("aria-pressed",!showingMissing);
    el("missing").setAttribute("aria-pressed",showingMissing);
    key=showingMissing?"agency":"name";order=1;el("find").value="";filters();draw();
  };
}
start().catch(error=>{
  console.error(error);
  el("updated").textContent="Could not load the register. Refresh the page or use the downloads. On your computer, start the local server first.";
});
