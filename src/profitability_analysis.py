"""
Profitability Analysis Module
Calculates profitability metrics and generates reports
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def calculate_profitability_metrics(df):
    """
    Calculate profitability metrics for all items
    
    Args:
        df: Enriched DataFrame with sales data
        
    Returns:
        DataFrame with profitability metrics
    """
    logger.info("Calculating profitability metrics")
    
    # Group by item (barcode + item_desc)
    # NOTE: Do NOT group by year - we want item-level totals for the filtered period
    group_cols = ['barcode', 'item_desc', 'category', 'vendor_code', 'vendor_name']
    available_cols = [col for col in group_cols if col in df.columns]
    
    profitability = df.groupby(available_cols, dropna=False).agg({
        'sales_qty': 'sum',
        'revenue': 'sum',
        'cogs': 'sum',
        'gross_profit': 'sum',
        'margin_pct': 'mean'  # Average margin
    }).reset_index()
    
    # Recalculate margin for aggregated data
    profitability['margin_pct'] = np.where(
        profitability['revenue'] != 0,
        (profitability['gross_profit'] / profitability['revenue']) * 100,
        0
    )
    
    # Add additional metrics
    profitability['avg_unit_price'] = np.where(
        profitability['sales_qty'] != 0,
        profitability['revenue'] / profitability['sales_qty'],
        0
    )
    
    profitability['avg_unit_cost'] = np.where(
        profitability['sales_qty'] != 0,
        profitability['cogs'] / profitability['sales_qty'],
        0
    )
    
    profitability = profitability.sort_values('revenue', ascending=False)
    
    logger.info(f"Profitability metrics calculated for {len(profitability)} items")
    return profitability


def get_top_performers(profitability_df, metric='revenue', top_n=10):
    """
    Get top performing SKUs by metric
    
    Args:
        profitability_df: DataFrame with profitability metrics
        metric: Metric to rank by ('revenue', 'gross_profit', 'sales_qty')
        top_n: Number of top items to return
        
    Returns:
        DataFrame with top N items
    """
    if metric not in profitability_df.columns:
        logger.warning(f"Metric '{metric}' not found, using 'revenue'")
        metric = 'revenue'
    
    top_items = profitability_df.nlargest(top_n, metric)
    logger.info(f"Top {top_n} items by {metric} identified")
    return top_items


def get_negative_margin_items(profitability_df):
    """
    Identify items with negative margins
    
    Args:
        profitability_df: DataFrame with profitability metrics
        
    Returns:
        DataFrame with negative margin items
    """
    negative_margin = profitability_df[profitability_df['margin_pct'] < 0].copy()
    negative_margin = negative_margin.sort_values('margin_pct')
    logger.info(f"Found {len(negative_margin)} items with negative margins")
    return negative_margin


def get_negative_quantity_items(profitability_df):
    """
    Identify items with negative quantities (returns, refunds, data errors)
    
    Args:
        profitability_df: DataFrame with profitability metrics
        
    Returns:
        DataFrame with negative quantity items
    """
    if 'sales_qty' not in profitability_df.columns:
        logger.warning("sales_qty column not found")
        return pd.DataFrame()
    
    negative_qty = profitability_df[profitability_df['sales_qty'] < 0].copy()
    negative_qty = negative_qty.sort_values('sales_qty')
    logger.warning(f"⚠️ Found {len(negative_qty)} items with NEGATIVE quantities (returns/errors)")
    
    if not negative_qty.empty:
        logger.warning(f"Total negative quantity impact: {negative_qty['sales_qty'].sum():.0f} units")
        logger.warning(f"Total negative revenue impact: ${negative_qty['revenue'].sum():,.2f}")
    
    return negative_qty


def get_profit_by_category(profitability_df):
    """
    Calculate profit contribution by category
    
    Args:
        profitability_df: DataFrame with profitability metrics
        
    Returns:
        DataFrame with category-level profitability
    """
    if 'category' not in profitability_df.columns:
        logger.warning("Category column not found")
        return pd.DataFrame()
    
    category_profit = profitability_df.groupby('category').agg({
        'revenue': 'sum',
        'gross_profit': 'sum',
        'sales_qty': 'sum',
        'barcode': 'count'  # Number of SKUs
    }).reset_index()
    
    category_profit.columns = ['category', 'total_revenue', 'total_profit', 
                               'total_qty', 'num_skus']
    
    category_profit['margin_pct'] = np.where(
        category_profit['total_revenue'] != 0,
        (category_profit['total_profit'] / category_profit['total_revenue']) * 100,
        0
    )
    
    category_profit['profit_contribution_pct'] = (
        category_profit['total_profit'] / category_profit['total_profit'].sum() * 100
    )
    
    category_profit = category_profit.sort_values('total_profit', ascending=False)
    
    logger.info(f"Profit by category calculated for {len(category_profit)} categories")
    return category_profit


def get_profit_by_vendor(profitability_df):
    """
    Calculate profit contribution by vendor
    
    Args:
        profitability_df: DataFrame with profitability metrics
        
    Returns:
        DataFrame with vendor-level profitability
    """
    vendor_col = 'vendor_name' if 'vendor_name' in profitability_df.columns else 'vendor_code'
    
    if vendor_col not in profitability_df.columns:
        logger.warning("Vendor column not found")
        return pd.DataFrame()
    
    vendor_profit = profitability_df.groupby(vendor_col).agg({
        'revenue': 'sum',
        'gross_profit': 'sum',
        'sales_qty': 'sum',
        'barcode': 'count'
    }).reset_index()
    
    vendor_profit.columns = [vendor_col, 'total_revenue', 'total_profit', 
                             'total_qty', 'num_skus']
    
    vendor_profit['margin_pct'] = np.where(
        vendor_profit['total_revenue'] != 0,
        (vendor_profit['total_profit'] / vendor_profit['total_revenue']) * 100,
        0
    )
    
    vendor_profit['profit_contribution_pct'] = (
        vendor_profit['total_profit'] / vendor_profit['total_profit'].sum() * 100
    )
    
    vendor_profit = vendor_profit.sort_values('total_profit', ascending=False)
    
    logger.info(f"Profit by vendor calculated for {len(vendor_profit)} vendors")
    return vendor_profit


def generate_profitability_report(profitability_df, output_dir='outputs/reports'):
    """
    Generate comprehensive profitability report
    
    Args:
        profitability_df: DataFrame with profitability metrics
        output_dir: Output directory for reports
        
    Returns:
        Dictionary with all profitability reports
    """
    logger.info("Generating profitability report")
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    reports = {
        'top_revenue': get_top_performers(profitability_df, 'revenue', 20),
        'top_profit': get_top_performers(profitability_df, 'gross_profit', 20),
        'top_volume': get_top_performers(profitability_df, 'sales_qty', 20),
        'negative_margin': get_negative_margin_items(profitability_df),
        'negative_quantity': get_negative_quantity_items(profitability_df),
        'by_category': get_profit_by_category(profitability_df),
        'by_vendor': get_profit_by_vendor(profitability_df),
        'full_metrics': profitability_df
    }
    
    # Save to CSV
    for report_name, report_df in reports.items():
        if not report_df.empty:
            file_path = output_path / f'profitability_{report_name}.csv'
            report_df.to_csv(file_path, index=False, encoding='utf-8-sig')
            logger.info(f"Saved {report_name} to {file_path}")
    
    return reports

