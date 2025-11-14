"""
HyperOne Retail Intelligence & Profitability Dashboard
Enhanced Streamlit dashboard for retail analytics
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

try:
    from src.load_and_clean_data import load_excel_sheets, prepare_annual_datasets, prepare_master_sheet, merge_all_years
    from src.merge_datasets import merge_with_master, enrich_data
    from src.profitability_analysis import (
        calculate_profitability_metrics, get_top_performers, 
        get_negative_margin_items, get_negative_quantity_items,
        get_profit_by_category, get_profit_by_vendor
    )
    from src.abc_analysis import perform_abc_analysis, get_fast_slow_movers
    from src.sales_trends import prepare_time_series, detect_seasonality, get_category_trends
    from src.forecasting import forecast_all_categories, save_forecasts
    from src.insights_generation import generate_executive_summary, save_executive_summary
    from src.utils import setup_directories
except ImportError:
    # Fallback to direct imports if package structure doesn't work
    from load_and_clean_data import load_excel_sheets, prepare_annual_datasets, prepare_master_sheet, merge_all_years
    from merge_datasets import merge_with_master, enrich_data
    from profitability_analysis import (
        calculate_profitability_metrics, get_top_performers, 
        get_negative_margin_items, get_negative_quantity_items,
        get_profit_by_category, get_profit_by_vendor
    )
    from abc_analysis import perform_abc_analysis, get_fast_slow_movers
    from sales_trends import prepare_time_series, detect_seasonality, get_category_trends
    from forecasting import forecast_all_categories, save_forecasts
    from insights_generation import generate_executive_summary, save_executive_summary
    from utils import setup_directories

# Page config
st.set_page_config(
    page_title="HyperOne Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .metric-card {
        background-color: #1e3a5f;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #4da6ff;
        color: #e0e0e0;
    }
    .kpi-container {
        margin-bottom: 1rem;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding-left: 20px;
        padding-right: 20px;
    }
</style>
""", unsafe_allow_html=True)

# Setup directories
setup_directories()

# Cache data loading
@st.cache_data(show_spinner="Loading and processing data...")
def load_data(file_path):
    """Load and process all data"""
    sheets = load_excel_sheets(file_path)
    annual_data = prepare_annual_datasets(sheets)
    master_df = prepare_master_sheet(sheets)
    combined = merge_all_years(annual_data)
    merged = merge_with_master(combined, master_df)
    enriched = enrich_data(merged)
    return enriched, master_df, annual_data, sheets


def compute_metrics(enriched_df):
    """
    Compute all analysis metrics
    
    NOTE: Cache removed to ensure metrics recalculate when filters change.
    Slow mover classification is relative to the dataset, so different 
    filters will produce different classifications.
    """
    profitability = calculate_profitability_metrics(enriched_df)
    abc_df, abc_summary = perform_abc_analysis(profitability)
    movers, slow_movers = get_fast_slow_movers(enriched_df, profitability)
    time_series = prepare_time_series(enriched_df)
    seasonality = detect_seasonality(time_series)
    category_profit = get_profit_by_category(profitability)
    vendor_profit = get_profit_by_vendor(profitability)
    
    return {
        'profitability': profitability,
        'abc': abc_df,
        'abc_summary': abc_summary,
        'movers': movers,
        'slow_movers': slow_movers,
        'time_series': time_series,
        'seasonality': seasonality,
        'category_profit': category_profit,
        'vendor_profit': vendor_profit
    }


def calculate_data_quality(enriched_df, master_df):
    """Calculate data quality metrics"""
    quality = {
        'total_records': len(enriched_df),
        'total_items': enriched_df['barcode'].nunique() if 'barcode' in enriched_df.columns else 0,
        'total_categories': enriched_df['category'].nunique() if 'category' in enriched_df.columns else 0,
        'records_with_prices': enriched_df['purchase_price'].notna().sum() if 'purchase_price' in enriched_df.columns else 0,
        'records_with_vendor': enriched_df['vendor_name'].notna().sum() if 'vendor_name' in enriched_df.columns else 0,
        'missing_prices_pct': (1 - enriched_df['purchase_price'].notna().sum() / len(enriched_df)) * 100 if 'purchase_price' in enriched_df.columns else 0,
        'master_sheet_records': len(master_df) if master_df is not None else 0
    }
    quality['price_coverage_pct'] = (quality['records_with_prices'] / quality['total_records'] * 100) if quality['total_records'] > 0 else 0
    return quality


def simple_forecast(time_series_df, periods=12):
    """Simple linear trend forecast as Prophet alternative"""
    if time_series_df.empty or len(time_series_df) < 2:
        return pd.DataFrame()
    
    try:
        # Sort by date
        ts = time_series_df.sort_values('date').copy()
        ts['numeric_date'] = range(len(ts))
        
        # Simple linear regression
        x = ts['numeric_date'].values
        y = ts['revenue'].values
        
        # Calculate trend
        slope = np.polyfit(x, y, 1)[0]
        intercept = np.polyfit(x, y, 1)[1]
        
        # Generate future dates
        last_date = pd.to_datetime(ts['date'].max())
        future_dates = pd.date_range(start=last_date, periods=periods+1, freq='MS')[1:]
        
        # Forecast
        future_numeric = range(len(ts), len(ts) + periods)
        forecast_values = [slope * x + intercept for x in future_numeric]
        
        # Create forecast dataframe
        forecast_df = pd.DataFrame({
            'ds': future_dates,
            'yhat': forecast_values,
            'yhat_lower': [v * 0.8 for v in forecast_values],  # Simple confidence bounds
            'yhat_upper': [v * 1.2 for v in forecast_values]
        })
        
        return forecast_df
    except Exception as e:
        st.warning(f"Simple forecast failed: {e}")
        return pd.DataFrame()


def generate_report_2023_2024_tab(enriched_df):
    """
    Generate ENHANCED comprehensive executive report for 2023→2024 period
    Includes deep analytics, advanced insights, and strategic recommendations
    """
    # Custom CSS for better UI
    st.markdown("""
    <style>
    .big-font {
        font-size: 24px !important;
        font-weight: bold;
        color: #4da6ff;
    }
    .highlight-box {
        padding: 20px;
        border-radius: 10px;
        background-color: #1e3a5f;
        border-left: 5px solid #4da6ff;
        margin: 10px 0;
        color: #e0e0e0;
    }
    .success-box {
        padding: 15px;
        border-radius: 8px;
        background-color: #1a472a;
        border-left: 4px solid #28a745;
        color: #d4edda;
    }
    .warning-box {
        padding: 15px;
        border-radius: 8px;
        background-color: #4d3800;
        border-left: 4px solid #ffc107;
        color: #fff3cd;
    }
    .danger-box {
        padding: 15px;
        border-radius: 8px;
        background-color: #4a1c1c;
        border-left: 4px solid #dc3545;
        color: #f8d7da;
    }
    </style>
    """, unsafe_allow_html=True)
    
    st.title("📋 Executive Performance Report: 2023 → 2024")
    st.markdown("### 🎯 Comprehensive Business Analysis with Advanced Strategic Intelligence")
    st.markdown("---")
    
    # Check if we have both years
    available_years = sorted(enriched_df['year'].dropna().unique())
    if 2023 not in available_years or 2024 not in available_years:
        st.warning("⚠️ This report requires both 2023 and 2024 data")
        return
    
    # Filter data for each year
    df_2023 = enriched_df[enriched_df['year'] == 2023].copy()
    df_2024 = enriched_df[enriched_df['year'] == 2024].copy()
    
    # Calculate metrics
    prof_2023 = calculate_profitability_metrics(df_2023)
    prof_2024 = calculate_profitability_metrics(df_2024)
    
    revenue_2023 = df_2023['revenue'].sum()
    revenue_2024 = df_2024['revenue'].sum()
    revenue_change = revenue_2024 - revenue_2023
    revenue_change_pct = (revenue_change / revenue_2023 * 100) if revenue_2023 != 0 else 0
    
    profit_2023 = df_2023['gross_profit'].sum()
    profit_2024 = df_2024['gross_profit'].sum()
    profit_change = profit_2024 - profit_2023
    
    margin_2023 = (profit_2023 / revenue_2023 * 100) if revenue_2023 != 0 else 0
    margin_2024 = (profit_2024 / revenue_2024 * 100) if revenue_2024 != 0 else 0
    margin_change = margin_2024 - margin_2023
    
    qty_2023 = df_2023['sales_qty'].sum()
    qty_2024 = df_2024['sales_qty'].sum()
    qty_change = qty_2024 - qty_2023
    qty_change_pct = (qty_change / qty_2023 * 100) if qty_2023 != 0 else 0
    
    items_2023 = df_2023['barcode'].nunique()
    items_2024 = df_2024['barcode'].nunique()
    items_change = items_2024 - items_2023
    
    # Pre-calculate comparison DataFrames for use throughout the report
    cat_2023 = get_profit_by_category(prof_2023)
    cat_2024 = get_profit_by_category(prof_2024)
    cat_comparison = pd.DataFrame()
    
    if not cat_2023.empty and not cat_2024.empty:
        cat_comparison = cat_2023[['category', 'total_profit', 'margin_pct']].merge(
            cat_2024[['category', 'total_profit', 'margin_pct']],
            on='category', how='outer', suffixes=('_2023', '_2024')
        ).fillna(0)
        cat_comparison['profit_change'] = cat_comparison['total_profit_2024'] - cat_comparison['total_profit_2023']
        cat_comparison['margin_change'] = cat_comparison['margin_pct_2024'] - cat_comparison['margin_pct_2023']
    
    vendor_2023 = get_profit_by_vendor(prof_2023)
    vendor_2024 = get_profit_by_vendor(prof_2024)
    vendor_comparison = pd.DataFrame()
    vendor_col = None
    
    if not vendor_2023.empty and not vendor_2024.empty:
        vendor_col = vendor_2023.columns[0]
        vendor_comparison = vendor_2023[[vendor_col, 'total_profit']].merge(
            vendor_2024[[vendor_col, 'total_profit']],
            on=vendor_col, how='outer', suffixes=('_2023', '_2024')
        ).fillna(0)
        vendor_comparison['change'] = vendor_comparison['total_profit_2024'] - vendor_comparison['total_profit_2023']
    
    # EXECUTIVE SUMMARY
    st.markdown("## 🧭 Executive Summary")
    
    # Determine if turned profitable
    turned_profitable = profit_2023 < 0 and profit_2024 > 0
    
    if turned_profitable:
        st.success(f"""
        **The company achieved a remarkable turnaround**, transforming from a **${abs(profit_2023):,.0f} loss** in 2023 to 
        **profitability** in 2024 with **+${profit_2024:,.0f} profit** — a **${profit_change:,.0f} improvement**.
        
        This was accompanied by exceptional top-line growth (+{revenue_change_pct:.1f}% revenue, +{qty_change_pct:.1f}% volume) 
        and margin recovery (+{margin_change:.1f} percentage points).
        
        The business successfully corrected severe 2023 pricing/cost inefficiencies while driving aggressive expansion. 
        However, **profitability remains fragile** at only {margin_2024:.1f}% margin, requiring continued focus on operational 
        efficiency and high-margin growth.
        """)
    else:
        st.info(f"""
        The company demonstrated strong top-line growth with revenue up {revenue_change_pct:.1f}% (≈ ${revenue_change:,.0f}), 
        margin {'improvement' if margin_change > 0 else 'decline'} ({margin_change:+.1f} pp), and a {qty_change_pct:.1f}% 
        {'increase' if qty_change > 0 else 'decrease'} in volume.
        """)
    
    st.markdown("---")
    
    # EXCLUSIVE EXECUTIVE HIGHLIGHTS
    st.markdown("## 🎯 Executive Highlights Dashboard")
    
    # Enhanced KPI metrics with visualizations
    viz_col1, viz_col2 = st.columns([3, 2])
    
    with viz_col1:
        # Financial performance chart
        fig = go.Figure()
        fig.add_trace(go.Bar(
            name='Revenue',
            x=['2023', '2024'],
            y=[revenue_2023/1e6, revenue_2024/1e6],
            marker_color='#1f77b4',
            text=[f'${revenue_2023/1e6:.1f}M', f'${revenue_2024/1e6:.1f}M'],
            textposition='auto'
        ))
        fig.add_trace(go.Bar(
            name='Profit',
            x=['2023', '2024'],
            y=[profit_2023/1e6, profit_2024/1e6],
            marker_color=['#d62728' if profit_2023 < 0 else '#2ca02c', '#2ca02c' if profit_2024 > 0 else '#d62728'],
            text=[f'${profit_2023/1e6:.1f}M', f'${profit_2024/1e6:.1f}M'],
            textposition='auto'
        ))
        fig.update_layout(
            title='Revenue & Profit Comparison (in Millions)',
            barmode='group',
            height=300,
            showlegend=True
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with viz_col2:
        # Margin trend
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=['2023', '2024'],
            y=[margin_2023, margin_2024],
            mode='lines+markers+text',
            marker=dict(size=20, color=['red' if margin_2023 < 0 else 'orange', 'green' if margin_2024 > 5 else 'orange']),
            line=dict(width=4, color='#1f77b4'),
            text=[f'{margin_2023:.1f}%', f'{margin_2024:.1f}%'],
            textposition='top center',
            textfont=dict(size=16, color='black')
        ))
        fig.add_hline(y=10, line_dash="dash", line_color="green", annotation_text="Industry Standard (10%)", annotation_position="right")
        fig.add_hline(y=0, line_dash="dot", line_color="red")
        fig.update_layout(
            title='Margin Recovery Trend',
            yaxis_title='Margin %',
            height=300
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Key insights summary
    insight_highlight_col1, insight_highlight_col2, insight_highlight_col3 = st.columns(3)
    
    with insight_highlight_col1:
        if turned_profitable:
            st.markdown("""
            <div style="padding: 15px; border-radius: 8px; background-color: #1a472a; border-left: 4px solid #28a745;">
            <h4 style="color: #5cb85c;">🏆 Turnaround Success</h4>
            <p style="font-size: 14px; color: #d4edda;">From <strong>-$69M loss</strong> to <strong>+$6M profit</strong></p>
            <p style="font-size: 12px; color: #c3e6cb;">+$75M improvement in 12 months</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info(f"**Profit Change**: ${profit_change/1e6:+.1f}M")
    
    with insight_highlight_col2:
        st.markdown(f"""
        <div style="padding: 15px; border-radius: 8px; background-color: #1a3d4d; border-left: 4px solid #17a2b8;">
        <h4 style="color: #5bc0de;">📈 Growth Momentum</h4>
        <p style="font-size: 14px; color: #d1ecf1;">Revenue: <strong>+{revenue_change_pct:.1f}%</strong></p>
        <p style="font-size: 12px; color: #b8daff;">Volume: +{qty_change_pct:.1f}% | +{qty_change/1e6:.2f}M units</p>
        </div>
        """, unsafe_allow_html=True)
    
    with insight_highlight_col3:
        margin_status = "warning" if margin_2024 < 5 else "info"
        margin_color = "#ffc107" if margin_2024 < 5 else "#17a2b8"
        margin_bg = "#4d3800" if margin_2024 < 5 else "#1a3d4d"
        margin_text_color = "#fff3cd" if margin_2024 < 5 else "#d1ecf1"
        st.markdown(f"""
        <div style="padding: 15px; border-radius: 8px; background-color: {margin_bg}; border-left: 4px solid {margin_color};">
        <h4 style="color: {margin_color};">🎯 Next Goal</h4>
        <p style="font-size: 14px; color: {margin_text_color};">Current: <strong>{margin_2024:.1f}%</strong> margin</p>
        <p style="font-size: 12px; color: {margin_text_color};">Target: 10-12% (industry standard)</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # PERFORMANCE METRICS TABLE
    st.markdown("## 📊 Detailed Performance Metrics")
    
    metrics_data = {
        "Metric": ["Revenue", "Profit", "Margin", "Sales Quantity", "SKUs"],
        "2023": [
            f"${revenue_2023:,.0f}",
            f"${profit_2023:,.0f}" if profit_2023 >= 0 else f"-${abs(profit_2023):,.0f} (LOSS)",
            f"{margin_2023:.1f}%",
            f"{qty_2023:,.0f}",
            f"{items_2023:,}"
        ],
        "2024": [
            f"${revenue_2024:,.0f}",
            f"${profit_2024:,.0f}",
            f"{margin_2024:.1f}%",
            f"{qty_2024:,.0f}",
            f"{items_2024:,}"
        ],
        "Change": [
            f"+${revenue_change:,.0f} (+{revenue_change_pct:.1f}%)",
            f"+${profit_change:,.0f} (TURNAROUND)" if turned_profitable else f"${profit_change:+,.0f}",
            f"{margin_change:+.1f} pp",
            f"{qty_change:+,.0f} ({qty_change_pct:+.1f}%)",
            f"{items_change:+,}"
        ],
        "Status": [
            "✅ Excellent" if revenue_change_pct > 30 else "✅ Good" if revenue_change_pct > 0 else "⚠️",
            "✅ Turnaround" if turned_profitable else ("✅" if profit_change > 0 else "🔴"),
            "✅ Major improvement" if margin_change > 20 else ("✅" if margin_change > 0 else "⚠️"),
            "✅ Strong" if qty_change_pct > 10 else ("✅" if qty_change > 0 else "⚠️"),
            "⚠️ Rationalization" if items_change < 0 else "✅"
        ]
    }
    
    st.dataframe(pd.DataFrame(metrics_data), use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # KEY BUSINESS INSIGHTS
    st.markdown("## 🔍 Key Business Insights")
    
    insight_col1, insight_col2 = st.columns(2)
    
    with insight_col1:
        st.markdown("### ✅ Major Achievements")
        
        achievements = []
        
        if turned_profitable:
            achievements.append(f"**✅ Turned Profitable**: Recovered from ${abs(profit_2023):,.0f} loss to ${profit_2024:,.0f} profit")
        elif profit_change > 0:
            achievements.append(f"**✅ Profit Growth**: +${profit_change:,.0f}")
        
        if revenue_change_pct > 0:
            achievements.append(f"**✅ Revenue Growth**: +{revenue_change_pct:.1f}% (${revenue_change:,.0f})")
        
        if margin_change > 0:
            achievements.append(f"**✅ Margin Recovery**: From {margin_2023:.1f}% to {margin_2024:.1f}% (+{margin_change:.1f} pp)")
        
        if qty_change > 0:
            achievements.append(f"**✅ Volume Growth**: +{qty_change_pct:.1f}% ({qty_change:,.0f} units)")
        
        # Top categories (already calculated above)
        if not cat_comparison.empty:
            top_cat = cat_comparison.nlargest(1, 'profit_change').iloc[0]
            if top_cat['profit_change'] > 0:
                achievements.append(f"**✅ Top Growing Category**: {top_cat['category']} (+${top_cat['profit_change']:,.0f})")
        
        # Top vendors (already calculated above)
        if not vendor_comparison.empty and vendor_col is not None:
            top_vendors = vendor_comparison.nlargest(2, 'change')
            vendors_text = ", ".join([f"{row[vendor_col]}" for _, row in top_vendors.iterrows() if row['change'] > 0])
            if vendors_text:
                achievements.append(f"**✅ Top Improving Vendors**: {vendors_text}")
        
        for achievement in achievements:
            st.markdown(achievement)
    
    with insight_col2:
        st.markdown("### ⚠️ Areas Requiring Attention")
        
        concerns = []
        
        if margin_2024 < 5:
            concerns.append(f"**🔴 Margin Still Low**: Current {margin_2024:.1f}% vs industry standard 10-15%")
        
        if items_change < 0:
            concerns.append(f"**⚠️ Product Portfolio**: Lost {abs(items_change)} SKUs")
        
        # Declining categories
        if not cat_comparison.empty:
            declining_cats = cat_comparison[cat_comparison['profit_change'] < 0].nsmallest(3, 'profit_change')
            if not declining_cats.empty:
                cats_text = ", ".join([f"{row['category']}" for _, row in declining_cats.head(2).iterrows()])
                concerns.append(f"**🔴 Weak Categories**: {cats_text}")
        
        # Declining vendors
        if not vendor_comparison.empty:
            declining_vendors = vendor_comparison[vendor_comparison['change'] < 0].nsmallest(1, 'change')
            if not declining_vendors.empty:
                vendor_name = declining_vendors.iloc[0][vendor_col]
                concerns.append(f"**🔴 Declining Vendor**: {vendor_name}")
        
        if profit_change < 0:
            concerns.append(f"**🔴 Profit Declined**: ${profit_change:,.0f}")
        
        if revenue_change < 0:
            concerns.append(f"**🔴 Revenue Declined**: {revenue_change_pct:.1f}%")
        
        if concerns:
            for concern in concerns:
                st.markdown(concern)
        else:
            st.success("✅ No major concerns identified")
    
    st.markdown("---")
    
    # STRATEGIC INTERPRETATION
    st.markdown("## 💡 Strategic Interpretation")
    
    if turned_profitable:
        st.markdown("""
        ### What Happened in 2023?
        The **negative margin** in 2023 indicates:
        - Selling products **below cost** (losing money on every sale)
        - Likely causes: Aggressive pricing, supplier cost increases, inventory write-downs
        
        ### What Changed in 2024?
        The turnaround shows:
        - ✅ Pricing corrections implemented
        - ✅ Cost management improved
        - ✅ Product mix optimization
        - ✅ Vendor negotiations successful
        - ✅ Operational efficiency gains
        
        ### Current State
        **Phase: Early-stage profitability recovery**
        
        **Strengths:**
        - ✅ Strong revenue momentum
        - ✅ Positive margin trajectory
        - ✅ Successfully corrected structural issues
        
        **Vulnerabilities:**
        - ⚠️ Thin margins provide little buffer
        - ⚠️ Scale efficiency not yet optimized
        - ⚠️ Cost structure still constraining profitability
        """)
    else:
        st.markdown("""
        ### Performance Analysis
        - Revenue growth demonstrates market expansion
        - Margin trends indicate pricing/cost dynamics
        - Volume changes reflect market demand
        - SKU rationalization suggests portfolio optimization
        """)
    
    st.markdown("---")
    
    # DEEP DIVE ANALYSIS
    st.markdown("## 🔍 Deep Dive Analysis & Intelligence")
    
    deep_tab1, deep_tab2, deep_tab3 = st.tabs(["🏆 Top Performers", "📉 Underperformers", "📊 Category & Vendor Intelligence"])
    
    with deep_tab1:
        st.markdown("### 🚀 Star Performers (Highest Growth)")
        
        # Item-level analysis
        item_comparison = prof_2023[['barcode', 'item_desc', 'revenue', 'gross_profit', 'sales_qty']].merge(
            prof_2024[['barcode', 'item_desc', 'revenue', 'gross_profit', 'sales_qty']],
            on=['barcode', 'item_desc'], how='outer', suffixes=('_2023', '_2024')
        ).fillna(0)
        item_comparison['revenue_change'] = item_comparison['revenue_2024'] - item_comparison['revenue_2023']
        item_comparison['profit_change'] = item_comparison['gross_profit_2024'] - item_comparison['gross_profit_2023']
        
        perf_col1, perf_col2 = st.columns(2)
        
        with perf_col1:
            st.markdown("#### 💎 Top 10 Growing Items by Revenue")
            top_items = item_comparison.nlargest(10, 'revenue_change')
            display_df = top_items[['item_desc', 'revenue_change', 'revenue_2024']].copy()
            display_df.columns = ['Item', 'Revenue Growth', '2024 Revenue']
            display_df['Revenue Growth'] = display_df['Revenue Growth'].apply(lambda x: f"${x:,.0f}")
            display_df['2024 Revenue'] = display_df['2024 Revenue'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            if len(top_items) > 0:
                st.info(f"💡 **Insight**: Top item grew by **${top_items.iloc[0]['revenue_change']:,.0f}** - consider increasing inventory and marketing")
        
        with perf_col2:
            st.markdown("#### 💰 Top 10 Growing Items by Profit")
            top_profit_items = item_comparison.nlargest(10, 'profit_change')
            display_df = top_profit_items[['item_desc', 'profit_change', 'gross_profit_2024']].copy()
            display_df.columns = ['Item', 'Profit Growth', '2024 Profit']
            display_df['Profit Growth'] = display_df['Profit Growth'].apply(lambda x: f"${x:,.0f}")
            display_df['2024 Profit'] = display_df['2024 Profit'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            if len(top_profit_items) > 0:
                st.success(f"✅ **Recommendation**: These high-profit items should be prioritized in your portfolio")
    
    with deep_tab2:
        st.markdown("### ⚠️ Underperformers (Declining Performance)")
        
        under_col1, under_col2 = st.columns(2)
        
        with under_col1:
            st.markdown("#### 📉 Top 10 Declining Items by Revenue")
            bottom_items = item_comparison.nsmallest(10, 'revenue_change')
            display_df = bottom_items[['item_desc', 'revenue_change', 'revenue_2024']].copy()
            display_df.columns = ['Item', 'Revenue Decline', '2024 Revenue']
            display_df['Revenue Decline'] = display_df['Revenue Decline'].apply(lambda x: f"${x:,.0f}")
            display_df['2024 Revenue'] = display_df['2024 Revenue'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        with under_col2:
            st.markdown("#### 💸 Top 10 Declining Items by Profit")
            bottom_profit_items = item_comparison.nsmallest(10, 'profit_change')
            display_df = bottom_profit_items[['item_desc', 'profit_change', 'gross_profit_2024']].copy()
            display_df.columns = ['Item', 'Profit Decline', '2024 Profit']
            display_df['Profit Decline'] = display_df['Profit Decline'].apply(lambda x: f"${x:,.0f}")
            display_df['2024 Profit'] = display_df['2024 Profit'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        st.warning(f"⚠️ **Action Required**: Review these items for discontinuation, repricing, or promotional campaigns")
    
    with deep_tab3:
        st.markdown("### 📊 Category & Vendor Intelligence")
        
        intell_col1, intell_col2 = st.columns(2)
        
        with intell_col1:
            st.markdown("#### 🎯 Category Performance Details")
            if not cat_comparison.empty:
                # Show top 5 growing and declining categories with expandable details
                st.markdown("**Top 5 Growing Categories:**")
                top_cats = cat_comparison.nlargest(5, 'profit_change')
                for idx, row in top_cats.iterrows():
                    with st.expander(f"🟢 {row['category']} (+${row['profit_change']:,.0f})", expanded=False):
                        exp_col1, exp_col2 = st.columns(2)
                        with exp_col1:
                            st.metric("2024 Profit", f"${row['total_profit_2024']:,.0f}")
                            st.metric("Profit Change", f"${row['profit_change']:,.0f}")
                        with exp_col2:
                            st.metric("2024 Margin", f"{row['margin_pct_2024']:.1f}%")
                            st.metric("Margin Change", f"{row['margin_change']:+.1f} pp")
                        st.success("**Strategy**: Increase inventory, expand product range, boost marketing investment")
                
                st.markdown("**Bottom 5 Declining Categories:**")
                bottom_cats = cat_comparison.nsmallest(5, 'profit_change')
                for idx, row in bottom_cats.iterrows():
                    with st.expander(f"🔴 {row['category']} (${row['profit_change']:,.0f})", expanded=False):
                        exp_col1, exp_col2 = st.columns(2)
                        with exp_col1:
                            st.metric("2024 Profit", f"${row['total_profit_2024']:,.0f}")
                            st.metric("Profit Change", f"${row['profit_change']:,.0f}")
                        with exp_col2:
                            st.metric("2024 Margin", f"{row['margin_pct_2024']:.1f}%")
                            st.metric("Margin Change", f"{row['margin_change']:+.1f} pp")
                        if row['total_profit_2024'] < 0:
                            st.error("**Critical**: Negative profit! Consider exit or major restructuring")
                        else:
                            st.warning("**Strategy**: Review pricing, reduce inventory investment, or phase out low performers")
        
        with intell_col2:
            st.markdown("#### 🏢 Vendor Performance Details")
            if not vendor_comparison.empty and vendor_col is not None:
                st.markdown("**Top 5 Growing Vendors:**")
                top_vendors = vendor_comparison.nlargest(5, 'change')
                for idx, row in top_vendors.iterrows():
                    with st.expander(f"🟢 {row[vendor_col]} (+${row['change']:,.0f})", expanded=False):
                        st.metric("2024 Profit", f"${row['total_profit_2024']:,.0f}")
                        st.metric("Profit Change", f"${row['change']:,.0f}")
                        st.success("**Strategy**: Strengthen partnership, negotiate volume discounts, explore exclusive agreements")
                
                st.markdown("**Declining Vendors:**")
                bottom_vendors = vendor_comparison[vendor_comparison['change'] < 0].nsmallest(5, 'change')
                for idx, row in bottom_vendors.iterrows():
                    with st.expander(f"🔴 {row[vendor_col]} (${row['change']:,.0f})", expanded=False):
                        st.metric("2024 Profit", f"${row['total_profit_2024']:,.0f}")
                        st.metric("Profit Change", f"${row['change']:,.0f}")
                        st.warning("**Strategy**: Renegotiate terms, diversify suppliers, or phase out underperformers")
            else:
                st.info("Vendor data not available for comparison")
    
    st.markdown("---")
    
    # 3-PHASE ACTION PLAN (ENHANCED)
    st.markdown("## 🗺️ Strategic 12-Month Roadmap")
    
    phase1, phase2, phase3 = st.columns(3)
    
    with phase1:
        st.markdown("### Phase 1: Immediate (0-30 Days)")
        st.markdown("""
        **Objective:** Secure and strengthen profitability
        
        **Actions:**
        - 🎯 Protect profit margins
        - 🎯 Cost analysis deep dive
        - 🎯 Vendor performance review
        - 🎯 Category health check
        
        **Targets:**
        - Margin: → 3-5%
        - Negative-margin SKUs identified
        - Vendor compliance ≥ 90%
        """)
    
    with phase2:
        st.markdown("### Phase 2: Acceleration (30-90 Days)")
        st.markdown("""
        **Objective:** Drive margin to 8-10%
        
        **Actions:**
        - 🚀 High-margin product focus
        - 🚀 Category rebalancing
        - 🚀 Dynamic pricing strategy
        - 🚀 Operational efficiency
        
        **Targets:**
        - Margin: → 8-10%
        - SKU profitability ≥ 90%
        - Inventory turnover ≥ 2×
        """)
    
    with phase3:
        st.markdown("### Phase 3: Sustainable Growth (90-365 Days)")
        st.markdown("""
        **Objective:** Build scalable profitable business
        
        **Actions:**
        - 🌐 BI platform deployment
        - 🌐 Advanced analytics
        - 🌐 Portfolio optimization
        - 🌐 Financial planning
        
        **Targets:**
        - Margin: ≥ 12%
        - Revenue: > $450M
        - Profit: 10× growth
        """)
    
    st.markdown("---")
    
    # DOWNLOAD SECTION (ENHANCED)
    st.markdown("## 💾 Download Comprehensive Reports & Data")
    st.info("📥 Export detailed analysis for presentations, strategic planning, and deeper investigation")
    
    download_col1, download_col2, download_col3, download_col4 = st.columns(4)
    
    with download_col1:
        # Generate full report as markdown
        report_md = f"""# Executive Report: 2023 → 2024 Performance Analysis

## Executive Summary

Revenue: ${revenue_2023:,.0f} → ${revenue_2024:,.0f} ({revenue_change_pct:+.1f}%)
Profit: ${profit_2023:,.0f} → ${profit_2024:,.0f} (+${profit_change:,.0f})
Margin: {margin_2023:.1f}% → {margin_2024:.1f}% ({margin_change:+.1f} pp)
Volume: {qty_2023:,.0f} → {qty_2024:,.0f} ({qty_change_pct:+.1f}%)
SKUs: {items_2023} → {items_2024} ({items_change:+,})

{'**TURNAROUND ACHIEVED**: From loss to profitability!' if turned_profitable else ''}

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
        
        st.download_button(
            label="📄 Download Report (Markdown)",
            data=report_md,
            file_name=f"executive_report_2023_2024_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown"
        )
    
    with download_col2:
        # Metrics comparison CSV
        metrics_df = pd.DataFrame(metrics_data)
        csv = metrics_df.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="📊 Download Metrics (CSV)",
            data=csv,
            file_name=f"metrics_comparison_2023_2024_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    with download_col3:
        # Category comparison
        if not cat_comparison.empty:
            csv = cat_comparison.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="📁 Category Analysis",
                data=csv,
                file_name=f"category_analysis_2023_2024_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
    
    with download_col4:
        # Item-level performance
        item_export = item_comparison[['item_desc', 'revenue_2023', 'revenue_2024', 'revenue_change',
                                       'gross_profit_2023', 'gross_profit_2024', 'profit_change',
                                       'sales_qty_2023', 'sales_qty_2024']].copy()
        csv = item_export.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="🎯 Item Performance",
            data=csv,
            file_name=f"item_performance_2023_2024_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    # Additional insights
    st.markdown("---")
    st.success("✅ Enhanced Report Generated Successfully!")
    st.caption("💡 This report includes corrected profit calculations, deep analytics, strategic recommendations, and advanced visualizations.")


def generate_report_2024_2025_tab(enriched_df):
    """
    Generate ENHANCED comprehensive executive report for 2024→2025 period
    Focused on efficiency gains despite revenue contraction
    """
    # Custom CSS (same as 2023-2024)
    st.markdown("""
    <style>
    .big-font {
        font-size: 24px !important;
        font-weight: bold;
        color: #4da6ff;
    }
    .highlight-box {
        padding: 20px;
        border-radius: 10px;
        background-color: #1e3a5f;
        border-left: 5px solid #4da6ff;
        margin: 10px 0;
        color: #e0e0e0;
    }
    .success-box {
        padding: 15px;
        border-radius: 8px;
        background-color: #1a472a;
        border-left: 4px solid #28a745;
        color: #d4edda;
    }
    .warning-box {
        padding: 15px;
        border-radius: 8px;
        background-color: #4d3800;
        border-left: 4px solid #ffc107;
        color: #fff3cd;
    }
    .danger-box {
        padding: 15px;
        border-radius: 8px;
        background-color: #4a1c1c;
        border-left: 4px solid #dc3545;
        color: #f8d7da;
    }
    .info-box {
        padding: 15px;
        border-radius: 8px;
        background-color: #1a3d4d;
        border-left: 4px solid #17a2b8;
        color: #d1ecf1;
    }
    </style>
    """, unsafe_allow_html=True)
    
    st.title("📋 Executive Performance Report: 2024 → 2025")
    st.markdown("### 🎯 Efficiency & Profitability Optimization Analysis")
    st.caption(f"📅 Generated: {datetime.now().strftime('%B %d, %Y at %H:%M')}")
    st.markdown("---")
    
    # Check if we have both years
    available_years = sorted(enriched_df['year'].dropna().unique())
    if 2024 not in available_years or 2025 not in available_years:
        st.warning("⚠️ This report requires both 2024 and 2025 data")
        return
    
    # Filter data for each year
    df_2024 = enriched_df[enriched_df['year'] == 2024].copy()
    df_2025 = enriched_df[enriched_df['year'] == 2025].copy()
    
    # Calculate comprehensive metrics
    prof_2024 = calculate_profitability_metrics(df_2024)
    prof_2025 = calculate_profitability_metrics(df_2025)
    
    revenue_2024 = df_2024['revenue'].sum()
    revenue_2025 = df_2025['revenue'].sum()
    revenue_change = revenue_2025 - revenue_2024
    revenue_change_pct = (revenue_change / revenue_2024 * 100) if revenue_2024 != 0 else 0
    
    profit_2024 = df_2024['gross_profit'].sum()
    profit_2025 = df_2025['gross_profit'].sum()
    profit_change = profit_2025 - profit_2024
    profit_change_pct = (profit_change / profit_2024 * 100) if profit_2024 != 0 else 0
    
    margin_2024 = (profit_2024 / revenue_2024 * 100) if revenue_2024 != 0 else 0
    margin_2025 = (profit_2025 / revenue_2025 * 100) if revenue_2025 != 0 else 0
    margin_change = margin_2025 - margin_2024
    
    qty_2024 = df_2024['sales_qty'].sum()
    qty_2025 = df_2025['sales_qty'].sum()
    qty_change = qty_2025 - qty_2024
    qty_change_pct = (qty_change / qty_2024 * 100) if qty_2024 != 0 else 0
    
    items_2024 = df_2024['barcode'].nunique()
    items_2025 = df_2025['barcode'].nunique()
    items_change = items_2025 - items_2024
    
    # Pre-calculate comparison DataFrames
    cat_2024 = get_profit_by_category(prof_2024)
    cat_2025 = get_profit_by_category(prof_2025)
    cat_comparison = pd.DataFrame()
    
    if not cat_2024.empty and not cat_2025.empty:
        cat_comparison = cat_2024[['category', 'total_profit', 'margin_pct']].merge(
            cat_2025[['category', 'total_profit', 'margin_pct']],
            on='category', how='outer', suffixes=('_2024', '_2025')
        ).fillna(0)
        cat_comparison['profit_change'] = cat_comparison['total_profit_2025'] - cat_comparison['total_profit_2024']
        cat_comparison['margin_change'] = cat_comparison['margin_pct_2025'] - cat_comparison['margin_pct_2024']
    
    vendor_2024 = get_profit_by_vendor(prof_2024)
    vendor_2025 = get_profit_by_vendor(prof_2025)
    vendor_comparison = pd.DataFrame()
    vendor_col = None
    
    if not vendor_2024.empty and not vendor_2025.empty:
        vendor_col = vendor_2024.columns[0]
        vendor_comparison = vendor_2024[[vendor_col, 'total_profit']].merge(
            vendor_2025[[vendor_col, 'total_profit']],
            on=vendor_col, how='outer', suffixes=('_2024', '_2025')
        ).fillna(0)
        vendor_comparison['change'] = vendor_comparison['total_profit_2025'] - vendor_comparison['total_profit_2024']
    
    # EXECUTIVE SUMMARY
    st.markdown("## 🎯 EXCLUSIVE EXECUTIVE SUMMARY")
    st.markdown("### The Efficiency Transformation Story")
    
    summary_col1, summary_col2 = st.columns([2, 1])
    
    with summary_col1:
        st.markdown("""
        <div class="info-box">
        <h4 style="color: #0c5460;">📊 Strategic Transformation: Quality Over Quantity</h4>
        <p style="font-size: 16px;">
        <strong>The company achieved remarkable profitability growth despite revenue contraction.</strong>
        </p>
        <ul>
        <li><strong style="font-size: 18px; color: #28a745;">Profit Nearly Tripled: +192.4%</strong></li>
        <li>Margin improved from <strong>1.5%</strong> to <strong>7.7%</strong> (+6.2 pp)</li>
        <li>Revenue contracted by <strong>42.6%</strong> (strategic portfolio optimization)</li>
        <li>Volume declined by <strong>48.3%</strong> (SKU rationalization)</li>
        </ul>
        <p style="color: #0c5460; font-size: 14px;"><strong>Interpretation:</strong> This represents a deliberate shift from volume-driven growth to profit-focused operations - focusing on high-margin products and eliminating unprofitable SKUs.</p>
        </div>
        """, unsafe_allow_html=True)
    
    with summary_col2:
        st.metric("2025 Revenue", f"${revenue_2025/1e6:.1f}M", f"{revenue_change_pct:+.1f}%", delta_color="inverse")
        st.metric("2025 Profit", f"${profit_2025/1e6:.1f}M", f"{profit_change_pct:+.1f}%")
        st.metric("2025 Margin", f"{margin_2025:.1f}%", f"{margin_change:+.1f} pp")
    
    st.markdown("---")
    
    # EXECUTIVE HIGHLIGHTS DASHBOARD
    st.markdown("## 🎯 Executive Highlights Dashboard")
    
    viz_col1, viz_col2 = st.columns([3, 2])
    
    with viz_col1:
        # Financial performance chart
        fig = go.Figure()
        fig.add_trace(go.Bar(
            name='Revenue',
            x=['2024', '2025'],
            y=[revenue_2024/1e6, revenue_2025/1e6],
            marker_color='#1f77b4',
            text=[f'${revenue_2024/1e6:.1f}M', f'${revenue_2025/1e6:.1f}M'],
            textposition='auto'
        ))
        fig.add_trace(go.Bar(
            name='Profit',
            x=['2024', '2025'],
            y=[profit_2024/1e6, profit_2025/1e6],
            marker_color='#2ca02c',
            text=[f'${profit_2024/1e6:.1f}M', f'${profit_2025/1e6:.1f}M'],
            textposition='auto'
        ))
        fig.update_layout(
            title='Revenue & Profit Comparison (in Millions)',
            barmode='group',
            height=300,
            showlegend=True
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with viz_col2:
        # Margin improvement visualization
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=['2024', '2025'],
            y=[margin_2024, margin_2025],
            mode='lines+markers+text',
            marker=dict(size=20, color=['orange', 'green']),
            line=dict(width=4, color='#1f77b4'),
            text=[f'{margin_2024:.1f}%', f'{margin_2025:.1f}%'],
            textposition='top center',
            textfont=dict(size=16, color='black')
        ))
        fig.add_hline(y=10, line_dash="dash", line_color="green", annotation_text="Industry Target (10%)", annotation_position="right")
        fig.update_layout(
            title='Margin Improvement Trajectory',
            yaxis_title='Margin %',
            height=300
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Three highlight cards
    insight_highlight_col1, insight_highlight_col2, insight_highlight_col3 = st.columns(3)
    
    with insight_highlight_col1:
        st.markdown(f"""
        <div style="padding: 15px; border-radius: 8px; background-color: #1a472a; border-left: 4px solid #28a745;">
        <h4 style="color: #5cb85c;">🏆 Profit Excellence</h4>
        <p style="font-size: 14px; color: #d4edda;">Profit grew <strong>+192.4%</strong></p>
        <p style="font-size: 12px; color: #c3e6cb;">${profit_2024/1e6:.1f}M → ${profit_2025/1e6:.1f}M (+${profit_change/1e6:.1f}M)</p>
        </div>
        """, unsafe_allow_html=True)
    
    with insight_highlight_col2:
        st.markdown(f"""
        <div style="padding: 15px; border-radius: 8px; background-color: #1a472a; border-left: 4px solid #28a745;">
        <h4 style="color: #5cb85c;">📈 Margin Success</h4>
        <p style="font-size: 14px; color: #d4edda;">Margin improved <strong>+6.2pp</strong></p>
        <p style="font-size: 12px; color: #c3e6cb;">1.5% → 7.7% (5× improvement)</p>
        </div>
        """, unsafe_allow_html=True)
    
    with insight_highlight_col3:
        margin_bg = "#4d3800" if margin_2025 < 10 else "#1a472a"
        margin_color = "#ffc107" if margin_2025 < 10 else "#28a745"
        margin_text_color = "#fff3cd" if margin_2025 < 10 else "#d4edda"
        st.markdown(f"""
        <div style="padding: 15px; border-radius: 8px; background-color: {margin_bg}; border-left: 4px solid {margin_color};">
        <h4 style="color: {margin_color};">🎯 Next Milestone</h4>
        <p style="font-size: 14px; color: {margin_text_color};">Current: <strong>{margin_2025:.1f}%</strong></p>
        <p style="font-size: 12px; color: {margin_text_color};">Gap to 10%: {10-margin_2025:.1f}pp remaining</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # KEY PERFORMANCE METRICS
    st.markdown("## 📊 Detailed Performance Metrics")
    
    metrics_data = {
        "Metric": ["Revenue", "Profit", "Margin", "Sales Quantity", "SKUs"],
        "2024": [
            f"${revenue_2024:,.0f}",
            f"${profit_2024:,.0f}",
            f"{margin_2024:.1f}%",
            f"{qty_2024:,.0f}",
            f"{items_2024:,}"
        ],
        "2025": [
            f"${revenue_2025:,.0f}",
            f"${profit_2025:,.0f}",
            f"{margin_2025:.1f}%",
            f"{qty_2025:,.0f}",
            f"{items_2025:,}"
        ],
        "Change": [
            f"${revenue_change:,.0f} ({revenue_change_pct:.1f}%)",
            f"+${profit_change:,.0f} (+{profit_change_pct:.1f}%)",
            f"{margin_change:+.1f} pp",
            f"{qty_change:+,.0f} ({qty_change_pct:.1f}%)",
            f"{items_change:+,}"
        ],
        "Status": [
            "⚠️ Strategic Contraction",
            "✅ Excellent Growth",
            "✅ Major Improvement",
            "⚠️ Portfolio Optimization",
            "⚠️ Rationalization"
        ]
    }
    
    st.dataframe(pd.DataFrame(metrics_data), use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # KEY BUSINESS INSIGHTS
    st.markdown("## 🔍 Strategic Analysis & Insights")
    
    insight_col1, insight_col2 = st.columns(2)
    
    with insight_col1:
        st.markdown("### ✅ Strategic Wins")
        
        achievements = []
        achievements.append(f"**✅ Profit Growth**: Nearly tripled (+{profit_change_pct:.1f}%, +${profit_change:,.0f})")
        achievements.append(f"**✅ Margin Excellence**: From {margin_2024:.1f}% to {margin_2025:.1f}% (+{margin_change:.1f} pp)")
        achievements.append(f"**✅ Operational Efficiency**: More profit with less revenue (focus on quality)")
        
        if not cat_comparison.empty:
            top_cat = cat_comparison.nlargest(1, 'profit_change').iloc[0]
            if top_cat['profit_change'] > 0:
                achievements.append(f"**✅ Top Category**: {top_cat['category']} (+${top_cat['profit_change']:,.0f})")
        
        if not vendor_comparison.empty and vendor_col is not None:
            top_vendors = vendor_comparison.nlargest(2, 'change')
            vendors_text = ", ".join([f"{row[vendor_col]}" for _, row in top_vendors.iterrows() if row['change'] > 0])
            if vendors_text:
                achievements.append(f"**✅ Top Vendors**: {vendors_text}")
        
        for achievement in achievements:
            st.markdown(achievement)
    
    with insight_col2:
        st.markdown("### ⚠️ Strategic Considerations")
        
        considerations = []
        
        if revenue_change_pct < 0:
            considerations.append(f"**⚠️ Revenue Contraction**: {abs(revenue_change_pct):.1f}% decline requires growth plan")
        
        if qty_change_pct < 0:
            considerations.append(f"**⚠️ Volume Decline**: {abs(qty_change_pct):.1f}% reduction - assess market impact")
        
        if items_change < 0:
            considerations.append(f"**⚠️ SKU Portfolio**: Lost {abs(items_change)} SKUs - evaluate reintroduction opportunities")
        
        if margin_2025 < 10:
            considerations.append(f"**⚠️ Margin Gap**: Current {margin_2025:.1f}% vs target 10% ({10-margin_2025:.1f}pp to go)")
        
        if not cat_comparison.empty:
            declining_cats = cat_comparison[cat_comparison['profit_change'] < 0]
            if not declining_cats.empty:
                worst_cats = declining_cats.nsmallest(2, 'profit_change')
                cats_text = ", ".join([f"{row['category']}" for _, row in worst_cats.iterrows()])
                considerations.append(f"**⚠️ Declining Categories**: {cats_text}")
        
        if considerations:
            for consideration in considerations:
                st.markdown(consideration)
        else:
            st.success("✅ No major strategic concerns")
    
    st.markdown("---")
    
    # DEEP DIVE ANALYSIS
    st.markdown("## 🔍 Deep Dive Analysis")
    
    deep_tab1, deep_tab2, deep_tab3 = st.tabs(["🏆 Top Performers", "📉 Underperformers", "📊 Category & Vendor Intelligence"])
    
    with deep_tab1:
        st.markdown("### 🚀 Star Performers")
        
        item_comparison = prof_2024[['barcode', 'item_desc', 'revenue', 'gross_profit']].merge(
            prof_2025[['barcode', 'item_desc', 'revenue', 'gross_profit']],
            on=['barcode', 'item_desc'], how='outer', suffixes=('_2024', '_2025')
        ).fillna(0)
        item_comparison['revenue_change'] = item_comparison['revenue_2025'] - item_comparison['revenue_2024']
        item_comparison['profit_change'] = item_comparison['gross_profit_2025'] - item_comparison['gross_profit_2024']
        
        perf_col1, perf_col2 = st.columns(2)
        
        with perf_col1:
            st.markdown("#### 💎 Top 10 Growing Items by Revenue")
            top_items = item_comparison.nlargest(10, 'revenue_change')
            display_df = top_items[['item_desc', 'revenue_change', 'revenue_2025']].copy()
            display_df.columns = ['Item', 'Revenue Growth', '2025 Revenue']
            display_df['Revenue Growth'] = display_df['Revenue Growth'].apply(lambda x: f"${x:,.0f}")
            display_df['2025 Revenue'] = display_df['2025 Revenue'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            if len(top_items) > 0:
                st.success(f"💡 **Top performer** grew by ${top_items.iloc[0]['revenue_change']:,.0f}")
        
        with perf_col2:
            st.markdown("#### 💰 Top 10 Growing Items by Profit")
            top_profit_items = item_comparison.nlargest(10, 'profit_change')
            display_df = top_profit_items[['item_desc', 'profit_change', 'gross_profit_2025']].copy()
            display_df.columns = ['Item', 'Profit Growth', '2025 Profit']
            display_df['Profit Growth'] = display_df['Profit Growth'].apply(lambda x: f"${x:,.0f}")
            display_df['2025 Profit'] = display_df['2025 Profit'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            if len(top_profit_items) > 0:
                st.success(f"💡 These high-margin items drove the profit surge")
    
    with deep_tab2:
        st.markdown("### ⚠️ Underperformers")
        
        under_col1, under_col2 = st.columns(2)
        
        with under_col1:
            st.markdown("#### 📉 Top 10 Declining Items by Revenue")
            bottom_items = item_comparison.nsmallest(10, 'revenue_change')
            display_df = bottom_items[['item_desc', 'revenue_change', 'revenue_2025']].copy()
            display_df.columns = ['Item', 'Revenue Decline', '2025 Revenue']
            display_df['Revenue Decline'] = display_df['Revenue Decline'].apply(lambda x: f"${x:,.0f}")
            display_df['2025 Revenue'] = display_df['2025 Revenue'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        with under_col2:
            st.markdown("#### 💸 Top 10 Declining Items by Profit")
            bottom_profit_items = item_comparison.nsmallest(10, 'profit_change')
            display_df = bottom_profit_items[['item_desc', 'profit_change', 'gross_profit_2025']].copy()
            display_df.columns = ['Item', 'Profit Decline', '2025 Profit']
            display_df['Profit Decline'] = display_df['Profit Decline'].apply(lambda x: f"${x:,.0f}")
            display_df['2025 Profit'] = display_df['2025 Profit'].apply(lambda x: f"${x:,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        st.info("💡 **Note**: Some declines may be intentional as part of portfolio optimization strategy")
    
    with deep_tab3:
        st.markdown("### 📊 Category & Vendor Intelligence")
        
        intell_col1, intell_col2 = st.columns(2)
        
        with intell_col1:
            st.markdown("#### 🎯 Category Performance")
            if not cat_comparison.empty:
                st.markdown("**Top 5 Growing Categories:**")
                top_cats = cat_comparison.nlargest(5, 'profit_change')
                for idx, row in top_cats.iterrows():
                    if row['profit_change'] > 0:
                        with st.expander(f"🟢 {row['category']} (+${row['profit_change']:,.0f})", expanded=False):
                            exp_col1, exp_col2 = st.columns(2)
                            with exp_col1:
                                st.metric("2025 Profit", f"${row['total_profit_2025']:,.0f}")
                                st.metric("Change", f"${row['profit_change']:,.0f}")
                            with exp_col2:
                                st.metric("2025 Margin", f"{row['margin_pct_2025']:.1f}%")
                                st.metric("Margin Δ", f"{row['margin_change']:+.1f} pp")
                            st.success("**Strategy**: Scale these categories - they're driving profitability")
        
        with intell_col2:
            st.markdown("#### 🏢 Vendor Performance")
            if not vendor_comparison.empty and vendor_col is not None:
                st.markdown("**Top 5 Growing Vendors:**")
                top_vendors = vendor_comparison.nlargest(5, 'change')
                for idx, row in top_vendors.iterrows():
                    if row['change'] > 0:
                        with st.expander(f"🟢 {row[vendor_col]} (+${row['change']:,.0f})", expanded=False):
                            st.metric("2025 Profit", f"${row['total_profit_2025']:,.0f}")
                            st.metric("Change", f"${row['change']:,.0f}")
                            st.success("**Strategy**: Strengthen these partnerships")
    
    st.markdown("---")
    
    # STRATEGIC ROADMAP
    st.markdown("## 🗺️ Strategic Roadmap: From Efficiency to Growth")
    
    roadmap_col1, roadmap_col2, roadmap_col3 = st.columns(3)
    
    with roadmap_col1:
        st.markdown("""
        <div class="warning-box">
        <h4>Phase 1: Immediate (0-30 Days)</h4>
        <p><strong>Objective:</strong> Secure & Communicate</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        **Actions:**
        - 📊 Executive dashboard communication
        - 🔍 SKU rationalization audit (48 lost)
        - ⚠️ Vendor urgency mapping
        - 📈 Internal briefing preparation
        
        **Targets:**
        - Document efficiency gains
        - Identify SKU reintroduction candidates
        - Plan revenue recovery strategy
        """)
    
    with roadmap_col2:
        st.markdown("""
        <div class="info-box">
        <h4>Phase 2: Recovery (30-90 Days)</h4>
        <p><strong>Objective:</strong> Balanced Growth</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        **Actions:**
        - 🚀 Category optimization (focus on winners)
        - 🤝 Vendor realignment
        - 📦 Supply chain efficiency
        - 📱 Sales & marketing integration
        
        **Targets:**
        - Margin: Maintain 7-8%
        - Revenue: Begin recovery (+10-15%)
        - SKU Portfolio: Add 20-30 profitable items
        """)
    
    with roadmap_col3:
        st.markdown("""
        <div class="success-box">
        <h4>Phase 3: Scale (90-365 Days)</h4>
        <p><strong>Objective:</strong> Profitable Growth</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        **Actions:**
        - 📈 Market share recovery program
        - 🤖 Advanced analytics & BI
        - 🏆 Vendor excellence program
        - 🎯 Category expansion
        
        **Targets:**
        - Margin: ≥ 10% (sustainable)
        - Revenue: $350M+ (growth with profit)
        - Market Position: Leadership reinforced
        """)
    
    st.markdown("---")
    
    # DOWNLOADS
    st.markdown("## 💾 Download Comprehensive Reports")
    st.info("📥 Export detailed analysis for presentations and strategic planning")
    
    download_col1, download_col2, download_col3, download_col4 = st.columns(4)
    
    with download_col1:
        report_md = f"""# Executive Report: 2024 → 2025 Performance Analysis

## Executive Summary

**Strategic Transformation: Quality Over Quantity**

- Revenue: ${revenue_2024:,.0f} → ${revenue_2025:,.0f} ({revenue_change_pct:+.1f}%)
- Profit: ${profit_2024:,.0f} → ${profit_2025:,.0f} (+{profit_change_pct:.1f}%)
- Margin: {margin_2024:.1f}% → {margin_2025:.1f}% ({margin_change:+.1f} pp)
- Volume: {qty_2024:,.0f} → {qty_2025:,.0f} ({qty_change_pct:+.1f}%)
- SKUs: {items_2024} → {items_2025} ({items_change:+,})

**KEY ACHIEVEMENT**: Profit nearly tripled (+192.4%) through operational excellence and portfolio optimization.

**STRATEGIC SHIFT**: From volume-driven to profit-focused operations.

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
        
        st.download_button(
            label="📄 Executive Summary",
            data=report_md,
            file_name=f"executive_report_2024_2025_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown"
        )
    
    with download_col2:
        metrics_df = pd.DataFrame(metrics_data)
        csv = metrics_df.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="📊 Full Metrics",
            data=csv,
            file_name=f"metrics_comparison_2024_2025_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    with download_col3:
        if not cat_comparison.empty:
            csv = cat_comparison.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label="📁 Category Analysis",
                data=csv,
                file_name=f"category_analysis_2024_2025_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
    
    with download_col4:
        item_export = item_comparison[['item_desc', 'revenue_2024', 'revenue_2025', 'revenue_change',
                                       'gross_profit_2024', 'gross_profit_2025', 'profit_change']].copy()
        csv = item_export.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="🎯 Item Performance",
            data=csv,
            file_name=f"item_performance_2024_2025_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    st.markdown("---")
    st.success("✅ Enhanced Report Generated Successfully!")
    st.caption("💡 This report highlights efficiency gains and strategic portfolio optimization from 2024 to 2025.")


def generate_yoy_comparison_tab(enriched_df):
    """
    Generate Year-over-Year comparison analysis
    Shows changes from 2023→2024 and 2024→2025
    """
    st.header("📊 Year-over-Year Performance Comparison")
    st.markdown("**Analyze how your business changed from year to year**")
    
    # Get available years
    available_years = sorted(enriched_df['year'].dropna().unique())
    
    if len(available_years) < 2:
        st.warning("⚠️ Need at least 2 years of data for comparison")
        return
    
    # Create year pairs for comparison
    year_pairs = []
    for i in range(len(available_years) - 1):
        year_pairs.append((available_years[i], available_years[i+1]))
    
    # Analyze each year pair
    for year1, year2 in year_pairs:
        st.markdown("---")
        st.subheader(f"📈 {int(year1)} → {int(year2)} Comparison")
        
        # Filter data
        df_year1 = enriched_df[enriched_df['year'] == year1].copy()
        df_year2 = enriched_df[enriched_df['year'] == year2].copy()
        
        # Calculate metrics for both years
        prof1 = calculate_profitability_metrics(df_year1)
        prof2 = calculate_profitability_metrics(df_year2)
        
        # 1. KEY METRICS COMPARISON
        st.markdown(f"### 💰 Key Performance Metrics")
        
        # Calculate totals
        revenue1 = df_year1['revenue'].sum()
        revenue2 = df_year2['revenue'].sum()
        revenue_change = revenue2 - revenue1
        revenue_change_pct = (revenue_change / revenue1 * 100) if revenue1 != 0 else 0
        
        profit1 = df_year1['gross_profit'].sum()
        profit2 = df_year2['gross_profit'].sum()
        profit_change = profit2 - profit1
        
        # Handle profit percentage change carefully when there's a sign change
        # (from loss to profit or profit to loss)
        if profit1 < 0 and profit2 > 0:
            # Turned profitable - special case
            profit_change_pct = None  # Percentage not meaningful
            profit_pct_display = f"Turned profitable (+${profit_change:,.0f})"
        elif profit1 > 0 and profit2 < 0:
            # Became unprofitable - special case
            profit_change_pct = None
            profit_pct_display = f"Became unprofitable (${profit_change:,.0f})"
        elif profit1 == 0:
            profit_change_pct = None
            profit_pct_display = f"${profit_change:+,.0f}"
        else:
            # Normal case - same sign
            profit_change_pct = (profit_change / abs(profit1) * 100)
            profit_pct_display = f"{profit_change_pct:+.1f}% (${profit_change:+,.0f})"
        
        margin1 = (profit1 / revenue1 * 100) if revenue1 != 0 else 0
        margin2 = (profit2 / revenue2 * 100) if revenue2 != 0 else 0
        margin_change = margin2 - margin1
        
        qty1 = df_year1['sales_qty'].sum()
        qty2 = df_year2['sales_qty'].sum()
        qty_change = qty2 - qty1
        qty_change_pct = (qty_change / qty1 * 100) if qty1 != 0 else 0
        
        items1 = df_year1['barcode'].nunique()
        items2 = df_year2['barcode'].nunique()
        items_change = items2 - items1
        
        # Display comparison metrics
        metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = st.columns(5)
        
        with metric_col1:
            st.metric(
                "💰 Revenue",
                f"${revenue2:,.0f}",
                delta=f"{revenue_change_pct:+.1f}% (${revenue_change:+,.0f})",
                delta_color="normal" if revenue_change >= 0 else "inverse"
            )
        
        with metric_col2:
            st.metric(
                "📊 Profit",
                f"${profit2:,.0f}",
                delta=profit_pct_display,
                delta_color="normal" if profit_change >= 0 else "inverse"
            )
        
        with metric_col3:
            st.metric(
                "📈 Margin",
                f"{margin2:.1f}%",
                delta=f"{margin_change:+.1f}pp",
                delta_color="normal" if margin_change >= 0 else "inverse"
            )
        
        with metric_col4:
            st.metric(
                "📦 Quantity",
                f"{qty2:,.0f}",
                delta=f"{qty_change_pct:+.1f}% ({qty_change:+,.0f})",
                delta_color="normal" if qty_change >= 0 else "inverse"
            )
        
        with metric_col5:
            st.metric(
                "🏷️ SKUs",
                f"{items2:,}",
                delta=f"{items_change:+,}",
                delta_color="normal" if items_change >= 0 else "inverse"
            )
        
        # 2. CATEGORY PERFORMANCE CHANGES
        st.markdown("### 📊 Category Performance Changes")
        
        cat1 = get_profit_by_category(prof1)
        cat2 = get_profit_by_category(prof2)
        
        if not cat1.empty and not cat2.empty:
            # Merge categories
            cat_comparison = cat1[['category', 'total_profit', 'margin_pct']].merge(
                cat2[['category', 'total_profit', 'margin_pct']],
                on='category',
                how='outer',
                suffixes=(f'_{int(year1)}', f'_{int(year2)}')
            ).fillna(0)
            
            cat_comparison[f'profit_change'] = cat_comparison[f'total_profit_{int(year2)}'] - cat_comparison[f'total_profit_{int(year1)}']
            cat_comparison[f'profit_change_pct'] = (
                cat_comparison[f'profit_change'] / cat_comparison[f'total_profit_{int(year1)}'].replace(0, 1) * 100
            )
            cat_comparison[f'margin_change'] = cat_comparison[f'margin_pct_{int(year2)}'] - cat_comparison[f'margin_pct_{int(year1)}']
            
            # Show top improvers and decliners
            cat_col1, cat_col2 = st.columns(2)
            
            with cat_col1:
                st.markdown("#### 📈 Top 5 Improving Categories")
                top_improvers = cat_comparison.nlargest(5, 'profit_change')
                for idx, row in top_improvers.iterrows():
                    st.markdown(f"""
                    **{row['category']}**  
                    Change: ${row['profit_change']:,.0f} ({row['profit_change_pct']:+.1f}%)  
                    Margin: {row[f'margin_pct_{int(year1)}']}% → {row[f'margin_pct_{int(year2)}']}%
                    """)
                    st.markdown("---")
            
            with cat_col2:
                st.markdown("#### 📉 Top 5 Declining Categories")
                top_decliners = cat_comparison.nsmallest(5, 'profit_change')
                for idx, row in top_decliners.iterrows():
                    st.markdown(f"""
                    **{row['category']}**  
                    Change: ${row['profit_change']:,.0f} ({row['profit_change_pct']:+.1f}%)  
                    Margin: {row[f'margin_pct_{int(year1)}']}% → {row[f'margin_pct_{int(year2)}']}%
                    """)
                    st.markdown("---")
        
        # 3. TOP GROWING & DECLINING ITEMS
        st.markdown("### 🎯 Top Growing & Declining Items")
        
        # Merge profitability data
        item_comparison = prof1[['barcode', 'item_desc', 'revenue', 'gross_profit']].merge(
            prof2[['barcode', 'item_desc', 'revenue', 'gross_profit']],
            on=['barcode', 'item_desc'],
            how='outer',
            suffixes=(f'_{int(year1)}', f'_{int(year2)}')
        ).fillna(0)
        
        item_comparison['revenue_change'] = item_comparison[f'revenue_{int(year2)}'] - item_comparison[f'revenue_{int(year1)}']
        item_comparison['profit_change'] = item_comparison[f'gross_profit_{int(year2)}'] - item_comparison[f'gross_profit_{int(year1)}']
        
        item_col1, item_col2 = st.columns(2)
        
        with item_col1:
            st.markdown("#### 🚀 Top 10 Growing Items (by Revenue)")
            top_growth = item_comparison.nlargest(10, 'revenue_change')
            display_df = top_growth[['item_desc', 'revenue_change']].copy()
            display_df.columns = ['Item', 'Revenue Growth']
            display_df['Revenue Growth'] = display_df['Revenue Growth'].apply(lambda x: f"${x:+,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        with item_col2:
            st.markdown("#### 📉 Top 10 Declining Items (by Revenue)")
            top_decline = item_comparison.nsmallest(10, 'revenue_change')
            display_df = top_decline[['item_desc', 'revenue_change']].copy()
            display_df.columns = ['Item', 'Revenue Change']
            display_df['Revenue Change'] = display_df['Revenue Change'].apply(lambda x: f"${x:+,.0f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        # 4. VENDOR PERFORMANCE CHANGES
        st.markdown("### 🏢 Vendor Performance Changes")
        
        vendor1 = get_profit_by_vendor(prof1)
        vendor2 = get_profit_by_vendor(prof2)
        
        if not vendor1.empty and not vendor2.empty:
            vendor_col = vendor1.columns[0]
            vendor_comparison = vendor1[[vendor_col, 'total_profit']].merge(
                vendor2[[vendor_col, 'total_profit']],
                on=vendor_col,
                how='outer',
                suffixes=(f'_{int(year1)}', f'_{int(year2)}')
            ).fillna(0)
            
            vendor_comparison['profit_change'] = vendor_comparison[f'total_profit_{int(year2)}'] - vendor_comparison[f'total_profit_{int(year1)}']
            
            vendor_col1, vendor_col2 = st.columns(2)
            
            with vendor_col1:
                st.markdown("#### 📈 Top 5 Improving Vendors")
                top_vendors = vendor_comparison.nlargest(5, 'profit_change')
                for idx, row in top_vendors.iterrows():
                    st.markdown(f"""
                    **{row[vendor_col]}**  
                    Change: ${row['profit_change']:+,.0f}
                    """)
            
            with vendor_col2:
                st.markdown("#### 📉 Top 5 Declining Vendors")
                bottom_vendors = vendor_comparison.nsmallest(5, 'profit_change')
                for idx, row in bottom_vendors.iterrows():
                    st.markdown(f"""
                    **{row[vendor_col]}**  
                    Change: ${row['profit_change']:+,.0f}
                    """)
        
        # 5. BUSINESS INSIGHTS
        st.markdown("### 💡 Key Business Insights")
        
        insight_col1, insight_col2 = st.columns(2)
        
        with insight_col1:
            st.markdown("#### 📈 Positive Developments")
            insights = []
            
            if revenue_change > 0:
                insights.append(f"✅ Revenue grew by {revenue_change_pct:.1f}% (${revenue_change:,.0f})")
            
            # Handle profit improvements carefully based on sign changes
            if profit_change > 0:
                if profit1 < 0 and profit2 > 0:
                    insights.append(f"✅ **Turned profitable**: From ${profit1:,.0f} loss to ${profit2:,.0f} profit (+${profit_change:,.0f})")
                elif profit1 < 0 and profit2 < 0:
                    insights.append(f"✅ Loss reduced by {abs(profit_change_pct):.1f}%: From ${profit1:,.0f} to ${profit2:,.0f} (+${profit_change:,.0f})")
                else:
                    insights.append(f"✅ Profit grew by {profit_change_pct:.1f}% (${profit_change:,.0f})")
            
            if margin_change > 0:
                insights.append(f"✅ Margin improved by {margin_change:.1f} percentage points ({margin1:.1f}% → {margin2:.1f}%)")
            if qty_change > 0:
                insights.append(f"✅ Sales volume increased by {qty_change_pct:.1f}%")
            if items_change > 0:
                insights.append(f"✅ Added {items_change} new SKUs")
            
            # Category insights
            if not cat_comparison.empty:
                best_cat = cat_comparison.nlargest(1, 'profit_change').iloc[0]
                if best_cat['profit_change'] > 0:
                    insights.append(f"✅ Best performing category: **{best_cat['category']}** (${best_cat['profit_change']:+,.0f})")
            
            if insights:
                for insight in insights:
                    st.markdown(insight)
            else:
                st.markdown("⚠️ No significant positive developments")
        
        with insight_col2:
            st.markdown("#### ⚠️ Areas of Concern")
            concerns = []
            
            if revenue_change < 0:
                concerns.append(f"🔴 Revenue declined by {revenue_change_pct:.1f}% (${revenue_change:,.0f})")
            
            # Handle profit declines carefully based on sign changes
            if profit_change < 0:
                if profit1 > 0 and profit2 < 0:
                    concerns.append(f"🔴 **Became unprofitable**: From ${profit1:,.0f} profit to ${profit2:,.0f} loss (${profit_change:,.0f})")
                elif profit1 < 0 and profit2 < 0:
                    concerns.append(f"🔴 Loss increased by {abs(profit_change_pct):.1f}%: From ${profit1:,.0f} to ${profit2:,.0f} (${profit_change:,.0f})")
                else:
                    concerns.append(f"🔴 Profit decreased by {profit_change_pct:.1f}% (${profit_change:,.0f})")
            
            if margin_change < 0:
                concerns.append(f"🔴 Margin declined by {abs(margin_change):.1f} percentage points ({margin1:.1f}% → {margin2:.1f}%)")
            if qty_change < 0:
                concerns.append(f"🔴 Sales volume decreased by {abs(qty_change_pct):.1f}%")
            if items_change < 0:
                concerns.append(f"🔴 Lost {abs(items_change)} SKUs")
            
            # Category concerns
            if not cat_comparison.empty:
                worst_cat = cat_comparison.nsmallest(1, 'profit_change').iloc[0]
                if worst_cat['profit_change'] < 0:
                    concerns.append(f"🔴 Worst performing category: **{worst_cat['category']}** (${worst_cat['profit_change']:,.0f})")
            
            if concerns:
                for concern in concerns:
                    st.markdown(concern)
            else:
                st.markdown("✅ No major concerns identified")
        
        # 6. DOWNLOAD COMPARISON DATA
        st.markdown("### 💾 Download Comparison Data")
        
        download_col1, download_col2, download_col3 = st.columns(3)
        
        with download_col1:
            # Category comparison
            if not cat_comparison.empty:
                csv = cat_comparison.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label=f"📥 Category Comparison {int(year1)}-{int(year2)}",
                    data=csv,
                    file_name=f"category_comparison_{int(year1)}_{int(year2)}_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
        
        with download_col2:
            # Item comparison
            csv = item_comparison.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Item Comparison {int(year1)}-{int(year2)}",
                data=csv,
                file_name=f"item_comparison_{int(year1)}_{int(year2)}_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        
        with download_col3:
            # Vendor comparison
            if not vendor_comparison.empty:
                csv = vendor_comparison.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label=f"📥 Vendor Comparison {int(year1)}-{int(year2)}",
                    data=csv,
                    file_name=f"vendor_comparison_{int(year1)}_{int(year2)}_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )


def generate_year_insights_tab(enriched_df, year):
    """
    Generate a comprehensive insights tab for a specific year
    """
    st.header(f"📊 Business Insights & Analysis for {int(year)}")
    st.info(f"🔍 **Viewing data for Year {int(year)} only**")
    
    # Filter data for this specific year
    year_df = enriched_df[enriched_df['year'] == year].copy()
    
    if year_df.empty:
        st.warning(f"⚠️ No data available for year {int(year)}")
        return
    
    # Calculate metrics for this year
    year_profitability = calculate_profitability_metrics(year_df)
    year_abc, year_abc_summary = perform_abc_analysis(year_profitability)
    year_movers, year_slow_movers = get_fast_slow_movers(year_df, year_profitability)
    year_time_series = prepare_time_series(year_df)
    year_seasonality = detect_seasonality(year_time_series)
    year_category_profit = get_profit_by_category(year_profitability)
    year_vendor_profit = get_profit_by_vendor(year_profitability)
    
    # 1. KEY PERFORMANCE INDICATORS
    st.markdown("---")
    st.subheader("📈 Key Performance Indicators")
    
    kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
    
    total_revenue = year_df['revenue'].sum()
    total_profit = year_df['gross_profit'].sum()
    avg_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
    total_qty = year_df['sales_qty'].sum()
    unique_items = year_df['barcode'].nunique()
    
    with kpi_col1:
        st.metric("💰 Total Revenue", f"${total_revenue:,.0f}")
    with kpi_col2:
        st.metric("📊 Total Profit", f"${total_profit:,.0f}")
    with kpi_col3:
        st.metric("📈 Avg Margin", f"{avg_margin:.1f}%",
                 delta="Healthy" if avg_margin > 20 else "Critical" if avg_margin < 0 else "Review")
    with kpi_col4:
        st.metric("📦 Total Qty Sold", f"{total_qty:,.0f}")
    with kpi_col5:
        st.metric("🏷️ Active SKUs", f"{unique_items:,}")
    
    # 2. TOP PERFORMERS
    st.markdown("---")
    st.subheader("🏆 Top Performers")
    
    top_col1, top_col2 = st.columns(2)
    
    with top_col1:
        st.markdown("#### 💵 Top 10 by Revenue")
        top_revenue = get_top_performers(year_profitability, 'revenue', 10)
        if not top_revenue.empty:
            display_df = top_revenue[['item_desc', 'revenue', 'margin_pct']].copy()
            display_df.columns = ['Item', 'Revenue', 'Margin %']
            display_df['Revenue'] = display_df['Revenue'].apply(lambda x: f"${x:,.0f}")
            display_df['Margin %'] = display_df['Margin %'].apply(lambda x: f"{x:.1f}%")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    with top_col2:
        st.markdown("#### 💰 Top 10 by Profit")
        top_profit = get_top_performers(year_profitability, 'gross_profit', 10)
        if not top_profit.empty:
            display_df = top_profit[['item_desc', 'gross_profit', 'margin_pct']].copy()
            display_df.columns = ['Item', 'Profit', 'Margin %']
            display_df['Profit'] = display_df['Profit'].apply(lambda x: f"${x:,.0f}")
            display_df['Margin %'] = display_df['Margin %'].apply(lambda x: f"{x:.1f}%")
            st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    # 3. ALERTS & CRITICAL ITEMS
    st.markdown("---")
    st.subheader("⚠️ Critical Alerts")
    
    alert_col1, alert_col2 = st.columns(2)
    
    with alert_col1:
        negative_margin = get_negative_margin_items(year_profitability)
        if not negative_margin.empty:
            st.error(f"🔴 **{len(negative_margin)} items** with negative margins!")
            st.markdown(f"**Total Loss:** ${negative_margin['gross_profit'].sum():,.0f}")
            with st.expander("View Top 10 Loss-Making Items"):
                st.dataframe(
                    negative_margin[['item_desc', 'revenue', 'gross_profit', 'margin_pct']].head(10),
                    use_container_width=True, hide_index=True
                )
        else:
            st.success("✅ No items with negative margins")
    
    with alert_col2:
        negative_qty = get_negative_quantity_items(year_profitability)
        if not negative_qty.empty:
            st.error(f"🔴 **{len(negative_qty)} items** with negative quantities!")
            st.markdown(f"**Total Impact:** {negative_qty['sales_qty'].sum():.0f} units")
            with st.expander("View Returns/Refunds"):
                st.dataframe(
                    negative_qty[['item_desc', 'sales_qty', 'revenue']].head(10),
                    use_container_width=True, hide_index=True
                )
        else:
            st.success("✅ No negative quantities")
    
    # 4. CATEGORY PROFITABILITY
    st.markdown("---")
    st.subheader("📊 Category Profitability")
    
    if not year_category_profit.empty:
        cat_col1, cat_col2 = st.columns([2, 1])
        
        with cat_col1:
            fig = px.bar(
                year_category_profit.head(10),
                x='category',
                y='total_profit',
                title=f"Top 10 Categories by Profit ({int(year)})",
                labels={'total_profit': 'Total Profit ($)', 'category': 'Category'},
                color='total_profit',
                color_continuous_scale='RdYlGn'
            )
            fig.update_xaxes(tickangle=45)
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with cat_col2:
            st.markdown("#### Top 5 Categories")
            for idx, row in year_category_profit.head(5).iterrows():
                st.markdown(f"**{row['category']}**")
                st.markdown(f"Profit: ${row['total_profit']:,.0f}")
                st.markdown(f"Margin: {row['margin_pct']:.1f}%")
                st.markdown("---")
    
    # 5. VENDOR PROFITABILITY
    st.markdown("---")
    st.subheader("🏢 Vendor Profitability")
    
    if not year_vendor_profit.empty:
        fig = px.bar(
            year_vendor_profit.head(15),
            x=year_vendor_profit.columns[0],
            y='total_profit',
            title=f"Top 15 Vendors by Profit ({int(year)})",
            labels={'total_profit': 'Total Profit ($)'},
            color='total_profit',
            color_continuous_scale='Blues'
        )
        fig.update_xaxes(tickangle=45)
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # 6. ABC CLASSIFICATION
    st.markdown("---")
    st.subheader("🔤 ABC Analysis")
    
    abc_col1, abc_col2 = st.columns(2)
    
    with abc_col1:
        if not year_abc.empty:
            abc_counts = year_abc['abc_class'].value_counts()
            fig = px.pie(
                values=abc_counts.values,
                names=abc_counts.index,
                title=f"ABC Classification ({int(year)})",
                color_discrete_map={'A': '#2ecc71', 'B': '#f39c12', 'C': '#e74c3c'}
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
    
    with abc_col2:
        st.markdown("#### ABC Summary")
        if not year_abc.empty:
            for class_type in ['A', 'B', 'C']:
                if class_type in year_abc['abc_class'].unique():
                    class_data = year_abc[year_abc['abc_class'] == class_type]
                    count = len(class_data)
                    revenue = class_data['revenue'].sum()
                    st.metric(f"Class {class_type}", f"{count} items", f"${revenue:,.0f}")
    
    # 7. FAST & SLOW MOVERS
    st.markdown("---")
    st.subheader("⚡ Fast & Slow Movers")
    
    mover_col1, mover_col2 = st.columns(2)
    
    with mover_col1:
        st.markdown("#### 🚀 Fast Movers")
        fast_movers = year_movers[year_movers['mover_class'] == 'Fast'].head(10)
        if not fast_movers.empty:
            st.dataframe(
                fast_movers[['item_desc', 'sales_qty', 'revenue']],
                use_container_width=True, hide_index=True
            )
    
    with mover_col2:
        st.markdown("#### 🐌 Slow Movers")
        if not year_slow_movers.empty:
            st.dataframe(
                year_slow_movers.head(10)[['item_desc', 'sales_qty', 'revenue']],
                use_container_width=True, hide_index=True
            )
    
    # 8. KEY BUSINESS INSIGHTS
    st.markdown("---")
    st.subheader("💡 Key Business Insights")
    
    insights_col1, insights_col2 = st.columns(2)
    
    with insights_col1:
        st.markdown("#### 📈 Performance Summary")
        st.markdown(f"""
        - **Total Revenue:** ${total_revenue:,.0f}
        - **Total Profit:** ${total_profit:,.0f}
        - **Overall Margin:** {avg_margin:.1f}%
        - **Active SKUs:** {unique_items:,}
        - **Total Qty Sold:** {total_qty:,.0f} units
        """)
        
        st.markdown("#### 🎯 Classification")
        if not year_abc.empty:
            abc_counts = year_abc['abc_class'].value_counts()
            st.markdown(f"""
            - **Class A Items:** {abc_counts.get('A', 0)} ({abc_counts.get('A', 0)/len(year_abc)*100:.1f}%)
            - **Class B Items:** {abc_counts.get('B', 0)} ({abc_counts.get('B', 0)/len(year_abc)*100:.1f}%)
            - **Class C Items:** {abc_counts.get('C', 0)} ({abc_counts.get('C', 0)/len(year_abc)*100:.1f}%)
            """)
    
    with insights_col2:
        st.markdown("#### ⚠️ Risk Assessment")
        st.markdown(f"""
        - **Negative Margin Items:** {len(negative_margin) if not negative_margin.empty else 0}
        - **Negative Quantity Items:** {len(negative_qty) if not negative_qty.empty else 0}
        - **Slow Movers:** {len(year_slow_movers)}
        - **Fast Movers:** {len(year_movers[year_movers['mover_class'] == 'Fast'])}
        """)
        
        st.markdown("#### 📊 Category Performance")
        if not year_category_profit.empty:
            top_cat = year_category_profit.iloc[0]
            worst_cat = year_category_profit.iloc[-1]
            st.markdown(f"""
            - **Best Category:** {top_cat['category']} (${top_cat['total_profit']:,.0f})
            - **Worst Category:** {worst_cat['category']} (${worst_cat['total_profit']:,.0f})
            - **Total Categories:** {len(year_category_profit)}
            """)
    
    # 9. DOWNLOAD SECTION
    st.markdown("---")
    st.subheader(f"💾 Download {int(year)} Analysis")
    
    download_col1, download_col2, download_col3, download_col4 = st.columns(4)
    
    with download_col1:
        # Full profitability for this year
        year_prof_export = year_profitability.copy()
        year_prof_export['revenue_rank'] = year_prof_export['revenue'].rank(ascending=False, method='min').astype(int)
        year_prof_export = year_prof_export.sort_values('revenue', ascending=False)
        csv = year_prof_export.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label=f"📥 Profitability {int(year)}",
            data=csv,
            file_name=f"profitability_{int(year)}_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    with download_col2:
        # ABC Analysis
        csv = year_abc.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label=f"📥 ABC Analysis {int(year)}",
            data=csv,
            file_name=f"abc_analysis_{int(year)}_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    with download_col3:
        # Category Profitability
        if not year_category_profit.empty:
            csv = year_category_profit.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Categories {int(year)}",
                data=csv,
                file_name=f"categories_{int(year)}_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
    
    with download_col4:
        # Vendor Profitability
        if not year_vendor_profit.empty:
            csv = year_vendor_profit.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Vendors {int(year)}",
                data=csv,
                file_name=f"vendors_{int(year)}_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )


def main():
    # Header
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title("📊 HyperOne Retail Intelligence Dashboard")
        st.caption("Advanced Analytics & Profitability Insights")
    with col2:
        st.markdown(f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    st.markdown("---")
    
    # File path - use absolute path for reliability
    base_dir = Path(__file__).parent.parent
    data_file = base_dir / "data" / "إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx"
    
    # Alternative: try to find the file if exact name doesn't match
    if not data_file.exists():
        data_dir = base_dir / "data"
        if data_dir.exists():
            xlsx_files = list(data_dir.glob("*.xlsx"))
            if xlsx_files:
                data_file = xlsx_files[0]
                st.info(f"📁 Using file: {data_file.name}")
            else:
                st.error(f"❌ Data file not found: {data_file}")
                st.info("Please ensure the Excel file is in the data/ directory")
                return
        else:
            st.error(f"❌ Data directory not found: {data_dir}")
            return
    
    # Load data
    try:
        with st.spinner("🔄 Loading and processing data... This may take a moment."):
            enriched_df, master_df, annual_data, sheets = load_data(data_file)
            data_quality = calculate_data_quality(enriched_df, master_df)
    except Exception as e:
        st.error(f"❌ Error loading data: {e}")
        st.exception(e)
        return
    
    # Sidebar filters
    st.sidebar.header("🔍 Filters & Settings")
    
    # Year filter
    if 'year' in enriched_df.columns:
        years = sorted(enriched_df['year'].dropna().unique())
        selected_years = st.sidebar.multiselect("📅 Select Years", years, default=years)
        if selected_years:
            filtered_df = enriched_df[enriched_df['year'].isin(selected_years)]
        else:
            filtered_df = enriched_df
    else:
        filtered_df = enriched_df
        selected_years = []
    
    # Category filter
    if 'category' in filtered_df.columns:
        categories = ['All'] + sorted(filtered_df['category'].dropna().unique().tolist())
        selected_category = st.sidebar.selectbox("📦 Select Category", categories)
        if selected_category != 'All':
            filtered_df = filtered_df[filtered_df['category'] == selected_category]
    else:
        selected_category = 'All'
    
    # Vendor filter
    vendor_col = 'vendor_name' if 'vendor_name' in filtered_df.columns else 'vendor_code'
    if vendor_col in filtered_df.columns:
        vendors = ['All'] + sorted(filtered_df[vendor_col].dropna().unique().tolist())[:50]  # Limit to 50 for performance
        selected_vendor = st.sidebar.selectbox("🏢 Select Vendor", vendors)
        if selected_vendor != 'All':
            filtered_df = filtered_df[filtered_df[vendor_col] == selected_vendor]
    else:
        selected_vendor = 'All'
    
    # Compute metrics based on FILTERED data
    # This ensures all analyses respect the year/category/vendor filters
    with st.spinner("📊 Computing metrics for selected filters..."):
        metrics = compute_metrics(filtered_df)
    
    # Calculate filtered data quality
    filtered_quality = calculate_data_quality(filtered_df, master_df)
    
    # Data Quality Summary in Sidebar
    st.sidebar.markdown("---")
    st.sidebar.header("📊 Filtered Data Stats")
    
    # Show active filters
    active_filters = []
    if selected_years and len(selected_years) < len(years):
        active_filters.append(f"📅 {len(selected_years)} year(s)")
    if selected_category != 'All':
        active_filters.append(f"📦 {selected_category[:20]}...")
    if selected_vendor != 'All':
        active_filters.append(f"🏢 {selected_vendor[:20]}...")
    
    if active_filters:
        st.sidebar.info("**Active Filters:**\n" + "\n".join([f"• {f}" for f in active_filters]))
    else:
        st.sidebar.success("✅ Showing all data")
    
    st.sidebar.metric("Total Records", 
                     f"{filtered_quality['total_records']:,}",
                     delta=f"{filtered_quality['total_records'] - data_quality['total_records']:,}" if filtered_quality['total_records'] != data_quality['total_records'] else None)
    st.sidebar.metric("Unique Items", 
                     f"{filtered_quality['total_items']:,}",
                     delta=f"{filtered_quality['total_items'] - data_quality['total_items']:,}" if filtered_quality['total_items'] != data_quality['total_items'] else None)
    st.sidebar.metric("Price Coverage", f"{filtered_quality['price_coverage_pct']:.1f}%")
    
    # Main Content with Tabs
    # Create dynamic tabs based on available years
    base_tabs = ["📈 Overview", "💰 Profitability", "📊 Sales Trends", 
                 "🔤 ABC Analysis", "🔮 Forecasting", "💡 Insights"]
    
    # Add year-specific insight tabs if multiple years available
    year_tabs = []
    yoy_tab_index = None
    report_2023_2024_tab_index = None
    if 'year' in enriched_df.columns:
        available_years = sorted(enriched_df['year'].dropna().unique(), reverse=True)
        
        # Add Year-over-Year comparison tab if we have multiple years
        if len(available_years) > 1:
            year_tabs.append("📊 Year-over-Year Comparison")
            yoy_tab_index = len(base_tabs)  # Index where YoY tab will be
        
        # Add 2023-2024 Executive Report tab if both years exist
        if 2023 in available_years and 2024 in available_years:
            year_tabs.append("📋 Report 2023-2024")
            report_2023_2024_tab_index = len(base_tabs) + len(year_tabs) - 1
        
        # Add 2024-2025 Executive Report tab if both years exist
        report_2024_2025_tab_index = None
        if 2024 in available_years and 2025 in available_years:
            year_tabs.append("📋 Report 2024-2025")
            report_2024_2025_tab_index = len(base_tabs) + len(year_tabs) - 1
        
        # Add individual year tabs
        for year in available_years:
            year_tabs.append(f"📊 Insights {int(year)}")
    
    all_tabs = base_tabs + year_tabs
    tabs = st.tabs(all_tabs)
    
    tab1, tab2, tab3, tab4, tab5, tab6 = tabs[0:6]
    yoy_tab = tabs[yoy_tab_index] if yoy_tab_index is not None else None
    report_2023_2024_tab = tabs[report_2023_2024_tab_index] if report_2023_2024_tab_index is not None else None
    report_2024_2025_tab = tabs[report_2024_2025_tab_index] if report_2024_2025_tab_index is not None else None
    year_insight_start = len(base_tabs) + len([t for t in [yoy_tab_index, report_2023_2024_tab_index, report_2024_2025_tab_index] if t is not None])
    year_insight_tabs = tabs[year_insight_start:] if len(tabs) > year_insight_start else []
    
    # ========== TAB 1: OVERVIEW ==========
    with tab1:
        st.header("📈 Key Performance Indicators")
        
        # Show filter status at the top
        if active_filters:
            filter_text = " | ".join(active_filters)
            st.info(f"🔍 **Active Filters:** {filter_text}")
        else:
            st.success("✅ Viewing all data (no filters applied)")
        
        # Enhanced KPI Cards
        kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5 = st.columns(5)
        
        total_revenue = filtered_df['revenue'].sum()
        total_profit = filtered_df['gross_profit'].sum()
        avg_margin = (filtered_df['gross_profit'].sum() / filtered_df['revenue'].sum() * 100) if total_revenue > 0 else 0
        total_qty = filtered_df['sales_qty'].sum()
        avg_basket = total_revenue / total_qty if total_qty > 0 else 0
        
        with kpi_col1:
            st.metric("💰 Total Revenue", f"${total_revenue:,.0f}", 
                     delta=f"${total_revenue/1000:.0f}K" if total_revenue > 0 else None)
        with kpi_col2:
            st.metric("📊 Total Profit", f"${total_profit:,.0f}",
                     delta=f"{avg_margin:.1f}% margin" if avg_margin > 0 else None)
        with kpi_col3:
            st.metric("📈 Avg Margin", f"{avg_margin:.1f}%",
                     delta="Healthy" if avg_margin > 20 else "Review needed" if avg_margin > 0 else "Critical")
        with kpi_col4:
            st.metric("🛒 Avg Basket", f"${avg_basket:.2f}")
        with kpi_col5:
            unique_items = filtered_df['barcode'].nunique() if 'barcode' in filtered_df.columns else 0
            st.metric("📦 SKUs", f"{unique_items:,}")
        
        st.markdown("---")
        
        # Quick Stats Grid
        st.subheader("📊 Quick Statistics")
        stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
        
        with stat_col1:
            st.metric("Total Categories", f"{data_quality['total_categories']}")
        with stat_col2:
            abc_counts = metrics['abc']['abc_class'].value_counts()
            st.metric("Class A Items", f"{abc_counts.get('A', 0)}")
        with stat_col3:
            negative_count = len(get_negative_margin_items(metrics['profitability']))
            st.metric("Negative Margins", f"{negative_count}", 
                     delta="⚠️" if negative_count > 0 else "✅")
        with stat_col4:
            slow_movers_count = len(metrics['slow_movers'])
            st.metric("Slow Movers", f"{slow_movers_count}")
        
        # Top Performers Grid
        st.markdown("---")
        st.subheader("🏆 Top Performers")
        top_col1, top_col2, top_col3 = st.columns(3)
        
        with top_col1:
            st.markdown("#### 💵 Top 10 by Revenue")
            top_revenue = get_top_performers(metrics['profitability'], 'revenue', 10)
            if not top_revenue.empty:
                display_df = top_revenue[['item_desc', 'revenue', 'margin_pct']].head(10).copy()
                display_df.columns = ['Item', 'Revenue', 'Margin %']
                display_df['Revenue'] = display_df['Revenue'].apply(lambda x: f"${x:,.0f}")
                display_df['Margin %'] = display_df['Margin %'].apply(lambda x: f"{x:.1f}%")
                st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        with top_col2:
            st.markdown("#### 💰 Top 10 by Profit")
            top_profit = get_top_performers(metrics['profitability'], 'gross_profit', 10)
            if not top_profit.empty:
                display_df = top_profit[['item_desc', 'gross_profit', 'margin_pct']].head(10).copy()
                display_df.columns = ['Item', 'Profit', 'Margin %']
                display_df['Profit'] = display_df['Profit'].apply(lambda x: f"${x:,.0f}")
                display_df['Margin %'] = display_df['Margin %'].apply(lambda x: f"{x:.1f}%")
                st.dataframe(display_df, use_container_width=True, hide_index=True)
        
        with top_col3:
            st.markdown("#### 📉 Slow Movers (Top 10)")
            if not metrics['slow_movers'].empty:
                # Show slow movers count and threshold info
                total_items = len(metrics['movers'])
                slow_count = len(metrics['slow_movers'])
                st.caption(f"📊 {slow_count} of {total_items} items ({slow_count/total_items*100:.1f}%) classified as slow")
                
                slow_display = metrics['slow_movers'].head(10)
                display_df = slow_display[['item_desc', 'sales_qty', 'revenue']].copy()
                display_df.columns = ['Item', 'Qty', 'Revenue']
                display_df['Revenue'] = display_df['Revenue'].apply(lambda x: f"${x:,.0f}")
                st.dataframe(display_df, use_container_width=True, hide_index=True)
                st.caption("ℹ️ Classification is relative to filtered data. Items may appear different when changing filters.")
        
        # Alerts Section
        st.markdown("---")
        st.subheader("⚠️ Alerts & Warnings")
        alert_col1, alert_col2, alert_col3 = st.columns(3)
        
        with alert_col1:
            negative_margin = get_negative_margin_items(metrics['profitability'])
            if not negative_margin.empty:
                st.error(f"⚠️ **{len(negative_margin)} items** with negative margins detected!")
                st.dataframe(
                    negative_margin[['item_desc', 'revenue', 'gross_profit', 'margin_pct']].head(5),
                    use_container_width=True, hide_index=True
                )
            else:
                st.success("✅ No items with negative margins")
        
        with alert_col2:
            # Check for negative quantities (returns/errors)
            negative_qty = get_negative_quantity_items(metrics['profitability'])
            if not negative_qty.empty:
                total_neg_qty = negative_qty['sales_qty'].sum()
                total_neg_revenue = negative_qty['revenue'].sum()
                st.error(f"🔴 **{len(negative_qty)} items** with negative quantities!")
                st.markdown(f"**Total Impact:** {total_neg_qty:.0f} units, ${total_neg_revenue:,.0f}")
                with st.expander("View Details"):
                    st.dataframe(
                        negative_qty[['item_desc', 'sales_qty', 'revenue']].head(10),
                        use_container_width=True, hide_index=True
                    )
                st.info("💡 These may be returns, refunds, or data errors")
            else:
                st.success("✅ No negative quantities")
        
        with alert_col3:
            if data_quality['price_coverage_pct'] < 50:
                st.warning(f"⚠️ **Low price coverage**: Only {data_quality['price_coverage_pct']:.1f}% of records have purchase prices")
            else:
                st.success(f"✅ **Price coverage**: {data_quality['price_coverage_pct']:.1f}%")
            
            if data_quality['records_with_vendor'] == 0:
                st.warning("⚠️ **No vendor information** available in merged data")
            else:
                st.success(f"✅ **Vendor data**: {data_quality['records_with_vendor']:,} records")
    
    # ========== TAB 2: PROFITABILITY ==========
    with tab2:
        st.header("💰 Profitability Analysis")
        
        # Show filter status
        if active_filters:
            filter_text = " | ".join(active_filters)
            st.info(f"🔍 **Active Filters:** {filter_text}")
        
        # Category Profitability
        st.subheader("📊 Category Profitability")
        if not metrics['category_profit'].empty:
            cat_col1, cat_col2 = st.columns([2, 1])
            
            with cat_col1:
                fig = px.bar(
                    metrics['category_profit'].head(15),
                    x='category',
                    y='total_profit',
                    title="Top Categories by Total Profit",
                    labels={'total_profit': 'Total Profit ($)', 'category': 'Category'},
                    color='total_profit',
                    color_continuous_scale='Greens'
                )
                fig.update_xaxes(tickangle=45)
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            with cat_col2:
                st.markdown("#### Top 5 Categories")
                top_cats = metrics['category_profit'].head(5)
                for idx, row in top_cats.iterrows():
                    st.markdown(f"**{row['category']}**")
                    st.markdown(f"Profit: ${row['total_profit']:,.0f}")
                    st.markdown(f"Margin: {row['margin_pct']:.1f}%")
                    st.markdown("---")
        
        # Vendor Profitability
        st.markdown("---")
        st.subheader("🏢 Vendor Profitability")
        if not metrics['vendor_profit'].empty:
            fig = px.bar(
                metrics['vendor_profit'].head(15),
                x=metrics['vendor_profit'].columns[0],
                y='total_profit',
                title="Top Vendors by Profit",
                labels={'total_profit': 'Total Profit ($)'},
                color='total_profit',
                color_continuous_scale='Blues'
            )
            fig.update_xaxes(tickangle=45)
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No vendor profitability data available")
        
        # Profitability Table
        st.markdown("---")
        st.subheader("📋 Detailed Profitability Report")
        display_profit = metrics['profitability'].head(50)[
            ['item_desc', 'revenue', 'gross_profit', 'margin_pct', 'sales_qty']
        ].copy()
        display_profit.columns = ['Item Description', 'Revenue', 'Profit', 'Margin %', 'Quantity']
        st.dataframe(display_profit, use_container_width=True, hide_index=True)
    
    # ========== TAB 3: SALES TRENDS ==========
    with tab3:
        st.header("📊 Sales Trends & Seasonality")
        
        # Show filter status
        if active_filters:
            filter_text = " | ".join(active_filters)
            st.info(f"🔍 **Active Filters:** {filter_text}")
        
        if not metrics['time_series'].empty:
            # Revenue Trend
            st.subheader("📈 Revenue Trend Over Time")
            fig = px.line(
                metrics['time_series'],
                x='date',
                y='revenue',
                title="Revenue Over Time",
                labels={'revenue': 'Revenue ($)', 'date': 'Date'},
                markers=True
            )
            fig.update_traces(line_width=3, marker_size=8)
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
            
            # Monthly Heatmap
            if 'month' in metrics['time_series'].columns and 'year' in metrics['time_series'].columns:
                st.subheader("🔥 Revenue Heatmap (Year × Month)")
                pivot_data = metrics['time_series'].pivot_table(
                    values='revenue',
                    index='year',
                    columns='month',
                    aggfunc='sum'
                )
                fig = px.imshow(
                    pivot_data,
                    title="Revenue Heatmap",
                    labels=dict(x="Month", y="Year", color="Revenue ($)"),
                    color_continuous_scale='Viridis'
                )
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            # Seasonality Insights
            if metrics['seasonality']:
                st.subheader("📅 Seasonality Insights")
                season_col1, season_col2 = st.columns(2)
                
                with season_col1:
                    if 'top_months' in metrics['seasonality']:
                        st.markdown("#### 🌟 Top 3 Months")
                        for idx, row in metrics['seasonality']['top_months'].iterrows():
                            st.markdown(f"**Month {int(row['month'])}**: ${row['revenue']:,.0f} avg")
                
                with season_col2:
                    if 'yoy_growth' in metrics['seasonality']:
                        st.markdown("#### 📊 Year-over-Year Growth")
                        yoy = metrics['seasonality']['yoy_growth']
                        for idx, row in yoy.iterrows():
                            if pd.notna(row.get('yoy_growth')):
                                st.markdown(f"**{int(row['year'])}**: {row['yoy_growth']:.1f}% growth")
        else:
            st.info("No time series data available")
    
    # ========== TAB 4: ABC ANALYSIS ==========
    with tab4:
        st.header("🔤 ABC Analysis & Inventory Classification")
        
        # Show filter status
        if active_filters:
            filter_text = " | ".join(active_filters)
            st.info(f"🔍 **Active Filters:** {filter_text}")
        
        abc_col1, abc_col2 = st.columns(2)
        
        with abc_col1:
            st.subheader("📊 ABC Classification Distribution")
            if not metrics['abc'].empty:
                abc_counts = metrics['abc']['abc_class'].value_counts()
                fig = px.pie(
                    values=abc_counts.values,
                    names=abc_counts.index,
                    title="ABC Classification",
                    color_discrete_map={'A': '#2ecc71', 'B': '#f39c12', 'C': '#e74c3c'}
                )
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
        
        with abc_col2:
            st.subheader("📈 ABC Summary")
            if not metrics['abc_summary'].empty:
                st.dataframe(metrics['abc_summary'], use_container_width=True)
            
            # ABC Statistics
            if not metrics['abc'].empty:
                st.markdown("#### Statistics")
                abc_stats = metrics['abc'].groupby('abc_class').agg({
                    'revenue': 'sum',
                    'barcode': 'count'
                })
                for class_type in ['A', 'B', 'C']:
                    if class_type in abc_stats.index:
                        revenue = abc_stats.loc[class_type, 'revenue']
                        count = abc_stats.loc[class_type, 'barcode']
                        st.metric(f"Class {class_type}", f"{count} items", f"${revenue:,.0f}")
        
        # Fast/Slow Movers
        st.markdown("---")
        st.subheader("⚡ Fast & Slow Movers Analysis")
        
        mover_col1, mover_col2 = st.columns(2)
        
        with mover_col1:
            st.markdown("#### 🚀 Fast Movers")
            fast_movers = metrics['movers'][metrics['movers']['mover_class'] == 'Fast'].head(10)
            if not fast_movers.empty:
                st.dataframe(
                    fast_movers[['item_desc', 'sales_qty', 'revenue', 'turnover_rate']],
                    use_container_width=True, hide_index=True
                )
        
        with mover_col2:
            st.markdown("#### 🐌 Slow Movers")
            if not metrics['slow_movers'].empty:
                st.dataframe(
                    metrics['slow_movers'].head(10)[['item_desc', 'sales_qty', 'revenue']],
                    use_container_width=True, hide_index=True
                )
                st.info("💡 Consider promotional campaigns or clearance for slow movers")
                st.warning("⚠️ **Note:** Slow mover classification is based on the **bottom 33% of sales** in the filtered dataset. The same item may classify differently when viewing all years vs individual years because rankings change.")
    
    # ========== TAB 5: FORECASTING ==========
    with tab5:
        st.header("🔮 Demand Forecasting")
        
        # Show filter status
        if active_filters:
            filter_text = " | ".join(active_filters)
            st.info(f"🔍 **Active Filters:** {filter_text}")
            st.warning("⚠️ Forecast is based on filtered data only")
        
        forecast_col1, forecast_col2 = st.columns([2, 1])
        
        with forecast_col2:
            st.subheader("⚙️ Forecast Settings")
            forecast_method = st.radio("Forecast Method", ["Simple Linear", "Prophet (if available)"])
            forecast_periods = st.slider("Forecast Periods (months)", 3, 24, 12)
            selected_category_forecast = st.selectbox(
                "Select Category for Forecast",
                ['All'] + (sorted(filtered_df['category'].dropna().unique().tolist()) if 'category' in filtered_df.columns else [])
            )
        
        if st.button("🚀 Generate Forecast", type="primary"):
            with st.spinner("Generating forecast..."):
                try:
                    # Use filtered time series for forecasting
                    forecast_time_series = metrics['time_series']
                    
                    if forecast_method == "Prophet (if available)":
                        forecasts = forecast_all_categories(filtered_df, forecast_time_series, periods=forecast_periods)
                        if forecasts and selected_category_forecast in forecasts:
                            forecast_df = forecasts[selected_category_forecast]
                        elif forecasts:
                            forecast_df = list(forecasts.values())[0]
                        else:
                            st.warning("Prophet forecasting failed. Using simple linear forecast...")
                            forecast_method = "Simple Linear"
                    
                    if forecast_method == "Simple Linear" or (forecast_method == "Prophet (if available)" and not forecasts):
                        forecast_df = simple_forecast(forecast_time_series, periods=forecast_periods)
                    
                    if not forecast_df.empty:
                        # Create forecast visualization
                        fig = go.Figure()
                        
                        # Historical data (using filtered time series)
                        if not forecast_time_series.empty:
                            fig.add_trace(go.Scatter(
                                x=forecast_time_series['date'],
                                y=forecast_time_series['revenue'],
                                mode='lines+markers',
                                name='Historical',
                                line=dict(color='#1f77b4', width=3),
                                marker=dict(size=8)
                            ))
                        
                        # Forecast
                        fig.add_trace(go.Scatter(
                            x=forecast_df['ds'],
                            y=forecast_df['yhat'],
                            mode='lines+markers',
                            name='Forecast',
                            line=dict(color='#ff7f0e', width=3, dash='dash'),
                            marker=dict(size=8)
                        ))
                        
                        # Confidence intervals
                        fig.add_trace(go.Scatter(
                            x=forecast_df['ds'],
                            y=forecast_df['yhat_upper'],
                            mode='lines',
                            name='Upper Bound',
                            line=dict(width=0),
                            showlegend=False
                        ))
                        fig.add_trace(go.Scatter(
                            x=forecast_df['ds'],
                            y=forecast_df['yhat_lower'],
                            mode='lines',
                            name='Lower Bound',
                            fill='tonexty',
                            fillcolor='rgba(255,127,14,0.2)',
                            line=dict(width=0)
                        ))
                        
                        fig.update_layout(
                            title=f"Sales Forecast - {selected_category_forecast}",
                            xaxis_title="Date",
                            yaxis_title="Revenue ($)",
                            height=500,
                            hovermode='x unified'
                        )
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Forecast Summary
                        st.success(f"✅ Forecast generated successfully using {forecast_method} method")
                        st.markdown(f"**Forecast Summary:**")
                        st.markdown(f"- Forecast Period: {forecast_periods} months")
                        st.markdown(f"- Average Forecasted Revenue: ${forecast_df['yhat'].mean():,.0f}")
                        st.markdown(f"- Forecast Range: ${forecast_df['yhat'].min():,.0f} - ${forecast_df['yhat'].max():,.0f}")
                    else:
                        st.error("Could not generate forecast. Insufficient data.")
                except Exception as e:
                    st.error(f"Forecast generation failed: {e}")
                    st.exception(e)
        else:
            st.info("👆 Click 'Generate Forecast' to create demand predictions")
    
    # ========== TAB 6: INSIGHTS ==========
    with tab6:
        st.header("💡 Final Comprehensive Insights | الرؤى النهائية الشاملة")
        
        # Language selection
        col1, col2, col3 = st.columns([2, 1, 2])
        with col2:
            language = st.selectbox(
                "Language | اللغة:",
                ["🇸🇦 العربية (Arabic)", "🇬🇧 English"],
                index=0
            )
        
        st.markdown("---")
        
        # Determine which file to load based on language
        if "Arabic" in language or "العربية" in language:
            insights_file = Path("outputs/reports/final_insights_arabic.md")
            old_insights_file = Path("outputs/reports/executive_summary.md")
        else:
            insights_file = Path("outputs/reports/final_insights_english.md")
            old_insights_file = Path("outputs/reports/executive_summary.md")
        
        # Load and display insights
        if insights_file.exists():
            with open(insights_file, 'r', encoding='utf-8') as f:
                insights_content = f.read()
            
            # Display the insights
            st.markdown(insights_content)
            
            # Download button for current language
            st.markdown("---")
            col_dl1, col_dl2, col_dl3 = st.columns([1, 2, 1])
            with col_dl2:
                filename = "final_insights_arabic.md" if "Arabic" in language or "العربية" in language else "final_insights_english.md"
                st.download_button(
                    label=f"📥 Download Report | تحميل التقرير",
                    data=insights_content,
                    file_name=f"{filename}",
                    mime="text/markdown",
                    use_container_width=True,
                    type="primary"
                )
        elif old_insights_file.exists():
            # Fallback to old executive summary if new files don't exist
            with open(old_insights_file, 'r', encoding='utf-8') as f:
                insights_content = f.read()
            st.markdown(insights_content)
            st.info("💡 Using legacy executive summary. Final insights files will be available after next analysis run.")
        else:
            st.warning("⚠️ Insights files not found")
            st.info("💡 The comprehensive insights include:")
            st.markdown("""
            ### ✅ What's Included:
            
            **1. Top Performing SKUs**
            - Top 5 by revenue, profit, and volume
            - Critical warnings for loss-making items
            
            **2. Category Profitability**
            - Best and worst performing categories
            - Golden opportunities (Raw Materials: 93.4% margin!)
            
            **3. Vendor Performance**
            - Top 5 profitable vendors
            - Vendors requiring renegotiation
            
            **4. ABC Classification**
            - Class A, B, C analysis
            - Inventory optimization recommendations
            
            **5. Risk Items**
            - 909 products with negative margins
            - Immediate action items
            
            **6. Slow Movers**
            - 538 slow-moving products
            - Clearance recommendations
            
            **7. Seasonal Patterns**
            - Year-over-year growth analysis
            - Critical revenue decline warning (-42.6%)
            
            **8. Financial Overview**
            - Total revenue: $899.7M
            - Total loss: -$45.1M
            - Overall margin: -5.0%
            
            **9. Demand Forecast**
            - 12-month predictions
            - Strategic recommendations
            
            **10. Key Recommendations**
            - Immediate actions (48 hours)
            - Short-term strategy (30 days)
            - Medium-term goals (90 days)
            
            ---
            
            **🔴 Critical Status:** Requires immediate intervention
            **💡 Expected Improvement:** $92.5M turnaround potential
            """)
    
    # Export Section (always visible at bottom)
    st.markdown("---")
    st.header("💾 Export All Reports | تصدير جميع التقارير")
    
    # Prepare enhanced exports with rankings
    # 1. Full Profitability with Revenue Ranking
    prof_full = metrics['profitability'].copy()
    prof_full['revenue_rank'] = prof_full['revenue'].rank(ascending=False, method='min').astype(int)
    prof_full['profit_rank'] = prof_full['gross_profit'].rank(ascending=False, method='min').astype(int)
    prof_full['volume_rank'] = prof_full['sales_qty'].rank(ascending=False, method='min').astype(int)
    prof_full = prof_full.sort_values('revenue', ascending=False)
    
    # 2. ABC Analysis with rankings
    abc_full = metrics['abc'].copy()
    abc_full['revenue_rank'] = abc_full['revenue'].rank(ascending=False, method='min').astype(int)
    abc_full = abc_full.sort_values('revenue', ascending=False)
    
    # 3. Full Slow Movers List (ranked by quantity)
    slow_full = metrics['slow_movers'].copy()
    slow_full['slow_rank'] = range(1, len(slow_full) + 1)
    
    # 4. Full Fast Movers List
    fast_full = metrics['movers'][metrics['movers']['mover_class'] == 'Fast'].copy()
    fast_full = fast_full.sort_values('sales_qty', ascending=False)
    fast_full['fast_rank'] = range(1, len(fast_full) + 1)
    
    # First row of exports
    export_col1, export_col2, export_col3, export_col4 = st.columns(4)
    
    with export_col1:
        csv = prof_full.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label=f"📥 Full Profitability ({len(prof_full)} items)",
            data=csv,
            file_name=f"full_profitability_ranked_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            help="All items ranked by revenue, profit, and volume"
        )
    
    with export_col2:
        csv = abc_full.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label=f"📥 ABC Analysis ({len(abc_full)} items)",
            data=csv,
            file_name=f"abc_analysis_full_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            help="All items with ABC classification and rankings"
        )
    
    with export_col3:
        # Slow Movers - Full List
        if not slow_full.empty:
            csv = slow_full.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Slow Movers ({len(slow_full)} items)",
                data=csv,
                file_name=f"slow_movers_full_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                help="Complete list of slow-moving items with rankings"
            )
    
    with export_col4:
        # Fast Movers - Full List
        if not fast_full.empty:
            csv = fast_full.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Fast Movers ({len(fast_full)} items)",
                data=csv,
                file_name=f"fast_movers_full_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                help="Complete list of fast-moving items with rankings"
            )
    
    # Second row of exports
    export_col5, export_col6, export_col7, export_col8 = st.columns(4)
    
    with export_col5:
        # Negative Margins - Full List
        negative_items = get_negative_margin_items(metrics['profitability'])
        if not negative_items.empty:
            negative_full = negative_items.copy()
            negative_full['loss_rank'] = range(1, len(negative_full) + 1)
            negative_full = negative_full.sort_values('margin_pct')
            csv = negative_full.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Negative Margins ({len(negative_full)} items)",
                data=csv,
                file_name=f"negative_margins_full_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                help="All items with negative profit margins"
            )
    
    with export_col6:
        # Category Profitability - Full List
        if not metrics['category_profit'].empty:
            cat_full = metrics['category_profit'].copy()
            cat_full['category_rank'] = range(1, len(cat_full) + 1)
            csv = cat_full.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Category Analysis ({len(cat_full)} categories)",
                data=csv,
                file_name=f"category_profitability_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                help="Complete category profitability analysis"
            )
    
    with export_col7:
        # Vendor Profitability - Full List
        if not metrics['vendor_profit'].empty:
            vendor_full = metrics['vendor_profit'].copy()
            vendor_full['vendor_rank'] = range(1, len(vendor_full) + 1)
            csv = vendor_full.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Vendor Analysis ({len(vendor_full)} vendors)",
                data=csv,
                file_name=f"vendor_profitability_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                help="Complete vendor profitability analysis"
            )
    
    with export_col8:
        # Time Series Data
        if not metrics['time_series'].empty:
            csv = metrics['time_series'].to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                label=f"📥 Time Series ({len(metrics['time_series'])} periods)",
                data=csv,
                file_name=f"time_series_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                help="Sales trends over time"
            )
    
    # Third row of exports - Reports
    st.markdown("---")
    st.markdown("### 📄 Insight Reports")
    export_col9, export_col10, export_col11, export_col12 = st.columns(4)
    
    with export_col9:
        insights_arabic = Path("outputs/reports/final_insights_arabic.md")
        if insights_arabic.exists():
            with open(insights_arabic, 'r', encoding='utf-8') as f:
                insights_content = f.read()
            st.download_button(
                label="📥 Insights (عربي)",
                data=insights_content,
                file_name=f"final_insights_arabic_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown"
            )
    
    with export_col10:
        insights_english = Path("outputs/reports/final_insights_english.md")
        if insights_english.exists():
            with open(insights_english, 'r', encoding='utf-8') as f:
                insights_content = f.read()
            st.download_button(
                label="📥 Insights (English)",
                data=insights_content,
                file_name=f"final_insights_english_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown"
            )
    
    with export_col11:
        # 15 Key Insights file
        key_insights = Path("outputs/reports/15_key_business_insights_arabic.md")
        if key_insights.exists():
            with open(key_insights, 'r', encoding='utf-8') as f:
                insights_content = f.read()
            st.download_button(
                label="📥 15 Key Insights",
                data=insights_content,
                file_name=f"15_key_insights_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown"
            )
    
    with export_col12:
        # Full detailed report (Arabic)
        full_report = Path("outputs/reports/final_report_arabic.md")
        if full_report.exists():
            with open(full_report, 'r', encoding='utf-8') as f:
                report_content = f.read()
            st.download_button(
                label="📥 Full Report (عربي)",
                data=report_content,
                file_name=f"full_report_arabic_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown"
            )
    
    # Summary of exports
    st.markdown("---")
    st.info(f"""
    📊 **Export Summary:**
    - ✅ **{len(prof_full)}** items in Full Profitability Report (with revenue, profit, volume rankings)
    - ✅ **{len(abc_full)}** items in ABC Analysis (with revenue rankings)
    - ✅ **{len(slow_full)}** Slow Movers (ranked by slowest to fastest)
    - ✅ **{len(fast_full)}** Fast Movers (ranked by fastest to slowest)
    - ✅ **{len(negative_items) if not negative_items.empty else 0}** items with Negative Margins
    - ✅ **{len(cat_full) if not metrics['category_profit'].empty else 0}** Categories analyzed
    - ✅ **{len(vendor_full) if not metrics['vendor_profit'].empty else 0}** Vendors analyzed
    - ✅ **{len(metrics['time_series'])}** Time periods in Time Series
    
    💡 **All exports respect the current filters!** (Year, Category, Vendor)
    """)
    
    # ========== YEAR-OVER-YEAR COMPARISON TAB ==========
    if yoy_tab is not None and 'year' in enriched_df.columns:
        with yoy_tab:
            generate_yoy_comparison_tab(enriched_df)
    
    # ========== EXECUTIVE REPORT 2023-2024 TAB ==========
    if report_2023_2024_tab is not None:
        with report_2023_2024_tab:
            generate_report_2023_2024_tab(enriched_df)
    
    # ========== EXECUTIVE REPORT 2024-2025 TAB ==========
    if report_2024_2025_tab is not None:
        with report_2024_2025_tab:
            generate_report_2024_2025_tab(enriched_df)
    
    # ========== YEAR-SPECIFIC INSIGHTS TABS ==========
    # Generate a dedicated insights tab for each year
    if year_insight_tabs and 'year' in enriched_df.columns:
        available_years = sorted(enriched_df['year'].dropna().unique(), reverse=True)
        
        for idx, year in enumerate(available_years):
            if idx < len(year_insight_tabs):
                with year_insight_tabs[idx]:
                    generate_year_insights_tab(enriched_df, year)


if __name__ == "__main__":
    main()
