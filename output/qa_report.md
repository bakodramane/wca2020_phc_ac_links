# AC/PHC linkage QA report

Files processed: 103 of 103.
Countries covered: 93.

## Input and method coverage

- Extraction methods: docx_python-docx (102), doc_olefile_worddocument (1)
- Missing expected PDF sample: no `.pdf` file is present; the corpus contains one legacy `.doc` instead.
- Missing modality note: `type_of_AC-PHC_linkage___MRs.docx` was not supplied; controlled vocabulary is reproduced in `reference/vocabularies.yaml` from the task specification.
- Language reference: all rows use the user-supplied confirmed `country_official_languages_UN.csv` reference.

## Primary modality distribution

| Code | n |
|---|---:|
| AM_IN_PHC | 4 |
| MA_CORE_IN_PHC | 0 |
| AC_PHC_JOINT | 2 |
| SHARED_EA_CARTO | 21 |
| LINKED_MICRODATA | 4 |
| PHC_HH_LIST | 4 |
| COMMON_CONCEPTS | 1 |
| NO_LINKAGE | 46 |
| NOT_REPORTED | 12 |
| MULTI_MODALITY_COMBINATION | 9 |

`NOT_REPORTED` (12) and `NO_LINKAGE` (46) are kept distinct: the former is source silence, while the latter requires an explicit denial of relationship/linkage.
Country-level manual checks applied: 93; evidence follow-up flags: 4.

## Confidence

Low-confidence records: 26.
- `MR_Australia_2015.docx` — `NO_LINKAGE` — The AC 2015/2016  was conducted in the same reference period as the (separate) ABS’ Census of Population and Housing 2016. No direct linkage of businesses or individuals (or survey frame) occurred between the two census collections.
- `MR_Bhutan_2022.docx` — `SHARED_EA_CARTO` — The list frame was developed with support from the Tshogpas (local governance members) in respective Chiwogs. Tshogpas from 205 gewogs updated the list of crop growers and livestock households residing in their respective chiwogs, and the updated list, was later shared to NSB. The updated lists received from Tshogpas were checked and corrected for inconsistencies.
- `MR_Brazil_2017.docx` — `SHARED_EA_CARTO` — In the AC 2007, a list of agricultural holdings was created, in an integrated operation to build the National List of Addresses for Statistical Purposes (CNEFE). This list was updated by the Population and Housing Census 2010 (PHC) and by update operations between April 2014 and March 2017. The Enumeration Area Frame from the PHC 2010 was updated prior to 2017 census operation. Both frames will be
- `MR_Cambodia_2023.docx` — `NO_LINKAGE` — NR
- `MR_Canada_2016.docx` — `AC_PHC_JOINT` — The CA 2016 was conducted in conjunction with the CP, with the reference day for inventory items as of 10 May 2016. Although the CA and the CP were conducted at the same time, they do have separate questionnaires. However, sharing the data collection and communications activities for both censuses streamlines procedures and reduces costs considerably. Another important benefit is that information
- `MR_Canada_2021.docx` — `AC_PHC_JOINT` — The CA 2021 was conducted in conjunction with the CP, with the reference day for inventory items as of 11 May 2021. Although the CA and the CP were conducted simultaneously, they do have separate questionnaires. Most of the development, testing, processing, data validation and preparation for data dissemination for the CA and the CP were handled by different groups within Statistics Canada. Howeve
- `MR_Fiji_2020.docx` — `COMMON_CONCEPTS` — There was limited coordination and relationship between the FAC 2020 and PHC 2017. The review of farmer listing conducted by the MoA in 2018 was verified using population data at the locality level from the PHC 2017. The concept of household and its compositions variables were sourced from the PHC 2017.
- `MR_Gabon_2020.docx` — `SHARED_EA_CARTO` — The GCA 2020 used the enumeration areas (EA) defined for the General Population and Housing Census (GPHC) 2013, and the equipment and materials (vehicles, tablets, GPS, etc.) used in the General Business Census.
- `MR_Ghana_2017.docx` — `SHARED_EA_CARTO` — The CA 2017/2018 adopted the 37 657 Enumeration Areas (EAs) created by GSS for the Population and Housing Census (PHC) 2010. These EAs have well-defined identifiable boundaries on maps and can be canvassed by an enumerator during the data collection period of a population census with an average of 150 households. During data collection for CA 2017/2018, the country was administratively divided int
- `MR_Grenada_2023.docx` — `SHARED_EA_CARTO` — The 2021/2022 Population and Housing Census (PHC) ED maps were used for the CA 2023.
- `MR_Israel_2017.docx` — `LINKED_MICRODATA` — Dissemination of census results and microdata
- `MR_Jordan_2017.docx` — `PHC_HH_LIST` — The AC 2017 used the list of names of families who live in the buildings only and GIS coordinates for buildings from the PC 2015.The AC 2017 was linked to community-level data collected in the PC 2015, such as status of electricity connection and presence of radio and telephone.
- `MR_Korea_2020.docx` — `SHARED_EA_CARTO` — The CAFF 2020 shared staff and material infrastructure with the Population and Housing Census 2020 (PHC), i.e., the situation room, recruitment research staff, and IT infrastructure. In addition, CAFF 2020 used the enumeration districts (EDs) of the PHC 2020.
- `MR_Latvia_2020.docx` — `LINKED_MICRODATA` — Metadata was published on 15 November 2021 and was updated on 28 June 2022, using SIMS v2.0 of the European Statistical Service (ESS). It is available at https://stat.gov.lv/en/metadata/10234-agricultural-census-2020/sims2. Microdata was disseminated using EU methodology and is available via remote access without direct identifiers to avoid disclosure. AC 2020 results are available online at https
- `MR_Lesotho_2019.docx` — `SHARED_EA_CARTO` — The sampling frame used for AC 2019/2020 was the Lesotho Population and Housing Census (PHC) 2016. The frame was updated during the listing phase.
- `MR_Montenegro_2024.docx` — `SHARED_EA_CARTO` — Data from the Census of Population, Households and Dwellings 2023 were used to compile the AC frame.
- `MR_Nepal_2021.docx` — `AM_IN_PHC|SHARED_EA_CARTO` — The NSCA 2021/22 was a sample-based census conducted using the classical approach. Some basic questions were administered in the Population Census 2021’s listing operation (holding area and livestock numbers) to screen the NSCA target population and to improve the sampling design. The sample-based census was conducted as a single one-off operation in the selected sample holdings.
- `MR_Pakistan_2024.docx` — `SHARED_EA_CARTO` — The enumeration blocks from the 7th Population and Housing Census (PHC) 2023 with information on agricultural activities were used to build the AC frame for the household sector. The hardware and IT related requirements for the AC included 10 000 tablet devices with allied accessories that were re-used from the PHC to minimize costs.
- `MR_Palestine_2021.docx` — `SHARED_EA_CARTO` — The basic geographical database, which was one of the outputs of the Population, Housing and Establishments Census 2017 (PHEC), was used in the implementation of the AC 2021. It contained all the geographical layers needed to assign enumeration areas to fieldwork teams, support inference, update, monitor, accomplish and disseminate activities, as this base contained all the buildings visited durin
- `MR_Poland_2020.docx` — `SHARED_EA_CARTO` — The Central Census Bureau was appointed to support AC 2020 and the National Population and Housing Census in 2021 (NSP), considering working groups on management, data sources, IT development, data processing, publicity, etc. Despite this, no joint activities were carried out between AC and NSP.
- `MR_Portugal_2019.docx` — `NO_LINKAGE` — NR
- `MR_Romania_2020.docx` — `SHARED_EA_CARTO` — Coordination in time regarding data collection period and relationship in some resources between the GAC 2020 and the Population and Housing Census (PHC 2021) was ensured. For both censuses the integrated IT system was used.
- `MR_Serbia_2023.docx` — `LINKED_MICRODATA` — The Statistical Farm Register (SFR) was updated based on information provided by the Census of Population, Households and Dwellings 2022 (CPHD), including those households engaged in agricultural activities that were not included in the SFR, but which could potentially be agricultural holdings.
- `MR_Tanzania_2020.docx` — `AM_IN_PHC|SHARED_EA_CARTO` — The sampling frame used for NSCA 2019/2020 was the Tanzania Population and Housing Census (PHC) 2012. The questionnaires were formulated based on the previous census of agriculture and PHC with respect to questions regarding demographics and poverty indicators formulated in order to develop relationships between censuses.
- `MR_Timor Leste_2019.docx` — `SHARED_EA_CARTO` — The enumeration area (EA) in the TLAC 2019 was an area defined for the Population and Housing Census (PHC) 2015, delimited by natural or artificial boundaries (river, seaside, road, etc.). In the PHC 2015, an EA contained approximately 90 households on an average.
- `MR_Uruguay_2024.docx` — `LINKED_MICRODATA` — Dissemination of census results and microdata

## QA violations

Quarantined/flagged violations: 4.

## Open blockers and review rules

- The official-language reference is user-confirmed and is used for language fields and counts.
- Human review queue includes low-confidence, `NOT_REPORTED`, and QA-flagged records.
- Country selection retains the AC MR closest to 2020; if no AC MR exists, the available MR is retained.
- The corpus scan found no French-language MR and no PDF MR, so those requested pilot strata could not be supplied.

## Country-level manual review

The `by_country` sheet in `ac_phc_linkage.xlsx` was treated as the authoritative manually checked country summary and propagated to the dependent CSV and row-level selected records. Non-verbatim manual evidence quotes remain flagged in `qa_violations.csv` for reviewer resolution.
