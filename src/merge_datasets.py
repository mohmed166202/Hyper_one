"""
Dataset Merging Module
Merges annual sales data with master SKU sheet
"""
import pandas as pd
import logging
try:
    from .utils import normalize_arabic_columns, canonicalize_barcode
except ImportError:
    from utils import normalize_arabic_columns, canonicalize_barcode

logger = logging.getLogger(__name__)


def merge_with_master(sales_df, master_df, merge_on='barcode'):
    """
    Merge sales data with master SKU sheet
    
    Args:
        sales_df: Combined sales DataFrame
        master_df: Master SKU DataFrame
        merge_on: Column to merge on (default: 'barcode')
        
    Returns:
        Enriched DataFrame with purchase price, sales price, and vendor name
    """
    logger.info(f"Merging sales data with master sheet on '{merge_on}'")
    
    # Log available columns for debugging
    logger.info(f"Sales columns: {list(sales_df.columns)}")
    logger.info(f"Master columns: {list(master_df.columns)}")
    
    sales_df = sales_df.copy()
    master_df = master_df.copy()
    
    # Find merge column in sales data
    if merge_on not in sales_df.columns:
        # Try alternative column names
        alternatives = ['barcode', 'الباركود', 'Barcode', 'BARCODE', 'code', 'item_code']
        found_col = None
        for alt in alternatives:
            if alt in sales_df.columns:
                found_col = alt
                merge_on = alt
                logger.info(f"Using alternative column in sales: '{merge_on}'")
                break
        
        if found_col is None:
            logger.error(f"Merge column '{merge_on}' not found in sales data")
            logger.error(f"Available columns: {list(sales_df.columns)}")
            raise ValueError(f"Column '{merge_on}' not found in sales data")
    
    # Find merge column in master data
    master_merge_col = merge_on
    if merge_on not in master_df.columns:
        # Try alternative column names (including GTIN which is common in master sheets)
        alternatives = ['barcode', 'GTIN', 'الباركود', 'Barcode', 'BARCODE', 'code', 'item_code', 
                        'كود الصنف', 'كود', 'item_id', 'sku', 'Article Number']
        found_col = None
        for alt in alternatives:
            if alt in master_df.columns:
                found_col = alt
                master_merge_col = alt
                logger.info(f"Using alternative column in master: '{master_merge_col}'")
                break
        
        if found_col is None:
            logger.warning(f"Merge column '{merge_on}' not found in master sheet")
            logger.warning(f"Available master columns: {list(master_df.columns)}")
            logger.warning("Attempting merge without matching - will create empty master fields")
            # Return sales data with empty master fields
            for col in ['purchase_price', 'sales_price', 'vendor_name']:
                if col not in sales_df.columns:
                    sales_df[col] = None
            return sales_df
    
    # Clean merge columns using canonical barcode normalization
    sales_df[merge_on] = sales_df[merge_on].apply(canonicalize_barcode)
    master_df[master_merge_col] = master_df[master_merge_col].apply(canonicalize_barcode)
    
    # Rename master merge column to match sales if different
    if master_merge_col != merge_on:
        master_df = master_df.rename(columns={master_merge_col: merge_on})
    
    # Perform left merge to keep all sales records
    try:
        merged_df = pd.merge(
            sales_df,
            master_df,
            on=merge_on,
            how='left',
            suffixes=('', '_master')
        )
    except Exception as e:
        logger.error(f"Merge failed: {e}")
        logger.info("Returning sales data without master enrichment")
        # Return sales data with empty master fields
        for col in ['purchase_price', 'sales_price', 'vendor_name']:
            if col not in sales_df.columns:
                sales_df[col] = None
        return sales_df
    
    # Update columns from master if they don't exist in sales
    master_cols = ['purchase_price', 'sales_price', 'vendor_name', 'item_desc', 'category']
    for col in master_cols:
        if f'{col}_master' in merged_df.columns:
            if col not in merged_df.columns or merged_df[col].isna().all():
                merged_df[col] = merged_df[f'{col}_master']
            merged_df = merged_df.drop(columns=[f'{col}_master'])
    
    # Log merge statistics
    matched = merged_df['purchase_price'].notna().sum()
    total = len(merged_df)
    logger.info(f"Merge complete: {matched}/{total} records matched ({matched/total*100:.1f}%)")
    
    return merged_df


def enrich_data(df):
    """
    Enrich merged dataset with additional calculated fields
    
    Args:
        df: Merged DataFrame
        
    Returns:
        Enriched DataFrame
    """
    logger.info("Enriching data with calculated fields")
    
    df = df.copy()
    
    # Ensure required columns exist
    required_cols = ['sales_qty', 'purchase_price', 'sales_value']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        logger.warning(f"Missing columns: {missing_cols}. Creating with default values.")
        for col in missing_cols:
            df[col] = 0
    
    # Calculate COGS if not present
    if 'cogs' not in df.columns:
        df['cogs'] = df['sales_qty'] * df['purchase_price'].fillna(0)
    
    # Calculate revenue
    if 'revenue' not in df.columns:
        df['revenue'] = df['sales_value'].fillna(0)
    
    # Calculate gross profit
    if 'gross_profit' not in df.columns:
        df['gross_profit'] = df['revenue'] - df['cogs']
    
    # Calculate margin percentage
    if 'margin_pct' not in df.columns:
        import numpy as np
        df['margin_pct'] = np.where(
            df['revenue'] != 0,
            (df['gross_profit'] / df['revenue']) * 100,
            0
        )
    
    # Add month if date column exists
    if 'date' in df.columns:
        try:
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            df['month'] = df['date'].dt.month
            df['month_name'] = df['date'].dt.strftime('%B')
        except:
            logger.warning("Could not parse date column")
    
    # Add year-month for time series analysis
    if 'year' in df.columns and 'month' in df.columns:
        df['year_month'] = pd.to_datetime(
            df['year'].astype(str) + '-' + df['month'].astype(str) + '-01'
        )
    
    logger.info("Data enrichment complete")
    return df

