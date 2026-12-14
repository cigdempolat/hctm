# Phase 19 report - dynamic skill intelligence V2

## 1. Hierarchical taxonomy (O*NET 31.0 + ESCO 1.2.1)
| level | source | n |
|---|---|---|
| 1 | ESCO 1.2.1 | 454 |
| 1 | O*NET 31.0 | 62 |
| 2 | ESCO 1.2.1 | 3787 |
| 2 | O*NET 31.0 | 99 |
| 3 | ESCO 1.2.1 | 9719 |
| 3 | O*NET 31.0 Technology Skills | 8753 |

Level 1 foundational capabilities, level 2 professional competencies, level 3 specific technical skills (definitions in
`skills_v2/taxonomy.py`). 5,818 ESCO skill->skill essential/optional links are kept as prerequisite
relations (official classification). Level 2 -> level 3 links (which specific technologies are used where a competency
matters) are derived from occupation profiles and exclude ubiquitous tools (listed by > 25% of occupations).

## 2. Skill demand history 2015 -> 2020 -> 2025 (161 O*NET elements, 701 occupations on SOC 2018)
Demand index = employment-weighted importance; each period's change splits exactly into employment composition and
within-occupation intensity (O*NET profile revisions). See `element_demand_history.csv` and `within_occupation_changes_top.csv`.

## 3. Validation (origin 2020 -> realised 2020-2025; learned model trained 2015 -> 2020)
| method | spearman | mae | top20_precision |
|---|---|---|---|
| static | nan | 0.0079 | nan |
| momentum | 0.5060 | 0.0081 | 0.4000 |
| half_momentum | 0.5060 | 0.0062 | 0.4000 |
| composition_momentum | 0.2641 | 0.0072 | 0.2500 |
| ridge_origin_features | 0.2239 | 0.0112 | 0.2000 |
| rank_avg_momentum_ridge | 0.4235 | nan | 0.4000 |

- **Momentum works for broad competencies:** Spearman 0.51 vs permutation 95th percentile 0.15; beats
  composition-only momentum (the Phase 11 method, which failed) by CI [0.07, 0.41].
  Half momentum also beats 'no change' on error (MAE reduction CI [0.0006, 0.0026]).
- The ridge model on origin features (level, wage association, transferability, dispersion) is **worse** than momentum
  (CI [-0.46, -0.11]); the fixed rank average does not beat momentum. Not promoted.
- Why Phase 11 failed and this works: Phase 11 used 3-year composition-only momentum; the signal is mostly in
  within-occupation intensity (O*NET profile revisions), which persists across vintages.

Technologies (level 3; change in number of occupations listing a technology, 25.1 -> 31.0; names harmonised
across vintages, 95% of 2020 names resolved to 2026 names):
| method | spearman | mean_y_top50 | share_growing_top50 |
|---|---|---|---|
| frequency | 0.150 | -0.249 | 0.820 |
| momentum | 0.194 | -0.089 | 0.700 |
| hot_flag | 0.145 | -0.026 | 0.200 |
| diversity | 0.169 | -0.400 | 0.740 |
| user_wage | 0.059 | -0.018 | 0.060 |
| rank_avg_hot_momentum | 0.172 | -0.047 | 0.800 |

- Momentum is the best simple predictor (Spearman 0.19 vs permutation p95 0.02; beats
  frequency CI [0.014, 0.077]). The O*NET 'hot' flag (job-posting frequency) does **not**
  beat frequency. Signal is weak: use for direction, not magnitude.
- AI substitution / complementarity could not be backtested (exposure labels date from 2023): shown separately as
  scenario-conditioned columns from the Phase 16 unified model.

## 4. Outlook to 2030
Validated part = half of the 2020-2025 change (elements); scenario part = AI effect on element demand relative to the
average element (percentage points, Phase 16 draws, pooled scenarios and mechanisms; unvalidated).

Rising competencies:
| element_name | domain | change_2015_20 | change_2020_25 | forecast_change_2025_30 | ai_relative_pp_median | ai_relative_pp_p10 | ai_relative_pp_p90 |
|---|---|---|---|---|---|---|---|
| Staffing Organizational Units | activities | 0.0242 | 0.0355 | 0.0177 | -0.0460 | -0.2647 | 0.1225 |
| Explosive Strength | abilities | 0.0373 | 0.0266 | 0.0133 | 0.4971 | 0.0224 | 2.1591 |
| Providing Consultation and Advice to Others | activities | 0.0180 | 0.0243 | 0.0122 | -0.0069 | -0.2309 | 0.1940 |
| Developing Objectives and Strategies | activities | 0.0323 | 0.0242 | 0.0121 | -0.0005 | -0.1892 | 0.1550 |
| Working with Computers | activities | 0.0254 | 0.0242 | 0.0121 | -0.1669 | -0.8813 | 0.1300 |
| Administration and Management | knowledge | 0.0259 | 0.0237 | 0.0118 | -0.0734 | -0.3666 | 0.0667 |
| Analyzing Data or Information | activities | 0.0311 | 0.0220 | 0.0110 | -0.0652 | -0.3933 | 0.1260 |
| Trunk Strength | abilities | 0.0102 | 0.0218 | 0.0109 | 0.2334 | -0.1045 | 1.1534 |
| Wrist-Finger Speed | abilities | 0.0257 | 0.0198 | 0.0099 | 0.1340 | -0.0907 | 0.6328 |
| Training and Teaching Others | activities | 0.0181 | 0.0192 | 0.0096 | 0.0562 | 0.0222 | 0.1675 |
| Drafting, Laying Out, and Specifying Technical Devices, Parts, and Equipment | activities | 0.0206 | 0.0180 | 0.0090 | 0.2602 | 0.0130 | 0.7608 |
| Personnel and Human Resources | knowledge | 0.0174 | 0.0177 | 0.0089 | -0.0730 | -0.3701 | 0.0810 |
| Coaching and Developing Others | activities | 0.0218 | 0.0170 | 0.0085 | 0.0353 | -0.0134 | 0.1564 |
| Operating Vehicles, Mechanized Devices, or Equipment | activities | 0.0159 | 0.0167 | 0.0083 | 0.2260 | -0.1203 | 1.0439 |
| Guiding, Directing, and Motivating Subordinates | activities | 0.0170 | 0.0159 | 0.0079 | 0.0376 | -0.0590 | 0.1979 |

Declining competencies:
| element_name | domain | change_2015_20 | change_2020_25 | forecast_change_2025_30 | ai_relative_pp_median | ai_relative_pp_p10 | ai_relative_pp_p90 |
|---|---|---|---|---|---|---|---|
| Speed of Limb Movement | abilities | -0.0349 | -0.0292 | -0.0146 | 0.4240 | -0.2898 | 2.2480 |
| Finger Dexterity | abilities | -0.0303 | -0.0266 | -0.0133 | 0.1356 | -0.1058 | 0.6893 |
| Controlling Machines and Processes | activities | 0.0243 | -0.0154 | -0.0077 | 0.2034 | -0.0794 | 0.8824 |
| Establishing and Maintaining Interpersonal Relationships | activities | 0.0077 | -0.0147 | -0.0073 | -0.0242 | -0.2584 | 0.1497 |
| Performing for or Working Directly with the Public | activities | -0.0102 | -0.0129 | -0.0065 | -0.0233 | -0.2036 | 0.0946 |
| Hearing Sensitivity | abilities | -0.0101 | -0.0120 | -0.0060 | 0.1407 | 0.0182 | 0.5580 |
| Depth Perception | abilities | -0.0006 | -0.0119 | -0.0059 | 0.2534 | -0.0712 | 1.1835 |
| Selling or Influencing Others | activities | 0.0088 | -0.0118 | -0.0059 | -0.0920 | -0.4089 | 0.0445 |
| Operations Analysis | skills | -0.0039 | -0.0111 | -0.0056 | -0.0236 | -0.7002 | 0.5413 |
| Rate Control | abilities | 0.0105 | -0.0092 | -0.0046 | 0.4185 | -0.2646 | 2.0329 |

Obsolescence signal (declined in both periods and AI effect below average):
| element_name | domain | change_2015_20 | change_2020_25 | forecast_change_2025_30 | ai_relative_pp_median | ai_relative_pp_p10 | ai_relative_pp_p90 |
|---|---|---|---|---|---|---|---|
| Time Management | skills | -0.0012 | -0.0015 | -0.0007 | -0.0251 | -0.2106 | 0.0995 |
| Speech Recognition | abilities | -0.0063 | -0.0028 | -0.0014 | -0.0456 | -0.2619 | 0.0836 |
| Social Perceptiveness | skills | -0.0038 | -0.0034 | -0.0017 | -0.0060 | -0.1556 | 0.1663 |
| Communicating with People Outside the Organization | activities | -0.0068 | -0.0061 | -0.0030 | -0.1224 | -0.6604 | 0.1214 |
| Persuasion | skills | -0.0014 | -0.0073 | -0.0036 | -0.0733 | -0.4617 | 0.1934 |
| Negotiation | skills | -0.0003 | -0.0091 | -0.0046 | -0.0938 | -0.5413 | 0.1754 |
| Operations Analysis | skills | -0.0039 | -0.0111 | -0.0056 | -0.0236 | -0.7002 | 0.5413 |
| Performing for or Working Directly with the Public | activities | -0.0102 | -0.0129 | -0.0065 | -0.0233 | -0.2036 | 0.0946 |

Specific technologies gaining users (in demand in job postings per O*NET 31.0, not ubiquitous, listed in both vintages):
| label | r25 | r31 | momentum_25_31 | hot31 |
|---|---|---|---|---|
| Geographic information system GIS systems | 2.000 | 48.000 | 2.793 | False |
| Inventory management systems | 1.000 | 19.000 | 2.303 | False |
| Apache Spark | 1.000 | 13.000 | 1.946 | True |
| Atlassian Confluence | 2.000 | 20.000 | 1.946 | True |
| Patient management software | 1.000 | 10.000 | 1.705 | False |
| Magellan Firmware | 1.000 | 8.000 | 1.504 | False |
| Oracle HRIS | 1.000 | 8.000 | 1.504 | False |
| Enterprise application integration EAI software | 1.000 | 7.000 | 1.386 | False |
| Apple Safari | 4.000 | 18.000 | 1.335 | True |
| Border Gateway Protocol BGP | 1.000 | 6.000 | 1.253 | True |
| Adobe After Effects | 10.000 | 32.000 | 1.099 | True |
| Inventory control system software | 1.000 | 5.000 | 1.099 | False |
| NavisWorks Jetstream | 1.000 | 5.000 | 1.099 | False |
| Xactware Xactimate | 1.000 | 5.000 | 1.099 | False |
| Content management systems CMS | 1.000 | 4.000 | 0.916 | False |
| Guidance Software EnCase Enterprise | 1.000 | 4.000 | 0.916 | False |
| Microsoft Internet Information Services (IIS) | 1.000 | 4.000 | 0.916 | False |
| Order management software | 1.000 | 4.000 | 0.916 | False |
| Property management system PMS software | 1.000 | 4.000 | 0.916 | False |
| SystemVerilog | 1.000 | 4.000 | 0.916 | False |

Dropped from O*NET by 2026 (largest 2020 reach): Word processing software, Spreadsheet software, Computer aided design CAD software, Enterprise resource planning ERP software, Desire2Learn, Adobe Systems Adobe Flash, PHP: Hypertext Preprocessor, Microsoft Exchange Server, Computer aided manufacturing CAM software, Adobe Systems Adobe Fireworks, Internet browser software, Customer relationship management CRM software.

## 5. Specific competencies behind broad skills (examples)
| element_name | technology | lift | occupations |
|---|---|---|---|
| Installation | Insight Direct ServiceCEO | 0.446 | 5 |
| Installation | Estimating software | 0.442 | 5 |
| Installation | Maintenance management software | 0.320 | 9 |
| Installation | 1CadCam Unigraphics | 0.307 | 9 |
| Installation | Root cause analysis software | 0.290 | 6 |
| Programming | Network intrusion prevention systems NIPS | 0.425 | 6 |
| Programming | Interface definition language IDL | 0.421 | 6 |
| Programming | IBM DB2 | 0.415 | 5 |
| Programming | Snort | 0.399 | 7 |
| Programming | IBM Rational ClearCase | 0.398 | 6 |
| Customer and Personal Service | Poll Everywhere | 0.172 | 6 |
| Customer and Personal Service | Patterson Dental Supply Patterson EagleSoft | 0.164 | 5 |
| Customer and Personal Service | HEAT Software GoldMine | 0.152 | 5 |
| Customer and Personal Service | Voice over internet protocol VoIP system software | 0.142 | 16 |
| Customer and Personal Service | Plexis Software Plexis POS | 0.137 | 6 |
| Medicine and Dentistry | Prognosis Innovation Healthcare ChartAccess | 0.707 | 5 |
| Medicine and Dentistry | Patient management software | 0.702 | 10 |
| Medicine and Dentistry | Allscripts Professional EHR | 0.658 | 9 |
| Medicine and Dentistry | e-MDs software | 0.658 | 9 |
| Medicine and Dentistry | SOAPware EMR | 0.658 | 8 |
| Analyzing Data or Information | Aptech Systems GAUSS | 0.380 | 5 |
| Analyzing Data or Information | Insightful S-PLUS | 0.346 | 14 |
| Analyzing Data or Information | Golden Software Surfer | 0.310 | 6 |
| Analyzing Data or Information | Interface definition language IDL | 0.294 | 6 |
| Analyzing Data or Information | STATISTICA | 0.284 | 10 |

## Status
| Component | Status |
|---|---|
| Element demand direction (half momentum) | validated (2020-25) |
| Technology adoption direction (momentum) | validated, weak |
| Learned feature models, hot flag alone | not promoted |
| AI substitution / complementarity by skill | scenario-conditioned, unvalidated |
| ESCO prerequisites | official links; training durations **not** inferred from them |
