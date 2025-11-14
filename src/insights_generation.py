"""
Insights Generation Module
Generates textual summaries and executive reports
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


def generate_executive_summary(profitability_df, abc_df, movers_df, time_series_df, 
                               category_profit, vendor_profit, seasonality_insights):
    """
    Generate comprehensive executive summary
    
    Args:
        profitability_df: Profitability metrics DataFrame
        abc_df: ABC classification DataFrame
        movers_df: Fast/slow movers DataFrame
        time_series_df: Time series DataFrame
        category_profit: Category profitability DataFrame
        vendor_profit: Vendor profitability DataFrame
        seasonality_insights: Seasonality insights dictionary
        
    Returns:
        Markdown formatted executive summary
    """
    logger.info("Generating executive summary")
    
    summary = []
    summary.append("# HyperOne Retail Intelligence - Executive Summary\n")
    summary.append(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    summary.append("---\n\n")

    # Data quality guardrails (derive from profitability/time-series)
    try:
        total_revenue = profitability_df['revenue'].sum()
        total_profit = profitability_df['gross_profit'].sum()
        overall_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
        # If margins look too perfect (likely missing COGS), warn prominently
        if total_revenue > 0 and abs(overall_margin - 100.0) < 0.1:
            summary.append("> ⚠ Data Quality Notice: Costs appear missing or zero in many records (overall margin ~100%).\n")
            summary.append("> Profitability insights may be overstated. Verify master data merge and purchase prices.\n\n")
    except Exception:
        pass
    
    # 1. Top Performing SKUs
    summary.append("## 1. Top Performing SKUs\n\n")
    
    top_revenue = profitability_df.nlargest(5, 'revenue')
    top_profit = profitability_df.nlargest(5, 'gross_profit')
    top_volume = profitability_df.nlargest(5, 'sales_qty')
    
    summary.append("### Top 5 by Revenue:\n")
    for idx, row in top_revenue.iterrows():
        summary.append(f"- **{row.get('item_desc', 'N/A')}**: ${row['revenue']:,.0f} revenue, "
                      f"{row['margin_pct']:.1f}% margin\n")
    
    summary.append("\n### Top 5 by Profit:\n")
    for idx, row in top_profit.iterrows():
        summary.append(f"- **{row.get('item_desc', 'N/A')}**: ${row['gross_profit']:,.0f} profit, "
                      f"${row['revenue']:,.0f} revenue\n")
    
    summary.append("\n### Top 5 by Volume:\n")
    for idx, row in top_volume.iterrows():
        summary.append(f"- **{row.get('item_desc', 'N/A')}**: {row['sales_qty']:,.0f} units sold\n")
    
    # 2. Category Performance
    summary.append("\n## 2. Category Profitability\n\n")
    if not category_profit.empty:
        summary.append("Top 5 Categories by Profit Contribution:\n")
        for idx, row in category_profit.head(5).iterrows():
            summary.append(f"- **{row['category']}**: ${row['total_profit']:,.0f} profit "
                          f"({row['profit_contribution_pct']:.1f}% of total), "
                          f"{row['margin_pct']:.1f}% margin\n")
    
    # 3. Vendor Performance
    summary.append("\n## 3. Vendor Performance\n\n")
    if not vendor_profit.empty:
        vendor_col = vendor_profit.columns[0]
        summary.append("Top 5 Vendors by Profit:\n")
        for idx, row in vendor_profit.head(5).iterrows():
            summary.append(f"- **{row[vendor_col]}**: ${row['total_profit']:,.0f} profit, "
                          f"{row['num_skus']} SKUs\n")
    
    # 4. ABC Analysis
    summary.append("\n## 4. ABC Classification\n\n")
    if not abc_df.empty:
        abc_counts = abc_df['abc_class'].value_counts()
        for class_type in ['A', 'B', 'C']:
            count = abc_counts.get(class_type, 0)
            class_revenue = abc_df[abc_df['abc_class'] == class_type]['revenue'].sum()
            total_revenue = abc_df['revenue'].sum()
            pct = (class_revenue / total_revenue * 100) if total_revenue > 0 else 0
            summary.append(f"- **Class {class_type}**: {count} items, ${class_revenue:,.0f} revenue ({pct:.1f}%)\n")
    
    # 5. Negative Margins
    summary.append("\n## 5. Risk Items (Negative Margins)\n\n")
    negative_margin = profitability_df[profitability_df['margin_pct'] < 0]
    if not negative_margin.empty:
        summary.append(f"⚠️ **{len(negative_margin)} items** with negative margins:\n")
        for idx, row in negative_margin.head(10).iterrows():
            summary.append(f"- **{row.get('item_desc', 'N/A')}**: {row['margin_pct']:.1f}% margin, "
                          f"${row['revenue']:,.0f} revenue\n")
    else:
        summary.append("✅ No items with negative margins\n")
    
    # 6. Slow Movers
    summary.append("\n## 6. Slow Movers & Inventory Optimization\n\n")
    slow_movers = movers_df[movers_df['mover_class'] == 'Slow'] if 'mover_class' in movers_df.columns else pd.DataFrame()
    if not slow_movers.empty:
        summary.append(f"**{len(slow_movers)} slow-moving items** identified for clearance consideration:\n")
        for idx, row in slow_movers.head(10).iterrows():
            summary.append(f"- **{row.get('item_desc', 'N/A')}**: {row['sales_qty']:,.0f} units, "
                          f"${row['revenue']:,.0f} revenue\n")
        summary.append("\n**Recommendation**: Review slow movers for promotional campaigns or clearance.\n")
    else:
        summary.append("✅ No significant slow movers identified\n")
    
    # 7. Seasonality
    summary.append("\n## 7. Seasonal Patterns\n\n")
    if seasonality_insights:
        if 'top_months' in seasonality_insights:
            summary.append("Top 3 Months by Revenue:\n")
            for idx, row in seasonality_insights['top_months'].iterrows():
                summary.append(f"- Month {int(row['month'])}: ${row['revenue']:,.0f} avg revenue\n")
        
        if 'yoy_growth' in seasonality_insights:
            summary.append("\nYear-over-Year Growth:\n")
            for idx, row in seasonality_insights['yoy_growth'].iterrows():
                if pd.notna(row.get('yoy_growth')):
                    summary.append(f"- {int(row['year'])}: {row['yoy_growth']:.1f}% growth\n")
        
        # Only assert strong seasonality when enough history likely exists
        if seasonality_insights.get('has_seasonality', False) and len(time_series_df) >= 12:
            summary.append(f"\n**Strong seasonality detected** (CV: {seasonality_insights.get('seasonality_strength', 0):.2f})\n")
        elif len(time_series_df) < 12:
            summary.append("\n_Seasonality assessment limited by short history (<12 periods)._\n")
    
    # 8. Profit Contribution
    summary.append("\n## 8. Profit Contribution Analysis\n\n")
    total_profit = profitability_df['gross_profit'].sum()
    total_revenue = profitability_df['revenue'].sum()
    overall_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
    
    summary.append(f"- **Total Revenue**: ${total_revenue:,.0f}\n")
    summary.append(f"- **Total Profit**: ${total_profit:,.0f}\n")
    summary.append(f"- **Overall Margin**: {overall_margin:.1f}%\n")
    
    # 9. Forecast Summary
    summary.append("\n## 9. Demand Forecast & Product Mix Strategy\n\n")
    summary.append("Based on historical data analysis:\n")
    summary.append("- Forecasts are available in the dashboard for next 12 months\n")
    summary.append("- Focus inventory investment on Class A items (top 20% by revenue)\n")
    summary.append("- Consider promotional strategies for slow movers\n")
    summary.append("- Monitor seasonality patterns for inventory planning\n")
    summary.append("- Optimize product mix based on category profitability\n")
    
    # 10. Recommendations
    summary.append("\n## 10. Key Recommendations\n\n")
    
    recommendations = []
    
    if not negative_margin.empty:
        recommendations.append("- **Immediate Action**: Review and adjust pricing for negative margin items")
    
    if not slow_movers.empty and len(slow_movers) > 10:
        recommendations.append("- **Inventory Optimization**: Implement clearance strategy for slow movers")
    
    if not category_profit.empty:
        top_category = category_profit.iloc[0]
        recommendations.append(f"- **Focus Category**: Increase investment in {top_category['category']} (highest profit contributor)")
    
    if abc_df is not None and not abc_df.empty:
        class_a_count = len(abc_df[abc_df['abc_class'] == 'A'])
        if class_a_count < 50:
            recommendations.append("- **Inventory Management**: Ensure adequate stock for Class A items (critical revenue drivers)")
    
    # Data availability note
    summary.append("### Data Availability Note\n\n")
    summary.append("This analysis is based on available data: SKU information, sales quantities, values, categories, vendors, and pricing.\n")
    summary.append("Analysis does not include customer segments, branch comparisons, or promotion impact as this data is not available in the current dataset.\n\n")
    
    if not recommendations:
        recommendations.append("- Continue monitoring performance metrics")
        recommendations.append("- Maintain current product mix and pricing strategy")
    
    for rec in recommendations:
        summary.append(f"{rec}\n")
    
    summary.append("\n---\n")
    summary.append("*Report generated by HyperOne Retail Intelligence System*\n")
    
    return "\n".join(summary)


def save_executive_summary(summary_text, output_dir='outputs/reports'):
    """
    Save executive summary to markdown file
    
    Args:
        summary_text: Markdown formatted summary text
        output_dir: Output directory
        
    Returns:
        Path to saved file
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    file_path = output_path / 'executive_summary.md'
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(summary_text)
    
    logger.info(f"Executive summary saved to {file_path}")
    return file_path

