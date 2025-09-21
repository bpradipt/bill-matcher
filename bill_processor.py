import os
import pandas as pd
from typing import Dict, List, Any, Optional
import json
from pathlib import Path

class BillProcessor:
    def __init__(self):
        """Initialize bill processor."""
        pass


    def extract_bill_info(self, file_path: str) -> Dict[str, Any]:
        """Extract bill information from file."""
        file_path = Path(file_path)

        # This method is kept for compatibility but not used in CSV-only mode
        return {}


    def _extract_with_regex(self, text: str, filename: str) -> Dict[str, Any]:
        """Enhanced extraction using improved regex patterns for Indian bills."""
        import re

        # Clean the text first
        text = text.replace('\n', ' ').replace('\r', ' ').strip()

        # Enhanced approach: Look for keywords and extract nearby numbers
        amount = None

        # Look for "Total" or "Amount" keywords (case insensitive) with more context
        keywords = ['total', 'amount', 'grand total', 'total amount', 'net amount', 'final amount', 'sum', 'balance']

        for keyword in keywords:
            # Find the keyword in text
            keyword_pattern = rf'\b{re.escape(keyword)}\b'
            keyword_match = re.search(keyword_pattern, text, re.IGNORECASE)

            if keyword_match:
                # Extract larger context around the keyword (100 chars before and after)
                start = max(0, keyword_match.start() - 100)
                end = min(len(text), keyword_match.end() + 100)
                context = text[start:end]

                # Look for numbers in the context with improved patterns
                number_patterns = [
                    r'₹?\s*([\d,]+\.?\d*)',  # ₹ 1000 or 1000
                    r'([\d,]+\.?\d*)\s*₹?',  # 1000 ₹
                    r'Rs\.?\s*([\d,]+\.?\d*)',  # Rs. 1000
                    r'INR\s*([\d,]+\.?\d*)',  # INR 1000
                    r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # 1,000 or 1,000.00
                ]

                for num_pattern in number_patterns:
                    matches = re.finditer(num_pattern, context, re.IGNORECASE)
                    for num_match in matches:
                        try:
                            amount_str = num_match.group(1).replace(',', '')
                            amount = float(amount_str)
                            # Only consider amounts greater than 100 (to avoid small numbers)
                            if amount > 100:
                                break
                        except (ValueError, IndexError):
                            continue

                    if amount and amount > 100:
                        break

                if amount and amount > 100:
                    break

        # If no keyword found, look for standalone numbers with currency symbols
        if not amount:
            currency_patterns = [
                r'₹\s*([\d,]+\.?\d*)',  # Direct ₹ symbol
                r'([\d,]+\.?\d*)\s*₹',  # Number followed by ₹
                r'Rs\.?\s*([\d,]+\.?\d*)',  # Rs. format
                r'INR\s*([\d,]+\.?\d*)',  # INR format
            ]

            for pattern in currency_patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    try:
                        amount_str = match.group(1).replace(',', '')
                        amount = float(amount_str)
                        if amount > 100:  # Only consider amounts greater than 100
                            break
                    except (ValueError, IndexError):
                        continue

                if amount and amount > 100:
                    break

        # Extract date - multiple formats
        date_patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{4})',  # DD/MM/YYYY or DD-MM-YYYY
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2})',  # DD/MM/YY or DD-MM-YY
            r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})',  # YYYY/MM/DD
            r'Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})',  # Date: DD/MM/YYYY
            r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})',  # DD Month YYYY
        ]

        date = None
        for pattern in date_patterns:
            try:
                date_match = re.search(pattern, text, re.IGNORECASE)
                if date_match and date_match.groups():
                    date = date_match.group(1)
                    break
            except (IndexError, AttributeError):
                continue

        # Extract bill/invoice number - multiple patterns
        bill_patterns = [
            r'(?:bill|invoice|inv|receipt)\s*#?\s*:?\s*([A-Za-z0-9/-]+)',
            r'(?:bill|invoice|inv|receipt)\s+no\s*:?\s*([A-Za-z0-9/-]+)',
            r'(?:bill|invoice|inv|receipt)\s+number\s*:?\s*([A-Za-z0-9/-]+)',
            r'No\s*:?\s*([A-Za-z0-9/-]+)',
            r'#\s*([A-Za-z0-9/-]+)',
        ]

        bill_number = None
        for pattern in bill_patterns:
            try:
                bill_match = re.search(pattern, text, re.IGNORECASE)
                if bill_match and bill_match.groups():
                    bill_number = bill_match.group(1).strip()
                    if len(bill_number) > 2:  # Avoid single characters
                        break
            except (IndexError, AttributeError):
                continue

        # Simple approach: Look for names and beneficiary keywords
        beneficiary = None

        # Look for common beneficiary keywords
        beneficiary_keywords = ['name', 'student', 'patient', 'customer', 'beneficiary', 'to', 'payable to']

        for keyword in beneficiary_keywords:
            keyword_pattern = rf'\b{re.escape(keyword)}\b'
            keyword_match = re.search(keyword_pattern, text, re.IGNORECASE)

            if keyword_match:
                # Extract text around the keyword
                start = max(0, keyword_match.start() - 30)
                end = min(len(text), keyword_match.end() + 50)
                context = text[start:end]

                # Look for names in the context (words starting with capital letters)
                name_patterns = [
                    r'(?:Name|NAME|Student|STUDENT|Patient|PATIENT|Customer|CUSTOMER)\s*:?\s*([A-Za-z\s]+)',
                    r'(?:To|Payable to|Beneficiary)\s*:?\s*([A-Za-z\s]+)',
                    r'([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',  # Multiple proper names
                ]

                for name_pattern in name_patterns:
                    name_match = re.search(name_pattern, context, re.IGNORECASE)
                    if name_match:
                        beneficiary = name_match.group(1).strip()
                        if len(beneficiary) > 2 and not beneficiary.isdigit():
                            break

                if beneficiary and len(beneficiary) > 2:
                    break

        # If no keyword found, look for standalone names (multiple capitalized words)
        if not beneficiary:
            name_match = re.search(r'([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text)
            if name_match:
                beneficiary = name_match.group(1).strip()

        return {
            'filename': filename,
            'amount': amount,
            'date': date,
            'bill_number': bill_number,
            'beneficiary': beneficiary
        }


    def process_bills_csv(self, csv_path: str) -> pd.DataFrame:
        """Process bills from CSV file and return DataFrame."""
        try:
            # Read the bills CSV file
            bills_df = pd.read_csv(csv_path)

            # Validate required columns
            required_columns = ['filename', 'amount', 'date', 'bill_number', 'beneficiary']
            missing_columns = [col for col in required_columns if col not in bills_df.columns]

            if missing_columns:
                print(f"Warning: Missing columns in bills CSV: {missing_columns}")
                print(f"Available columns: {list(bills_df.columns)}")
                # Add missing columns with None values
                for col in missing_columns:
                    bills_df[col] = None

            # Clean and standardize the data
            bills_data = []
            for _, row in bills_df.iterrows():
                try:
                    # Clean amount - remove currency symbols and commas
                    amount_str = str(row.get('amount', '')).replace('₹', '').replace(',', '').strip()
                    amount = float(amount_str) if amount_str and amount_str != 'nan' else None

                    # Clean beneficiary name
                    beneficiary = str(row.get('beneficiary', '')).strip() if row.get('beneficiary') else None

                    # Clean bill_number
                    bill_number = str(row.get('bill_number', '')).strip() if row.get('bill_number') else None

                    # Clean date
                    date = str(row.get('date', '')).strip() if row.get('date') else None

                    # Clean filename
                    filename = str(row.get('filename', '')).strip() if row.get('filename') else None

                    if amount and beneficiary:  # Only include bills with amount and beneficiary
                        bills_data.append({
                            'filename': filename,
                            'amount': amount,
                            'date': date,
                            'bill_number': bill_number,
                            'beneficiary': beneficiary
                        })

                except (ValueError, TypeError) as e:
                    print(f"Warning: Could not process bill row: {e}")
                    continue

            print(f"Successfully processed {len(bills_data)} bills from CSV")
            return pd.DataFrame(bills_data)

        except Exception as e:
            print(f"Error processing bills CSV: {e}")
            return pd.DataFrame()