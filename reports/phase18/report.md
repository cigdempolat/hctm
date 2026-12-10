# Phase 18 report - emerging occupation discovery V2

Embedder: **lsa:tfidf12+svd200** (sentence-transformer models could not be downloaded: huggingface.co is blocked in this
environment; the pipeline switches to them automatically when available and this report will be regenerated).

## 1. Labels: what counts as new work (DOT editions 1939-1991)
Entries were parsed from the transcribed Dictionary of Occupational Titles (Autor et al., Harvard Dataverse DQW8IP).
An entry is **new** only if its title (incl. alternate and cross-reference titles) never appeared before, it is not a
gender-neutral rename (1977: FOREMAN -> SUPERVISOR, -MAN -> WORKER; 620 cases) and its definition is
less similar to every earlier definition than 90% of those administrative renames (tau = 0.676, calibrated on
renames, not chosen by hand). 1991 transcription covers major groups 6-9 only.

| edition | first_edition | known | new | renamed_gender | reworded |
|---|---|---|---|---|---|
| 1939 | 13484 | 0 | 0 | 0 | 0 |
| 1949 | 0 | 6888 | 2096 | 34 | 2225 |
| 1965 | 0 | 5348 | 3305 | 37 | 2703 |
| 1977 | 0 | 8052 | 630 | 544 | 2843 |
| 1991 | 0 | 5585 | 125 | 5 | 378 |

Examples of new entries (1977): SUNGLASS-CLIP ATTACHER; BRUSH-HEAD MAKER; ROOF-TRUSS-MACHINE TENDER; SEMICONDUCTOR PROCESSOR; RUG-SAMPLE BEVELER; PANEL INSTALLER; SHOT-PEENING OPERATOR, TAPE CONTROL; LAUNDRY-MACHINE TENDER; STOCK-PARTS FABRICATOR; FOREST-PRODUCTS GATHERER; WELDER SETTER, ELECTRON-BEAM MACHINE; STEAM-DRIER TENDER.

## 2. Predicting where new work appears (rolling origin; clusters of occupations at edition t -> new entries at t+1)
Primary metric fixed in VALIDATION_PROTOCOL before results: precision@20.

| origin | target_edition | method | n_clusters | precision_at_20 | spearman | auc_top_quintile |
|---|---|---|---|---|---|---|
| 1949 | 1965 | frequency | 281 | 0.050 | 0.106 | 0.584 |
| 1949 | 1965 | growth | 281 | 0.000 | -0.053 | 0.540 |
| 1949 | 1965 | host_past_emergence | 281 | 0.200 | 0.480 | 0.756 |
| 1949 | 1965 | v3_text_novelty | 281 | 0.000 | -0.156 | 0.513 |
| 1949 | 1965 | permutation_null | 281 | 0.000 | -0.011 | 0.521 |
| 1949 | 1965 | poisson_glm | 281 | 0.250 | 0.249 | 0.670 |
| 1949 | 1965 | poisson_gbm | 281 | 0.100 | 0.500 | 0.744 |
| 1965 | 1977 | frequency | 284 | 0.100 | 0.070 | 0.611 |
| 1965 | 1977 | growth | 284 | 0.050 | 0.119 | 0.563 |
| 1965 | 1977 | host_past_emergence | 284 | 0.250 | 0.353 | 0.756 |
| 1965 | 1977 | v3_text_novelty | 284 | 0.050 | 0.023 | 0.561 |
| 1965 | 1977 | permutation_null | 284 | 0.000 | -0.082 | 0.432 |
| 1965 | 1977 | poisson_glm | 284 | 0.200 | 0.259 | 0.719 |
| 1965 | 1977 | poisson_gbm | 284 | 0.250 | 0.356 | 0.722 |
| 1977 | 1991 | frequency | 171 | 0.300 | 0.083 | 0.624 |
| 1977 | 1991 | growth | 171 | 0.150 | 0.164 | 0.587 |
| 1977 | 1991 | host_past_emergence | 171 | 0.400 | 0.312 | 0.716 |
| 1977 | 1991 | v3_text_novelty | 171 | 0.100 | 0.012 | 0.498 |
| 1977 | 1991 | permutation_null | 171 | 0.100 | -0.031 | 0.455 |
| 1977 | 1991 | poisson_glm | 171 | 0.250 | 0.143 | 0.662 |
| 1977 | 1991 | poisson_gbm | 171 | 0.300 | 0.207 | 0.701 |

Mean over test transitions:

| method | precision_at_20 | spearman | auc_top_quintile |
|---|---|---|---|
| frequency | 0.150 | 0.086 | 0.606 |
| growth | 0.067 | 0.076 | 0.563 |
| host_past_emergence | 0.283 | 0.382 | 0.743 |
| permutation_null | 0.033 | -0.042 | 0.469 |
| poisson_gbm | 0.217 | 0.354 | 0.722 |
| poisson_glm | 0.233 | 0.217 | 0.684 |
| v3_text_novelty | 0.050 | -0.041 | 0.524 |

**Findings**
- The best predictor is the simple **past-emergence rule** (clusters that produced new work recently produce more):
  precision@20 vs permutation null +[0.13, 0.35], vs frequency
  +[0.03, 0.27], vs V3 text novelty +[0.13, 0.35] (95% CIs exclude 0).
- Supervised Poisson models (GLM, gradient boosting) with size, growth, acceleration, industry diversity, technology
  terms and drift **do not beat** that rule (GLM -0.05, CI
  [-0.18, 0.07]) -> **not promoted, labelled experimental**.
- V3-style text novelty (centroid drift) performs like chance again, replicating the Phase 14 failure.

Label sensitivity (tau quantile) - conclusions unchanged:

| tau_quantile | tau | frequency | growth | host_past_emergence | permutation_null | poisson_gbm | poisson_glm | v3_text_novelty |
|---|---|---|---|---|---|---|---|---|
| 0.050 | 0.636 | 0.133 | 0.100 | 0.267 | 0.050 | 0.200 | 0.233 | 0.050 |
| 0.100 | 0.676 | 0.150 | 0.067 | 0.283 | 0.033 | 0.217 | 0.233 | 0.050 |
| 0.200 | 0.732 | 0.167 | 0.083 | 0.250 | 0.033 | 0.150 | 0.250 | 0.067 |

HDBSCAN check (brief's preferred clustering): in this embedding it labels 76-83% of entries as noise and finds 37-76
clusters, too coarse to rank; spherical k-means (entries/40 clusters) is used until sentence embeddings are available.

| origin | clusters | noise_share |
|---|---|---|
| 1939.000 | 76.000 | 0.789 |
| 1949.000 | 51.000 | 0.762 |
| 1965.000 | 37.000 | 0.826 |
| 1977.000 | 44.000 | 0.797 |

## 3. Persistence (durable new work vs transient titles)
New 1949 entries survive to 1965 at 52%; new 1965 entries survive to 1977 at 85%.
Logistic model AUC 0.69 vs definition length alone 0.68; difference CI
[-0.004, 0.028] -> **not promoted** (well-documented, longer definitions persist; nothing else adds).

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
past-emergence rule is **inconclusive** here (vs null CI [-0.15, 0.15]).
A valid contemporary label needs job-posting data (not available; listed as an optional download).

## 5. Where new job titles appear now (observed, 2020 -> 2026), annotated with the Phase 16 outlook
Ranking = past-emergence rule (validated on DOT, inconclusive on O*NET); technology-linked titles = keyword match;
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
| Past-emergence rule (cluster level) | validated on DOT 1949-1991; inconclusive on O*NET 2015-2026 |
| Supervised emergence models | experimental (do not beat the rule) |
| Survival model | experimental (does not beat definition length) |
| V3 text-novelty index | failed again (kept as baseline) |
| Emerging specialties in career recommendations | **not admitted** (no model passed promotion) |
