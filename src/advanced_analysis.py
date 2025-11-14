"""
Advanced Analysis Module
Handles customer segments, branch comparison, and promotion impact
(Activated if relevant data columns are available)
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def analyze_customer_segments(df):
    """
    Analyze customer segments if customer data is available
    
    Args:
        df: Sales DataFrame
        
    Returns:
        Dictionary with segment analysis or empty dict if data not available
    """
    logger.info("Analyzing customer segments")
    
    # Check if customer-related columns exist
    customer_cols = ['customer_id', 'customer_code', 'customer_name', 'customer_type', 
                    'segment', 'customer_segment']
    available_customer_cols = [col for col in customer_cols if col in df.columns]
    
    if not available_customer_cols:
        logger.info("No customer segment data available")
        return {}
    
    customer_col = available_customer_cols[0]
    
    # Segment analysis
    segment_analysis = df.groupby(customer_col).agg({
        'revenue': 'sum',
        'sales_qty': 'sum',
        'barcode': 'nunique',  # Unique items purchased
        'gross_profit': 'sum'
    }).reset_index()
    
    segment_analysis.columns = ['segment', 'total_revenue', 'total_qty', 'unique_items', 'total_profit']
    
    # Calculate metrics
    segment_analysis['avg_basket_size'] = segment_analysis['total_revenue'] / segment_analysis['total_qty']
    segment_analysis['avg_items_per_transaction'] = segment_analysis['total_qty'] / segment_analysis['unique_items']
    segment_analysis['profit_margin'] = (segment_analysis['total_profit'] / segment_analysis['total_revenue']) * 100
    
    # Category preferences by segment
    if 'category' in df.columns:
        category_preferences = df.groupby([customer_col, 'category']).agg({
            'revenue': 'sum'
        }).reset_index()
        category_preferences.columns = ['segment', 'category', 'revenue']
        category_preferences = category_preferences.sort_values(['segment', 'revenue'], ascending=[True, False])
        
        return {
            'segment_analysis': segment_analysis.sort_values('total_revenue', ascending=False),
            'category_preferences': category_preferences,
            'has_customer_data': True
        }
    
    return {
        'segment_analysis': segment_analysis.sort_values('total_revenue', ascending=False),
        'has_customer_data': True
    }


def compare_branches(df):
    """
    Compare sales and profitability across branches if branch data is available
    
    Args:
        df: Sales DataFrame
        
    Returns:
        Dictionary with branch comparison or empty dict if data not available
    """
    logger.info("Comparing branches")
    
    # Check if branch-related columns exist
    branch_cols = ['branch', 'branch_id', 'branch_code', 'branch_name', 'store', 
                  'store_id', 'location', 'branch_location']
    available_branch_cols = [col for col in branch_cols if col in df.columns]
    
    if not available_branch_cols:
        logger.info("No branch data available")
        return {}
    
    branch_col = available_branch_cols[0]
    
    # Branch comparison
    branch_comparison = df.groupby(branch_col).agg({
        'revenue': 'sum',
        'gross_profit': 'sum',
        'sales_qty': 'sum',
        'barcode': 'nunique',
        'margin_pct': 'mean'
    }).reset_index()
    
    branch_comparison.columns = ['branch', 'total_revenue', 'total_profit', 'total_qty', 
                                'unique_items', 'avg_margin']
    
    # Calculate additional metrics
    branch_comparison['profit_margin_pct'] = (branch_comparison['total_profit'] / 
                                             branch_comparison['total_revenue']) * 100
    branch_comparison['avg_basket_size'] = branch_comparison['total_revenue'] / branch_comparison['total_qty']
    branch_comparison['items_per_transaction'] = branch_comparison['total_qty'] / branch_comparison['unique_items']
    
    # Rank branches
    branch_comparison['revenue_rank'] = branch_comparison['total_revenue'].rank(ascending=False)
    branch_comparison['profit_rank'] = branch_comparison['total_profit'].rank(ascending=False)
    branch_comparison['margin_rank'] = branch_comparison['avg_margin'].rank(ascending=False)
    
    # Category performance by branch
    if 'category' in df.columns:
        branch_category = df.groupby([branch_col, 'category']).agg({
            'revenue': 'sum',
            'gross_profit': 'sum'
        }).reset_index()
        branch_category.columns = ['branch', 'category', 'revenue', 'profit']
        branch_category['margin_pct'] = (branch_category['profit'] / branch_category['revenue']) * 100
        
        return {
            'branch_comparison': branch_comparison.sort_values('total_revenue', ascending=False),
            'branch_category': branch_category,
            'has_branch_data': True
        }
    
    return {
        'branch_comparison': branch_comparison.sort_values('total_revenue', ascending=False),
        'has_branch_data': True
    }


def analyze_promotion_impact(df):
    """
    Analyze discount and promotion impact if promotion data is available
    
    Args:
        df: Sales DataFrame
        
    Returns:
        Dictionary with promotion analysis or empty dict if data not available
    """
    logger.info("Analyzing promotion impact")
    
    # Check if promotion-related columns exist
    promotion_cols = ['discount', 'discount_pct', 'promotion', 'promotion_code', 
                     'promotion_type', 'discount_amount', 'is_promotion', 'is_discount']
    available_promotion_cols = [col for col in promotion_cols if col in df.columns]
    
    if not available_promotion_cols:
        logger.info("No promotion/discount data available")
        return {}
    
    promotion_col = available_promotion_cols[0]
    
    # Promotion analysis
    if df[promotion_col].dtype in ['object', 'bool']:
        # Categorical promotion data
        promotion_analysis = df.groupby(promotion_col).agg({
            'revenue': 'sum',
            'gross_profit': 'sum',
            'sales_qty': 'sum',
            'barcode': 'nunique'
        }).reset_index()
        promotion_analysis.columns = ['promotion_type', 'total_revenue', 'total_profit', 
                                     'total_qty', 'unique_items']
        promotion_analysis['profit_margin'] = (promotion_analysis['total_profit'] / 
                                              promotion_analysis['total_revenue']) * 100
    else:
        # Numeric discount data
        # Compare discounted vs non-discounted
        df['has_discount'] = df[promotion_col] > 0
        
        promotion_analysis = df.groupby('has_discount').agg({
            'revenue': 'sum',
            'gross_profit': 'sum',
            'sales_qty': 'sum',
            'barcode': 'nunique',
            promotion_col: 'mean'
        }).reset_index()
        promotion_analysis.columns = ['has_discount', 'total_revenue', 'total_profit', 
                                     'total_qty', 'unique_items', 'avg_discount_pct']
        promotion_analysis['profit_margin'] = (promotion_analysis['total_profit'] / 
                                              promotion_analysis['total_revenue']) * 100
    
    # Calculate incremental impact (if time series available)
    if 'year' in df.columns or 'date' in df.columns:
        # Compare periods with/without promotions
        date_col = 'date' if 'date' in df.columns else 'year'
        promotion_trend = df.groupby([date_col, promotion_col if promotion_col in df.columns else 'has_discount']).agg({
            'revenue': 'sum',
            'sales_qty': 'sum'
        }).reset_index()
        
        return {
            'promotion_analysis': promotion_analysis,
            'promotion_trend': promotion_trend,
            'has_promotion_data': True
        }
    
    return {
        'promotion_analysis': promotion_analysis,
        'has_promotion_data': True
    }


def generate_advanced_reports(df, output_dir='outputs/reports'):
    """
    Generate advanced analysis reports if data is available
    
    Args:
        df: Sales DataFrame
        output_dir: Output directory
        
    Returns:
        Dictionary with all advanced reports
    """
    logger.info("Generating advanced reports")
    
    reports = {}
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Customer segments
    customer_analysis = analyze_customer_segments(df)
    if customer_analysis:
        reports['customer_segments'] = customer_analysis
        if 'segment_analysis' in customer_analysis:
            file_path = output_path / 'customer_segment_analysis.csv'
            customer_analysis['segment_analysis'].to_csv(file_path, index=False, encoding='utf-8-sig')
            logger.info(f"Saved customer segment analysis to {file_path}")
    
    # Branch comparison
    branch_analysis = compare_branches(df)
    if branch_analysis:
        reports['branch_comparison'] = branch_analysis
        if 'branch_comparison' in branch_analysis:
            file_path = output_path / 'branch_comparison.csv'
            branch_analysis['branch_comparison'].to_csv(file_path, index=False, encoding='utf-8-sig')
            logger.info(f"Saved branch comparison to {file_path}")
    
    # Promotion impact
    promotion_analysis = analyze_promotion_impact(df)
    if promotion_analysis:
        reports['promotion_impact'] = promotion_analysis
        if 'promotion_analysis' in promotion_analysis:
            file_path = output_path / 'promotion_impact_analysis.csv'
            promotion_analysis['promotion_analysis'].to_csv(file_path, index=False, encoding='utf-8-sig')
            logger.info(f"Saved promotion impact analysis to {file_path}")
    
    return reports

