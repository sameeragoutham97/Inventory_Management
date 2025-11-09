"""
Export service to generate purchase order Excel files by matching invoices with inventory.
"""

import os
from typing import List, Dict, Any
from sqlalchemy.orm import Session
import openpyxl
from openpyxl.utils import get_column_letter
import tempfile
import logging

from ..models.invoice import Invoice, InvoiceItem
from ..models.inventory import Inventory

logger = logging.getLogger(__name__)

# Template file path
TEMPLATE_PATH = "/app/templates/template_excel.xlsx"


def get_unique_supplier_codes(db: Session, user_id: int) -> List[str]:
    """
    Get unique supplier codes from user's inventory (excluding None/empty values).

    Args:
        db: Database session
        user_id: User ID

    Returns:
        List of unique supplier codes (sorted)
    """
    supplier_codes = db.query(Inventory.SupplierCode).filter(
        Inventory.user_id == user_id,
        Inventory.SupplierCode.isnot(None),
        Inventory.SupplierCode != ""
    ).distinct().all()

    # Extract strings from tuples and sort
    codes = sorted([code[0] for code in supplier_codes])
    logger.info(f"Found {len(codes)} unique supplier codes for user {user_id}")
    return codes


def match_invoice_items_with_inventory(
    db: Session,
    user_id: int,
    invoice_ids: List[int],
    supplier_code: str
) -> Dict[str, Any]:
    """
    Match invoice items with inventory by SupplierSKU.

    Args:
        db: Database session
        user_id: User ID
        invoice_ids: List of invoice IDs to export
        supplier_code: Supplier code to filter inventory

    Returns:
        Dictionary with matched items and statistics
    """
    logger.info(f"Matching invoices {invoice_ids} with supplier {supplier_code}")

    # Get all invoices with their items
    invoices = db.query(Invoice).filter(
        Invoice.id.in_(invoice_ids),
        Invoice.user_id == user_id
    ).all()

    if not invoices:
        return {
            'success': False,
            'error': 'No invoices found with given IDs'
        }

    # Get all inventory for this supplier
    inventory_items = db.query(Inventory).filter(
        Inventory.user_id == user_id,
        Inventory.SupplierCode == supplier_code
    ).all()

    if not inventory_items:
        return {
            'success': False,
            'error': f'No inventory found for supplier code: {supplier_code}'
        }

    # Build lookup dictionary: SupplierSKU -> Inventory item
    inventory_lookup = {
        item.SupplierSKU: item
        for item in inventory_items
        if item.SupplierSKU
    }

    logger.info(f"Built inventory lookup with {len(inventory_lookup)} items")

    # Match invoice items with inventory
    matched_items = []
    unmatched_items = []

    for invoice in invoices:
        for invoice_item in invoice.items:
            sku = invoice_item.sku_code

            if not sku:
                unmatched_items.append({
                    'invoice_id': invoice.id,
                    'article': invoice_item.article,
                    'description': invoice_item.description,
                    'reason': 'No SKU code in invoice item'
                })
                continue

            # Try to find matching inventory item
            inventory_item = inventory_lookup.get(sku)

            if inventory_item:
                matched_items.append({
                    'invoice_id': invoice.id,
                    'invoice_item': invoice_item,
                    'inventory_item': inventory_item,
                    'quantity': invoice_item.quantity
                })
            else:
                unmatched_items.append({
                    'invoice_id': invoice.id,
                    'sku': sku,
                    'article': invoice_item.article,
                    'description': invoice_item.description,
                    'reason': f'SKU not found in {supplier_code} inventory'
                })

    logger.info(f"Matched {len(matched_items)} items, {len(unmatched_items)} unmatched")

    return {
        'success': True,
        'matched_items': matched_items,
        'unmatched_items': unmatched_items,
        'total_invoices': len(invoices),
        'supplier_code': supplier_code
    }


def generate_export_excel(
    db: Session,
    user_id: int,
    invoice_ids: List[int],
    supplier_code: str,
    outlet_name: str = "Toyworld Whangarei"
) -> Dict[str, Any]:
    """
    Generate Excel file from template with matched invoice and inventory data.

    Args:
        db: Database session
        user_id: User ID
        invoice_ids: List of invoice IDs to export
        supplier_code: Supplier code
        outlet_name: Outlet name for the purchase order

    Returns:
        Dictionary with file path and statistics
    """
    logger.info(f"Generating export Excel for supplier {supplier_code}")

    # Match invoice items with inventory
    match_result = match_invoice_items_with_inventory(
        db, user_id, invoice_ids, supplier_code
    )

    if not match_result['success']:
        return match_result

    matched_items = match_result['matched_items']

    if not matched_items:
        return {
            'success': False,
            'error': 'No matching items found between invoices and inventory',
            'unmatched_items': match_result['unmatched_items']
        }

    try:
        # Load template
        wb = openpyxl.load_workbook(TEMPLATE_PATH)

        # Get sheets
        product_master_sheet = wb['Product Master']

        # Rename second sheet to supplier code (or create if doesn't exist)
        if len(wb.sheetnames) > 1:
            supplier_sheet = wb[wb.sheetnames[1]]
            supplier_sheet.title = supplier_code
        else:
            # If template doesn't have second sheet, create it
            supplier_sheet = wb.create_sheet(supplier_code)

        # Update outlet and supplier in supplier sheet
        supplier_sheet['B3'] = outlet_name
        supplier_sheet['B4'] = supplier_code

        # Write data to Product Master sheet (starting from row 11)
        master_row = 11

        # Track unique items for Product Master (avoid duplicates)
        written_skus = set()

        for item in matched_items:
            inv = item['inventory_item']

            # Only write each SKU once to Product Master
            if inv.SupplierSKU not in written_skus:
                product_master_sheet[f'A{master_row}'] = inv.ProductId
                product_master_sheet[f'B{master_row}'] = inv.ManufacturerSKU
                product_master_sheet[f'C{master_row}'] = inv.SupplierSKU
                product_master_sheet[f'D{master_row}'] = inv.ShortDescription
                # Columns E-J: Size, Colour, Season, Custom1, Custom2, Custom3 (not in our inventory)
                product_master_sheet[f'K{master_row}'] = None  # SupplierBuy
                product_master_sheet[f'L{master_row}'] = inv.BuyPriceEx
                product_master_sheet[f'M{master_row}'] = None  # DirectCosts
                product_master_sheet[f'N{master_row}'] = None  # RRP
                product_master_sheet[f'O{master_row}'] = inv.POSPrice  # POSPriceMarkupTarget
                product_master_sheet[f'P{master_row}'] = inv.POSPrice  # POSPrice
                # Column Q-S: WebPrice, DiscountPrice, DiscountEnd
                product_master_sheet[f'T{master_row}'] = inv.ProductType  # ProductType
                # Columns U-AB: WebstoreMenuID, LongDescription, WarrantyDetails, LeadTime, CartonQty, CoreProduct, Manufacturer, Brand
                product_master_sheet[f'AC{master_row}'] = inv.SupplierCode  # SupplierCode
                # Columns AD-AN: Length, Depth, Breadth, ShippingCubic, Weight, Freight, RequiresAssembly, Disabled, ExportToWebService, Attribute:Secondary Brand, Channel:Store1
                product_master_sheet[f'AO{master_row}'] = inv.SupplierSKU  # SupplierSKU2 (copy of SupplierSKU)

                written_skus.add(inv.SupplierSKU)
                master_row += 1

        # Write data to Supplier sheet (starting from row 11)
        supplier_row = 11

        for item in matched_items:
            inv = item['inventory_item']
            quantity = item['quantity']

            # Supplier sheet columns: ProductId, ManufacturerSKU, SupplierSKU, ShortDescription, SupplierSKU2, Qty, SupplierBuy
            supplier_sheet[f'A{supplier_row}'] = inv.ProductId
            supplier_sheet[f'B{supplier_row}'] = inv.ManufacturerSKU
            supplier_sheet[f'C{supplier_row}'] = inv.SupplierSKU
            supplier_sheet[f'D{supplier_row}'] = inv.ShortDescription
            supplier_sheet[f'E{supplier_row}'] = inv.SupplierSKU  # SupplierSKU2 (copy of SupplierSKU)
            supplier_sheet[f'F{supplier_row}'] = quantity  # From invoice
            supplier_sheet[f'G{supplier_row}'] = inv.BuyPriceEx  # SupplierBuy

            supplier_row += 1

        # Save to temporary file
        temp_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix='.xlsx',
            prefix=f'PO_{supplier_code}_'
        )

        wb.save(temp_file.name)
        temp_file.close()

        logger.info(f"Export file created: {temp_file.name}")

        return {
            'success': True,
            'file_path': temp_file.name,
            'matched_count': len(matched_items),
            'unique_products': len(written_skus),
            'unmatched_count': len(match_result['unmatched_items']),
            'unmatched_items': match_result['unmatched_items'],
            'supplier_code': supplier_code
        }

    except Exception as e:
        logger.error(f"Error generating export Excel: {str(e)}")
        return {
            'success': False,
            'error': f'Failed to generate Excel file: {str(e)}'
        }
