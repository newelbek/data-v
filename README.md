# 📊 Data Wrangler & Visualizer Pro

**🟢 Live App URL:** [https://data-v-ugpqwdvszubn8uezzkbc2x.streamlit.app/](https://data-v-ugpqwdvszubn8uezzkbc2x.streamlit.app/)

> AI-Assisted Data Preparation Studio — built with Streamlit

A comprehensive, interactive data wrangling and visualization application that lets users upload datasets, clean and transform them through an intuitive UI, build dynamic visualizations, and export results — all within the browser.

---

## 🚀 Features

### Page A — Upload & Overview
- Upload **CSV**, **Excel (.xlsx)**, and **JSON** files
- Connect to **public Google Sheets** via URL
- Instant data profiling: shape, column types, summary statistics, missing values, and duplicates
- Session reset functionality

### Page B — Cleaning & Preparation Studio
| Tool | Description |
|------|-------------|
| **Missing Values** | Drop, fill (mean/median/mode/constant/forward/backward fill) per column |
| **Duplicates** | Detect full-row or subset duplicates; remove with keep first/last |
| **Data Types** | Convert to numeric, datetime, category; clean dirty numeric strings ($, commas) |
| **Categorical Tools** | Standardize casing, value mapping/replacement, group rare categories, one-hot encoding |
| **Numeric / Outliers** | IQR and Z-score detection; remove or cap/winsorize outliers |
| **Normalization** | Min-Max scaling and Z-score standardization |
| **Column Operations** | Rename, drop, create with formulas, bin into categories |
| **Data Validation** | Numeric range checks, allowed categories, non-null constraints with violations export |

### Page C — Visualization Builder
Six chart types with **matplotlib**:
- Histogram, Box Plot, Scatter Plot, Line Chart, Grouped Bar Chart, Correlation Heatmap
- Categorical and numeric range filtering
- Optional aggregation (sum, mean, count, median)
- Top N category support for bar charts

### Page D — Export & Report
- Download cleaned dataset as **CSV** or **Excel**
- **Transformation report** (text) documenting every step applied
- **JSON recipe** for reproducible pipelines
- **Python replay script** that recreates the entire pipeline programmatically

### 🤖 LLM Assistant (Optional Bonus)
- Natural language cleaning commands
- Chart suggestion engine
- Code snippet generator
- Automatic data dictionary generation
- Toggle on/off — full app works without AI

---

## 🛠️ Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd dv_cw

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 📂 Project Structure

```
dv_cw/
├── app.py                  # Main Streamlit application
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── AI_USAGE.md             # AI usage documentation
├── sample_data/
│   ├── ecommerce_sales.csv # Sample dataset 1 (1520 rows, 10 cols)
│   └── weather_station.csv # Sample dataset 2 (1210 rows, 9 cols)
└── src/
    ├── __init__.py
    ├── dataloader.py       # Upload logic + Google Sheets
    ├── profiler.py         # Data profiling & overview
    ├── cleaner.py          # All cleaning & prep tools
    ├── visualizer.py       # Chart builder (matplotlib)
    ├── exporter.py         # Export & report generation
    └── llm_helper.py       # Optional LLM integration
```

---

## 📊 Sample Datasets

Two sample datasets are included in `sample_data/` for demonstration:

1. **ecommerce_sales.csv** — E-commerce sales data with 1,520 rows and 10 columns (OrderID, OrderDate, Product, Category, Price, Quantity, CustomerAge, Rating, Region, PaymentMethod). Includes intentional data quality issues: missing values, dirty price strings, case inconsistencies, duplicates, and outliers.

2. **weather_station.csv** — Weather station readings with 1,210 rows and 9 columns (Timestamp, StationID, Temperature, Humidity, WindSpeed, Pressure, Condition, UV Index, Visibility). Includes missing values and duplicates.

---

## 📋 Requirements

- Python 3.9+
- See `requirements.txt` for full dependency list

---

## 👥 Team

- Elbek Makhmudov
00021960
- Nodiraxon Sanoyeva 
00021977

---

## 📄 License

This project was created as coursework for the Data Wrangling and Visualization module (5COSC038C).
