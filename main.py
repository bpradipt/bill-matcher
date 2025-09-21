import click
import os
import re
from csv_reader import CSVReader
from bill_processor import BillProcessor
from matcher import BillMatcher
import pandas as pd
from pathlib import Path

def parse_row_range(row_range_str):
    """Parse row range string like '1-100' or '50-200' into start and end integers."""
    if not row_range_str:
        return None, None

    # Match pattern like "1-100" or "50-200"
    match = re.match(r'^(\d+)-(\d+)$', row_range_str.strip())
    if not match:
        raise ValueError(f"Invalid row range format: {row_range_str}. Use format like '1-100' or '50-200'")

    start_row = int(match.group(1))
    end_row = int(match.group(2))

    if start_row < 1:
        raise ValueError("Start row must be >= 1")

    if end_row < start_row:
        raise ValueError("End row must be >= start row")

    return start_row, end_row

@click.command()
@click.option('--csv-file', required=True, help='Path to CSV file with transaction data')
@click.option('--row-range', help='Row range to process (e.g., "1-100" or "50-200"). If not specified, processes all rows')
@click.option('--bills', required=True, help='CSV file containing bill details with columns: filename,amount,date,bill_number,beneficiary')
@click.option('--output-dir', default='output', help='Output directory for CSV files')
def main(csv_file, row_range, bills, output_dir):
    """Bill scanner: Match CSV transaction entries with bill files."""

    # Validate inputs
    if not os.path.exists(csv_file):
        click.echo(f"❌ CSV file not found: {csv_file}")
        return

    # Validate input
    if not os.path.exists(csv_file):
        click.echo(f"❌ CSV file not found: {csv_file}")
        return

    if not os.path.exists(bills):
        click.echo(f"❌ Bills CSV file not found: {bills}")
        return

    # Create output directory
    Path(output_dir).mkdir(exist_ok=True)

    try:
        # Parse row range
        start_row, end_row = parse_row_range(row_range)

        if row_range:
            click.echo(f"📋 Processing row range: {start_row}-{end_row}")
        else:
            click.echo("📋 Processing all rows")

        # Initialize components
        click.echo("🔧 Initializing components...")

        csv_reader = CSVReader()
        bill_processor = BillProcessor()
        matcher = BillMatcher()

        # Validate CSV format
        click.echo("📋 Validating CSV format...")
        if not csv_reader.validate_csv_format(csv_file):
            click.echo("❌ CSV format validation failed")
            return

        # Read CSV data
        if row_range:
            click.echo(f"📊 Reading CSV data (rows {start_row}-{end_row})...")
            sheet_df = csv_reader.get_transaction_data_range(csv_file, start_row, end_row)
        else:
            click.echo("📊 Reading CSV data...")
            sheet_df = csv_reader.get_transaction_data(csv_file)

        if sheet_df.empty:
            click.echo("❌ No data found in CSV")
            return

        click.echo(f"✅ Found {len(sheet_df)} rows in CSV")

        # Process bills
        click.echo(f"📄 Reading bills from CSV: {bills}...")
        bills_df = bill_processor.process_bills_csv(bills)

        if bills_df.empty:
            click.echo("❌ No valid bills found")
            return

        click.echo(f"✅ Processed {len(bills_df)} bills")

        # Save bills data to CSV
        bills_csv_path = os.path.join(output_dir, 'extracted_bills.csv')
        bills_df.to_csv(bills_csv_path, index=False)
        click.echo(f"💾 Saved bills data to {bills_csv_path}")

        # Match bills to sheet entries
        click.echo("🔍 Matching bills to sheet entries...")
        match_results = matcher.match_bills_to_sheet(sheet_df, bills_df)

        # Print results
        matcher.print_matches(match_results)

        # Save match results to CSV
        matches_df = pd.DataFrame(match_results['matches'])
        if not matches_df.empty:
            matches_csv_path = os.path.join(output_dir, 'matches.csv')
            matches_df.to_csv(matches_csv_path, index=False)
            click.echo(f"💾 Saved matches to {matches_csv_path}")

        # Save unmatched sheet rows to CSV
        unmatched_sheet_df = pd.DataFrame(match_results['unmatched_sheet_rows'])
        if not unmatched_sheet_df.empty:
            unmatched_csv_path = os.path.join(output_dir, 'unmatched_sheet_rows.csv')
            unmatched_sheet_df.to_csv(unmatched_csv_path, index=False)
            click.echo(f"💾 Saved unmatched sheet rows to {unmatched_csv_path}")

        # Save unmatched bills to CSV
        unmatched_bills_df = pd.DataFrame(match_results['unmatched_bills'])
        if not unmatched_bills_df.empty:
            unmatched_bills_csv_path = os.path.join(output_dir, 'unmatched_bills.csv')
            unmatched_bills_df.to_csv(unmatched_bills_csv_path, index=False)
            click.echo(f"💾 Saved unmatched bills to {unmatched_bills_csv_path}")

        # Summary
        total_matches = len(match_results['matches'])
        total_unmatched_sheet = len(match_results['unmatched_sheet_rows'])
        total_unmatched_bills = len(match_results['unmatched_bills'])

        click.echo("\n📋 SUMMARY:")
        click.echo(f"  ✅ Matches: {total_matches}")
        click.echo(f"  ❌ Unmatched sheet rows: {total_unmatched_sheet}")
        click.echo(f"  📄 Unmatched bills: {total_unmatched_bills}")

        if total_unmatched_sheet == 0:
            click.echo("🎉 All sheet entries have matching bills!")
        else:
            click.echo(f"⚠️  {total_unmatched_sheet} sheet entries need attention")

    except Exception as e:
        click.echo(f"❌ Error: {e}")
        raise click.Abort()

if __name__ == "__main__":
    main()
