"""
Data Audit Module
Generates a detailed audit of keys, coverage, and merge diagnostics.
"""
from pathlib import Path
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


def _series_stats(s: pd.Series) -> dict:
    return {
        'count': int(s.shape[0]),
        'unique': int(s.nunique(dropna=True)) if s is not None else 0,
        'nulls': int(s.isna().sum()) if s is not None else 0,
        'sample': list(s.dropna().astype(str).head(5)) if s is not None else [],
    }


def generate_data_audit(enriched_df: pd.DataFrame, master_df: pd.DataFrame, annual_data: dict, output_dir: str = 'outputs/reports') -> Path:
    """Generate a markdown audit report with key diagnostics.

    - Identifier integrity: barcode distribution, empties after normalization
    - Merge quality: price coverage, vendor coverage, approximate match rate
    - Orphans: sales barcodes not in master and vice versa (samples)
    - Time coverage: periods count suitable for seasonality/forecasting
    """
    logger.info("Generating data audit report")
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    lines = []
    lines.append("# Data Audit Report\n\n")

    # Basic sizes
    total_records = len(enriched_df)
    total_items = enriched_df['barcode'].nunique() if 'barcode' in enriched_df.columns else 0
    lines.append(f"- Total records: {total_records}\n")
    lines.append(f"- Unique items: {total_items}\n")

    # Coverage
    price_cov = (enriched_df['purchase_price'].notna().mean()*100) if 'purchase_price' in enriched_df.columns else 0
    vendor_cov = (enriched_df['vendor_name'].notna().mean()*100) if 'vendor_name' in enriched_df.columns else 0
    lines.append(f"- Price coverage: {price_cov:.1f}%\n")
    lines.append(f"- Vendor coverage: {vendor_cov:.1f}%\n")

    # Merge quality proxy
    matched = int(enriched_df['purchase_price'].notna().sum()) if 'purchase_price' in enriched_df.columns else 0
    match_rate = (matched/total_records*100) if total_records else 0
    lines.append(f"- Merge match rate (proxy by non-null purchase_price): {match_rate:.1f}%\n\n")

    # Identifier stats
    if 'barcode' in enriched_df.columns:
        lines.append("## Barcode Stats (Sales)\n\n")
        s_stats = _series_stats(enriched_df['barcode'])
        lines.append(f"- Count: {s_stats['count']}\n")
        lines.append(f"- Unique: {s_stats['unique']}\n")
        lines.append(f"- Nulls: {s_stats['nulls']}\n")
        lines.append(f"- Sample: {s_stats['sample']}\n\n")

    if 'barcode' in master_df.columns:
        lines.append("## Barcode Stats (Master)\n\n")
        m_stats = _series_stats(master_df['barcode'])
        lines.append(f"- Count: {m_stats['count']}\n")
        lines.append(f"- Unique: {m_stats['unique']}\n")
        lines.append(f"- Nulls: {m_stats['nulls']}\n")
        lines.append(f"- Sample: {m_stats['sample']}\n\n")

    # Orphans samples
    try:
        sales_barcodes = set(enriched_df['barcode'].dropna().unique()) if 'barcode' in enriched_df.columns else set()
        master_barcodes = set(master_df['barcode'].dropna().unique()) if 'barcode' in master_df.columns else set()
        sales_not_in_master = list(sales_barcodes - master_barcodes)[:10]
        master_not_in_sales = list(master_barcodes - sales_barcodes)[:10]
        lines.append("## Orphan Barcodes (Samples)\n\n")
        lines.append(f"- Sales not in Master (sample): {sales_not_in_master}\n")
        lines.append(f"- Master not in Sales (sample): {master_not_in_sales}\n\n")
    except Exception as e:
        logger.warning(f"Orphan computation failed: {e}")

    # Time coverage
    lines.append("## Time Coverage\n\n")
    try:
        if {'year', 'month'}.issubset(enriched_df.columns):
            periods = enriched_df[['year','month']].dropna().drop_duplicates().shape[0]
        else:
            periods = enriched_df['year'].nunique() if 'year' in enriched_df.columns else 0
        lines.append(f"- Distinct periods (year×month): {periods}\n")
    except Exception:
        lines.append("- Distinct periods: N/A\n")

    # Save
    path = out_dir / 'data_audit.md'
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    logger.info(f"Data audit saved to {path}")
    return path


