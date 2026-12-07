# Phase 9: Emerging occupation engine (first vintage)

Vintage 2026-12-07, O*NET 31.0. Text embeddings: TF-IDF + SVD (pretrained sentence models could not be downloaded in the build environment). Historical backtest: **unvalidated** until the SOC crosswalks, OEWS 2012–2018 and O*NET 20.1/25.0 files are added.

## What O*NET's newest data say

- 338 emerging tasks (O*NET marks them New or Revision; dated 2019–2026); 11 near-duplicates removed.
- New work vs existing work in a new place: 73 new tasks are far from any existing task statement (novelty ≥ 0.29, the 75th percentile of how unusual ordinary tasks are); 208 restate work that already exists in another occupation; 46 are revisions.
- O*NET task statements barely mention AI: 'artificial intelligence' 4, 'machine learning' 2, 'generative' 2, 'chatbot' 0 of 18,838 statements. Occupational databases lag the technology; AI-related new work will not show up here until O*NET re-surveys occupations, so this source alone under-detects AI occupations.
- Strongest burst: drones / uncrewed aircraft (no uses in statements dated before 2020; 50+ new tasks across 50+ occupations: construction, surveying, agriculture, forestry, fire, inspection, logistics).

## Candidates (Emerging Occupation Index = mean of 8 standardized features; a ranking, not a probability)

|   rank | route    | label                                         |   index |   novelty |   breadth |   recency |   demand_growth |   viability |   complementarity |   tech_dependency |   ai_saved_2030_pct |   n_evidence |
|-------:|:---------|:----------------------------------------------|--------:|----------:|----------:|----------:|----------------:|------------:|------------------:|------------------:|--------------------:|-------------:|
|      1 | topic    | drones / drone / drone technology             |    0.66 |      0.28 |        52 |      1    |            0.04 |        0.23 |              0.34 |              1    |                4.23 |           54 |
|      5 | topic    | vital                                         |    0.25 |      0.25 |        11 |      1    |            0.07 |        0.3  |              0.54 |              0.08 |                2.58 |           12 |
|      6 | semantic | monitor, aircraft, airport, airspace          |    0.19 |      0.38 |         3 |      0.67 |            0.04 |        0.23 |              0.37 |              0.33 |                4.05 |            3 |
|      7 | topic    | interventions                                 |    0.16 |      0.2  |         7 |      0.87 |            0.05 |        0.73 |              0.29 |              0.07 |                3.48 |           15 |
|      8 | topic    | family members                                |    0.11 |      0.25 |        12 |      0.89 |            0.04 |        0.12 |              0.22 |              0    |                2.03 |           18 |
|      9 | topic    | safety equipment                              |    0.09 |      0.18 |         9 |      0.64 |            0.09 |        0.03 |              0.54 |              0    |                2.4  |           11 |
|     10 | topic    | gis / systems gis                             |    0.04 |      0.18 |         5 |      0.91 |            0.05 |        0.59 |              0.02 |              0.52 |                7.13 |           23 |
|     11 | topic    | crime                                         |    0.01 |      0.22 |         5 |      0.89 |            0.01 |        0.36 |              0.18 |              0.28 |                4.9  |           18 |
|     12 | semantic | production, estimate, scale, analyzing        |   -0.04 |      0.32 |         3 |      0.33 |            0.05 |        0.58 |              0.07 |              0.33 |                6.23 |            3 |
|     13 | topic    | physical education                            |   -0.07 |      0.26 |         2 |      1    |            0.02 |        0.19 |              0.58 |              0    |                2.06 |           11 |
|     14 | topic    | wildlife                                      |   -0.12 |      0.21 |         8 |      1    |           -0    |        0.17 |              0.35 |              0.17 |                3.93 |           23 |
|     15 | semantic | employees, train, action, develop             |   -0.13 |      0.35 |         3 |      0    |            0.05 |        0.78 |              0.17 |              0    |                5.65 |            3 |
|     16 | topic    | beverages                                     |   -0.21 |      0.16 |         7 |      0.92 |            0.03 |       -0.62 |              0.73 |              0    |                1.24 |           13 |
|     17 | semantic | customers, apply, check, claimants            |   -0.31 |      0.36 |         3 |      0.33 |           -0    |       -0.07 |              0.49 |              0    |                3.43 |            3 |
|     18 | topic    | economic                                      |   -0.36 |      0.04 |        11 |      0.32 |            0.06 |        0.56 |              0.08 |              0.16 |                6.19 |           19 |
|     19 | topic    | jewelry                                       |   -0.55 |      0.07 |         3 |      0.94 |           -0.02 |       -0.12 |              0.5  |              0    |                2.91 |           17 |
|     20 | semantic | parts, appliances, contact vendors, equipment |   -0.56 |      0.31 |         3 |      0    |           -0.04 |        0.05 |              0.57 |              0    |                2.8  |            3 |

Sub-clusters folded into a higher-ranked topic are listed in candidates.csv (column part_of).

### 1. drones / drone / drone technology

- Hosts: Civil engineers (2); Detectives and criminal investigators (2); Transportation, storage, and distribution managers (1); Construction managers (1); Compliance officers (1)
- Industries: Construction; Federal, State, and Local Government, excluding State and Local Government Schools and Hospitals and the U.S. Postal Service (OEWS Designation); Professional, Scientific, and Technical Services
- Distinctive skills/knowledge of hosts: Law and Government, Transportation, Geography, Systems Analysis, Systems Evaluation, Building and Construction
- Hot technologies over-represented in hosts: Procore software, Autodesk AutoCAD Civil 3D, Trimble SketchUp Pro, Autodesk Revit, Oracle Primavera Enterprise Project Portfolio Management
- Demand outlook: hosts BLS 2025-35: -17% to +18%; AI hours saved in hosts by 2030 (Phase 8, base): 4.2%
- Evidence (54 tasks, 2025.3-2025.3): Direct the use of drones and autonomous vehicles for efficient and cost-effective delivery of goods and inventory management. | Direct how drone technology is used for site inspections and progress monitoring, ensuring accurate and timely project completion. | Use emerging technologies, such as drones, for remote or automated inspections.
- Uncertainty: broader evidence. Emergence window: not estimated: needs SOC 2010/2018 history (unvalidated)

### 5. vital

- Hosts: Phlebotomists (2); Community health workers (1); Respiratory therapists (1); Emergency medicine physicians (1); Diagnostic medical sonographers (1)
- Industries: Health Care and Social Assistance; Federal, State, and Local Government, excluding State and Local Government Schools and Hospitals and the U.S. Postal Service (OEWS Designation); Administrative and Support and Waste Management and Remediation Services
- Distinctive skills/knowledge of hosts: Medicine and Dentistry, Biology, Therapy and Counseling, Psychology, Service Orientation, Customer and Personal Service
- Hot technologies over-represented in hosts: MEDITECH software, eClinicalWorks EHR software, Microsoft Office software, Microsoft Excel, Microsoft PowerPoint
- Demand outlook: hosts BLS 2025-35: -1% to +14%; AI hours saved in hosts by 2030 (Phase 8, base): 2.6%
- Evidence (12 tasks, 2025.6-2026.6): Collect information from individuals to compile vital statistics about the general health of community members. | Monitor patient's physiological responses to therapy, such as vital signs, arterial blood gases, or blood chemistry changes, and consult with physician if adverse reactions occur. | Perform medical procedures, such as administering oxygen, inserting and removing airways, taking vital signs, or giving emergency treatment, such as first aid or cardiopulmonary resuscitation (CPR).
- Uncertainty: moderate. Emergence window: not estimated: needs SOC 2010/2018 history (unvalidated)

### 6. monitor, aircraft, airport, airspace

- Hosts: Forestry and conservation science teachers, postsecondary (1); Special education teachers, secondary school (1); Airfield operations specialists (1)
- Industries: Educational Services; Transportation and Warehousing; Federal, State, and Local Government, excluding State and Local Government Schools and Hospitals and the U.S. Postal Service (OEWS Designation)
- Distinctive skills/knowledge of hosts: Education and Training, Geography, Instructing, Biology, Learning Strategies, English Language
- Hot technologies over-represented in hosts: Oracle Database, Adobe Photoshop, Microsoft SharePoint, SAP software, Microsoft Access
- Demand outlook: hosts BLS 2025-35: -0% to +8%; AI hours saved in hosts by 2030 (Phase 8, base): 4.0%
- Evidence (3 tasks, 2020.6-2025.6): Monitor students using personal electronics or school-issued technology. | Monitor and manage the operation of drones within the airport airspace to ensure safe aircraft operations. | Monitor research program budgets.
- Uncertainty: low evidence. Emergence window: not estimated: needs SOC 2010/2018 history (unvalidated)

### 7. interventions

- Hosts: Registered nurses (4); Physicians, all other (3); Psychologists, all other (2); 21-1014 (2); Paramedics (2)
- Industries: Health Care and Social Assistance; Federal, State, and Local Government, excluding State and Local Government Schools and Hospitals and the U.S. Postal Service (OEWS Designation); Administrative and Support and Waste Management and Remediation Services
- Distinctive skills/knowledge of hosts: Medicine and Dentistry, Biology, Therapy and Counseling, Psychology, Science, Sociology and Anthropology
- Hot technologies over-represented in hosts: eClinicalWorks EHR software, MEDITECH software, Epic Systems, R, SAS
- Demand outlook: hosts BLS 2025-35: +2% to +21%; AI hours saved in hosts by 2030 (Phase 8, base): 3.5%
- Evidence (15 tasks, 2024.6-2026.6): Provide airway management interventions including tracheal intubation, fiber optics, or ventilary support. | Perform diagnostic and therapeutic musculoskeletal procedures by using ultrasound guidance to identify conditions and conduct interventions, such as musculoskeletal injections. | Perform diagnostic and therapeutic guided interventions, including injections and ablations.
- Uncertainty: broader evidence. Emergence window: not estimated: needs SOC 2010/2018 history (unvalidated)

### 8. family members

- Hosts: 21-1011 (3); Marriage and family therapists (2); 21-1014 (2); Registered nurses (2); 29-2011 (2)
- Industries: Health Care and Social Assistance; Federal, State, and Local Government, excluding State and Local Government Schools and Hospitals and the U.S. Postal Service (OEWS Designation); Administrative and Support and Waste Management and Remediation Services
- Distinctive skills/knowledge of hosts: Medicine and Dentistry, Therapy and Counseling, Biology, Psychology, Sociology and Anthropology, Science
- Hot technologies over-represented in hosts: Henry Schein Dentrix, eClinicalWorks EHR software, Microsoft Teams, Zoom, MEDITECH software
- Demand outlook: hosts BLS 2025-35: +3% to +13%; AI hours saved in hosts by 2030 (Phase 8, base): 2.0%
- Evidence (18 tasks, 2020.6-2026.6): Provide clients or family members with information about addiction issues and about available services or programs, making appropriate referrals when necessary. | Counsel family members to assist them in understanding, dealing with, and supporting clients or patients. | Confer with family members or others close to clients to keep them informed of treatment planning and progress.
- Uncertainty: broader evidence. Emergence window: not estimated: needs SOC 2010/2018 history (unvalidated)

## Robustness (embedding dimension)

|   dim | top5                                                                                                                                                                                     |   n_candidates |
|------:|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------:|
|   100 | drones / drone / drone technology | patient, care, clinical symptoms, conditions hypotension | monitor, drones, operate, assess conditions | equipment, 3d, activities, adaptive | vital |             24 |
|   200 | drones / drone / drone technology | vital | monitor, aircraft, airport, airspace | interventions | family members                                                                        |             20 |
|   300 | drones / drone / drone technology | vital | interventions | safety equipment | family members                                                                                            |             16 |

## Known biases and limits

- O*NET re-reviews occupations on a cycle; recently dated statements reflect which occupations were reviewed, not only new work. Topics confined to one SOC family or seen only in re-reviewed statements are dropped; version-to-version comparison (needs older O*NET releases) is the proper fix.
- Health-care terms (vital, interventions, family members) rank because many health occupations were re-surveyed recently; treat them as review-cycle artifacts until the historical comparison exists.
- Job postings, patents, research and business-activity text are not available here (licensing/network); their interfaces are listed in data/catalog/emerging_signal_sources.yaml as unvalidated.
- Index weights are equal by assumption; they will be learned from 2010/2018 SOC emergence when available.
- Every run saves a dated vintage (reports/phase9/vintages/) for prospective scoring.