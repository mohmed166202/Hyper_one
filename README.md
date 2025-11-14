# HyperOne Retail Intelligence & Profitability Dashboard

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28%2B-FF4B4B.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: PEP8](https://img.shields.io/badge/code%20style-PEP8-orange.svg)](https://www.python.org/dev/peps/pep-0008/)

A comprehensive retail analytics system that merges sales data (2023-2025) with SKU master lists, builds profitability reports, performs ABC analysis, detects seasonality, forecasts demand, and visualizes everything in an interactive Streamlit dashboard.

## 🚀 Features

- **Data Loading & Cleaning**: Automated loading and normalization of Arabic column names
- **Profitability Analysis**: Comprehensive profit calculations and margin analysis
- **ABC Classification**: Automatic categorization of SKUs by revenue contribution
- **Sales Trends**: Seasonality detection and trend analysis
- **Demand Forecasting**: Prophet-based forecasting for next 12 months
- **Interactive Dashboard**: Streamlit-based visualization with filters and exports
- **Executive Reports**: Automated markdown reports with key insights

## 📁 Project Structure

```
project_root/
├── data/
│   └── إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx
├── src/
│   ├── __init__.py
│   ├── load_and_clean_data.py
│   ├── merge_datasets.py
│   ├── profitability_analysis.py
│   ├── sales_trends.py
│   ├── abc_analysis.py
│   ├── forecasting.py
│   ├── insights_generation.py
│   ├── dashboard_app.py
│   └── utils.py
├── models/
│   └── prophet_forecast.pkl (generated)
├── outputs/
│   ├── reports/
│   └── figures/
├── requirements.txt
└── README.md
```

## 🛠️ Installation

### Quick Start

1. **Clone the repository:**
```bash
git clone https://github.com/YOUR_USERNAME/Hyper_one.git
cd Hyper_one
```

2. **Create a virtual environment (recommended):**
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Set up your data file in the data/ directory:**
   - File name: `إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx`
   - Should contain sheets: 2023, 2024, 2025, summary, الاصناف (master sheet)
   - See `data/README.md` for detailed data structure requirements

## 📊 Usage

### Running the Dashboard

```bash
streamlit run src/dashboard_app.py
```

The dashboard will open in your browser at `http://localhost:8501`

### Using Individual Modules

You can also use the modules programmatically:

```python
from src.load_and_clean_data import load_excel_sheets, prepare_annual_datasets
from src.merge_datasets import merge_with_master, enrich_data
from src.profitability_analysis import calculate_profitability_metrics

# Load and process data
sheets = load_excel_sheets("data/إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx")
annual_data = prepare_annual_datasets(sheets)
# ... continue with analysis
```

## 📈 Dashboard Features

1. **KPIs**: Total Revenue, Total Profit, Average Margin, Average Basket Value
2. **Top Performers**: Top 10 by Revenue, Profit, and Slow Movers
3. **Visualizations**: Category profitability, ABC classification, sales trends, seasonality heatmaps
4. **Forecasting**: Interactive Prophet forecasts with confidence intervals
5. **Alerts**: Negative margin items and slow movers
6. **Filters**: Year, Category, and Vendor filters
7. **Export**: Download CSV reports for profitability and ABC analysis

## 🔍 Analysis Modules

### 1. Data Loading & Cleaning (`load_and_clean_data.py`)
- Loads Excel sheets (2023, 2024, 2025, master)
- Normalizes Arabic column names to English
- Cleans numeric data and removes duplicates
- Handles missing values

### 2. Dataset Merging (`merge_datasets.py`)
- Merges annual sales data
- Enriches with master SKU information (purchase price, sales price, vendor)
- Calculates COGS, Revenue, Gross Profit, Margin %

### 3. Profitability Analysis (`profitability_analysis.py`)
- Item-level profitability metrics
- Category and vendor profitability
- Top performers identification
- Negative margin detection

### 4. ABC Analysis (`abc_analysis.py`)
- Class A: Top 20% items (80% revenue)
- Class B: Next 30% items (15% revenue)
- Class C: Bottom 50% items (5% revenue)
- Fast/Slow mover classification

### 5. Sales Trends (`sales_trends.py`)
- Time series preparation
- Seasonality detection
- Monthly/yearly patterns
- Category trends

### 6. Forecasting (`forecasting.py`)
- Prophet-based demand forecasting
- Category-level forecasts
- 12-month ahead predictions
- Confidence intervals

### 7. Insights Generation (`insights_generation.py`)
- Executive summary generation
- Markdown report creation
- Key recommendations
- Performance summaries

## 📋 Column Mapping

The system automatically maps Arabic column names:
- `الباركود` → `barcode`
- `وصف الصنف` → `item_desc`
- `وصف القسم` → `category`
- `كمية المبيعات` → `sales_qty`
- `قيمة المبيعات` → `sales_value`
- `كود المورد` → `vendor_code`
- `سعر الشراء` → `purchase_price`
- `سعر البيع` → `sales_price`
- `اسم المورد` → `vendor_name`

## 🎯 Output Files

Reports are saved in `outputs/reports/`:
- `profitability_top_revenue.csv`
- `profitability_top_profit.csv`
- `profitability_by_category.csv`
- `profitability_by_vendor.csv`
- `profitability_negative_margin.csv`
- `abc_analysis.csv`
- `seasonality_analysis.csv`
- `forecast_summary.csv`
- `executive_summary.md`

## 🔧 Requirements

- Python 3.8+
- pandas >= 2.0.0
- numpy >= 1.24.0
- plotly >= 5.14.0
- streamlit >= 1.28.0
- prophet >= 1.1.4
- openpyxl >= 3.1.0
- arabic-reshaper >= 3.0.0
- python-bidi >= 0.4.2

## 📝 Notes

- The system handles Arabic text encoding and RTL display
- All modules include logging for debugging
- Data is cached in Streamlit for performance
- Forecasts require sufficient historical data (minimum 3 periods)

## 🐛 Troubleshooting

1. **Import errors**: Ensure you're running from the project root directory
2. **Prophet installation**: On Windows, you may need to install Prophet separately: `pip install prophet`
3. **Arabic text display**: Ensure `arabic-reshaper` and `python-bidi` are installed
4. **Excel file not found**: Verify the file path and name match exactly

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👥 Authors

- **HyperOne Team** - *Initial work*

## 🙏 Acknowledgments

- Built with [Streamlit](https://streamlit.io/)
- Forecasting powered by [Prophet](https://facebook.github.io/prophet/)
- Data manipulation with [Pandas](https://pandas.pydata.org/)

## 📞 Support

For support, please open an issue in the GitHub repository or contact the development team.

