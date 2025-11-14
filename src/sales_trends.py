"""
Sales Trends Analysis Module
Detects seasonality and analyzes sales patterns
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def prepare_time_series(df):
    """
    Prepare time series data for analysis
    
    Args:
        df: Sales DataFrame with date/year/month information
        
    Returns:
        Time series DataFrame aggregated by month
    """
    logger.info("Preparing time series data")
    
    # Try different date column options
    date_col = None
    for col in ['year_month', 'date', 'month']:
        if col in df.columns:
            date_col = col
            break
    
    if date_col is None:
        # Create year_month from year if available
        if 'year' in df.columns:
            df['year_month'] = pd.to_datetime(
                df['year'].astype(str) + '-01-01'
            )
            date_col = 'year_month'
        else:
            logger.error("No date column found for time series")
            return pd.DataFrame()
    
    # Aggregate by month
    time_series = df.groupby(date_col).agg({
        'revenue': 'sum',
        'gross_profit': 'sum',
        'sales_qty': 'sum',
        'barcode': 'nunique'  # Unique items sold
    }).reset_index()
    
    time_series.columns = ['date', 'revenue', 'profit', 'qty', 'unique_items']
    
    # Add month and year columns
    time_series['month'] = pd.to_datetime(time_series['date']).dt.month
    time_series['year'] = pd.to_datetime(time_series['date']).dt.year
    time_series['month_name'] = pd.to_datetime(time_series['date']).dt.strftime('%B')
    
    time_series = time_series.sort_values('date')
    
    logger.info(f"Time series prepared: {len(time_series)} periods")
    return time_series


def detect_seasonality(time_series_df):
    """
    Detect seasonality patterns in sales data
    
    Args:
        time_series_df: Time series DataFrame
        
    Returns:
        Dictionary with seasonality insights
    """
    logger.info("Detecting seasonality patterns")
    
    if time_series_df.empty:
        return {}
    
    insights = {}
    
    # Monthly averages
    if 'month' in time_series_df.columns:
        monthly_avg = time_series_df.groupby('month').agg({
            'revenue': 'mean',
            'qty': 'mean'
        }).reset_index()
        
        monthly_avg = monthly_avg.sort_values('revenue', ascending=False)
        insights['top_months'] = monthly_avg.head(3)
        insights['bottom_months'] = monthly_avg.tail(3)
        
        # Identify Ramadan period (typically months 9-10 in Islamic calendar)
        # Adjust based on actual data patterns
        insights['peak_season'] = monthly_avg.nlargest(3, 'revenue')['month'].tolist()
    
    # Year-over-year growth
    if 'year' in time_series_df.columns and len(time_series_df['year'].unique()) > 1:
        yearly = time_series_df.groupby('year')['revenue'].sum().reset_index()
        yearly = yearly.sort_values('year')
        if len(yearly) > 1:
            yearly['yoy_growth'] = yearly['revenue'].pct_change() * 100
            insights['yoy_growth'] = yearly
    
    # Calculate coefficient of variation for seasonality strength
    if len(time_series_df) > 1:
        cv = time_series_df['revenue'].std() / time_series_df['revenue'].mean()
        insights['seasonality_strength'] = cv
        insights['has_seasonality'] = cv > 0.2  # Threshold for significant seasonality
    
    logger.info("Seasonality detection complete")
    return insights


def get_category_trends(df):
    """
    Analyze sales trends by category
    
    Args:
        df: Sales DataFrame
        
    Returns:
        DataFrame with category trends over time
    """
    if 'category' not in df.columns or 'year_month' not in df.columns:
        logger.warning("Category or date columns not available")
        return pd.DataFrame()
    
    category_trends = df.groupby(['year_month', 'category']).agg({
        'revenue': 'sum',
        'sales_qty': 'sum'
    }).reset_index()
    
    category_trends = category_trends.sort_values(['category', 'year_month'])
    
    # Calculate growth rates
    category_trends['revenue_growth'] = category_trends.groupby('category')['revenue'].pct_change() * 100
    
    return category_trends


def generate_seasonality_report(time_series_df, insights, output_dir='outputs/reports'):
    """
    Generate seasonality analysis report
    
    Args:
        time_series_df: Time series DataFrame
        insights: Dictionary with seasonality insights
        output_dir: Output directory
        
    Returns:
        Path to saved report
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Save time series data
    file_path = output_path / 'seasonality_analysis.csv'
    time_series_df.to_csv(file_path, index=False, encoding='utf-8-sig')
    
    logger.info(f"Seasonality report saved to {file_path}")
    return file_path

