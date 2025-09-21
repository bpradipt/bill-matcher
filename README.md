# Bill Scanner

A Python tool to verify billing entries in CSV files against CSV bills data using matching algorithms.

## Features

- 📊 **CSV Integration**: Read transaction data from CSV files with tab-separated values
- 📋 **CSV Bills Support**: Read bill details from CSV files with columns: filename,amount,date,bill_number,beneficiary
- 🔍 **Smart Matching**: Match bills to CSV entries using amount, beneficiary name, and filename
- 📈 **Detailed Reporting**: Generate CSV reports for matches, unmatched entries, and extracted data
- 🚩 **Flagging System**: Identify CSV entries without corresponding bills

## Installation

1. **Clone and setup**:
   ```bash
   git clone <your-repo>
   cd bill-scanner
   uv sync
   ```

### CSV Format Requirements

Your CSV file should have the following columns (tab-separated):
- `SevaId` - Unique identifier
- `Transaction Amount(in Rs)` - Amount with currency symbol (e.g., "₹ 33,000")
- `Reference No` - Transaction reference number
- `Description` - Transaction description
- `Transaction Date` - Date in DD/MM/YYYY format
- `Beneficiary` - Beneficiary name
- `Project Type` - Type of project
- `comments` - Additional comments
- `Medical Case Details` - Medical case information
- `Location` - Location information
- `Support Provided` - Support details

Example CSV row:
```
11245	₹ 33,000	525308133394	ABCD	9/10/2025	Person1	SAS
```

## Usage

### Basic Usage

```bash
cd bill-scanner
uv run python main.py --csv-file "/path/to/transactions.csv" --bills "/path/to/bills.csv"
```

### All Options

```bash
uv run python main.py \
    --csv-file "/path/to/transactions.csv" \
    --row-range "1-100" \
    --bills "/path/to/bills.csv" \
    --output-dir "results"
```

### Command Line Options

- `--csv-file` (required): Path to CSV file with transaction data
- `--row-range`: Row range to process (e.g., "1-100" or "50-200"). If not specified, processes all rows
- `--bills` (required): CSV file containing bill details with columns: filename,amount,date,bill_number,beneficiary
- `--output-dir`: Output directory for CSV files (default: output)

### Row Range Examples

- `--row-range "1-50"`: Process first 50 rows
- `--row-range "100-200"`: Process rows 100 to 200
- `--row-range "500-1000"`: Process rows 500 to 1000
- No `--row-range`: Process all rows in the CSV

## Output Files

The tool generates several CSV files in the output directory:

- `extracted_bills.csv`: Extracted information from all bill files
- `matches.csv`: Matched sheet entries with corresponding bills
- `unmatched_sheet_rows.csv`: Sheet entries without matching bills
- `unmatched_bills.csv`: Bill files without matching sheet entries

## Matching Logic

The tool uses a multi-tier matching system:

1. **Primary**: Exact amount match (within ₹0.01 tolerance)
2. **Secondary**: Beneficiary name matching (partial string match)
3. **Tertiary**: Filename contains beneficiary name

### Match Types

- `amount_exact`: Single bill matches sheet entry by amount
- `amount_beneficiary`: Multiple bills narrowed down by beneficiary name
- `amount_filename`: Multiple bills narrowed down by filename

## Example Output

```
📊 Reading sheet data (max 50 rows)...
✅ Found 45 rows in sheet
📄 Processing bills from /bills...
✅ Processed 23 bills
🔍 Matching bills to sheet entries...

=== MATCH RESULTS ===

✅ Matched entries (18):
  Row 2: invoice_001.pdf (amount_exact, high)
  Row 5: vendor_bill.jpg (amount_beneficiary, high)
  Row 12: company_receipt.png (amount_filename, medium)

❌ Unmatched sheet rows (3):
  Row 8: ABC Corp - ₹15,000 (no_matching_bill)
  Row 15: XYZ Ltd - ₹8,500 (no_matching_bill)

📄 Unmatched bills (5):
  bill_123.pdf: Tech Solutions - ₹25,000 (no_matching_sheet_entry)

📋 SUMMARY:
  ✅ Matches: 18
  ❌ Unmatched sheet rows: 3
  📄 Unmatched bills: 5
⚠️  3 sheet entries need attention
```

## Requirements

- Python 3.8+
- CSV file with transaction data (tab-separated)
- CSV bills file with columns: filename,amount,date,bill_number,beneficiary

## Troubleshooting

### Common Issues

1. **"CSV file not found"**: Check the file path provided to `--csv-file`

2. **"CSV format validation failed"**: Ensure CSV has required columns: `Transaction Amount(in Rs)` and `Beneficiary`

3. **"No data found in CSV"**: Check that CSV file is not empty and has proper tab-separated format

4. **"No valid bills found"**: Ensure bills CSV has correct format with required columns

5. **"Bills CSV file not found"**: Check the file path provided to `--bills` and ensure it exists

### Performance Tips

- Use `--row-range` to limit processing for large sheets

## License

MIT License - see LICENSE file for details
