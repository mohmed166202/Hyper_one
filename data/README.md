# Data Directory

## Required File

Place your Excel data file in this directory:

**Filename:** `إجمالي مبيعات سنويا 2025 -2024-2023 old.xlsx`

### Expected Sheet Structure

The Excel file should contain the following sheets:

1. **2023** - Sales data for 2023
2. **2024** - Sales data for 2024
3. **2025** - Sales data for 2025
4. **summary** - Summary information
5. **الاصناف** - Master SKU list (items master data)

### Required Columns

#### Sales Data Sheets (2023, 2024, 2025):
- `الباركود` (Barcode)
- `وصف الصنف` (Item Description)
- `وصف القسم` (Category)
- `كمية المبيعات` (Sales Quantity)
- `قيمة المبيعات` (Sales Value)

#### Master Sheet (الاصناف):
- `الباركود` (Barcode)
- `وصف الصنف` (Item Description)
- `كود المورد` (Vendor Code)
- `اسم المورد` (Vendor Name)
- `سعر الشراء` (Purchase Price)
- `سعر البيع` (Sales Price)

### Note

⚠️ Data files are excluded from Git for privacy and size reasons. Ensure you have the data file locally before running the analysis.

