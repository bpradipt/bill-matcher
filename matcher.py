import pandas as pd
import re
from typing import List, Dict, Tuple, Set
import numpy as np

class BillMatcher:
    def __init__(self):
        """Initialize the bill matcher."""
        pass

    def normalize_amount(self, amount_str: str) -> float:
        """Normalize amount string to float, handling commas and currency symbols."""
        if not amount_str:
            return 0.0

        # Remove specific currency patterns
        cleaned = str(amount_str)
        cleaned = re.sub(r'₹\s*', '', cleaned)  # Remove rupee symbol
        cleaned = re.sub(r'Rs\.?\s*', '', cleaned)  # Remove Rs or Rs.
        cleaned = re.sub(r'\s+', '', cleaned)  # Remove spaces
        # Remove commas
        cleaned = cleaned.replace(',', '')
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    def normalize_beneficiary(self, name: str) -> str:
        """Normalize beneficiary name for better matching."""
        if not name:
            return ""

        # Convert to lowercase, remove extra spaces, special chars
        normalized = re.sub(r'[^\w\s]', '', str(name).lower())
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized

    def match_bills_to_sheet(self, sheet_df: pd.DataFrame, bills_df: pd.DataFrame) -> Dict[str, List]:
        """Match bills to sheet entries using multiple criteria."""
        matches = []
        unmatched_sheet_rows = []
        matched_bills = set()

        # Normalize sheet data
        sheet_df = sheet_df.copy()
        sheet_df['normalized_amount'] = sheet_df['amount'].apply(self.normalize_amount)
        sheet_df['normalized_beneficiary'] = sheet_df['beneficiary'].apply(self.normalize_beneficiary)

        # Normalize bills data
        bills_df = bills_df.copy()
        bills_df['normalized_amount'] = bills_df['amount'].apply(lambda x: x if pd.isna(x) else float(x))
        bills_df['normalized_beneficiary'] = bills_df['beneficiary'].apply(self.normalize_beneficiary)

        # Match by amount (exact match within 0.01 tolerance)
        for sheet_idx, sheet_row in sheet_df.iterrows():
            sheet_amount = sheet_row['normalized_amount']
            sheet_beneficiary = sheet_row['normalized_beneficiary']

            if sheet_amount == 0:
                continue

            # Find matching bills
            matching_bills = bills_df[
                (abs(bills_df['normalized_amount'] - sheet_amount) < 0.01) &
                (bills_df['normalized_amount'] > 0)
            ]

            if len(matching_bills) == 1:
                # Single match by amount
                bill = matching_bills.iloc[0]
                matches.append({
                    'sheet_row': sheet_row['row_number'],
                    'bill_filename': bill['filename'],
                    'match_type': 'amount_exact',
                    'confidence': 'high'
                })
                matched_bills.add(bill.name)
            elif len(matching_bills) > 1:
                # Multiple matches by amount, try beneficiary matching
                for bill_idx, bill in matching_bills.iterrows():
                    bill_beneficiary = bill['normalized_beneficiary']

                    if bill_beneficiary and sheet_beneficiary:
                        # Check if beneficiary names match (partial match)
                        if (sheet_beneficiary in bill_beneficiary or
                            bill_beneficiary in sheet_beneficiary or
                            self._calculate_similarity(sheet_beneficiary, bill_beneficiary) > 0.6):

                            matches.append({
                                'sheet_row': sheet_row['row_number'],
                                'bill_filename': bill['filename'],
                                'match_type': 'amount_beneficiary',
                                'confidence': 'high'
                            })
                            matched_bills.add(bill_idx)
                            break
                else:
                    # No beneficiary match, try filename matching
                    for bill_idx, bill in matching_bills.iterrows():
                        filename = bill['filename'].lower()
                        if sheet_beneficiary and sheet_beneficiary in filename:
                            matches.append({
                                'sheet_row': sheet_row['row_number'],
                                'bill_filename': bill['filename'],
                                'match_type': 'amount_filename',
                                'confidence': 'medium'
                            })
                            matched_bills.add(bill_idx)
                            break

        # Find unmatched sheet rows
        matched_sheet_rows = {match['sheet_row'] for match in matches}
        for sheet_idx, sheet_row in sheet_df.iterrows():
            if sheet_row['row_number'] not in matched_sheet_rows:
                unmatched_sheet_rows.append({
                    'row_number': sheet_row['row_number'],
                    'amount': sheet_row['original_amount'],
                    'beneficiary': sheet_row['original_beneficiary'],
                    'reference_no': sheet_row.get('reference_no', ''),
                    'transaction_date': sheet_row.get('transaction_date', ''),
                    'reason': 'no_matching_bill'
                })

        # Find unmatched bills
        unmatched_bills = []
        for bill_idx, bill in bills_df.iterrows():
            if bill_idx not in matched_bills:
                unmatched_bills.append({
                    'filename': bill['filename'],
                    'amount': bill['amount'],
                    'beneficiary': bill['beneficiary'],
                    'reason': 'no_matching_sheet_entry'
                })

        return {
            'matches': matches,
            'unmatched_sheet_rows': unmatched_sheet_rows,
            'unmatched_bills': unmatched_bills
        }

    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings."""
        if not str1 or not str2:
            return 0.0

        # Simple similarity based on common words
        words1 = set(str1.split())
        words2 = set(str2.split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union)

    def print_matches(self, match_results: Dict[str, List]):
        """Print match results in a readable format."""
        print("\n=== MATCH RESULTS ===")

        print(f"\n✅ Matched entries ({len(match_results['matches'])}):")
        for match in match_results['matches']:
            print(f"  Row {match['sheet_row']}: {match['bill_filename']} ({match['match_type']}, {match['confidence']})")

        print(f"\n❌ Unmatched sheet rows ({len(match_results['unmatched_sheet_rows'])}):")
        for row in match_results['unmatched_sheet_rows']:
            print(f"  Row {row['row_number']}: {row['beneficiary']} - {row['amount']} ({row['reason']})")

        print(f"\n📄 Unmatched bills ({len(match_results['unmatched_bills'])}):")
        for bill in match_results['unmatched_bills']:
            print(f"  {bill['filename']}: {bill['beneficiary']} - {bill['amount']} ({bill['reason']})")