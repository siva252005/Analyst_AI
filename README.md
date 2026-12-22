<div align="center">

# 📊 AnalystAI

### A self-verifying AI agent for data analytics and business intelligence

**Calculate · Verify · Explain · Visualize · Provide evidence**

![Status](https://img.shields.io/badge/Status-In_development-orange?style=flat-square)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)

[Quick start](#quick-start) · [Example results](#example-results) · [Excel walkthrough](#excel-walkthrough) · [Tests](#tests) · [Roadmap](#roadmap)

</div>

## Overview

AnalystAI helps an analyst inspect a dataset before deciding what to clean. Upload a CSV or select an Excel worksheet to see missing values, repeated records, constant columns and unusual numeric values. Download a JSON profile to keep the results alongside the source file fingerprint.

**Phases 1–9 implemented.** Python, Pandas and DuckDB perform the calculations locally. The analytics tools work without a model or API key. An optional Ollama check tests local model generation. The application preserves the input and leaves cleaning decisions to the user.

The longer-term goal is to let users ask business questions in plain language, execute Python and SQL tools, verify metric definitions and calculations, and trace each finding back to the data. The local planner supports a limited set of questions. Approved calculations now include an arithmetic cross-check.

## Quick start

### 1. Get the project

```bash
git clone https://github.com/siva252005/Analyst_AI.git
cd Analyst_AI
python -m venv .venv
```

If you already have a local copy, open the project folder and use its existing virtual environment.

### 2. Activate the environment

**Windows Command Prompt**

```cmd
.venv\Scripts\activate
```

**Linux or macOS**

```bash
source .venv/bin/activate
```

### 3. Install dependencies and launch

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501) or the local URL printed in the terminal. Upload [sales.csv](tests/fixtures/sales.csv) for a first run. Select **5** preview rows and confirm that the profile still covers all **8** records.

## Example results

The synthetic sales sample contains a repeated order, a missing city and an empty notes column.

| Check | Result | What to investigate |
|---|---:|---|
| Table size | 8 rows × 5 columns | The header is excluded from the row count. |
| Missing cells | 9 | One City value and all eight Notes values are missing. |
| Extra duplicate rows | 1 | Order D appears twice with the same values. |
| Constant columns | 1 | Every Channel value is Online. |
| Empty columns | 1 | Notes has no observed values. |
| Mean and median sales | 93.75 and 40 | The large order raises the mean. |
| Potential outliers | 1 | Sales of 500 exceed the upper limit of 90. |
| Quality score | **80.5 / 100** | Completeness is 77.5% and row uniqueness is 87.5%. |

A large sale could be legitimate. The profiler flags it for review and keeps it in the statistics.

## Excel walkthrough

An Excel workbook is one file containing one or more worksheets. AnalystAI profiles **one selected worksheet at a time**. It does not combine worksheets.

1. Upload a local `.xlsx` workbook. The **Select an Excel worksheet** dropdown appears.
2. Choose a sheet and check the row count, columns and profile.
3. Expand **View complete file metadata** to see `sheet_name` and `file_hash`.
4. Switch sheets. The selected name and profile change. The SHA-256 remains the same because it covers the entire uploaded workbook.
5. Use **Download profile (JSON)** to save the selected sheet's results. Rename the download before exporting another sheet.

The optional Phase 2 test workbook, `02_multi_sheet.xlsx`, has these expected results. It is a local test file and is not required to run the app.

| Worksheet | Rows | Columns | Missing cells | Expected result |
|---|---:|---:|---:|---|
| Sales | 25 | 5 | 2 | Score **98.88**. ORD-007 lacks Sales and ORD-012 lacks Quantity. |
| Customers | 4 | 3 | 1 | Score **94.17**. Customer C003 lacks Region. |
| Empty_Sheet | 0 | 5 headers | — | Validation stops before profiling because there are no data rows. |

The Customers sheet contains text only, so the numeric summary is skipped. The Sales worksheet and the eight-row CSV example are separate datasets.

## Implemented features

### Phase 1 — Application foundation

- Modular Streamlit interface with CSV and Excel uploads.
- Dataset preview, row and column counts, missing cell count and Pandas data types.

### Phase 2 — Data ingestion and traceability

- Accepts `.csv` and `.xlsx` files up to 50 MiB (52,428,800 bytes).
- Rejects zero-byte uploads and tables without data rows.
- Tries UTF-8 with optional BOM, UTF-8, CP1252 and Latin-1 for CSV input. A successful fallback can still misread characters, so check the preview.
- Records file metadata, the selected worksheet or CSV decoder, and a SHA-256 fingerprint of the original bytes.

### Phase 3 — Automated profiling

- Reports missing counts, percentages and distinct non-missing values for each column.
- Classifies columns as numeric, categorical/text, Boolean, datetime or empty.
- Counts every extra copy of an identical full row. Repeated IDs alone do not establish duplicate rows.
- Calculates numeric summaries, flags potential outliers and exports a JSON report containing the summary, column profiles, numeric results, rules and source metadata.

### Phase 4 — Intelligent data cleaning

Rule-based recommendations flag issues such as missing values, extra duplicate rows, empty or constant columns, whitespace and potential outliers. Choose what to change and review a preview before approving a separate copy.

1. Upload [sales.csv](tests/fixtures/sales.csv). Select **Remove exact duplicate rows** and drop **Notes**.
2. Edit **City**, choose **Custom** for missing values and enter **Unknown**. Keep Sales and Channel unchanged.
3. Select **Approve and apply to a copy**. Review the results and download the approved data or report.

| Metric | Before | After |
|---|---:|---:|
| Rows | 8 | 7 |
| Columns | 5 | 4 |
| Missing cells | 9 | 0 |
| Extra duplicate rows | 1 | 0 |
| Potential numeric outliers | 1 | 1 |
| Quality score | 80.5 | 100 |

The score rose **19.5 points**, a **24.22% relative increase** (point difference divided by the original score). If the original score is zero, the relative change is undefined. The sale of 500 remains flagged. A perfect completeness and uniqueness score cannot establish accuracy.

**Cleaning controls.** Remove exact duplicate rows, drop selected columns, trim text, convert text to numbers or ISO dates, fill missing values with a single mode, mean, median or custom value where supported, and keep, cap or remove potential outliers. Operations run in selection order after duplicate and column removal. Each new preview starts from the original table.

**Approval and history.** Changing the plan invalidates the current approval and hides the downloads until a new copy is approved. The JSON report includes the original source metadata, before and after metrics, UTC approval times and action summaries for the current workbook sheet or CSV. History is session-only. Download it before resetting, changing sources or closing the session. Reports can include sensitive replacement values.

**Exports.** Cleaned CSV and Excel contain the approved table only, without the Pandas index. CSV prefixes formula-like text with an apostrophe to reduce spreadsheet interpretation. Excel stores these values as literal text. The exported workbook contains one cleaned sheet. The original file stays unchanged.

### Phase 5 — Exploratory data analysis

Use **Analysis source** to switch between the original upload and the approved copy. Without an approved copy, the application analyzes the original table.

- Explore one column using Plotly histograms, box plots, frequency tables and bar charts. Numeric summaries include sample skewness and excess kurtosis.
- Enable **Compare columns** to explore pairwise correlations, scatter plots colored by a third variable, grouped statistics and category cross-tabulations.
- **Automated findings and report** summarizes the active table independently of the chart selection. Choose a grouping and measure to compare group means. Open **View supporting calculations** to check counts, denominators, distributions and correlations.
- Download **HTML** for an offline report with findings and tables or **JSON** for structured evidence. Interactive charts stay in the app. Reports may include category labels, source filename and worksheet. Review them before sharing.

#### Reproduce a finding

Upload [retail.csv](tests/fixtures/retail.csv) and select City and Sales in the report controls. The 240 synthetic orders have mean sales of 985. Chennai has the highest city mean at 1,062 from 60 rows. All four cities tie on order count. Online accounts for 131 of 240 rows (54.58%). Sales and Cost have the strongest screened correlation (r = 0.9780, 240 pairs). The sample was generated with related sales and cost values.

#### Interpretation rules

- Use up to ten numeric fields for the report. If the table has more, the first ten are selected initially. Numeric identifiers may need exclusion.
- Frequency rankings include text and Boolean fields with up to 20 distinct non-missing values. Shares exclude missing entries and tied leaders are reported together.
- Positive skew above 0.5 is labeled right-skewed and negative skew below −0.5 is labeled left-skewed. Other defined values are labeled low skew. These are descriptive conventions.
- Correlations use finite pairs, with at least three pairs for the matrix. Strong relationships require at least ten pairs and absolute Pearson r of 0.70 or higher. These thresholds are screening choices. Correlation cannot prove causation.
- The original file fingerprint stays the same after cleaning. The source label and approval timestamp distinguish the approved copy. The separate cleaning report contains the action history.

### Phase 6 — Business analytics engine

The **Business KPIs** section uses the same original or approved table as exploratory analysis. Matching column names suggest roles. Review the suggestions and select any ambiguous fields manually. Choose **Skip** to exclude a role. DuckDB runs SQL summaries locally. Compare groups and export the results in HTML and JSON.

- Use row amounts in one currency. Do not sum unit prices or order totals repeated on each line.
- Orders and customers count distinct IDs after trimming spaces. Average order value divides total sales by distinct orders.
- Sales less cost subtracts total cost from total sales. Margin divides this difference by positive total sales and multiplies by 100. The interpretation depends on what the cost column includes.
- Missing IDs or invalid amounts suppress dependent measures. Duplicate rows contribute to totals until removed in an approved copy. Calculations use floating point and display two decimal places.
- Try [order_lines.csv](tests/fixtures/order_lines.csv). Four rows represent three orders, two customers, sales of 450 and an average order value of 150. With [retail.csv](tests/fixtures/retail.csv), expect 240 orders, sales of 236,400 and an average order value of 985.

#### SQL analytics with DuckDB

Ensure `duckdb` is in requirements.txt and run `python -m pip install -r requirements.txt`. Turn on **Run SQL analytics** below the KPI cards. Choose **Overall** or a grouping field. Expand **View SQL and column mapping** to inspect the query and its input aliases.

The query reads a temporary in-memory table using the selected dataset and valid KPI fields. It includes missing group labels and sorts groups by descending sales, or row count if sales is unavailable. Each group counts distinct IDs separately. An order spanning two groups can count once in each. Margin is blank for nonpositive sales. These SQL calculations share the KPI input preparation and do not independently validate the field choices.

Try [sql_orders.csv](tests/fixtures/sql_orders.csv). Five lines represent four orders, three customers and 450 in sales. Average order value is 112.50. Group by City to see Chennai (250), Salem (200) and a missing label (0). The last group has cost 10 and no defined margin.

#### Compare groups and export results

Enable **Run SQL analytics** and choose a grouping. Under **Business comparisons and reports**, select **Rank by**, **Group A** and **Baseline B**. Overall mode exports the summary without a pair comparison.

- The largest value ranks first, even for cost. A higher rank does not always indicate better performance. Ties share the same rank and missing measures remain unranked.
- Difference = A − B. Relative difference = 100 × (A − B) / B for positive baselines. Margin comparisons use percentage points.
- Try [comparison.csv](tests/fixtures/comparison.csv) with Region and total_sales. North leads with 200. East and South tie at 160. West has zero sales. North is 25% above East, while East is 20% below North.
- Reports cover up to 2,000 groups. HTML and JSON include the source details, overall KPIs, SQL, mappings, results, warnings and selected comparison. Review sensitive labels before sharing. The fingerprint identifies the original upload. Phase 9 checks approved Ask AnalystAI calculations.

### Phase 7 — Local model, question planning and explanations

The sidebar can test a local model before a dataset is uploaded. The application sends a fixed two-word response request to Ollama on the Streamlit host. The test never includes dataset contents. The displayed result records the last test. Question planning is available after upload. After approval, the app can explain the calculated result.

1. Install [Ollama for Windows](https://ollama.com/download/windows) on the computer running Streamlit. Open Ollama and a new Command Prompt.
2. Download [Qwen2.5 1.5B](https://ollama.com/library/qwen2.5:1.5b) with `ollama pull qwen2.5:1.5b`. Check the installed model using `ollama list`.
3. Launch AnalystAI and click **Test AI connection** in the sidebar. A complete, nonempty assistant reply confirms generation. The exact wording may vary.
4. If the service is offline, open Ollama and retry. If it times out, close memory-intensive apps and retry. Analytics remain available without Ollama.

The automated connection tests use simulated responses. Run the sidebar check separately to verify your actual installation.

#### Ask AnalystAI

Upload [retail.csv](tests/fixtures/retail.csv) and check the business KPI mappings. Scroll to **Ask AnalystAI** below SQL analytics. Enter one question and click **Generate plan**. Check action, metric, grouping and active table before choosing **Run approved plan**. For comparisons, confirm the two group selections in the desired order.

| Example question | Expected result |
|---|---|
| What are total sales? | 236,400 |
| Which city has the highest revenue? | Chennai, 63,720 |
| Which city has the lowest sales? | Madurai, 55,770 |
| Show total sales by category. | Home 92,160, Office 82,800, Books 61,440 |
| Compare Home and Office sales by Category. | Home minus Office = 9,360 |
| Which city has the most orders? | Four cities tied at 60 orders each |

The local model receives your typed question, available KPI names and eligible column headers. No dataset rows are attached. The planner offers up to 40 grouping headers with up to 2,000 distinct values each. Questions can contain sensitive information. Use appropriate examples.

The planner validates allowed fields and operations. Python reads overall KPIs and fixed DuckDB queries calculate grouped results. Model-generated SQL or code is never executed. Rankings omit missing labels and undefined values. Comparison differences use first minus second. All rows of the chosen table are in scope. Filters, date ranges and forecasts are unsupported. A model can still misunderstand a question, so rephrase any incorrect proposal. Automated tests simulate the model. Check your installed model separately.

#### Explain an approved result

Select **Explain result** after **Run approved plan**. The approved table stays visible. **Calculation evidence** shows the source, input row count, metric definition, approved plan, column mapping, original file fingerprint and available approval details. For grouped results, expand the supporting SQL to see the query before the final selection.

Ollama chooses between predefined openings and supporting facts using the question, action, metric and allowed options. Python inserts labels and figures from the approved result. The explanation request does not attach calculated rows. Anything typed in the question is included. Free-form model replies are discarded. When the model is unavailable or its selection is invalid, a labelled Python summary appears for the existing result. Generating a new question plan still needs Ollama.

- Compare Home and Office sales by Category on retail.csv. Check the evidence for 92,160 minus 82,800 = 9,360, or 11.30% relative to Office.
- Rankings preserve ties. Relative differences need a positive baseline and margin differences use percentage points.
- Change the question to clear the previous answer. Generate and approve a fresh plan for a new question.
- These summaries describe the calculations. They do not establish causes or independently verify the approved plan. Phase 9 checks approved Ask AnalystAI calculations.

### Phase 8 — Agent orchestration

Upload [agent_orders.csv](tests/fixtures/agent_orders.csv), confirm the KPI mappings and enable **Agent mode** under **Ask AnalystAI**. The toggle starts off so the manual controls remain available. The SQL analytics toggle can stay off.

1. Ask “Which city has the highest sales?” and select **Generate plan**.
2. Check for highest, Total sales and City. Check the planned tool. If the plan is wrong, rephrase the question.
3. Select **Approve and run agent**. The app validates the approved action, uses a registered calculation and prepares an explanation. Expect Chennai with 300. Open the supporting SQL and calculation evidence.
4. Open **Agent history** to see the steps. Save the JSON before switching tables if needed.

| Question | Expected result |
|---|---|
| What are total sales? | 700 using the Python KPI |
| How many unique orders are there? | 4 distinct IDs across 5 rows |
| Which city has the lowest sales? | Madurai and Salem tied at 200 |
| Compare Home and Books sales by Category. | Home 500 minus Books 200 gives 300 |
| Show total sales by City. | Chennai 300, Madurai 200, Salem 200 |

The registry supports one approved analytical request per run. It maps overall requests to a Python KPI and grouped requests to fixed DuckDB queries. The application then prepares evidence and an explanation. It executes fixed tools and checks approved figures before explaining them.

If Ollama stops after planning, an approved calculation can still produce a fallback summary. **Retry explanation** reuses the existing result after Ollama restarts. Planning failures require a new plan. The session keeps up to 20 events, including failed plans and retries. A change of source, worksheet, approval, or KPI mapping resets the history when the planner processes the new context. **Clear agent history** removes the log, leaving the current result visible. Exported history contains questions, selected groups and source details. Review it before sharing.

### Phase 9 — Self-verification engine

Every approved **Ask AnalystAI** calculation in manual or agent mode runs a Python recalculation over the active table and a DuckDB summary. Both share the selected table, column mapping and metric definition. Python uses direct sums and distinct ID sets. The SQL check reuses the grouped analytics query. The gate compares engine values, returned groups, ties, selected order and comparison differences before enabling an explanation.

| Status | Behavior |
|---|---|
| Verified | The arithmetic agrees. The result and explanation are available. |
| Mismatch | A value or group check failed. Review the diagnostic evidence before retrying. |
| Unverified | A check could not finish or no defined value could be checked. Review the input and rerun. |

Counts and labels must agree exactly. Other values allow an absolute difference of 0.000001. Undefined margins remain null when sales are nonpositive. Both engines must agree on undefined cells. If no values are defined, the check cannot pass. Rankings preserve exact ties. A primary calculation that fails before verification can start displays its own error.

Open **Verification evidence** to preview up to 20 checks and download the full JSON. The report contains the source context, groups, plan, mapping, timestamp and SQL. Review it for sensitive information before sharing. The verification status applies to the approved calculation only. It cannot validate source accuracy, inferred intent, business definitions, prose or the standalone dashboards and exports.

#### Reproduce the checks

Upload [verification.csv](tests/fixtures/verification.csv) with Ollama running. Check the proposed operation and metric before approving.

| Question | Expected result |
|---|---|
| What are total sales? | 450 |
| How many unique orders are there? | 4 across 5 rows |
| What is the average order value? | 112.50 |
| Which city has the highest sales? | Chennai and Salem, 200 each |
| Compare Home and Books sales by Category. | 320 minus 130 = 190 |
| Show margin by City. | Coimbatore has zero sales and an undefined margin |

Run `python -m unittest discover -s tests -p test_verification.py -v` for 12 checks. Tests deliberately simulate a wrong result, lost ties, reversed groups, an incorrect difference and an unavailable engine. Production data is unchanged.

## How the calculations work

### Quality score

The project gives completeness a 70% weight and full-row uniqueness a 30% weight. These are design choices for this prototype.

| Component | Calculation | Sales CSV example |
|---|---|---|
| Completeness | 100 × (1 − missing cells / total cells) | 100 × (1 − 9/40) = 77.5% |
| Uniqueness | 100 × (1 − extra duplicate rows / total rows) | 100 × (1 − 1/8) = 87.5% |
| Score | 0.70 × completeness + 0.30 × uniqueness | **80.5** |

The calculation uses unrounded proportions and rounds the final score to two decimals. A table can score 100 and still contain outliers or incorrect entries.

### Numeric statistics and outliers

The profiler uses finite values for the minimum, maximum, mean, median, quartiles and sample standard deviation. It reports infinite values separately. With at least four finite values, it computes the interquartile range (IQR).

```text
IQR         = Q3 − Q1
Lower limit = Q1 − 1.5 × IQR
Upper limit = Q3 + 1.5 × IQR
```

Values strictly outside the limits are flagged. For the sample sales CSV, Q1 is 27.5 and Q3 is 52.5. The limits are −10 and 90. A blank outlier count indicates a skipped check. Zero means the check ran and found no outliers.

## Current architecture

```mermaid
flowchart TD
    A[Upload file] --> B{Validate size and format}
    B -->|CSV| C[Try text encodings]
    B -->|XLSX| D[Select worksheet]
    B -->|Invalid| E[Show error]
    C --> F{Data rows available?}
    D --> F
    F -->|No| E
    F -->|Yes| G[Full DataFrame]
    G --> H[Preview selected rows]
    G --> I[Profile all rows]
    G --> J[Metadata and file hash]
    I --> K[Display profile]
    I --> L[JSON export]
    J --> L
    I --> M[Review cleaning suggestions]
    M --> N[Preview changes]
    N --> O{Approved?}
    O -->|Revise| M
    O -->|Yes| P[Compare original and copy]
    P --> Q[Download data and history]
    G --> R[Select analysis source]
    P --> R
    R --> S[Interactive charts]
    R --> T[Automated findings]
    T --> U[HTML and JSON reports]
```

## Tests

Run 107 tests covering profiling, cleaning, single-column analysis, relationships, EDA reports, business KPIs, SQL summaries, planning, explanations, agent orchestration and numerical verification from the project root with the virtual environment active.

```bash
python -m unittest discover -s tests -v
```

The tests cover scoring, column classification, descriptive statistics, text-only and small tables, zero IQR, empty input, special data types and preservation of the input DataFrame. Cleaning tests cover approvals, history, reset, outliers, and reopening exported data. Worksheet switching and saving downloads in a browser are separate manual checks.

| Synthetic dataset | Expected behavior |
|---|---|
| [sales.csv](tests/fixtures/sales.csv) | Score 80.5, nine missing cells and one extra duplicate |
| [text.csv](tests/fixtures/text.csv) | Text profile without a numeric summary |
| [small.csv](tests/fixtures/small.csv) | Mean price of 18 and no outlier check |
| [flat.csv](tests/fixtures/flat.csv) | Zero IQR and one flagged value of 1,000 despite a score of 100 |

## Project structure and tools

| File | Responsibility |
|---|---|
| [app.py](app.py) | Streamlit upload, preview, worksheet selection and profile display |
| [core/data_loader.py](core/data_loader.py) | File checks, CSV decoding, OpenPyXL workbook reading and SHA-256 hashing |
| [core/profiler.py](core/profiler.py) | Pandas and NumPy calculations, report display and JSON export |
| [core/cleaning_recommender.py](core/cleaning_recommender.py) | Rule-based suggestions and priority filters |
| [core/cleaner.py](core/cleaner.py) | Preview, approval and session history |
| [core/cleaning_report.py](core/cleaning_report.py) | Quality comparison and CSV, XLSX and JSON exports |
| [core/business_report.py](core/business_report.py) | Rankings, differences and offline HTML and JSON reports |
| [tests/test_business_report.py](tests/test_business_report.py) | Ranking, export and interface tests |
| [core/sql_analytics.py](core/sql_analytics.py) | DuckDB overall and grouped summaries |
| [tests/test_sql_analytics.py](tests/test_sql_analytics.py) | SQL results and source selection |
| [core/explanations.py](core/explanations.py) | Controlled AI-assisted summaries and calculation evidence |
| [tests/test_explanations.py](tests/test_explanations.py) | Ties, differences, invalid replies, fallback and reset |
| [core/verification.py](core/verification.py) | Recalculation, comparison, publication gate and JSON evidence |
| [tests/test_verification.py](tests/test_verification.py) | Agreement, injected errors, ties, missing values and UI recovery |
| [core/agent.py](core/agent.py) | Tool registry, approved workflow, fallback and session history |
| [tests/test_agent.py](tests/test_agent.py) | Routing, approvals, ties, failure recovery and history checks |
| [core/query_planner.py](core/query_planner.py) | Local structured plans and user-approved execution |
| [tests/test_query_planner.py](tests/test_query_planner.py) | Model response checks, calculations and review flow |
| [core/llm_client.py](core/llm_client.py) | Local Ollama connection and fixed prompt check |
| [tests/test_llm_client.py](tests/test_llm_client.py) | Offline model connection and sidebar tests |
| [core/business.py](core/business.py) | Field suggestions, metric calculations and business KPI cards |
| [tests/test_business.py](tests/test_business.py) | Column mapping, invalid inputs, KPI and source selection checks |
| [core/univariate.py](core/univariate.py) | Source selection and single-column charts |
| [core/relationships.py](core/relationships.py) | Group comparisons and correlations |
| [core/eda_report.py](core/eda_report.py) | Rule-based findings and offline reports |
| [tests/test_univariate.py](tests/test_univariate.py) | Single-column checks |
| [tests/test_relationships.py](tests/test_relationships.py) | Comparison checks |
| [tests/test_eda_report.py](tests/test_eda_report.py) | Findings, exports and source switching |
| [tests/test_cleaning.py](tests/test_cleaning.py) | Cleaning and export checks |
| [tests/test_profiler.py](tests/test_profiler.py) | Automated checks using Python unittest |
| [tests/fixtures/](tests/fixtures/) | Synthetic CSV samples |
| [requirements.txt](requirements.txt) | Python dependencies |
| [.gitignore](.gitignore) | Git exclusions for local data, environments and generated files |

## Interpretation limits

- Missing values follow Pandas parsing rules. Whitespace can remain a text value.
- One distinct non-missing value indicates a constant column. Zero indicates an empty column.
- Dates loaded as strings remain text, and numeric identifiers may appear in the statistical summary.
- A matching file fingerprint links reports to the same input bytes. It cannot establish that the records or business assumptions are correct.

## Roadmap

| Phase | Module | Status |
|---:|---|---|
| 1 | Project setup | ✅ Completed |
| 2 | Advanced data ingestion | ✅ Completed |
| 3 | Automated data profiling | ✅ Completed |
| 4 | Intelligent data cleaning with approval and change history | ✅ Completed |
| 5 | Exploratory data analysis | ✅ Completed |
| 6 | Business KPIs, SQL analytics and comparison reports | ✅ Completed |
| 7 | Large language model integration | ✅ Completed |
| 8 | Agent orchestration | ✅ Completed |
| 9 | Independent calculation and evidence checks | ✅ Completed |
| 10 | Interactive dashboards | Next |
| 11 | Business insight generation | Planned |
| 12 | Analytical report generation | Planned |
| 13 | System testing and evaluation | Planned |
| 14 | Deployment and documentation | Planned |

### Proposed AI workflow

```mermaid
flowchart TD
    A[Dataset profile] --> B[Review cleaning suggestions]
    B --> C[Apply approved changes]
    C --> D[Plan analysis]
    E[Business question] --> D
    D --> F[Run Python and SQL tools]
    F --> G{Evidence supports result?}
    G -->|Yes| H[Explain and visualize]
    H --> I[Report with evidence]
    G -->|Retry available| D
    G -->|Unresolved| J[Report uncertainty]
```

## Author

**Siva S** · Aspiring Data Analyst · B.Tech in Artificial Intelligence and Data Science  
Final-year project · 2027

[GitHub](https://github.com/siva252005) · [LinkedIn](https://www.linkedin.com/in/sivasivakumar252005) · [Portfolio](https://siva252005.github.io/siva-portfolio)
