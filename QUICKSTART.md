# Quick Start Guide

## 🚀 Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: On Windows, Prophet may require additional setup:
```bash
pip install prophet
```

### 2. Verify Data File

Ensure your Excel file is located at:
```
data/إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx
```

The file should contain sheets:
- `2023` (or sheet containing 2023 data)
- `2024` (or sheet containing 2024 data)
- `2025` (or sheet containing 2025 data)
- `الاصناف` (master SKU sheet with purchase prices, sales prices, vendor names)

### 3. Run Analysis Pipeline

To generate all reports:

```bash
python run_analysis.py
```

This will:
- Load and clean all data
- Merge annual datasets
- Calculate profitability metrics
- Perform ABC analysis
- Detect seasonality
- Generate forecasts
- Create executive summary

Outputs will be saved to `outputs/reports/`

### 4. Launch Interactive Dashboard

```bash
streamlit run src/dashboard_app.py
```

The dashboard will open in your browser automatically.

## 📊 Dashboard Features

1. **KPIs**: View key metrics at a glance
2. **Top Performers**: See best-selling items by revenue, profit, and volume
3. **Visualizations**: Interactive charts for category profitability, ABC classification, and trends
4. **Forecasting**: Generate and view 12-month demand forecasts
5. **Filters**: Filter by year, category, and vendor
6. **Export**: Download CSV reports directly from the dashboard

## 🔍 Module Usage

### Individual Module Usage

```python
from src.load_and_clean_data import load_excel_sheets
from src.profitability_analysis import calculate_profitability_metrics

# Load data
sheets = load_excel_sheets("data/إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx")

# Calculate profitability
profitability = calculate_profitability_metrics(enriched_df)
```

## ⚠️ Troubleshooting

### Import Errors
If you get import errors, ensure you're running from the project root:
```bash
cd "D:\Hyper_one Task"
python run_analysis.py
```

### Prophet Not Available
If forecasting fails, install Prophet:
```bash
pip install prophet
```

### Arabic Text Display Issues
Ensure Arabic support packages are installed:
```bash
pip install arabic-reshaper python-bidi
```

### Excel File Not Found
- Verify the exact file name matches
- Check that the file is in the `data/` directory
- Ensure the file path doesn't have hidden characters

## 📈 Expected Outputs

After running the analysis, you'll find:

- `outputs/reports/profitability_top_revenue.csv`
- `outputs/reports/profitability_top_profit.csv`
- `outputs/reports/profitability_by_category.csv`
- `outputs/reports/profitability_by_vendor.csv`
- `outputs/reports/profitability_negative_margin.csv`
- `outputs/reports/seasonality_analysis.csv`
- `outputs/reports/forecast_summary.csv`
- `outputs/reports/executive_summary.md`

## 🎯 Next Steps

1. Review the executive summary in `outputs/reports/executive_summary.md`
2. Explore the interactive dashboard
3. Export specific reports for further analysis
4. Use forecasts for inventory planning

## 📞 Support

For issues or questions:
1. Check the README.md for detailed documentation
2. Review the module docstrings in `src/` directory
3. Check logs for error messages

