# Software Requirements Specification (SRS)

## 1. Introduction

### 1.1 Purpose
This document defines the requirements for a student project that analyzes retail transaction data using market basket analysis. The project will identify frequently purchased products and product associations, then present findings and practical suggestions in a Power BI report.

### 1.2 Project scope
The project covers one suitable public or anonymized transaction dataset. It includes basic data checks, data cleaning, product-frequency analysis, association-rule analysis using support, confidence, and lift, and presentation of results. It does not include a live recommendation system, individual customer predictions, controlled promotion testing, or demographic analysis unless suitable data is available.

### 1.3 Intended audience
This specification is for the student developing the project and the instructor or reviewer evaluating its outputs.

## 2. Overall Description

### 2.1 Users

| User | Needs |
|---|---|
| Student analyst | Import, check, prepare, analyze, and document the transaction data. |
| Instructor or reviewer | Review the methods, results, and whether the project meets its objectives. |
| Retail decision-maker (intended audience) | Understand the product associations and consider practical uses for them. |

### 2.2 Assumptions
- The selected dataset is publicly available or supplied in anonymized form, and its use is permitted for this academic project.
- The data contains at least a transaction or basket ID and a product name.
- A transaction can contain one or more products, and transaction IDs can be used to group products into baskets.
- Excel, Python, and Power BI are available to the student.
- The project analyzes observed patterns; it does not establish that an association causes a purchase.

### 2.3 Constraints
- The project uses one dataset selected for availability and suitability.
- Data quality and the detail available in the chosen dataset may limit the analysis.
- Analysis is limited to product-level patterns; customer demographics and individual-level predictions are out of scope unless suitable data is available.
- The project is planned for completion in six weeks.
- The results and report must be produced with Excel, Python, and Power BI.

## 3. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR1 | The project shall load a selected public or anonymized transaction dataset containing transaction IDs and product names. | Must |
| FR2 | The project shall inspect the dataset and report its row count, distinct transaction count, distinct product count, and missing values in required fields. | Must |
| FR3 | The project shall clean the data by addressing missing required values, duplicate records, and inconsistent product names, and document the actions taken. | Must |
| FR4 | The project shall group products by transaction ID to form baskets for analysis. | Must |
| FR5 | The project shall calculate product frequencies and identify the most frequently purchased products. | Must |
| FR6 | The project shall calculate frequent product combinations and report their support. | Must |
| FR7 | The project shall generate association rules and calculate support, confidence, and lift for each reported rule. | Mustz |
| FR8 | The project shall allow the analyst to set and document minimum support and confidence thresholds used to generate rules. | Should |
| FR9 | The project shall rank or filter association rules to help identify useful product associations. | Should |
| FR10 | The project shall present key product frequencies, combinations, rule measures, and findings in a Power BI report. | Must |
| FR11 | The project shall provide concise business suggestions based on the analysis and state that associations do not prove causation. | Must |
| FR12 | The project shall document the dataset source, preparation steps, analysis approach, and limitations in the final project report. | Must |

## 4. Non-Functional Requirements

| ID | Requirement | How it is measured |
|---|---|---|
| NFR1 | Reproducibility: the documented preparation and analysis steps shall allow the student to regenerate the reported results from the selected source dataset. | Re-run the documented workflow and compare the main counts and rule measures; values should match, subject to documented rounding. |
| NFR2 | Data integrity: cleaning shall not silently change or remove records. | A cleaning log records the number of rows before and after each cleaning step and explains each removal or correction. |
| NFR3 | Correctness: support, confidence, and lift shall be calculated consistently from the transaction baskets. | Manually verify the measures for at least three reported rules using their item and transaction counts. |
| NFR4 | Usability: report pages shall have clear titles, labels, and definitions for the measures shown. | Reviewer can identify the products, rule direction, and meaning of support, confidence, and lift without consulting code. |
| NFR5 | Performance: the workflow shall complete on the selected dataset using the student's available computer and chosen tools. | Record the dataset size and approximate processing time; the analysis completes without a crash or manual splitting not documented in the report. |
| NFR6 | Privacy: no direct personal identifiers shall be included in the analysis outputs. | Inspect the final cleaned dataset and report; confirm no names, emails, phone numbers, or other direct identifiers are present. |
| NFR7 | Traceability: reported results shall be linked to the source dataset and analysis settings. | Final report records the dataset source, cleaning notes, date or version, and selected thresholds. |

## 5. Data Requirements

### 5.1 Required fields

| Field | Requirement | Use |
|---|---|---|
| Transaction or basket ID | Required, non-empty for included records; should identify the basket consistently. | Groups products into a transaction. |
| Product name | Required, non-empty for included records; should identify a product consistently after cleaning. | Defines the items counted and analyzed. |

### 5.2 Optional fields
Date/time, quantity, price, category, or store may be used for additional summaries if present and suitable. They are not required for the core association analysis. Customer identifiers should not be used to identify individuals; demographic analysis is outside the core scope.

### 5.3 Data handling
The student shall record the dataset source and any license or usage conditions, preserve an unchanged source copy, and document data cleaning. Missing required fields, duplicate transaction-product rows, and inconsistent product labels shall be assessed and handled consistently. The final analysis dataset shall retain the transaction ID and cleaned product name needed to create baskets.

## 6. Acceptance Criteria

The project is accepted when all of the following are true:

1. A suitable dataset and its source are documented, and the dataset contains transaction IDs and product names.
2. The data preparation steps are recorded, including counts before and after cleaning and the handling of missing values, duplicates, and inconsistent product names.
3. Products are grouped into transaction baskets, and the project reports product frequencies and frequent combinations.
4. Association rules are reported with support, confidence, and lift, and the thresholds or selection method are documented.
5. At least three reported rules have their measures manually checked against transaction counts.
6. A Power BI report presents the main findings with readable labels and explanations of the measures.
7. The final report includes practical suggestions, data limitations, and a clear statement that observed associations do not prove cause and effect.
8. The final deliverables include the cleaned dataset, documented preparation and analysis, Power BI report, and short project report.
