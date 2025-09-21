import pandas as pd
from typing import Optional
import re

class CSVReader:
    def __init__(self):
        """Initialize CSV reader for transaction data."""
        pass

    def read_csv(self, csv_path: str, max_rows: Optional[int] = None) -> pd.DataFrame:
        """Read CSV file with transaction data."""
        try:
            # Try different separators in order of preference
            separators = ['\t', ',', ';', '|']  # Tab, comma, semicolon, pipe
            df = None

            for sep in separators:
                try:
                    df = pd.read_csv(csv_path, sep=sep, nrows=max_rows)
                    if len(df.columns) > 1:
                        print(f"✅ Successfully read CSV with separator: '{sep}'")
                        break
                except Exception:
                    continue

            if df is None:
                raise ValueError("Could not read CSV file with any common separator")

            # Clean column names (remove extra spaces)
            df.columns = df.columns.str.strip()

            # Add row numbers starting from 1
            df['row_number'] = range(1, len(df) + 1)

            return df

        except Exception as e:
            raise ValueError(f"Error reading CSV file: {e}")

    def get_transaction_data(self, csv_path: str, max_rows: Optional[int] = None) -> pd.DataFrame:
        """Get transaction data from CSV and return normalized DataFrame."""
        df = self.read_csv(csv_path, max_rows)

        if df.empty:
            return pd.DataFrame()

        return self._normalize_dataframe(df, csv_path)

    def get_transaction_data_range(self, csv_path: str, start_row: int, end_row: int) -> pd.DataFrame:
        """Get transaction data from CSV for specific row range and return normalized DataFrame."""
        # Read the full CSV first
        df = self.read_csv(csv_path)

        if df.empty:
            return pd.DataFrame()

        # Filter to the specified range (adjusting for 1-based indexing)
        # Row numbers in the dataframe start from 1
        filtered_df = df[(df['row_number'] >= start_row) & (df['row_number'] <= end_row)]

        if filtered_df.empty:
            print(f"⚠️  No rows found in range {start_row}-{end_row}")
            return pd.DataFrame()

        return self._normalize_dataframe(filtered_df)

    def _normalize_dataframe(self, df: pd.DataFrame, csv_path: str = "") -> pd.DataFrame:
        """Normalize dataframe columns for matching."""
        # Normalize the data for matching
        result_df = pd.DataFrame()

        # Map columns to standard names for matching
        result_df['row_number'] = df['row_number']

        # Handle exact column names from user's CSV (with flexible matching)
        amount_col = None
        beneficiary_col = None

        # Find amount column (with or without extra spaces)
        for col in df.columns:
            if 'Transaction Amount' in col and 'Rs' in col:
                amount_col = col
                break

        # Find beneficiary column
        for col in df.columns:
            if 'Beneficiary' in col:
                beneficiary_col = col
                break

        if amount_col:
            result_df['amount'] = df[amount_col].apply(self._normalize_amount)
            result_df['original_amount'] = df[amount_col]
        else:
            print("⚠️  Amount column not found in CSV")
            result_df['amount'] = 0.0
            result_df['original_amount'] = ''

        if beneficiary_col:
            result_df['beneficiary'] = df[beneficiary_col].apply(self._normalize_beneficiary)
            result_df['original_beneficiary'] = df[beneficiary_col]
        else:
            print("⚠️  Beneficiary column not found in CSV")
            result_df['beneficiary'] = ''
            result_df['original_beneficiary'] = ''

        # Optional columns
        result_df['reference_no'] = df.get('Reference No', '')
        result_df['transaction_date'] = df.get('Transaction Date', '')
        result_df['description'] = df.get('Description', '')

        return result_df

    def _normalize_amount(self, amount_str: str) -> float:
        """Normalize amount string to float, handling various formats."""
        if not amount_str or pd.isna(amount_str):
            return 0.0

        # Remove currency symbols and extra spaces
        cleaned = str(amount_str).strip()
        cleaned = re.sub(r'[₹Rs\s]', '', cleaned)
        # Remove commas
        cleaned = cleaned.replace(',', '')

        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    def _normalize_beneficiary(self, beneficiary_str: str) -> str:
        """Normalize beneficiary name for better matching."""
        if not beneficiary_str or pd.isna(beneficiary_str):
            return ""

        # Convert to lowercase, remove extra spaces and special chars
        normalized = re.sub(r'[^\w\s]', '', str(beneficiary_str).lower())
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized

    def validate_csv_format(self, csv_path: str) -> bool:
        """Validate that CSV has required columns or suggest alternatives."""
        try:
            # Try different separators
            separators = ['\t', ',', ';', '|']
            df = None

            for sep in separators:
                try:
                    df = pd.read_csv(csv_path, sep=sep, nrows=1)
                    if len(df.columns) > 1:
                        print(f"✅ Successfully read with separator: '{sep}'")
                        break
                except Exception:
                    continue

            if df is None:
                print("❌ Could not read CSV file with any common separator")
                return False

            # Required columns with common variations
            amount_column_patterns = [
                'Transaction Amount(in Rs)',
                'Transaction Amount',
                'Amount(in Rs)',
                'Amount',
                'Value(in Rs)',
                'Value',
                'Total(in Rs)',
                'Total'
            ]

            beneficiary_column_patterns = [
                'Beneficiary',
                'Beneficiary Name',
                'Vendor',
                'Vendor Name',
                'Party',
                'Party Name',
                'Name',
                'Payee'
            ]

            # Find amount column
            amount_col = None
            for pattern in amount_column_patterns:
                for col in df.columns:
                    if pattern.lower() in col.lower():
                        amount_col = col
                        break
                if amount_col:
                    break

            # Find beneficiary column
            beneficiary_col = None
            for pattern in beneficiary_column_patterns:
                for col in df.columns:
                    if pattern.lower() in col.lower():
                        beneficiary_col = col
                        break
                if beneficiary_col:
                    break

            if not amount_col:
                print("❌ Could not find amount column. Looking for columns containing:")
                for pattern in amount_column_patterns:
                    print(f"   - '{pattern}'")
                print("\n📋 Available columns:")
                for i, col in enumerate(df.columns, 1):
                    print(f"   {i}. '{col}'")
                return False

            if not beneficiary_col:
                print("❌ Could not find beneficiary column. Looking for columns containing:")
                for pattern in beneficiary_column_patterns:
                    print(f"   - '{pattern}'")
                print("\n📋 Available columns:")
                for i, col in enumerate(df.columns, 1):
                    print(f"   {i}. '{col}'")
                return False

            print("✅ CSV format validation passed")
            print(f"   💰 Amount column: '{amount_col}'")
            print(f"   👤 Beneficiary column: '{beneficiary_col}'")
            return True

        except Exception as e:
            print(f"❌ CSV validation failed: {e}")
            return False