# Test Data Management Suite

A comprehensive Python-based portfolio project demonstrating enterprise-grade test data automation, quality assurance, and environment validation. Provides end-to-end test data lifecycle management from generation through validation and analysis.

## 📊 System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     TEST DATA MANAGEMENT SUITE                   │
└─────────────────────────────────────────────────────────────────┘

                          ▼

┌─────────────────────────────────────────────────────────────────┐
│  GENERATION LAYER                                                │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Script 1: Test Data Generator                            │   │
│  │ • Synthetic user records (profiles, contacts, addresses) │   │
│  │ • Order transactions (products, pricing, status)         │   │
│  │ • Defect records (severity, modules, timestamps)         │   │
│  └──────────────────────────────────────────────────────────┘   │
│                    ▼                                              │
│          [CSV Files] [Excel Files]                               │
└─────────────────────────────────────────────────────────────────┘

                          ▼

┌─────────────────────────────────────────────────────────────────┐
│  PARSING & QUALITY ASSURANCE LAYER                              │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Script 2: CSV/Excel Parser                               │   │
│  │ • Data quality checks (nulls, duplicates, types)         │   │
│  │ • Schema validation (formats, ranges, constraints)       │   │
│  │ • Statistical summaries & distributions                  │   │
│  └──────────────────────────────────────────────────────────┘   │
│                    ▼                                              │
│        [Quality Reports] [Data Summaries]                        │
└─────────────────────────────────────────────────────────────────┘

                          ▼

┌─────────────────────────────────────────────────────────────────┐
│  VALIDATION & PERSISTENCE LAYER                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Script 3: Bulk Data Validator (Firebase Firestore)       │   │
│  │ • CSV ↔ Firestore record comparison                      │   │
│  │ • Field-level mismatch detection                         │   │
│  │ • Mock & Live modes (with/without credentials)           │   │
│  └──────────────────────────────────────────────────────────┘   │
│              ▼                          ▼                        │
│        [Mock Mode]              [Firebase Live Mode]             │
│      (Development)              (Production Validation)          │
└─────────────────────────────────────────────────────────────────┘

                          ▼

┌─────────────────────────────────────────────────────────────────┐
│  ANALYSIS & DIAGNOSTICS LAYER                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Script 4: Log File Analyzer                              │   │
│  │ • Error pattern detection                                │   │
│  │ • Performance analysis (slow operations, bottlenecks)    │   │
│  │ • Log statistics and trends                              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Script 5: Defect Pattern Identifier                       │   │
│  │ • Root cause analysis                                     │   │
│  │ • Severity trending                                       │   │
│  │ • Module-wise impact assessment                           │   │
│  └──────────────────────────────────────────────────────────┘   │
│                    ▼                                              │
│        [Insights] [Recommendations]                              │
└─────────────────────────────────────────────────────────────────┘

                          ▼

┌─────────────────────────────────────────────────────────────────┐
│  ENVIRONMENT HEALTH & MONITORING LAYER                           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Script 6: Environment Health Checker                      │   │
│  │ • Endpoint availability & response times                  │   │
│  │ • Environment variable validation                         │   │
│  │ • Infrastructure dependency checks                        │   │
│  └──────────────────────────────────────────────────────────┘   │
│              ▼                          ▼                        │
│        [Mock Mode]              [Live Mode]                      │
│    (CI/CD Simulation)       (Production Verification)            │
└─────────────────────────────────────────────────────────────────┘

                          ▼

                 [UNIFIED ENTRY POINT]
                 test_data_manager.py
                 (Single CLI for all tools)
```

---

## 📁 Project Structure & File Purposes

```
test_data_management/
├── test_data_manager.py                    # ⭐ Master CLI entry point
├── requirements.txt                        # Python dependencies
├── README.md                               # This file
│
├── scripts/                                # Individual data utilities
│   ├── 1_test_data_generator.py           # Generate synthetic test records
│   ├── 2_csv_excel_parser.py              # Parse & quality-check files
│   ├── 3_bulk_data_validator.py           # Validate against Firebase
│   ├── 4_log_file_analyzer.py             # Analyze logs for errors/trends
│   ├── 5_defect_pattern_identifier.py     # Identify defect hotspots
│   └── 6_env_health_checker.py            # Check environment health
│
├── config/
│   └── health_config.json                 # Endpoints, thresholds, env vars
│
├── data/                                   # Generated data (auto-created)
│   ├── users.csv
│   ├── orders.csv
│   ├── defects.csv
│   └── test_data_combined.xlsx
│
├── logs/                                   # Generated logs (auto-created)
│   ├── sample.log
│   └── app.log
│
└── utils/                                  # (Reserved for shared utilities)
```

---

## 🔧 Detailed File Purposes

### **Core Entry Point**

#### `test_data_manager.py`
**Purpose:** Single unified command-line interface for all test data utilities.  
**Capabilities:**
- Routes subcommands to individual scripts (generate, parse, validate, logs, defects, health)
- Provides consistent argument parsing and error handling
- Enables piping data between tools in a workflow
- Centralized logging and reporting

**Usage Examples:**
```bash
python test_data_manager.py generate --users 200 --orders 500
python test_data_manager.py parse --file data/users.csv
python test_data_manager.py validate --mode live
python test_data_manager.py logs --slow-ms 2000
python test_data_manager.py defects --severity Critical
python test_data_manager.py health --mode live
```

---

### **Generation Layer**

#### `1_test_data_generator.py`
**Purpose:** Creates realistic, reproducible synthetic test data for QA workflows.

**Key Features:**
- **User Data:** Generates 100+ realistic user profiles with:
  - Personal information (name, email, phone, DOB)
  - Address data (city, country, postal codes)
  - Account metadata (status, signup date, last login)
  - Seeded randomization for reproducibility
  
- **Order Data:** Links to user records with:
  - Product catalogs (6+ categories)
  - Pricing and quantity
  - Order lifecycle (placed → shipped → delivered)
  - 2-year historical data
  
- **Defect Data:** QA-focused records with:
  - Severity levels (Critical, High, Medium, Low)
  - Module mapping (Login, Checkout, Search, etc.)
  - Timestamps and reporter info
  - Status tracking (Open, In Progress, Resolved)

**Output Formats:**
- CSV files (machine-readable, lightweight)
- Excel workbooks (human-readable, presentable)

**CLI:**
```bash
python 1_test_data_generator.py
python 1_test_data_generator.py --users 200 --orders 500 --defects 150
python 1_test_data_generator.py --output /custom/path
```

---

### **Parsing & QA Layer**

#### `2_csv_excel_parser.py`
**Purpose:** Comprehensive data quality validation and analysis for test datasets.

**Validation Checks Performed:**
1. **Structural Validation:**
   - Null/missing value detection per column with percentages
   - Duplicate record identification
   - Column count verification

2. **Data Type Validation:**
   - Email format verification (regex-based)
   - Date format checking (ISO 8601)
   - Numeric range validation
   - Categorical value constraints

3. **Data Profiling:**
   - Null count and percentage per column
   - Unique value counts
   - Value distributions for categorical fields
   - Min/max/mean for numeric columns

4. **Output Reports:**
   - Pretty-printed tables for terminal viewing
   - CSV quality summary (exported for further analysis)
   - Statistical summaries by column

**CLI:**
```bash
python 2_csv_excel_parser.py                                    # Default: data/users.csv
python 2_csv_excel_parser.py --file ../data/orders.csv
python 2_csv_excel_parser.py --file ../data/test_data_combined.xlsx --sheet Orders
```

---

### **Validation Layer**

#### `3_bulk_data_validator.py`
**Purpose:** Validates local test data against a Firebase Firestore database to ensure consistency between test datasets and production data.

**Key Capabilities:**

1. **MOCK Mode (No credentials required):**
   - Simulates a Firestore database locally
   - Tests script logic without Firebase access
   - Perfect for CI/CD pipelines and demos
   - Provides reproducible validation results

2. **LIVE Mode (Production validation):**
   - Connects to real Firebase Firestore
   - Compares CSV records against database documents
   - Identifies field-level mismatches
   - Generates mismatch reports with detailed diffs

3. **Validation Features:**
   - Configurable fields to validate (name, email, status, country)
   - Record-by-record comparison
   - Mismatch categorization (missing in DB, field differences, etc.)
   - Summary statistics (pass rate, failure patterns)

**Setup for Live Mode:**
```bash
# 1. Download Firebase service account key
#    Firebase Console → Project Settings → Service Accounts → Generate Key

# 2. Save to config/firebase_service_account.json

# 3. Run in live mode
python 3_bulk_data_validator.py --mode live --file ../data/users.csv --collection users
```

**CLI:**
```bash
python 3_bulk_data_validator.py                           # Mock mode
python 3_bulk_data_validator.py --mode live               # Live Firebase
python 3_bulk_data_validator.py --file ../data/users.csv --collection users
python 3_bulk_data_validator.py --mode live --collection orders
```

---

### **Analysis & Diagnostics Layer**

#### `4_log_file_analyzer.py`
**Purpose:** Parses application/test logs to surface errors, performance issues, and operational trends.

**Analysis Capabilities:**

1. **Error Detection:**
   - Extracts ERROR and EXCEPTION entries
   - Counts error occurrences
   - Identifies unique error patterns
   - Groups errors by module or component

2. **Performance Analysis:**
   - Identifies slow operations (configurable threshold)
   - Detects bottlenecks in request/response cycles
   - Calculates response time statistics
   - Flags operations exceeding SLA thresholds

3. **Statistical Summaries:**
   - Log volume (total lines, errors, warnings)
   - Error frequency distribution
   - Performance percentiles (p50, p95, p99)
   - Trend analysis over time windows

4. **Log Format Support:**
   - Structured logs (JSON, key=value)
   - Semi-structured logs (common app formats)
   - Auto-detection of log format

**CLI:**
```bash
python 4_log_file_analyzer.py                          # Auto-generates sample log
python 4_log_file_analyzer.py --file ../logs/app.log
python 4_log_file_analyzer.py --slow-ms 2000           # Threshold: 2 seconds
python 4_log_file_analyzer.py --file ../logs/app.log --slow-ms 1000 --errors
```

---

#### `5_defect_pattern_identifier.py`
**Purpose:** Analyzes defect records to identify patterns, root causes, and hotspots for prioritization.

**Analysis Features:**

1. **Pattern Recognition:**
   - Defect clustering by module
   - Severity distribution analysis
   - Temporal trends (e.g., peak defect creation times)
   - Recurring vs. one-off issues

2. **Root Cause Analysis:**
   - Identifies modules with highest defect density
   - Correlates defect types with specific components
   - Flags systemic issues (multiple related defects)
   - Suggests problem areas needing attention

3. **Impact Assessment:**
   - Critical defect concentration
   - Module-wise impact scoring
   - Sprint/release-based trending
   - Resolution rate metrics

4. **Reporting:**
   - Hotspot heatmaps (modules by severity/count)
   - Trend charts (defects over time)
   - Prioritized recommendation lists
   - Data-driven risk assessment

**CLI:**
```bash
python 5_defect_pattern_identifier.py                          # Default: data/defects.csv
python 5_defect_pattern_identifier.py --file ../data/defects.csv
python 5_defect_pattern_identifier.py --severity Critical      # Only critical defects
python 5_defect_pattern_identifier.py --module Checkout        # Single module analysis
```

---

### **Environment & Health Monitoring Layer**

#### `6_env_health_checker.py`
**Purpose:** Validates test environment configuration, dependencies, and infrastructure health.

**Health Checks Include:**

1. **Endpoint Availability:**
   - HTTP/HTTPS endpoint connectivity
   - Response time measurement
   - Status code validation (200, 401, etc.)
   - SSL/TLS certificate verification

2. **Environment Configuration:**
   - Required environment variables presence
   - Variable value validation (format, range)
   - Permission checks on config files
   - Path accessibility (data, logs directories)

3. **Infrastructure Dependencies:**
   - Database connectivity (if applicable)
   - External service availability
   - Network connectivity checks
   - Resource availability (disk space, memory)

4. **Operational Health:**
   - Python interpreter version
   - Required package versions
   - System time synchronization
   - Log file writability

**Configuration File (`config/health_config.json`):**
```json
{
  "endpoints": [
    {
      "name": "API Base URL",
      "url": "https://api.example.com/health",
      "timeout_ms": 5000,
      "expected_status": 200
    }
  ],
  "env_vars": [
    {
      "name": "DATABASE_URL",
      "required": true,
      "pattern": "^postgres://"
    }
  ],
  "thresholds": {
    "response_time_ms": 2000,
    "disk_space_gb": 1.0
  }
}
```

**CLI:**
```bash
python 6_env_health_checker.py                           # Mock mode (no external calls)
python 6_env_health_checker.py --mode live               # Real endpoint checks
python 6_env_health_checker.py --verbose                 # Detailed output
python 6_env_health_checker.py --config ../config/health_config.json
```

---

## 🚀 Quick Start Guide

### Installation & Setup

```bash
# 1. Navigate to test_data_management directory
cd test_data_management

# 2. Create and activate virtual environment
python3.11 -m venv venv
source venv/bin/activate              # On macOS/Linux
# OR
venv\Scripts\activate                 # On Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Verify installation
python test_data_manager.py --help
```

### Example Workflow

```bash
# Step 1: Generate synthetic test data
python test_data_manager.py generate --users 150 --orders 300 --defects 80

# Step 2: Validate data quality
python test_data_manager.py parse --file data/users.csv
python test_data_manager.py parse --file data/test_data_combined.xlsx --sheet Orders

# Step 3: Validate against Firebase (mock for demo)
python test_data_manager.py validate --mode mock

# Step 4: Analyze defect patterns
python test_data_manager.py defects

# Step 5: Check environment health
python test_data_manager.py health
```

### Production Workflow with Live Firebase

```bash
# Setup: Download Firebase service account key
# (Firebase Console → Settings → Service Accounts → Generate Key)
# Save as: config/firebase_service_account.json

# Validate real data against production Firebase
python test_data_manager.py validate --mode live --file data/users.csv

# Check production environment health
python test_data_manager.py health --mode live
```

---

## 📦 Tech Stack & Dependencies

| Component | Purpose | Version |
|-----------|---------|---------|
| **Python** | Runtime | 3.10+ |
| **Faker** | Synthetic data generation | Latest |
| **Pandas** | CSV/Excel I/O and analysis | Latest |
| **OpenPyXL** | Excel file writing | Latest |
| **firebase-admin** | Firestore connectivity (optional) | Latest |
| **Requests** | HTTP endpoint checks | Latest |
| **Tabulate** | Pretty-print terminal tables | Latest |

### Installation

```bash
# Core dependencies
pip install faker pandas openpyxl requests tabulate

# Optional: Firebase support (for live validation)
pip install firebase-admin

# All dependencies
pip install -r requirements.txt
```

---

## 🔄 Data Flow & Integration

```
Manual Test Data Need
         │
         ▼
  test_data_manager.py
         │
    ┌────┴────┬────────┬────────┬────────┬────────┐
    │          │        │        │        │        │
    ▼          ▼        ▼        ▼        ▼        ▼
  GEN→CSV  PARSE→QA  VALIDATE→DB  LOGS→ERR  DEFECT→PAT  HEALTH→OK
    │          │        │        │        │        │
    └────┬─────┴───┬────┴──┬─────┴─┬──────┴────┬───┘
         │         │       │       │           │
         ▼         ▼       ▼       ▼           ▼
      Reports  Quality  Mismatches Insights  Status
      Summary  Checks                        
```

---

## 📋 Common Use Cases

### 1. **Test Data Preparation**
```bash
# Generate data for upcoming test cycle
python test_data_manager.py generate --users 500 --orders 2000 --defects 200

# Validate quality before using
python test_data_manager.py parse --file data/users.csv
```

### 2. **Regression Testing**
```bash
# Validate test data against latest database
python test_data_manager.py validate --mode live --collection users

# Identify any data inconsistencies
```

### 3. **Performance Baseline**
```bash
# Analyze logs to establish baseline
python test_data_manager.py logs --file logs/baseline.log --slow-ms 1000

# Compare future runs against baseline
```

### 4. **Defect Management**
```bash
# Identify critical defect patterns
python test_data_manager.py defects --severity Critical

# Plan remediation based on hotspots
```

### 5. **CI/CD Integration**
```bash
# Health check before test execution
python test_data_manager.py health --mode mock

# Generate fresh data for each run
python test_data_manager.py generate --users 100
```

---

## 🛠️ Configuration & Customization

### Health Check Configuration (`config/health_config.json`)

```json
{
  "endpoints": [
    {
      "name": "Frontend",
      "url": "https://app.example.com",
      "timeout_ms": 5000,
      "expected_status": 200
    },
    {
      "name": "API Server",
      "url": "https://api.example.com/health",
      "timeout_ms": 3000,
      "expected_status": 200
    }
  ],
  "env_vars": [
    {
      "name": "DATABASE_URL",
      "required": true,
      "pattern": "^postgres://"
    },
    {
      "name": "API_KEY",
      "required": true
    }
  ],
  "thresholds": {
    "response_time_ms": 2000,
    "disk_space_gb": 5.0,
    "min_free_memory_mb": 512
  }
}
```

---

## 🔐 Security Considerations

1. **Firebase Credentials:** Never commit `config/firebase_service_account.json` to version control
   ```bash
   echo "config/firebase_service_account.json" >> .gitignore
   ```

2. **Environment Variables:** Use `.env` files for sensitive data (not committed)

3. **Data Privacy:** Generated test data uses Faker with seeded randomization for consistency

4. **Access Control:** Run health checks with appropriate user permissions

---

## 📊 Expected Outputs

### Data Generation
- `data/users.csv` (~50KB for 100 users)
- `data/orders.csv` (~80KB for 200 orders)
- `data/defects.csv` (~20KB for 100 defects)
- `data/test_data_combined.xlsx` (Excel workbook with all sheets)

### Quality Checks
- Terminal table with column statistics
- `data/quality_report_[timestamp].csv`
- Null analysis, duplicate counts, type validations

### Validation Reports
- Mismatch summary (passed/failed records)
- Field-level differences
- Actionable fix recommendations

### Log Analysis
- Error frequency distribution
- Slow operation rankings
- Performance percentiles

### Health Checks
- Endpoint availability matrix
- Environment variable status
- System resource metrics

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'faker'` | Run `pip install -r requirements.txt` |
| Firebase validation fails in live mode | Verify service account JSON is valid and has Firestore access |
| Excel files won't open | Ensure OpenPyXL is installed: `pip install openpyxl` |
| Permission denied on data/ directory | Run with appropriate permissions or check directory ownership |
| Logs not parsing correctly | Verify log format matches expected format; try with sample log first |

---

## 📚 Further Documentation

- **Data Format Specs:** See comments in each script for detailed field definitions
- **Firebase Setup:** Follow [Firebase Admin SDK documentation](https://firebase.google.com/docs/admin/setup)
- **Pandas Guide:** [Official Pandas documentation](https://pandas.pydata.org/docs/)
- **Faker Documentation:** [Faker GitHub](https://github.com/joke2k/faker)

---

## 💡 Design Patterns & Best Practices

### Why This Architecture?

1. **Modularity:** Each script handles one concern (generation, parsing, validation, etc.)
2. **Reusability:** Scripts can be run independently or via the unified CLI
3. **Testability:** Individual components can be unit tested
4. **Scalability:** Easy to add new analysis scripts (e.g., Script 7, 8, etc.)
5. **Flexibility:** Mock/Live modes support various deployment scenarios

### Single Responsibility Principle
- Generator: Only creates data
- Parser: Only validates quality
- Validator: Only compares with database
- Analyzer: Only identifies patterns
- Health Checker: Only verifies environment

### Error Handling
- Graceful degradation (missing files, invalid data don't crash)
- Detailed error messages for troubleshooting
- Fallback to mock mode when credentials unavailable

---

## 📝 License & Attribution

Part of the Pose Director QA automation suite.
