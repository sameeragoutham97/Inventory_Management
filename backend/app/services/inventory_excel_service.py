import pandas as pd
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class InventoryExcelParser:
    """Service to parse inventory Excel files and extract required columns."""

    # Required columns from the Excel file (headers in Row 10, data starts Row 11)
    # Using exact column names as they appear in Excel
    REQUIRED_COLUMNS = [
        'ProductId',
        'ManufacturerSKU',
        'SupplierSKU',
        'ShortDescription',
        'BuyPriceEx',
        'POSPrice',
        'ProductType',
        'SupplierCode'
    ]

    # Price columns that need float conversion
    PRICE_COLUMNS = ['BuyPriceEx', 'POSPrice']

    @staticmethod
    def parse_excel_file(file_path: str, filename: str) -> Dict[str, Any]:
        """
        Parse Excel file and extract inventory data.
        Headers are in Row 10 (index 9), data starts from Row 11 (index 10).

        Args:
            file_path: Path to the Excel file
            filename: Original filename for tracking

        Returns:
            Dictionary containing parsing results and extracted data
        """
        try:
            logger.info(f"Starting to parse Excel file: {filename}")

            # Read Excel file - Row 10 (index 9) contains headers, data starts Row 11
            df = pd.read_excel(file_path, engine='openpyxl', header=9)

            logger.info(f"Excel file loaded. Total rows: {len(df)}")
            logger.info(f"Columns found in Excel: {list(df.columns)}")

            # Generate unique batch ID for this upload
            batch_id = str(uuid.uuid4())

            # Validate required columns exist
            missing_columns = []
            available_columns = list(df.columns)

            for required_col in InventoryExcelParser.REQUIRED_COLUMNS:
                if required_col not in available_columns:
                    missing_columns.append(required_col)

            if missing_columns:
                error_msg = f"Missing required columns: {', '.join(missing_columns)}. Found columns: {', '.join(available_columns)}"
                logger.error(error_msg)
                return {
                    'success': False,
                    'error': error_msg,
                    'total_rows': len(df),
                    'data': []
                }

            # Extract only the required columns
            extracted_data = []
            skipped_rows = 0

            for idx, row in df.iterrows():
                try:
                    # Row number in Excel (Row 11 is first data row = idx 0, so row_number = idx + 11)
                    excel_row_number = idx + 11

                    # Extract data using exact column names
                    item = {}
                    has_data = False

                    for col_name in InventoryExcelParser.REQUIRED_COLUMNS:
                        value = row[col_name]

                        # Convert to appropriate type
                        if pd.isna(value):
                            item[col_name] = None
                        elif col_name in InventoryExcelParser.PRICE_COLUMNS:
                            # Convert to float for price fields
                            try:
                                item[col_name] = float(value)
                                has_data = True
                            except (ValueError, TypeError):
                                logger.warning(f"Row {excel_row_number}, Column {col_name}: Could not convert '{value}' to float")
                                item[col_name] = None
                        else:
                            # String fields
                            item[col_name] = str(value).strip() if value else None
                            if item[col_name]:
                                has_data = True

                    # Only add rows that have at least some data
                    if has_data:
                        item['row_number'] = excel_row_number
                        item['original_filename'] = filename
                        item['upload_batch_id'] = batch_id
                        extracted_data.append(item)
                    else:
                        skipped_rows += 1

                except Exception as e:
                    logger.warning(f"Error processing row {excel_row_number}: {str(e)}")
                    skipped_rows += 1
                    continue

            logger.info(f"Successfully extracted {len(extracted_data)} rows, skipped {skipped_rows} empty rows")

            return {
                'success': True,
                'total_rows': len(df),
                'imported_rows': len(extracted_data),
                'skipped_rows': skipped_rows,
                'data': extracted_data,
                'batch_id': batch_id
            }

        except Exception as e:
            logger.error(f"Error parsing Excel file: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to parse Excel file: {str(e)}",
                'total_rows': 0,
                'data': []
            }

    @staticmethod
    def validate_file_extension(filename: str) -> bool:
        """Validate that the file is an Excel file."""
        valid_extensions = ['.xlsx', '.xls']
        return any(filename.lower().endswith(ext) for ext in valid_extensions)


def parse_inventory_excel(file_path: str, filename: str) -> Dict[str, Any]:
    """
    Convenience function to parse inventory Excel file.

    Args:
        file_path: Path to the Excel file
        filename: Original filename

    Returns:
        Parsing results dictionary
    """
    return InventoryExcelParser.parse_excel_file(file_path, filename)
