"""
Main script to run complete analysis pipeline
Generates all reports and insights
"""
import sys
import pandas as pd
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from load_and_clean_data import (
    load_excel_sheets, prepare_annual_datasets, 
    prepare_master_sheet, merge_all_years
)
from merge_datasets import merge_with_master, enrich_data
from profitability_analysis import (
    calculate_profitability_metrics, generate_profitability_report
)
from abc_analysis import perform_abc_analysis, get_fast_slow_movers
from sales_trends import prepare_time_series, detect_seasonality, generate_seasonality_report
from forecasting import forecast_all_categories, save_forecasts
from insights_generation import generate_executive_summary, save_executive_summary
from utils import setup_directories
from data_audit import generate_data_audit

def main():
    """Run complete analysis pipeline"""
    print("=" * 60)
    print("HyperOne Retail Intelligence - Analysis Pipeline")
    print("=" * 60)
    
    # Setup directories
    setup_directories()
    
    # Data file path - use absolute path for reliability
    base_dir = Path(__file__).parent
    data_file = base_dir / "data" / "إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx"
    
    # Alternative: try to find the file if exact name doesn't match
    if not data_file.exists():
        # Try to find any xlsx file in data directory
        data_dir = base_dir / "data"
        if data_dir.exists():
            xlsx_files = list(data_dir.glob("*.xlsx"))
            if xlsx_files:
                data_file = xlsx_files[0]
                print(f"INFO: Using file: {data_file.name}")
            else:
                print(f"ERROR: Data file not found: {data_file}")
                print("Please ensure the Excel file is in the data/ directory")
                return
        else:
            print(f"ERROR: Data directory not found: {data_dir}")
            return
    
    # Step 1: Load data
    print("\n[1/7] Loading Excel sheets...")
    sheets = load_excel_sheets(data_file)
    print(f"   ✓ Loaded {len(sheets)} sheets")
    
    # Step 2: Prepare annual datasets
    print("\n[2/7] Preparing annual datasets...")
    annual_data = prepare_annual_datasets(sheets)
    print(f"   ✓ Prepared data for {len(annual_data)} years")
    
    # Step 3: Prepare master sheet
    print("\n[3/7] Preparing master sheet...")
    master_df = prepare_master_sheet(sheets)
    print(f"   ✓ Master sheet: {len(master_df)} SKUs")
    
    # Step 4: Merge all years
    print("\n[4/7] Merging annual data...")
    combined = merge_all_years(annual_data)
    print(f"   ✓ Combined dataset: {len(combined)} records")
    
    # Step 5: Merge with master
    print("\n[5/7] Enriching with master data...")
    merged = merge_with_master(combined, master_df)
    enriched = enrich_data(merged)
    print(f"   ✓ Enriched dataset: {len(enriched)} records")
    
    # Data audit
    print("\n[5a/7] Auditing data quality and merge diagnostics...")
    try:
        audit_path = generate_data_audit(enriched, master_df, annual_data)
        print(f"   ✓ Data audit saved to {audit_path}")
    except Exception as e:
        print(f"   ⚠ Data audit failed: {e}")
    
    # Step 6: Profitability analysis
    print("\n[6/7] Calculating profitability metrics...")
    profitability = calculate_profitability_metrics(enriched)
    profitability_reports = generate_profitability_report(profitability)
    print(f"   ✓ Profitability analysis complete")
    print(f"     - Top revenue items: {len(profitability_reports['top_revenue'])}")
    print(f"     - Negative margin items: {len(profitability_reports['negative_margin'])}")
    
    # Step 7: ABC Analysis
    print("\n[7/7] Performing ABC analysis...")
    abc_df, abc_summary = perform_abc_analysis(profitability)
    movers, slow_movers = get_fast_slow_movers(enriched, profitability)
    print(f"   ✓ ABC analysis complete")
    print(f"     - Class A items: {len(abc_df[abc_df['abc_class']=='A'])}")
    print(f"     - Slow movers: {len(slow_movers)}")
    
    # Step 8: Sales trends
    print("\n[8/7] Analyzing sales trends...")
    time_series = prepare_time_series(enriched)
    seasonality_insights = detect_seasonality(time_series)
    generate_seasonality_report(time_series, seasonality_insights)
    print(f"   ✓ Trend analysis complete")
    if seasonality_insights.get('has_seasonality'):
        print(f"     - Seasonality detected (CV: {seasonality_insights.get('seasonality_strength', 0):.2f})")
    
    # Step 9: Forecasting
    print("\n[9/7] Generating forecasts...")
    try:
        forecasts = forecast_all_categories(enriched, time_series, periods=12)
        if forecasts:
            save_forecasts(forecasts)
            print(f"   ✓ Forecasts generated for {len(forecasts)} categories")
        else:
            print("   ⚠ No forecasts generated (insufficient data or Prophet not available)")
    except Exception as e:
        print(f"   ⚠ Forecast generation failed: {e}")
    
    # Step 10: Generate insights
    print("\n[10/7] Generating executive summary...")
    category_profit = profitability_reports.get('by_category', pd.DataFrame())
    vendor_profit = profitability_reports.get('by_vendor', pd.DataFrame())
    
    summary_text = generate_executive_summary(
        profitability, abc_df, movers, time_series,
        category_profit, vendor_profit, seasonality_insights
    )
    save_executive_summary(summary_text)
    print("   ✓ Executive summary generated")
    
    # Final summary
    print("\n" + "=" * 60)
    print("Analysis Complete!")
    print("=" * 60)
    print(f"\nOutput files saved to:")
    print(f"  - outputs/reports/profitability_*.csv")
    print(f"  - outputs/reports/seasonality_analysis.csv")
    print(f"  - outputs/reports/forecast_summary.csv")
    print(f"  - outputs/reports/executive_summary.md")
    print("\nTo view interactive dashboard, run:")
    print("  streamlit run src/dashboard_app.py")

if __name__ == "__main__":
    main()

