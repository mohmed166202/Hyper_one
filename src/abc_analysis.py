"""
ABC Analysis Module
Performs ABC classification of SKUs
"""
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


def perform_abc_analysis(profitability_df, revenue_col='revenue'):
    """
    Perform ABC analysis based on revenue contribution
    
    Args:
        profitability_df: DataFrame with profitability metrics
        revenue_col: Column to use for ABC classification
        
    Returns:
        DataFrame with ABC classification added
    """
    logger.info("Performing ABC analysis")
    
    df = profitability_df.copy()
    df = df.sort_values(revenue_col, ascending=False)
    
    # Calculate cumulative revenue and percentage
    df['cumulative_revenue'] = df[revenue_col].cumsum()
    df['cumulative_revenue_pct'] = (df['cumulative_revenue'] / df[revenue_col].sum()) * 100
    
    # Calculate cumulative item count percentage
    df['item_rank'] = range(1, len(df) + 1)
    df['cumulative_items_pct'] = (df['item_rank'] / len(df)) * 100
    
    # Classify items
    def classify_abc(row):
        if row['cumulative_revenue_pct'] <= 80:
            return 'A'
        elif row['cumulative_revenue_pct'] <= 95:
            return 'B'
        else:
            return 'C'
    
    df['abc_class'] = df.apply(classify_abc, axis=1)
    
    # Summary statistics
    abc_summary = df.groupby('abc_class').agg({
        revenue_col: ['sum', 'mean', 'count'],
        'gross_profit': 'sum',
        'sales_qty': 'sum'
    }).round(2)
    
    logger.info("ABC Analysis complete")
    logger.info(f"Class A: {len(df[df['abc_class']=='A'])} items (~80% revenue)")
    logger.info(f"Class B: {len(df[df['abc_class']=='B'])} items (~15% revenue)")
    logger.info(f"Class C: {len(df[df['abc_class']=='C'])} items (~5% revenue)")
    
    return df, abc_summary


def get_fast_slow_movers(df, profitability_df):
    """
    Identify fast and slow moving items
    
    Args:
        df: Full sales DataFrame
        profitability_df: Profitability DataFrame with aggregated metrics
        
    Returns:
        DataFrame with turnover rates and mover classification
    """
    logger.info("Identifying fast and slow movers")
    
    movers = profitability_df.copy()
    
    # Calculate average inventory (if available, otherwise use proxy)
    if 'avg_inventory' in movers.columns:
        movers['turnover_rate'] = np.where(
            movers['avg_inventory'] > 0,
            movers['sales_qty'] / movers['avg_inventory'],
            np.nan
        )
    else:
        # Use rank-based proxy: higher sales_qty relative to rank = faster mover
        movers['turnover_rate'] = movers['sales_qty'] / (movers['sales_qty'].rank() + 1)
    
    # Classify movers
    if movers['turnover_rate'].notna().any():
        q33 = movers['turnover_rate'].quantile(0.33)
        q67 = movers['turnover_rate'].quantile(0.67)
        
        def classify_mover(rate):
            if pd.isna(rate):
                return 'Unknown'
            elif rate >= q67:
                return 'Fast'
            elif rate >= q33:
                return 'Medium'
            else:
                return 'Slow'
        
        movers['mover_class'] = movers['turnover_rate'].apply(classify_mover)
    else:
        movers['mover_class'] = 'Unknown'
    
    # Get slow movers for clearance
    # Filter out negative and zero quantities (returns, errors, no sales)
    slow_movers = movers[
        (movers['mover_class'] == 'Slow') & 
        (movers['sales_qty'] > 0)
    ].copy()
    slow_movers = slow_movers.sort_values('sales_qty')
    
    logger.info(f"Fast movers: {len(movers[movers['mover_class']=='Fast'])}")
    logger.info(f"Slow movers (qty > 0): {len(slow_movers)}")
    
    return movers, slow_movers

