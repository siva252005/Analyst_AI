
<div align="center">

# 📊 AnalystAI

### Self-Verifying AI Agent for Automated Data Analytics
### and Business Intelligence

Calculate • Verify • Explain • Visualize • Provide Evidence

![Status](https://img.shields.io/badge/Status-In_Development-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)

</div>

---

## 📌 Project Overview

AnalystAI is a proposed self-verifying AI data analyst
agent designed to automate routine junior data analyst
responsibilities.

The system aims to transform raw structured datasets
into verified analytical results, interactive
visualizations, business insights and supporting
evidence.

The project combines deterministic Python and SQL
analytics with planned large language model
integration and agent orchestration.

## 🎯 Project Objectives

- Automate data ingestion and profiling.
- Identify and handle data quality issues.
- Perform exploratory data analysis.
- Calculate business KPIs using analytical tools.
- Verify analytical results independently.
- Generate interactive dashboards.
- Produce evidence-backed business insights.
- Generate downloadable analytical reports.

## 🚧 Development Status

The project is currently under active development.

| Phase | Implementation | Status |
|---|---|---|
| 1 | Project Setup | ✅ Completed |
| 2 | Advanced Data Ingestion | ✅ Completed |
| 3 | Data Profiling | ⏳ Pending |
| 4 | Intelligent Data Cleaning | ⏳ Pending |
| 5 | Automated EDA | ⏳ Pending |
| 6 | Business Analytics Engine | ⏳ Pending |
| 7 | LLM Integration | ⏳ Pending |
| 8 | Agent Orchestration | ⏳ Pending |
| 9 | Self-Verification Engine | ⏳ Pending |
| 10 | Visualization & Dashboard | ⏳ Pending |
| 11 | Business Insight Generation | ⏳ Pending |
| 12 | Report Generation | ⏳ Pending |
| 13 | Testing & Evaluation | ⏳ Pending |
| 14 | Deployment & Documentation | ⏳ Pending |

## ✨ Implemented Features

### Phase 1 — Project Setup

- Modular Python application architecture.
- Streamlit user interface.
- CSV and Excel file upload.
- Dataset preview.
- Row and column count.
- Missing value count.
- Column data type inspection.

### Phase 2 — Advanced Data Ingestion

- CSV and XLSX file validation.
- File size restriction of 50 MB.
- Empty file and empty dataset detection.
- CSV encoding fallback mechanism.
- Multiple Excel worksheet support.
- Dataset metadata extraction.
- Configurable dataset preview.
- SHA-256 file fingerprint generation.
- Improved exception handling.

## 🏗️ Current System Architecture

```mermaid
flowchart TD
    A[User Upload] --> B[Streamlit Interface]
    B --> C[File Validation]
    C --> D{File Format}
    D -->|CSV| E[CSV Encoding Fallback]
    D -->|XLSX| F[Excel Worksheet Selection]
    E --> G[Dataset Validation]
    F --> G
    G --> H[Metadata Extraction]
    G --> I[SHA-256 Fingerprint]
    H --> J[Dataset Overview]
    I --> J
    J --> K[DataFrame Preview]
```

## 🤖 Proposed AI Architecture

```mermaid
flowchart TD
    A[Structured Dataset] --> B[Data Ingestion]
    B --> C[Data Profiling]
    C --> D[Data Cleaning]
    D --> E[AI Planner]
    E --> F[Python and SQL Tools]
    F --> G[Self-Verification Engine]
    G --> H{Result Valid}
    H -->|No| E
    H -->|Yes| I[Visualization]
    I --> J[Evidence-Backed Insights]
    J --> K[Analytical Report]
```

The proposed AI architecture represents planned
functionality. LLM integration and autonomous
agent execution have not yet been implemented.

## 🛠️ Current Technology Stack

| Category | Technology |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| Excel Processing | OpenPyXL |
| User Interface | Streamlit |
| File Integrity | SHA-256, hashlib |
| File Handling | pathlib, io |
| Version Control | Git, GitHub |

## 📂 Project Structure

```text
AnalystAI/
│
├── core/
│   ├── __init__.py
│   └── data_loader.py
│
├── data/
├── docs/
├── reports/
├── tests/
│
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
```

## 🔍 Data Ingestion Engine

The ingestion engine validates and loads
structured datasets before further analysis.

| Function | Responsibility |
|---|---|
| validate_file | Validate file format and size |
| generate_file_hash | Generate SHA-256 fingerprint |
| get_excel_sheets | Retrieve worksheet names |
| read_csv_file | Read CSV using encoding fallback |
| load_dataset | Load data and extract metadata |

## 🔐 Data Integrity

Each uploaded file is assigned a SHA-256
fingerprint.

This fingerprint supports future traceability by
identifying the original file used during analysis.

For Excel files, the selected worksheet is recorded
alongside the file fingerprint.

File hashing establishes source identity but does
not independently verify data accuracy.

## 🚀 Installation and Setup

### Create a virtual environment

```bash
python -m venv .venv
```

### Activate the environment

Windows:

```bash
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the application

```bash
python -m streamlit run app.py
```

Open:

http://localhost:8501

## 📊 Supported Data Sources

| Source | Status |
|---|---|
| CSV | Supported |
| Excel (.xlsx) | Supported |
| SQL Databases | Planned |
| API Data | Future enhancement |

## 🔮 Upcoming Development

- Advanced automated data profiling.
- Data cleaning with audit trails.
- Exploratory data analysis.
- Business KPI calculation.
- LLM tool calling.
- Agent orchestration.
- Independent numerical verification.
- Interactive dashboard generation.
- Evidence-backed business reporting.

## 👨‍💻 Author

<div align="center">

### Siva S

**Aspiring Data Analyst | Business Intelligence Enthusiast**

B.Tech — Artificial Intelligence and Data Science

Python | SQL | Power BI | Excel | Data Analytics

Exploring Agentic AI for reliable and automated
data analytics.

[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/siva252005)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/sivasivakumar252005)
[![Portfolio](https://img.shields.io/badge/Portfolio-000000?style=for-the-badge&logo=googlechrome&logoColor=white)](https://siva252005.github.io/siva-portfolio)

</div>

---

<div align="center">

Final Year Project — 2027

Developed by **Siva S**

</div>
