# Facility name review | 13 December 2026

The [ICE summary](ice_list_summary.json) rose from 27 to 29 of 163 listed sites. Neither addition is a documented food-service contract. The [original import](../legacy/PRIOR_POSTINGS_REPORT.md) remains a snapshot of what was known before this review.

- **Mesa Verde, California:** [spreadsheet row 104, job 668925](../legacy/prior_postings.csv) records a commissary delivery title naming Mesa Verde in Bakersfield. [ICE identifies the center](https://www.ice.gov/detain/detention-facilities/mesa-verde-ice-processing-facility). Tier 2, researcher note, no archived copy. Neither the role nor the source establishes meal service.
- **Pottawattamie County, Iowa:** [ICE lists Council Bluffs](https://www.ice.gov/detain/detention-facilities/pottawattamie-county-jail). Two saved postings say Council Blfs and name the county, not the building. Tier 3, needs review. The building already appeared in Nearby; it is new to the summary only.
- **Butler County, Ohio:** [ICE names the sheriff’s office](https://www.ice.gov/detain/detention-facilities/butler-county-sheriffs-office). Job 671707 remains a same-city lead in Hamilton. A county name alone cannot identify one building.
- **Dodge County, Wisconsin:** [ICE's mail instructions](https://www.ice.gov/detain/detention-facilities/dodge-detention-facility) explicitly say Dodge County Jail. Job 672584 has that name in the archive. Job 679250's saved edition does not, so the former stays Tier 2 and the latter stays Tier 3.

## What changed

| Measure | Before | After |
|---|---:|---:|
| Job records | 1,245 | 1,245 |
| Jobs with a lead, including nearby | 705 | 718 |
| Jobs without a lead | 540 | 527 |
| Facilities with any lead | 409 | 412 |
| All job and facility pairs | 1,899 | 1,923 |
| Tier 1: public document | 33 | 33 |
| Tier 2: named lead | 157 | 196 |
| Tier 3: same place | 563 | 537 |
| Tier 4: nearby only | 1,146 | 1,157 |
| ICE summary, tiers 1 through 3 | 27 | 29 |
| Summary sites without a saved posting | 4 | 5 |

The 24 new pairs include 10 named leads (8 researcher notes and 2 archived names), 3 same-place leads and 11 nearby leads. Another 29 existing pairs moved from Tier 3 to Tier 2 on saved wording. No original pair was removed. The [daily count](ice_list_summary_history.json) freezes the first reading each day; this report records the later revision without rewriting that history.

## All 501 names left unresolved by the import

The [full spreadsheet review](alias_review.csv) and [structured review](alias_review.json) record every group, its job numbers and the candidates checked. This was a rule-based comparison with the 1,064-site register followed by a source check of accepted names, not independent research into every unidentified row.

- **32 accepted groups:** a reviewed name, matching town and state, and a public facility source. Seven still carry multi-site warnings. With the 67 initial matches, the [current translation table](reviewed_crosswalk.json) now identifies 99 of 568 groups.
- **110 needing review:** local facilities, similar names or inconsistent locations. They are not automatic matches. The [name register](facility_aliases.json) has 33 entries because Kilby is usable in individual copies but not assigned to its entire mixed-location group. [Alabama's directory](https://www.doc.alabama.gov/facilities/) confirms 12201 Wares Ferry Road for Kilby and Decatur for North Alabama. “Decater” is normalized in Alabama only.
- **202 without a candidate:** no listed site in the town and no qualifying name in the state. This does not prove the institution is absent from other records.
- **157 without an identified name:** the spreadsheet gives insufficient evidence to translate the name. Job-level geographic or archived evidence is still evaluated separately.

## Every new or stronger pair

Select a job number to inspect the saved page or, for a researcher note, find its number in the original CSV. Select a facility to check its public identity. Distance is a straight line from a [Census place point](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gaz_place_national.zip), not a workplace address. Nearby rows do not enter the summary.

| Job | Facility source and town | Tier change | Evidence |
|---|---|---|---|
| [666888](../legacy/prior_postings.csv) | [Tutwiler Women’s Correctional Facility](https://www.doc.alabama.gov/facilities/julia-tutwiler/), Wetumpka, AL | New to 2 | researcher note: Researcher's note: In job posting. Julia Tutwiler Prison |
| [667916](../legacy/prior_postings.csv) | [Forsyth CC](https://www.dac.nc.gov/divisions-and-sections/institutions/prison-facilities/forsyth-correctional-center), Winston Salem, NC | New to 3 | location only: same city: Winston Salem, NC |
| [668118](../legacy/prior_postings.csv) | [Sebastian County Adult Detention Center](https://www.sebastiancountyar.gov/Sheriff/Adult-Detention-Center), Fort Smith, AR | New to 2 | researcher note: Researcher's note: In job title. Sebastian County Jail |
| [668510](../legacy/prior_postings.csv) | [Main Jail](https://myescambia.com/our-services/corrections/community-detention/contacts), Pensacola, FL | New to 2 | researcher note: Researcher's note: In job title. Escambia County Jail |
| [668925](../legacy/prior_postings.csv) | [Mesa Verde ICE Processing Center](https://www.ice.gov/detain/detention-facilities/mesa-verde-ice-processing-facility), Bakersfield, CA | New to 2 | researcher note: Researcher's note: In job title. USCS - MESA VERDE |
| [676577](../../archive/html/676577_2026-12-12.html) | [Limestone Correctional Facility](https://www.doc.alabama.gov/facilities/), Harvest, AL | 3 to 2 | archived posting text: ALDOC - Limestone |
| [677363](../../archive/html/677363_2026-10-03.html) | [Donaldson Correctional Facility](https://www.doc.alabama.gov/facilities/), Bessemer, AL | 3 to 2 | archived posting text: ALDOC - William E. Donaldson |
| [678269](../../archive/html/678269_2026-10-03.html) | [Kilby Correctional Facility](https://www.doc.alabama.gov/facilities/), Montgomery, AL | 3 to 2 | archived posting text: ALDOC - Kilby |
| [678278](../../archive/html/678278_2026-10-03.html) | [Tutwiler Women’s Correctional Facility](https://www.doc.alabama.gov/facilities/julia-tutwiler/), Wetumpka, AL | 3 to 2 | archived posting text: ALDOC - Julia Tutwiler |
| [678309](../../archive/html/678309_2026-10-03.html) | [Donaldson Correctional Facility](https://www.doc.alabama.gov/facilities/), Bessemer, AL | 3 to 2 | archived posting text: ALDOC - William E. Donaldson |
| [678336](../../archive/html/678336_2026-10-03.html) | [Staton Correctional Facility](https://www.doc.alabama.gov/facilities/), Elmore, AL | 3 to 2 | archived posting text: ALDOC - Staton |
| [678341](../../archive/html/678341_2026-12-12.html) | [Tutwiler Women’s Correctional Facility](https://www.doc.alabama.gov/facilities/julia-tutwiler/), Wetumpka, AL | 3 to 2 | archived posting text: Julia Tutwiler Prison |
| [678383](../../archive/html/678383_2026-10-03.html) | [Bibb Correctional Facility](https://www.doc.alabama.gov/facilities/), Brent, AL | 3 to 2 | archived posting text: ALDOC - Bibb |
| [678402](../../archive/html/678402_2026-10-03.html) | [Fountain Correctional Facility](https://www.doc.alabama.gov/facilities/), Atmore, AL | 3 to 2 | archived posting text: ALDOC - G. K. Fountain |
| [678404](../../archive/html/678404_2026-10-03.html) | [Hamilton Aged & Infirmed Correctional Facility](https://www.doc.alabama.gov/facilities/), Hamilton, AL | 3 to 2 | archived posting text: ALDOC - Hamilton A&I |
| [678406](../../archive/html/678406_2026-10-03.html) | [Easterling Correctional Facility](https://www.doc.alabama.gov/facilities/), Clio, AL | 3 to 2 | archived posting text: ALDOC - Easterling |
| [678407](../../archive/html/678407_2026-10-03.html) | [Staton Correctional Facility](https://www.doc.alabama.gov/facilities/), Elmore, AL | 3 to 2 | archived posting text: ALDOC - Staton |
| [678411](../../archive/html/678411_2026-10-03.html) | [Fountain Correctional Facility](https://www.doc.alabama.gov/facilities/), Atmore, AL | 3 to 2 | archived posting text: ALDOC - G. K. Fountain |
| [678412](../../archive/html/678412_2026-10-03.html) | [Red Eagle Community Based Facility](https://www.doc.alabama.gov/facilities/), Montgomery, AL | 3 to 2 | archived posting text: ALDOC - Red Eagle |
| [678417](../../archive/html/678417_2026-10-03.html) | [Red Eagle Community Based Facility](https://www.doc.alabama.gov/facilities/), Montgomery, AL | 3 to 2 | archived posting text: ALDOC - Red Eagle |
| [678423](../../archive/html/678423_2026-10-03.html) | [North Alabama Community Based Facility](https://www.doc.alabama.gov/facilities/), Decatur, AL | 3 to 2 | archived posting text: ALDOC - North Alabama |
| [678426](../../archive/html/678426_2026-10-03.html) | [Bibb Correctional Facility](https://www.doc.alabama.gov/facilities/), Brent, AL | 3 to 2 | archived posting text: ALDOC - Bibb |
| [678427](../../archive/html/678427_2026-10-03.html) | [Childersburg Community Based Facility](https://www.doc.alabama.gov/facilities/), Childersburg, AL | 3 to 2 | archived posting text: ALDOC - Childersburg |
| [678997](../../archive/html/678997_2026-10-03.html) | [Easterling Correctional Facility](https://www.doc.alabama.gov/facilities/), Clio, AL | 3 to 2 | archived posting text: ALDOC - Easterling |
| [679017](../../archive/html/679017_2026-10-03.html) | [Easterling Correctional Facility](https://www.doc.alabama.gov/facilities/), Clio, AL | 3 to 2 | archived posting text: ALDOC - Easterling |
| [679421](../../archive/html/679421_2026-12-12.html) | [Eastern Reception, Diagnostic and Correctional Center](https://doc.mo.gov/facilities/all), Bonne Terre, MO | 3 to 2 | archived posting text: Eastern Reception, Diagnostic and CC |
| [679743](../../archive/html/679743_2026-10-04.html) | [Lois M DeBerry Special Needs Facility](https://www.tn.gov/correction/state-prisons/state-prison-list/lois-m-deberry-special-needs-facility.html), Nashville, TN | 3 to 2 | archived posting text: DeBerry Special Needs Facility |
| [679977](../../archive/html/679977_2026-10-04.html) | [St. Clair Correctional Facility](https://www.doc.alabama.gov/facilities/), Springville, AL | 3 to 2 | archived posting text: ALDOC - St. Clair |
| [679985](../../archive/html/679985_2026-10-04.html) | [St. Clair Correctional Facility](https://www.doc.alabama.gov/facilities/), Springville, AL | 3 to 2 | archived posting text: ALDOC - St. Clair |
| [680524](../../archive/html/680524_2026-10-04.html) | [Pottawattamie County Jail](https://www.ice.gov/detain/detention-facilities/pottawattamie-county-jail), Council Bluffs, IA | New to 3 | location only: same city: Council Blfs, IA |
| [680524](../../archive/html/680524_2026-10-04.html) | [Omaha Correctional Center](https://corrections.nebraska.gov/about/facilities), Omaha, NE | New to 4 | location only: 4.03 miles from Council Blfs, IA to omaha, NE |
| [680524](../../archive/html/680524_2026-10-04.html) | [Sarpy County Department of Corrections](https://www.ice.gov/detain/detention-facilities/sarpy-county-department-corrections), Papillion, NE | New to 4 | location only: 11.76 miles from Council Blfs, IA to papillion, NE |
| [680524](../../archive/html/680524_2026-10-04.html) | [Community Corrections Center - Omaha](https://corrections.nebraska.gov/about/facilities), Omaha, NE | New to 4 | location only: 4.08 miles from Council Blfs, IA to omaha, NE |
| [680524](../../archive/html/680524_2026-10-04.html) | [Cass County Jail](https://www.ice.gov/detain/detention-facilities/cass-county-jail), Plattsmouth, NE | New to 4 | location only: 15.59 miles from Council Blfs, IA to plattsmouth, NE |
| [680811](../../archive/html/680811_2026-10-04.html) | [Kilby Correctional Facility](https://www.doc.alabama.gov/facilities/), Montgomery, AL | New to 2 | archived posting text: ALDOC - Kilby |
| [682649](../../archive/html/682649_2026-10-04.html) | [Camden Community Based Facility](https://www.doc.alabama.gov/facilities/), Camden, AL | 3 to 2 | archived posting text: ALDOC - Camden |
| [682802](../../archive/html/682802_2026-10-04.html) | [Lawrence County Jail](https://sheriff.lawrencecountyal.gov/jail-info/inmates/), Moulton, AL | New to 4 | location only: 17.48 miles from Decater, AL to moulton, AL |
| [682802](../../archive/html/682802_2026-10-04.html) | [North Alabama Community Based Facility](https://www.doc.alabama.gov/facilities/), Decatur, AL | New to 2 | archived posting text: ALDOC - North Alabama |
| [682802](../../archive/html/682802_2026-10-04.html) | [Limestone County Jail](https://www.limestonecounty-al.gov/files/assets/public/v/1/bids/2026/rfp-inmate-medical-8.2026.pdf), Athens, AL | New to 4 | location only: 17.07 miles from Decater, AL to athens, AL |
| [682802](../../archive/html/682802_2026-10-04.html) | [Limestone Correctional Facility](https://www.doc.alabama.gov/facilities/), Harvest, AL | New to 4 | location only: 18.68 miles from Decater, AL to harvest, AL |
| [683174](../legacy/prior_postings.csv) | [Leon County Detention Center](https://www.leoncountyso.com/About-us/Departments/Detention-Facility), Tallahassee, FL | New to 2 | researcher note: Researcher's note: In job title. Leon County Jail Commissary |
| [683204](../legacy/prior_postings.csv) | [Hamilton County Jail & Detention Center](https://www.hcsheriff.gov/Corrections), Chattanooga, TN | New to 2 | researcher note: Researcher's note: In job title. Hamilton County Jail (TN) |
| [683500](../legacy/prior_postings.csv) | [Adult Detention](https://www.pinal.gov/m/directory/department?did=128), Florence, AZ | New to 2 | researcher note: Researcher's note: In job title. Pinal County Jail |
| [686272](../legacy/prior_postings.csv) | [Elba Community Based Facility](https://www.doc.alabama.gov/facilities/), Elba, AL | New to 2 | researcher note: Researcher's note: In job title. ALDOC - Elba |
| [688138](../../archive/html/688138_2026-12-12.html) | [Pottawattamie County Jail](https://www.ice.gov/detain/detention-facilities/pottawattamie-county-jail), Council Bluffs, IA | New to 3 | location only: same city: Council Blfs, IA |
| [688138](../../archive/html/688138_2026-12-12.html) | [Omaha Correctional Center](https://corrections.nebraska.gov/about/facilities), Omaha, NE | New to 4 | location only: 4.03 miles from Council Blfs, IA to omaha, NE |
| [688138](../../archive/html/688138_2026-12-12.html) | [Sarpy County Department of Corrections](https://www.ice.gov/detain/detention-facilities/sarpy-county-department-corrections), Papillion, NE | New to 4 | location only: 11.76 miles from Council Blfs, IA to papillion, NE |
| [688138](../../archive/html/688138_2026-12-12.html) | [Community Corrections Center - Omaha](https://corrections.nebraska.gov/about/facilities), Omaha, NE | New to 4 | location only: 4.08 miles from Council Blfs, IA to omaha, NE |
| [688138](../../archive/html/688138_2026-12-12.html) | [Cass County Jail](https://www.ice.gov/detain/detention-facilities/cass-county-jail), Plattsmouth, NE | New to 4 | location only: 15.59 miles from Council Blfs, IA to plattsmouth, NE |
| [688360](../../archive/html/688360_2026-12-12.html) | [Tutwiler Women’s Correctional Facility](https://www.doc.alabama.gov/facilities/julia-tutwiler/), Wetumpka, AL | 3 to 2 | archived posting text: Julia Tutwiler Prison |
| [691799](../../archive/html/691799_2026-12-12.html) | [Donaldson Correctional Facility](https://www.doc.alabama.gov/facilities/), Bessemer, AL | 3 to 2 | archived posting text: ALDOC - William E. Donaldson |
| [692814](../../archive/html/692814_2026-12-12.html) | [Easterling Correctional Facility](https://www.doc.alabama.gov/facilities/), Clio, AL | 3 to 2 | archived posting text: ALDOC - Easterling |
| [693291](../../archive/html/693291_2026-12-12.html) | [Red Eagle Community Based Facility](https://www.doc.alabama.gov/facilities/), Montgomery, AL | 3 to 2 | archived posting text: ALDOC - Red Eagle |

## Reviewed names and public sources

These are translations, not claims that a public agency used the spreadsheet wording. A matching address alone never assigns a job. The Kilby address exception also requires the complete reviewed name in saved text. The [Pinal posting](../../archive/html/670034_2026-10-03.html) includes its street address.

| Group | Spreadsheet name | Public facility record | Why |
|---|---|---|---|
| f014 | R.B. Dick Conner Correctional Center | [Dick Conner Correctional Center](https://www.oklahoma.gov/doc/facilities.html), Hominy, OK | Oklahoma identifies R. B. Dick Conner as the namesake of this Hominy prison. |
| f042 | South Dakota State Penitentiary (Sioux Falls) | [South Dakota State Penitentiary](https://www.doc.sd.gov/adult-corrections/facilities), Sioux Falls, SD | The parenthesis repeats the city, not a different unit. |
| f054 | Julia Tutwiler Prison | [Tutwiler Women’s Correctional Facility](https://www.doc.alabama.gov/facilities/julia-tutwiler/), Wetumpka, AL | Alabama calls its Wetumpka facility Tutwiler Prison for Women. |
| f071 | Forsyth Correctional Center | [Forsyth CC](https://www.dac.nc.gov/divisions-and-sections/institutions/prison-facilities/forsyth-correctional-center), Winston Salem, NC | The state expands CC to Correctional Center at the same 307 Craft Drive address. This is not Forsyth County Jail. |
| f072 | Sebastian County Jail | [Sebastian County Adult Detention Center](https://www.sebastiancountyar.gov/Sheriff/Adult-Detention-Center), Fort Smith, AR | The county names its Fort Smith jail the Adult Detention Center. |
| f080 | Escambia County Jail | [Main Jail](https://myescambia.com/our-services/corrections/community-detention/contacts), Pensacola, FL | The county lists Main Jail in Pensacola and the separate work annex in Cantonment. |
| f086 | USCS - MESA VERDE | [Mesa Verde ICE Processing Center](https://www.ice.gov/detain/detention-facilities/mesa-verde-ice-processing-facility), Bakersfield, CA | The recorded title names Mesa Verde in Bakersfield. ICE lists this center there. USCS is not an operator identification. Commissary delivery is not proof of meal service. |
| f117 | Pinal County Jail | [Adult Detention](https://www.pinal.gov/m/directory/department?did=128), Florence, AZ | The archived job 670034 gives 971 Jason Lopez Cir, matching the county adult detention directory. Not the federal centers in Florence. |
| f195 | Dodge County Jail | [Dodge Detention Facility](https://www.ice.gov/detain/detention-facilities/dodge-detention-facility), Juneau, WI | ICE uses Dodge County Jail, Wisconsin in the mail instructions for its Juneau facility. |
| f231 | Hamilton County Jail (TN) | [Hamilton County Jail & Detention Center](https://www.hcsheriff.gov/Corrections), Chattanooga, TN | The sheriff uses both Hamilton County Jail and the longer detention center name for Chattanooga. |
| f303 | Leon County Jail | [Leon County Detention Center](https://www.leoncountyso.com/About-us/Departments/Detention-Facility), Tallahassee, FL | The sheriff describes the county detention and booking facility in Tallahassee. |
| f309 | ALDOC - Limestone | [Limestone Correctional Facility](https://www.doc.alabama.gov/facilities/), Harvest, AL | Alabama lists Limestone Correctional Facility in Harvest. The ALDOC label uses the facility's short name in that town. |
| f342 | ALDOC - William E. Donaldson | [Donaldson Correctional Facility](https://www.doc.alabama.gov/facilities/), Bessemer, AL | Alabama lists Donaldson Correctional Facility in Bessemer. The ALDOC label uses the facility's short name in that town. |
| f346 | Petosi Correctional Center | [Potosi Correctional Center](https://doc.mo.gov/facilities/all), Mineral Point, MO | The Missouri directory spells the Mineral Point site Potosi, not Petosi. |
| f352 | Indian River County Jail | [Indian River County Sheriff's Office Jail](https://ircsheriff.org/corrections), Vero Beach, FL | The sheriff uses both names on the corrections page in Vero Beach. |
| f361 | ALDOC - Kilby | [Kilby Correctional Facility](https://www.doc.alabama.gov/facilities/), Montgomery, AL | Alabama lists Kilby Correctional Facility in Montgomery. The ALDOC label uses the facility's short name in that town. |
| f362 | ALDOC - Julia Tutwiler | [Tutwiler Women’s Correctional Facility](https://www.doc.alabama.gov/facilities/julia-tutwiler/), Wetumpka, AL | Alabama lists Tutwiler Women’s Correctional Facility in Wetumpka. The ALDOC label uses the facility's short name in that town. |
| f366 | ALDOC - Staton | [Staton Correctional Facility](https://www.doc.alabama.gov/facilities/), Elmore, AL | Alabama lists Staton Correctional Facility in Elmore. The ALDOC label uses the facility's short name in that town. |
| f370 | ALDOC - Bibb | [Bibb Correctional Facility](https://www.doc.alabama.gov/facilities/), Brent, AL | Alabama lists Bibb Correctional Facility in Brent. The ALDOC label uses the facility's short name in that town. |
| f371 | ALDOC - G. K. Fountain | [Fountain Correctional Facility](https://www.doc.alabama.gov/facilities/), Atmore, AL | Alabama lists Fountain Correctional Facility in Atmore. The ALDOC label uses the facility's short name in that town. |
| f372 | ALDOC - Hamilton A&I | [Hamilton Aged & Infirmed Correctional Facility](https://www.doc.alabama.gov/facilities/), Hamilton, AL | A&I means Aged and Infirmed here, not the Hamilton Community Based Facility. |
| f373 | ALDOC - Easterling | [Easterling Correctional Facility](https://www.doc.alabama.gov/facilities/), Clio, AL | Alabama lists Easterling Correctional Facility in Clio. The ALDOC label uses the facility's short name in that town. |
| f374 | ALDOC - Red Eagle | [Red Eagle Community Based Facility](https://www.doc.alabama.gov/facilities/), Montgomery, AL | Alabama lists Red Eagle Community Based Facility in Montgomery. The ALDOC label uses the facility's short name in that town. |
| f376 | ALDOC - North Alabama | [North Alabama Community Based Facility](https://www.doc.alabama.gov/facilities/), Decatur, AL | Alabama lists North Alabama Community Based Facility in Decatur. The ALDOC label uses the facility's short name in that town. |
| f377 | ALDOC - Childersburg | [Childersburg Community Based Facility](https://www.doc.alabama.gov/facilities/), Childersburg, AL | Alabama lists Childersburg Community Based Facility in Childersburg. The ALDOC label uses the facility's short name in that town. |
| f406 | Eastern Reception, Diagnostic and CC | [Eastern Reception, Diagnostic and Correctional Center](https://doc.mo.gov/facilities/all), Bonne Terre, MO | The state directory expands CC at Bonne Terre. The women's institution is in Vandalia. |
| f416 | DeBerry Special Needs Facility | [Lois M DeBerry Special Needs Facility](https://www.tn.gov/correction/state-prisons/state-prison-list/lois-m-deberry-special-needs-facility.html), Nashville, TN | The state lists the full namesake Lois M DeBerry at the Nashville special needs facility. |
| f425 | ALDOC - St. Clair | [St. Clair Correctional Facility](https://www.doc.alabama.gov/facilities/), Springville, AL | Alabama lists St. Clair Correctional Facility in Springville. The ALDOC label uses the facility's short name in that town. |
| f461 | ALDOC - Camden | [Camden Community Based Facility](https://www.doc.alabama.gov/facilities/), Camden, AL | Alabama lists Camden Community Based Facility in Camden. The ALDOC label uses the facility's short name in that town. |
| f476 | OKDOC - Charles E. "Bill" Johnson | [Bill Johnson Correctional Center](https://www.oklahoma.gov/doc/facilities.html), Alva, OK | Oklahoma identifies Charles E. Bill Johnson in its entry for the Alva facility. |
| f531 | Leon County Jail Commissary | [Leon County Detention Center](https://www.leoncountyso.com/About-us/Departments/Detention-Facility), Tallahassee, FL | The county jail name identifies the Tallahassee detention facility. Commissary describes a role, not a meal contract. |
| f534 | ALDOC - Elba | [Elba Community Based Facility](https://www.doc.alabama.gov/facilities/), Elba, AL | Alabama lists Elba Community Based Facility in Elba. The ALDOC label uses the facility's short name in that town. |
| f547 | OKDOC - Dick Conner | [Dick Conner Correctional Center](https://www.oklahoma.gov/doc/facilities.html), Hominy, OK | Oklahoma lists Dick Conner in Hominy. OKDOC identifies the state department. |

## Repeat the comparison

Start in the project folder with Python 3 installed. In the terminal, the window for typing commands, run one line at a time. The saved data and posting copies must be present. No new job collection is required.

1. `python -m pip install -r requirements.txt` installs the project tools. Expect “Successfully installed” or “Requirement already satisfied”.
2. `python crossref.py` compares names, towns and saved copies. Expect “1923 pairs; 412 sites; 29 on card; 527 jobs without matches” for this data. Later collections can change the totals.
3. `python check_crossref.py` checks identifiers, evidence, warnings, totals and exports. Expect five numbered checks ending with “Spreadsheet and map identifiers agree.”
4. `python -m http.server 8000` starts a local website. Expect “Serving HTTP”. Open localhost:8000/crossref.html, search for 668925 and check the no-copy label. Open “Review facility names and possible matches”, choose “Verified alias” and search Mesa Verde. Press Ctrl+C in the terminal to stop.

To review another name, open the candidate’s public page, check the town, state, institution and any separate units, and compare the original job evidence. If uncertain, leave it pending. Otherwise append a new entry to the aliases list in [facility_aliases.json](facility_aliases.json), using the previous entry as a pattern and a comma between entries. Use the permanent site identifier, original researcher label and group, facility type, official name, town, state, public URL, verification date and reason. Never edit the original import or use a county alone. Repeat steps 2 and 3. The weekly comparison reads the same list. This report stays dated; the current review files are rebuilt each week.
