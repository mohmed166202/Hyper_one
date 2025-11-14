"""
Data Loading and Cleaning Module
Loads Excel sheets and cleans the data
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path
try:
    from .utils import (
        normalize_arabic_columns,
        clean_numeric_column,
        setup_directories,
        canonicalize_barcode,
        normalize_vendor_name,
    )
except ImportError:
    from utils import (
        normalize_arabic_columns,
        clean_numeric_column,
        setup_directories,
        canonicalize_barcode,
        normalize_vendor_name,
    )

logger = logging.getLogger(__name__)


def load_excel_sheets(file_path):
    """
    Load all sheets from Excel file
    
    Args:
        file_path: Path to Excel file
        
    Returns:
        Dictionary of sheet names and DataFrames
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    logger.info(f"Loading Excel file: {file_path}")
    
    try:
        excel_file = pd.ExcelFile(file_path)
        sheets = {}
        
        for sheet_name in excel_file.sheet_names:
            logger.info(f"Loading sheet: {sheet_name}")
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            sheets[sheet_name] = df
            logger.info(f"Sheet '{sheet_name}' loaded: {len(df)} rows, {len(df.columns)} columns")
        
        return sheets
    except Exception as e:
        logger.error(f"Error loading Excel file: {e}")
        raise


def clean_annual_data(df, year):
    """
    Clean annual sales data
    
    Args:
        df: DataFrame with sales data
        year: Year of the data
        
    Returns:
        Cleaned DataFrame
    """
    logger.info(f"Cleaning data for year {year}")
    
    # Normalize column names
    df = normalize_arabic_columns(df)
    
    # Add year column
    df['year'] = year
    
    # Clean numeric columns
    numeric_cols = ['sales_qty', 'sales_value', 'purchase_price', 'sales_price']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = clean_numeric_column(df[col], fillna=0)
    
    # Remove duplicates
    initial_rows = len(df)
    df = df.drop_duplicates()
    removed_rows = initial_rows - len(df)
    if removed_rows > 0:
        logger.info(f"Removed {removed_rows} duplicate rows")
    
    # Remove rows with missing critical data
    critical_cols = ['barcode', 'item_desc']
    critical_cols_present = [col for col in critical_cols if col in df.columns]
    if critical_cols_present:
        df = df.dropna(subset=critical_cols_present)
        logger.info(f"Removed rows with missing {critical_cols_present}")
    
    # Clean text columns
    text_cols = ['barcode', 'item_desc', 'category', 'vendor_code', 'vendor_name']
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace('nan', '')
            df[col] = df[col].replace('', np.nan)

    # Canonicalize identifiers for reliable merges
    if 'barcode' in df.columns:
        df['barcode'] = df['barcode'].apply(canonicalize_barcode)
        # Remove rows with empty barcode after canonicalization
        df = df[df['barcode'] != '']
    if 'vendor_name' in df.columns:
        df['vendor_name'] = df['vendor_name'].apply(normalize_vendor_name)
    
    logger.info(f"Cleaned data: {len(df)} rows remaining")
    return df


def prepare_annual_datasets(sheets):
    """
    Prepare annual datasets (2023, 2024, 2025)
    
    Args:
        sheets: Dictionary of sheet names and DataFrames
        
    Returns:
        Dictionary of annual DataFrames
    """
    annual_data = {}
    
    # Try to find sheets by name or pattern
    sheet_names = list(sheets.keys())
    
    # Look for year-specific sheets
    for year in [2023, 2024, 2025]:
        year_str = str(year)
        # Try exact match first
        if year_str in sheet_names:
            df = sheets[year_str]
        else:
            # Try partial match
            matching = [s for s in sheet_names if year_str in s]
            if matching:
                df = sheets[matching[0]]
            else:
                logger.warning(f"Sheet for year {year} not found")
                continue
        
        df_cleaned = clean_annual_data(df, year)
        annual_data[year] = df_cleaned
        logger.info(f"Prepared data for {year}: {len(df_cleaned)} rows")
    
    return annual_data


def prepare_master_sheet(sheets):
    """
    Prepare master sheet (الاصناف) with SKU information
    
    Args:
        sheets: Dictionary of sheet names and DataFrames
        
    Returns:
        Cleaned master DataFrame
    """
    # Look for master sheet
    sheet_names = list(sheets.keys())
    
    # Try to find الاصناف sheet
    master_keywords = ['الاصناف', 'master', 'items', 'products', 'skus']
    master_sheet = None
    
    for keyword in master_keywords:
        matching = [s for s in sheet_names if keyword.lower() in s.lower()]
        if matching:
            master_sheet = sheets[matching[0]]
            logger.info(f"Found master sheet: {matching[0]}")
            break
    
    if master_sheet is None:
        logger.warning("Master sheet not found, using first available sheet")
        master_sheet = list(sheets.values())[0]
    
    # Normalize and clean
    master_df = normalize_arabic_columns(master_sheet)
    
    # Log columns after normalization for debugging
    logger.info(f"Master sheet columns after normalization: {list(master_df.columns)}")
    
    # Map English column names from master sheet to standard names
    column_mapping = {}
    
    # Try to identify barcode column (GTIN is the barcode in this case)
    if 'barcode' not in master_df.columns:
        barcode_alternatives = ['GTIN', 'الباركود', 'Barcode', 'BARCODE', 'code', 'item_code', 
                                'كود الصنف', 'كود', 'item_id', 'sku', 'SKU', 'Article Number']
        for alt in barcode_alternatives:
            if alt in master_df.columns:
                column_mapping[alt] = 'barcode'
                logger.info(f"Mapping '{alt}' to 'barcode' in master sheet")
                break
    
    # Map purchase price
    if 'purchase_price' not in master_df.columns:
        price_alternatives = ['Purchase price including Tax', 'Purchase Price including Tax',
                             'سعر الشراء', 'Purchase Price', 'Cost Price']
        for alt in price_alternatives:
            if alt in master_df.columns:
                column_mapping[alt] = 'purchase_price'
                logger.info(f"Mapping '{alt}' to 'purchase_price' in master sheet")
                break
    
    # Map sales price
    if 'sales_price' not in master_df.columns:
        sales_price_alternatives = ['Sales Price including Tax', 'Sales Price',
                                   'سعر البيع', 'Selling Price']
        for alt in sales_price_alternatives:
            if alt in master_df.columns:
                column_mapping[alt] = 'sales_price'
                logger.info(f"Mapping '{alt}' to 'sales_price' in master sheet")
                break
    
    # Map vendor name
    if 'vendor_name' not in master_df.columns:
        vendor_alternatives = ['Vendor Name', 'اسم المورد', 'Supplier Name']
        for alt in vendor_alternatives:
            if alt in master_df.columns:
                column_mapping[alt] = 'vendor_name'
                logger.info(f"Mapping '{alt}' to 'vendor_name' in master sheet")
                break
    
    # Map item description
    if 'item_desc' not in master_df.columns:
        desc_alternatives = ['GTIN Arabic Desc', 'Article Description', 'وصف الصنف', 'Description']
        for alt in desc_alternatives:
            if alt in master_df.columns:
                column_mapping[alt] = 'item_desc'
                logger.info(f"Mapping '{alt}' to 'item_desc' in master sheet")
                break
    
    # Map category
    if 'category' not in master_df.columns:
        category_alternatives = ['Merchandise Category Desc', 'Category Description',
                              'وصف القسم', 'Category']
        for alt in category_alternatives:
            if alt in master_df.columns:
                column_mapping[alt] = 'category'
                logger.info(f"Mapping '{alt}' to 'category' in master sheet")
                break
    
    # Apply mappings - force apply even if dict seems empty (debugging)
    logger.info(f"Column mapping dictionary before apply: {column_mapping}")
    if column_mapping:
        master_df = master_df.rename(columns=column_mapping)
        logger.info(f"✓ Applied column mappings: {column_mapping}")
    else:
        logger.warning("⚠ No column mappings to apply - checking if columns already exist")
        # Verify if columns already exist with different names
        if 'GTIN' in master_df.columns and 'barcode' not in master_df.columns:
            logger.warning("GTIN found but not mapped - forcing manual mapping")
            master_df = master_df.rename(columns={'GTIN': 'barcode'})
            logger.info("✓ Manually mapped GTIN to barcode")
    
    # Verify barcode column exists
    if 'barcode' not in master_df.columns:
        # Last resort: try direct GTIN mapping
        if 'GTIN' in master_df.columns:
            master_df = master_df.rename(columns={'GTIN': 'barcode'})
            logger.info("✓ Emergency mapping: GTIN → barcode")
    
    # Clean numeric columns
    numeric_cols = ['purchase_price', 'sales_price']
    for col in numeric_cols:
        if col in master_df.columns:
            master_df[col] = clean_numeric_column(master_df[col], fillna=0)
    
    # Clean barcode for merging
    if 'barcode' in master_df.columns:
        master_df['barcode'] = master_df['barcode'].apply(canonicalize_barcode)
        # Remove any empty values
        initial_count = len(master_df)
        master_df = master_df[(master_df['barcode'].notna()) & (master_df['barcode'] != '')]
        removed = initial_count - len(master_df)
        if removed > 0:
            logger.info(f"Removed {removed} rows with empty barcodes")
    
    # Normalize vendor name for analytics
    if 'vendor_name' in master_df.columns:
        master_df['vendor_name'] = master_df['vendor_name'].apply(normalize_vendor_name)
    
    logger.info(f"Master sheet prepared: {len(master_df)} rows")
    logger.info(f"Final master columns: {list(master_df.columns)}")
    logger.info(f"Barcode column present: {'barcode' in master_df.columns}")
    return master_df


def merge_all_years(annual_data):
    """
    Merge all annual datasets into one DataFrame
    
    Args:
        annual_data: Dictionary of annual DataFrames
        
    Returns:
        Combined DataFrame
    """
    if not annual_data:
        raise ValueError("No annual data to merge")
    
    logger.info("Merging annual datasets")
    combined = pd.concat(annual_data.values(), ignore_index=True)
    logger.info(f"Combined dataset: {len(combined)} rows")
    
    return combined

