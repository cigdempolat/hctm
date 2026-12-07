# Step 4: Occupational task automation model

772 US occupations (131M workers, BLS May 2021) broken into O*NET tasks with AI exposure labels from Eloundou et al. (2023). Employment-weighted, 56% of tasks are exposed to LLMs or LLM-based tools.

## How it works

1. **Feasible**: tasks an LLM alone speeds up (E1) count from now; tasks needing agents and tools (E2) phase in as AI agents reach work-week tasks (timed by Step 3).
2. **Adopted**: organizations reorganize along an S-curve. Its speed starts from Step 2's history and is then fitted (Bayesian) to the survey series of US work hours saved by gen AI (about 2.1% in mid-2026).
3. **Jobs**: saved hours cut labor per unit of output, but cheaper output raises demand (elasticity by occupation group), and new kinds of work appear (a share of displaced jobs).

![Hours saved](hours_saved.png)

## Economy-wide by end-2030 (mean of 2,000 joint simulations per scenario, relative to a no-AI world at 2021 employment)

| scenario   |   Hours saved % |   Jobs displaced (M) |   Jobs gained in same occupations (M) |   New work (M) |   Net (M) |
|:-----------|----------------:|---------------------:|--------------------------------------:|---------------:|----------:|
| slow       |             5.5 |                  5.8 |                                     0 |            4.3 |      -1.5 |
| base       |             6.1 |                  6.4 |                                     0 |            3.6 |      -2.9 |
| fast       |             7.6 |                  8   |                                     0 |            3   |      -5   |

Base scenario (means of joint draws, so the parts add up): **6.4M jobs displaced**, 0.0M added back in the same occupations by higher demand, 3.6M in new kinds of work, net **-2.9M** (80% range -4.3M to -1.6M). Scenarios are reported separately; no cross-scenario average is given because scenario weights are assumptions.

## Biggest expected losses (occupations with 100k+ workers)

| Occupation                                        | Workers (2021)   | Tasks exposed   |   Hours saved 2030 % |   Jobs 2030 % |   p10 |   p90 |
|:--------------------------------------------------|:-----------------|:----------------|---------------------:|--------------:|------:|------:|
| Order Clerks                                      | 134k             | 100%            |                 11.9 |         -10.8 | -15.1 |  -8.5 |
| Bookkeeping, Accounting, and Auditing Clerks      | 1509k            | 100%            |                 11.9 |         -10.7 | -14.9 |  -8.5 |
| Insurance Claims and Policy Processing Clerks     | 218k             | 100%            |                 11.9 |         -10.7 | -14.9 |  -8.5 |
| Payroll and Timekeeping Clerks                    | 149k             | 100%            |                 11.9 |         -10.7 | -14.8 |  -8.5 |
| Legal Secretaries and Administrative Assistants   | 155k             | 100%            |                 11.7 |         -10.6 | -14.6 |  -8.3 |
| Loan Interviewers and Clerks                      | 239k             | 100%            |                 11.5 |         -10.5 | -14.1 |  -8.4 |
| Bill and Account Collectors                       | 213k             | 100%            |                 11.4 |         -10.4 | -14   |  -8.3 |
| Medical Secretaries and Administrative Assistants | 657k             | 100%            |                 11.5 |         -10.4 | -14   |  -8.3 |
| Dispatchers, Except Police, Fire, and Ambulance   | 194k             | 100%            |                 11.3 |         -10.3 | -13.8 |  -8.3 |
| Customer Service Representatives                  | 2787k            | 100%            |                 11.4 |         -10.3 | -13.8 |  -8.3 |

## Occupations where cheaper output raises demand enough to add jobs

None among large occupations in the median case; job growth comes from new kinds of work.

## Least exposed large occupations (500k+ workers)

| Occupation                                                    | Workers (2021)   | Tasks exposed   |   Hours saved 2030 % |   Jobs 2030 % |   p10 |   p90 |
|:--------------------------------------------------------------|:-----------------|:----------------|---------------------:|--------------:|------:|------:|
| Cooks, Fast Food                                              | 768k             | 0%              |                  0   |           0   |   0   |   0   |
| Maids and Housekeeping Cleaners                               | 723k             | 0%              |                  0   |           0   |   0   |   0   |
| Janitors and Cleaners, Except Maids and Housekeeping Cleaners | 2037k            | 0%              |                  0   |           0   |   0   |   0   |
| Laborers and Freight, Stock, and Material Movers, Hand        | 2729k            | 4%              |                  0.5 |          -0.4 |  -0.6 |  -0.3 |
| Landscaping and Groundskeeping Workers                        | 892k             | 5%              |                  0.5 |          -0.4 |  -0.5 |  -0.3 |
| Food Preparation Workers                                      | 783k             | 6%              |                  0.6 |          -0.5 |  -0.7 |  -0.4 |
| Industrial Truck and Tractor Operators                        | 758k             | 6%              |                  0.6 |          -0.5 |  -0.7 |  -0.4 |
| Packers and Packagers, Hand                                   | 585k             | 10%             |                  1.2 |          -1   |  -1.4 |  -0.8 |

![Movers](occupation_movers.png)

## By wage level

|   wage_quintile |   employment_m | median_wage_range   |   avg_exposed_share |   hours_saved_pct_2030 |   jobs_change_pct_2030 |
|----------------:|---------------:|:--------------------|--------------------:|-----------------------:|-----------------------:|
|               1 |          25.39 | $24,180-$30,000     |                0.27 |                   3.06 |                  -2.52 |
|               2 |          26.02 | $30,010-$37,770     |                0.46 |                   5.16 |                  -4.53 |
|               3 |          26.76 | $37,770-$49,720     |                0.48 |                   5.37 |                  -4.62 |
|               4 |          25.74 | $49,770-$77,250     |                0.72 |                   7.79 |                  -6.21 |
|               5 |          26.02 | $77,250-$202,180    |                0.85 |                   8.93 |                  -6.78 |

![Wage quintiles](wage_quintiles.png)

## Example: Data Scientists (15-2051)

| Task                                                                                                                                                                    | Type         | Exposure   | Automatable   |
|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-------------|:-----------|:--------------|
| Analyze, manipulate, or process large sets of data using statistical software.                                                                                          | nan          | E2         | 75%           |
| Apply feature selection algorithms to models predicting outcomes of interest, such as sales, attrition, and healthcare use.                                             | nan          | E1         | 75%           |
| Apply sampling techniques to determine groups to be surveyed or use complete enumeration methods.                                                                       | nan          | E1         | 75%           |
| Clean and manipulate raw data using statistical software.                                                                                                               | nan          | E1         | 75%           |
| Compare models using statistical performance metrics, such as loss functions or proportion of explained variance.                                                       | nan          | E1         | 75%           |
| Create graphs, charts, or other visualizations to convey the results of data analysis using specialized software.                                                       | nan          | E2         | 75%           |
| Deliver oral or written presentations of the results of mathematical modeling and data analysis to management or other end users.                                       | nan          | E2         | 50%           |
| Design surveys, opinion polls, or other instruments to collect data.                                                                                                    | nan          | E1         | 50%           |
| Identify business problems or management objectives that can be addressed through data analysis.                                                                        | nan          | E2         | 25%           |
| Identify relationships and trends or any factors that could affect the results of research.                                                                             | nan          | E2         | 75%           |
| Identify solutions to business problems, such as budgeting, staffing, and marketing decisions, using the results of data analysis.                                      | nan          | E2         | 50%           |
| Propose solutions in engineering, the sciences, and other fields using mathematical theories and techniques.                                                            | nan          | E1         | 50%           |
| Read scientific articles, conference papers, or other sources of research to identify emerging analytic trends and technologies.                                        | nan          | E2         | 75%           |
| Recommend data-driven solutions to key stakeholders.                                                                                                                    | nan          | E2         | 50%           |
| Test, validate, and reformulate models to ensure accurate prediction of outcomes of interest.                                                                           | nan          | E1         | 50%           |
| Write new functions or applications in programming languages to conduct analyses.                                                                                       | nan          | E1         | 75%           |
| Generate standard or custom reports summarizing business, financial, or economic data for review by executives, managers, clients, and other stakeholders.              | Core         | E2         | 75%           |
| Synthesize current business intelligence or trend data to support recommendations for action.                                                                           | Core         | E2         | 75%           |
| Maintain library of model documents, templates, or other reusable knowledge assets.                                                                                     | Core         | E1         | 75%           |
| Create business intelligence tools or systems, including design of related databases, spreadsheets, or outputs.                                                         | Core         | E1         | 75%           |
| Manage timely flow of business intelligence information to users.                                                                                                       | Core         | E2         | 75%           |
| Collect business intelligence data from available industry reports, public information, field reports, or purchased sources.                                            | Core         | E2         | 75%           |
| Analyze competitive market strategies through analysis of related product, market, or share trends.                                                                     | Core         | E2         | 50%           |
| Maintain or update business intelligence tools, databases, dashboards, systems, or methods.                                                                             | Core         | E1         | 75%           |
| Identify or monitor current and potential customers, using business intelligence tools.                                                                                 | Core         | E2         | 75%           |
| Disseminate information regarding tools, reports, or metadata enhancements.                                                                                             | Core         | E2         | 75%           |
| Provide technical support for existing reports, dashboards, or other tools.                                                                                             | Core         | E1         | 75%           |
| Identify and analyze industry or geographic trends with business strategy implications.                                                                                 | Core         | E2         | 50%           |
| Communicate with customers, competitors, suppliers, professional organizations, or others to stay abreast of industry or business trends.                               | Core         | E2         | 25%           |
| Create or review technical design documentation to ensure the accurate development of reporting solutions.                                                              | Core         | E1         | 75%           |
| Analyze technology trends to identify markets for future product development or to improve sales of existing products.                                                  | Core         | E2         | 50%           |
| Conduct or coordinate tests to ensure that intelligence is consistent with defined needs.                                                                               | Core         | E1         | 75%           |
| Document specifications for business intelligence or information technology reports, dashboards, or other outputs.                                                      | Supplemental | E1         | 75%           |
| Design and validate clinical databases, including designing or testing logic checks.                                                                                    | Core         | E1         | 75%           |
| Process clinical data, including receipt, entry, verification, or filing of information.                                                                                | Core         | E2         | 75%           |
| Generate data queries, based on validation checks or errors and omissions identified during data entry, to resolve identified problems.                                 | Core         | E2         | 75%           |
| Develop project-specific data management plans that address areas such as coding, reporting, or transfer of data, database locks, and work flow processes.              | Core         | E2         | 50%           |
| Monitor work productivity or quality to ensure compliance with standard operating procedures.                                                                           | Core         | E2         | 75%           |
| Prepare appropriate formatting to data sets as requested.                                                                                                               | Core         | E1         | 75%           |
| Design forms for receiving, processing, or tracking data.                                                                                                               | Core         | E1         | 75%           |
| Prepare data analysis listings and activity, performance, or progress reports.                                                                                          | Core         | E2         | 75%           |
| Confer with end users to define or implement clinical system requirements such as data release formats, delivery schedules, and testing protocols.                      | Core         | E2         | 50%           |
| Perform quality control audits to ensure accuracy, completeness, or proper usage of clinical systems and data.                                                          | Core         | E2         | 75%           |
| Analyze clinical data using appropriate statistical tools.                                                                                                              | Core         | E2         | 75%           |
| Evaluate processes and technologies, and suggest revisions to increase productivity and efficiency.                                                                     | Core         | E2         | 50%           |
| Develop technical specifications for data management programming and communicate needs to information technology staff.                                                 | Core         | E1         | 50%           |
| Write work instruction manuals, data capture guidelines, or standard operating procedures.                                                                              | Core         | E1         | 75%           |
| Track the flow of work forms, including in-house data flow or electronic forms transfer.                                                                                | Core         | E2         | 75%           |
| Supervise the work of data management project staff.                                                                                                                    | Core         | E2         | 25%           |
| Contribute to the compilation, organization, and production of protocols, clinical study reports, regulatory submissions, or other controlled documentation.            | Core         | E2         | 75%           |
| Read technical literature and participate in continuing education or professional associations to maintain awareness of current database technology and best practices. | Core         | E2         | 75%           |
| Train staff on technical procedures or software program usage.                                                                                                          | Core         | E2         | 50%           |
| Develop or select specific software programs for various research scenarios.                                                                                            | Supplemental | E1         | 50%           |
| Provide support and information to functional areas such as marketing, clinical monitoring, and medical affairs.                                                        | Supplemental | E2         | 50%           |

## Caveats

- Exposure labels are GPT-4 ratings from 2023; agents today can do more than those labels assume.
- Demand elasticities, labor share, pass-through and the new-work ratio are assumption ranges (see `labor/employment.py`).
- Physical automation by robots is not in this step; Step 5 adds it.
- Employment is 2021 levels; results are changes versus a world without AI, not forecasts of total jobs.