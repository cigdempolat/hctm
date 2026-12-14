# Phase 18 report - emerging occupation discovery V2

Embedder: **sbert:all-MiniLM-L6-v2**. Sentence-transformer embeddings (all-MiniLM-L6-v2, supplied locally because huggingface.co is blocked in the workspace). The earlier text-statistics (LSA) run is preserved in reports/phase18_lsa_fallback.

## 1. Labels: what counts as new work (DOT editions 1939-1991)
Entries were parsed from the transcribed Dictionary of Occupational Titles (Autor et al., Harvard Dataverse DQW8IP).
An entry is **new** only if its title (incl. alternate and cross-reference titles) never appeared before, it is not a
gender-neutral rename (1977: FOREMAN -> SUPERVISOR, -MAN -> WORKER; 620 cases) and its definition is
less similar to every earlier definition than 90% of those administrative renames (tau = 0.718, calibrated on
renames, not chosen by hand). 1991 transcription covers major groups 6-9 only.

| edition | first_edition | known | new | renamed_gender | reworded |
|---|---|---|---|---|---|
| 1939 | 13484 | 0 | 0 | 0 | 0 |
| 1949 | 0 | 6888 | 2699 | 34 | 1622 |
| 1965 | 0 | 5348 | 3937 | 37 | 2071 |
| 1977 | 0 | 8052 | 984 | 544 | 2489 |
| 1991 | 0 | 5585 | 126 | 5 | 377 |

Examples of new entries (1977): ANIMAL-HOSPITAL CLERK; STEAMING-CABINET TENDER; TEST ENGINEER, AGRICULTURAL EQUIPMENT; GROOVING -LATHE TENDER; YARD WORKER, USED BUILDING MATERIALS; CORRECTION OFFICER, HEAD; CHILLER TENDER; WELDER SETTER, ELECTRON-BEAM MACHINE; MICA-PLATE LAYER, HAND; VENEER GRADER; SUPERVISOR, SPRAY, LAWN AND TREE SERVICE; PLAYER-PIANO TECHNICIAN.

## 2. Predicting where new work appears (rolling origin; clusters of occupations at edition t -> new entries at t+1)
Primary metric fixed in VALIDATION_PROTOCOL before results: precision@20.

| origin | target_edition | method | n_clusters | precision_at_20 | spearman | auc_top_quintile |
|---|---|---|---|---|---|---|
| 1949 | 1965 | frequency | 281 | 0.150 | 0.135 | 0.662 |
| 1949 | 1965 | growth | 281 | 0.000 | 0.267 | 0.591 |
| 1949 | 1965 | host_past_emergence | 281 | 0.100 | 0.440 | 0.760 |
| 1949 | 1965 | v3_text_novelty | 281 | 0.050 | -0.074 | 0.448 |
| 1949 | 1965 | permutation_null | 281 | 0.050 | 0.018 | 0.539 |
| 1949 | 1965 | poisson_glm | 281 | 0.150 | 0.232 | 0.733 |
| 1949 | 1965 | poisson_gbm | 281 | 0.200 | 0.271 | 0.740 |
| 1965 | 1977 | frequency | 284 | 0.200 | 0.200 | 0.601 |
| 1965 | 1977 | growth | 284 | 0.200 | 0.243 | 0.633 |
| 1965 | 1977 | host_past_emergence | 284 | 0.200 | 0.351 | 0.620 |
| 1965 | 1977 | v3_text_novelty | 284 | 0.050 | 0.033 | 0.524 |
| 1965 | 1977 | permutation_null | 284 | 0.150 | -0.013 | 0.546 |
| 1965 | 1977 | poisson_glm | 284 | 0.200 | 0.245 | 0.619 |
| 1965 | 1977 | poisson_gbm | 284 | 0.050 | 0.230 | 0.552 |
| 1977 | 1991 | frequency | 162 | 0.050 | 0.085 | 0.457 |
| 1977 | 1991 | growth | 162 | 0.150 | 0.053 | 0.488 |
| 1977 | 1991 | host_past_emergence | 162 | 0.100 | 0.053 | 0.438 |
| 1977 | 1991 | v3_text_novelty | 162 | 0.150 | 0.042 | 0.574 |
| 1977 | 1991 | permutation_null | 162 | 0.200 | 0.042 | 0.596 |
| 1977 | 1991 | poisson_glm | 162 | 0.050 | 0.102 | 0.463 |
| 1977 | 1991 | poisson_gbm | 162 | 0.100 | 0.070 | 0.457 |

Mean over test transitions:

| method | precision_at_20 | spearman | auc_top_quintile |
|---|---|---|---|
| frequency | 0.133 | 0.140 | 0.574 |
| growth | 0.117 | 0.188 | 0.571 |
| host_past_emergence | 0.133 | 0.281 | 0.606 |
| permutation_null | 0.133 | 0.016 | 0.561 |
| poisson_gbm | 0.117 | 0.190 | 0.583 |
| poisson_glm | 0.133 | 0.193 | 0.605 |
| v3_text_novelty | 0.083 | 0.000 | 0.515 |

**Findings**
- Simple **past-emergence rule** (clusters that produced new work recently produce more): precision@20 gain vs permutation null
  [-0.13, 0.10], vs frequency [-0.12, 0.10], vs V3 text novelty
  [-0.07, 0.15] (95% CIs) -> **not validated** on the primary metric (precision@20): CIs against null, frequency and V3 novelty include 0; an earlier LSA-embedding run had validated it (precision@20 0.28), so the result is **not robust to the embedder**. Its rank correlation with realised new entries is still positive (mean Spearman in the table).
- Supervised Poisson models (GLM, gradient boosting) with size, growth, acceleration, industry diversity, technology
  terms and drift **do not beat** the best baseline (GLM +0.00, CI
  [-0.07, 0.08]) -> **not promoted, labelled experimental**.
- V3-style text novelty (centroid drift) performs like chance again, replicating the Phase 14 failure.

Label sensitivity (tau quantile) - conclusions unchanged:

| tau_quantile | tau | frequency | growth | host_past_emergence | permutation_null | poisson_gbm | poisson_glm | v3_text_novelty |
|---|---|---|---|---|---|---|---|---|
| 0.050 | 0.680 | 0.117 | 0.100 | 0.133 | 0.150 | 0.150 | 0.100 | 0.100 |
| 0.100 | 0.718 | 0.133 | 0.117 | 0.133 | 0.133 | 0.117 | 0.133 | 0.083 |
| 0.200 | 0.759 | 0.200 | 0.167 | 0.217 | 0.117 | 0.083 | 0.200 | 0.100 |

HDBSCAN check (brief's preferred clustering): with this embedding it labels 78-87% of entries as noise, too coarse to rank;
spherical k-means (entries/40 clusters) is used.

| origin | clusters | noise_share |
|---|---|---|
| 1939.000 | 88.000 | 0.776 |
| 1949.000 | 41.000 | 0.831 |
| 1965.000 | 39.000 | 0.874 |
| 1977.000 | 41.000 | 0.871 |

## 3. Persistence (durable new work vs transient titles)
New 1949 entries survive to 1965 at 52%; new 1965 entries survive to 1977 at 81%.
Logistic model AUC 0.72 vs definition length alone 0.68; difference CI
[0.027, 0.043] -> **promoted** (small but positive gain over definition length; the 1965->1977 survival base rate differs from training, so calibration is not claimed).

## 4. Contemporary check: O*NET title vintages 2015 -> 2020 -> 2026
| vintage | first_vintage | known | new | spelling_variant |
|---|---|---|---|---|
| 20 | 59505 | 0 | 0 | 0 |
| 25 | 0 | 48437 | 3558 | 460 |
| 31 | 0 | 48005 | 5424 | 720 |

| method | n_hosts | precision_at_20 | spearman | auc_top_quintile |
|---|---|---|---|---|
| frequency | 1012 | 0.000 | 0.149 | 0.552 |
| growth | 1012 | 0.100 | 0.064 | 0.599 |
| host_past_emergence | 1012 | 0.050 | 0.257 | 0.630 |
| past_emergence_share | 1012 | 0.050 | 0.160 | 0.589 |
| permutation_null | 1012 | 0.100 | 0.032 | 0.525 |

O*NET 'new' titles are largely curation (added synonyms and specialisations, e.g. 'Professional Surfer'), so the
past-emergence rule is **inconclusive** here (vs null CI [-0.15, 0.10]).
A valid contemporary label needs job-posting data (not available; listed as an optional download).

## 5. Where new job titles appear now (observed, 2020 -> 2026), annotated with the Phase 16 outlook
Ranking = past-emergence rule (see status; not validated on the primary metric with sentence embeddings, inconclusive on O*NET); technology-linked titles = keyword match;
demand = Phase 16 median change 2025-2030 (with new tasks, pooled scenarios). Descriptive, not a forecast.

| occupation | new_titles_2026 | tech_titles | tech_examples | change_median_pct | category |
|---|---|---|---|---|---|
| Computer Occupations, All Other | 109 | 33 | Cyber Systems Engineer; Cybersecurity Engineer (Cyber Engineer); Cybersecurity Specialist; Cloud Engineer; Cloud Security Architect; Cloud Security Engineer | 0.4 | mixed / stable |
| Registered Nurses | 75 | 0 |  | 3.9 | mixed / stable |
| Compliance Officers | 51 | 0 |  | 3.5 | mixed / stable |
| Business Operations Specialists, All Other | 48 | 9 | E-Commerce Digital Marketing Manager (Electronic Commerce Digital Marketing Manager); Cloud Security Consultant; Cyber Risk Consultant; Cybersecurity Analyst; Cybersecurity Associate; Cybersecurity Consultant | -1.2 | mixed / stable |
| Managers, All Other | 47 | 1 | Digital Project Manager | 3.7 | mixed / stable |
| Detectives and Criminal Investigators | 40 | 13 | Cybercrimes Investigator; AI Consultant (Artificial Intelligence Consultant); Cyber All Source Analyst (Cybersecurity All Source Analyst); Cyber Defense Forensics Analyst (Cybersecurity Defense Forensics Analyst); Cyber Exploitation Analyst (Cybersecurity Exploitation Analyst); Cyber Intel Analyst (Cybersecurity Intelligence Analyst) | -2.1 | mixed / stable |
| Information Security Analysts | 39 | 19 | Cloud Security Architect; Cloud Security Engineer; Cyber Defense Forensics Analyst; Cyber Intelligence Specialist; Cyber Operations Specialist; Cyber Policy and Strategy Planner | 4.4 | mixed / stable |
| Athletes and Sports Competitors | 36 | 0 |  | 7.9 | significantly more |
| Engineering Technologists and Technicians, Except Drafters, All Other | 33 | 0 |  | -5.8 | mixed / stable |
| Computer User Support Specialists | 32 | 1 | Cloud Operations Specialist | -0.3 | mixed / stable |
| Camera Operators, Television, Video, and Film | 32 | 2 | Commercial Drone Operator; Drone Camera Operator | -2.4 | mixed / stable |
| Computer Systems Analysts | 31 | 2 | Healthcare Analytics Consultant; Telehealth Nurse Educator | -0.1 | mixed / stable |
| Life, Physical, and Social Science Technicians, All Other | 30 | 3 | Commercial Drone Operator; Commercial Drone Technician; Drone Technician | 6.9 | significantly more |
| Engineers, All Other | 28 | 8 | Automation Designer; Robotic Process Automation Analyst; Robotics Controls Engineer; Robotics Engineering Intern; Robotics Researcher; Solar PV Engineer (Solar Photovoltaic Engineer) | -0.1 | mixed / stable |
| Physicians, All Other | 27 | 0 |  | 4.3 | mixed / stable |

## Status
| Component | Status |
|---|---|
| Past-emergence rule (cluster level) | NOT validated on the primary metric (not robust to embedder); rank correlation positive; inconclusive on O*NET 2015-2026 |
| Supervised emergence models | experimental (do not beat the best baseline) |
| Survival model | promoted: small gain over definition length (AUC 0.72 vs 0.68) |
| V3 text-novelty index | failed again (kept as baseline) |
| Emerging specialties in career recommendations | **not admitted** (no model passed promotion) |
