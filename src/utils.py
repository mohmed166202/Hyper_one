"""
Utility functions for HyperOne Retail Intelligence Dashboard
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path
import arabic_reshaper
from bidi.algorithm import get_display

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def setup_directories():
    """Create necessary output directories if they don't exist"""
    base_dir = Path(__file__).parent.parent
    dirs = [
        base_dir / 'outputs' / 'reports',
        base_dir / 'outputs' / 'figures',
        base_dir / 'models'
    ]
    for dir_path in dirs:
        dir_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Directories setup complete: {[str(d) for d in dirs]}")


def reshape_arabic(text):
    """Reshape Arabic text for proper display"""
    if pd.isna(text) or text == '':
        return text
    try:
        reshaped = arabic_reshaper.reshape(str(text))
        return get_display(reshaped)
    except:
        return text


def normalize_arabic_columns(df):
    """Normalize Arabic column names to English equivalents"""
    column_mapping = {
        'الباركود': 'barcode',
        'وصف الصنف': 'item_desc',
        'وصف القسم': 'category',
        'كمية المبيعات': 'sales_qty',
        'قيمة المبيعات': 'sales_value',
        'كود المورد': 'vendor_code',
        'سعر الشراء': 'purchase_price',
        'سعر البيع': 'sales_price',
        'اسم المورد': 'vendor_name',
        'تاريخ': 'date',
        'التاريخ': 'date',
        'الكمية': 'qty',
        'القيمة': 'value'
    }
    
    df = df.copy()
    df.columns = df.columns.str.strip()
    
    # Map columns
    rename_dict = {}
    for arabic_col, english_col in column_mapping.items():
        if arabic_col in df.columns:
            rename_dict[arabic_col] = english_col
    
    if rename_dict:
        df = df.rename(columns=rename_dict)
        logger.info(f"Renamed columns: {rename_dict}")
    
    return df


def clean_numeric_column(series, fillna=0):
    """Clean numeric column, handling strings and missing values"""
    if series.dtype == 'object':
        # Remove commas and convert
        series = series.astype(str).str.replace(',', '').str.replace(' ', '')
        series = pd.to_numeric(series, errors='coerce')
    series = series.fillna(fillna)
    return series


def normalize_digits_to_latin(text: str) -> str:
    """Normalize Arabic-Indic digits to ASCII Latin digits in a string."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    s = str(text)
    # Arabic-Indic and Eastern Arabic-Indic digits
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    eastern_arabic_digits = "۰۱۲۳۴۵۶۷۸۹"
    for i, d in enumerate(arabic_digits):
        s = s.replace(d, str(i))
    for i, d in enumerate(eastern_arabic_digits):
        s = s.replace(d, str(i))
    return s


def canonicalize_barcode(raw_value: str) -> str:
    """Create a canonical barcode string suitable for reliable joins.

    - Normalizes Arabic/Eastern digits to Latin
    - Strips whitespace
    - Removes trailing ".0" artifacts from Excel numeric casts
    - Preserves leading zeros
    - Removes non-digit characters while keeping the full numeric sequence
    """
    if raw_value is None or (isinstance(raw_value, float) and pd.isna(raw_value)):
        return ""
    s = normalize_digits_to_latin(str(raw_value)).strip()
    # Remove common Excel float artifact
    if s.endswith('.0'):
        s = s[:-2]
    # Preserve leading zeros: filter to digits only
    digits = ''.join(ch for ch in s if ch.isdigit())
    return digits


def normalize_vendor_name(name: str) -> str:
    """Normalize vendor names for consistency in analytics (not for joining).
    - Trim spaces, collapse multiple spaces
    - Normalize Arabic shaping where possible is avoided for joins, used only for display.
    """
    if name is None or (isinstance(name, float) and pd.isna(name)):
        return ""
    s = str(name).strip()
    # Collapse whitespace
    s = ' '.join(s.split())
    return s


def calculate_margin(revenue, cogs):
    """Calculate margin percentage"""
    with np.errstate(divide='ignore', invalid='ignore'):
        margin = np.where(revenue != 0, ((revenue - cogs) / revenue) * 100, 0)
    return margin


def format_currency(value):
    """Format value as currency"""
    if pd.isna(value):
        return "N/A"
    return f"{value:,.2f}"


def format_percentage(value):
    """Format value as percentage"""
    if pd.isna(value):
        return "N/A"
    return f"{value:.2f}%"

