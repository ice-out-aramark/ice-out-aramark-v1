Reading the comparison downloads
================================
Open CSV in a spreadsheet as UTF-8 text, with comma separators and double
quotes. Import IDs as text. JSON keeps lists and true/false values; lists
and objects in CSV are JSON inside a cell. Blank/null means unavailable or
not applicable, never zero. Paths start at the website root folder.

matches.json and matches.csv: one observation record per job and facility.
match_id combines job_id and facility_id with a colon. job_title, job_city,
job_state, posting_url and job_status come from the job register. html_path
and pdf_path point to its latest saved copies. facility_name, facility_city,
facility_state, facility_operator, facility_status and facility_url identify
the institution and its source. facility_source_type is ICE list, 287(g) jail
or both. on_ice_list requires an active ICE listing. agencies_287g contains
agency name, models (agreement types) and url (booking or roster evidence).
JEM = Jail Enforcement Model; WSO = Warrant Service Officer; TFM = Task Force
Model. An agency link does not identify the people held at a site.

evidence_tier is 1 documented food service plus a named job, 2 named posting
or alias, 3 same place, 4 nearby only. evidence_label spells out the level.
reason explains the test. posting_basis gives the name excerpt or geography.
evidence_text and evidence_url give the strongest passage or comparison and
its source. document is the Tier 1 citation: see below. distance_miles is
only for Tier 4. needs_review flags ambiguity; review_reasons explains why.
reviewer_notes is space for human comments, preserved on subsequent runs.
first_seen and last_seen are UTC dates this pair qualified, not contract
dates. current means it still passes a test, not that hiring continues.
history entries store date and previous field values before a change.
matches.geojson uses the same match_id, job_id, facility_id, facility_name,
evidence_tier, evidence_url, current and on_ice_list. Each geometry gives
longitude then latitude or null. Repeated points can represent different jobs.

facility_summary.json and .csv: one facility per current group, all tiers.
name, operator_name, city, state, source_type (list), status, latitude and
longitude come from the facility. facility_id identifies it. best_tier is
the lowest tier number; evidence_label, evidence_url, needs_review refer to
that selected pair (prefer unflagged ties, then match_id). posting_count
counts job_ids including archived jobs; listed_count counts listed jobs only.
on_ice_list has the same meaning as above.

ice_list_summary.json: sites has the facility columns above but only counts
jobs in tiers 1 to 3 at active ICE sites. The card CSV contains this whole
array. aramark_sites_count counts sites, total_ice_listed_facilities is the
active ICE denominator. share is percent rounded to an integer. counts_by_tier
uses the best tier once per site; counts_by_state uses postal codes in states.
needs_review_count counts flagged best pairs. caveat limits interpretation.
last_updated is the build date, ice_updated the printed ICE date, ice_retrieved
and jobs_retrieved the source observations. ice_list_summary_history.json
freezes the first build per UTC date: count, counts_by_tier and facility_ids.
Compare ID lists, not just totals, for arrivals or departures.

documented_contracts.json: facility_id, contractor, document_title, publisher,
date (publication or document date), url, short_excerpt (verbatim passage),
retrieved (access date), added_by (review credit). One report may cover many
sites. These are not necessarily current contracts or contracts with ICE.
unmatched_jobs.json and unmatched_facilities.json preserve source fields for
records with no current link. gaps.json records dates, updated build day,
radius in miles, unmatched_jobs and unmatched_facilities totals, no_ice_posting
(names), no_city_point (unresolved towns), no_contract (linked sites without
accepted documents), no_pin (count without latitude), documents (record count).
See matching_notes.md for selection rules, limitations and a reproduction test.
