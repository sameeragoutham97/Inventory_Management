"""
Export service to generate purchase order Excel files by matching invoices with inventory.
"""

import os
import zipfile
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

    # Build lookup dictionaries for matching by different fields (case-insensitive)
    # SupplierSKU lookup
    inventory_lookup_by_supplier_sku = {
        item.SupplierSKU.upper(): item
        for item in inventory_items
        if item.SupplierSKU
    }

    # ManufacturerSKU lookup
    inventory_lookup_by_manufacturer_sku = {
        item.ManufacturerSKU.upper(): item
        for item in inventory_items
        if item.ManufacturerSKU
    }

    # ProductId lookup
    inventory_lookup_by_product_id = {
        item.ProductId.upper(): item
        for item in inventory_items
        if item.ProductId
    }

    logger.info(f"Built inventory lookups: {len(inventory_lookup_by_supplier_sku)} SupplierSKU, {len(inventory_lookup_by_manufacturer_sku)} ManufacturerSKU, {len(inventory_lookup_by_product_id)} ProductId")

    # Debug: Log sample inventory values
    sample_supplier_skus = list(inventory_lookup_by_supplier_sku.keys())[:5]
    sample_manufacturer_skus = list(inventory_lookup_by_manufacturer_sku.keys())[:5]
    sample_product_ids = list(inventory_lookup_by_product_id.keys())[:5]
    logger.info(f"Sample SupplierSKUs: {sample_supplier_skus}")
    logger.info(f"Sample ManufacturerSKUs: {sample_manufacturer_skus}")
    logger.info(f"Sample ProductIds: {sample_product_ids}")

    # Match invoice items with inventory
    matched_items = []
    unmatched_items = []

    # Debug: Log first few invoice items
    first_invoice_items = []
    for inv in invoices[:1]:
        for item in inv.items[:3]:
            first_invoice_items.append({'article': item.article, 'sku': item.sku_code})
    logger.info(f"Sample invoice items to match: {first_invoice_items}")

    for invoice in invoices:
        for invoice_item in invoice.items:
            article = invoice_item.article  # Supplier's item code (e.g., "STRT0043")
            sku = invoice_item.sku_code     # Barcode/EAN (e.g., "5702017814643")

            inventory_item = None
            match_method = None

            # Normalize for case-insensitive matching
            article_upper = article.upper() if article else None
            sku_upper = sku.upper() if sku else None

            # Try matching by article against multiple fields
            if article_upper:
                # 1. article -> ManufacturerSKU (most likely match for item codes)
                inventory_item = inventory_lookup_by_manufacturer_sku.get(article_upper)
                if inventory_item:
                    match_method = 'article->ManufacturerSKU'

                # 2. article -> SupplierSKU
                if not inventory_item:
                    inventory_item = inventory_lookup_by_supplier_sku.get(article_upper)
                    if inventory_item:
                        match_method = 'article->SupplierSKU'

                # 3. article -> ProductId
                if not inventory_item:
                    inventory_item = inventory_lookup_by_product_id.get(article_upper)
                    if inventory_item:
                        match_method = 'article->ProductId'

            # Try matching by sku_code (barcode) against multiple fields
            if not inventory_item and sku_upper:
                # 4. sku -> SupplierSKU (barcodes often stored here)
                inventory_item = inventory_lookup_by_supplier_sku.get(sku_upper)
                if inventory_item:
                    match_method = 'sku->SupplierSKU'

                # 5. sku -> ManufacturerSKU
                if not inventory_item:
                    inventory_item = inventory_lookup_by_manufacturer_sku.get(sku_upper)
                    if inventory_item:
                        match_method = 'sku->ManufacturerSKU'

                # 6. sku -> ProductId
                if not inventory_item:
                    inventory_item = inventory_lookup_by_product_id.get(sku_upper)
                    if inventory_item:
                        match_method = 'sku->ProductId'

            if inventory_item:
                matched_items.append({
                    'invoice_id': invoice.id,
                    'invoice_item': invoice_item,
                    'inventory_item': inventory_item,
                    'quantity': invoice_item.quantity,
                    'match_method': match_method
                })
            else:
                unmatched_items.append({
                    'invoice_id': invoice.id,
                    'article': article,
                    'sku': sku,
                    'description': invoice_item.description,
                    'reason': f'No match found in {supplier_code} inventory (tried article: {article}, sku: {sku})'
                })

    logger.info(f"Matched {len(matched_items)} items, {len(unmatched_items)} unmatched")

    return {
        'success': True,
        'matched_items': matched_items,
        'unmatched_items': unmatched_items,
        'total_invoices': len(invoices),
        'supplier_code': supplier_code
    }


def _generate_unmatched_excel(
    unmatched_items: List[Dict[str, Any]],
    supplier_code: str,
    invoice_ids: List[int],
    db: Session,
    user_id: int,
    outlet_name: str = "Toyworld Whangarei"
) -> str:
    """
    Generate an Excel file for unmatched invoice items using the same template
    format as the matched Excel file.

    Args:
        unmatched_items: List of unmatched item dicts from matching
        supplier_code: Supplier code
        invoice_ids: List of invoice IDs (used to look up full invoice item data)
        db: Database session
        user_id: User ID
        outlet_name: Outlet name for the purchase order

    Returns:
        Path to the generated Excel file
    """
    # Load the same template as matched
    wb = openpyxl.load_workbook(TEMPLATE_PATH)

    # Get sheets
    product_master_sheet = wb['Product Master']

    # Rename second sheet to supplier code (or create if doesn't exist)
    if len(wb.sheetnames) > 1:
        supplier_sheet = wb[wb.sheetnames[1]]
        supplier_sheet.title = supplier_code
    else:
        supplier_sheet = wb.create_sheet(supplier_code)

    # Update outlet and supplier in supplier sheet
    supplier_sheet['B3'] = outlet_name
    supplier_sheet['B4'] = supplier_code

    # Build a lookup of invoice items by (article, sku) for price/quantity data
    invoices = db.query(Invoice).filter(
        Invoice.id.in_(invoice_ids),
        Invoice.user_id == user_id
    ).all()

    invoice_item_lookup = {}
    for invoice in invoices:
        for item in invoice.items:
            key = (item.article, item.sku_code)
            invoice_item_lookup[key] = item

    # Write data to Product Master sheet (starting from row 11)
    master_row = 11
    written_skus = set()

    for unmatched in unmatched_items:
        article = unmatched.get('article', '')
        sku = unmatched.get('sku', '')
        description = unmatched.get('description', '')
        supplier_sku = sku if sku else article

        # Avoid duplicates in Product Master
        if supplier_sku in written_skus:
            continue

        inv_item = invoice_item_lookup.get((article, sku))
        unit_price = inv_item.unit_price_nzd if inv_item else None

        product_master_sheet[f'A{master_row}'] = None  # ProductId: empty (new product)
        product_master_sheet[f'B{master_row}'] = article  # ManufacturerSKU
        product_master_sheet[f'C{master_row}'] = supplier_sku  # SupplierSKU
        product_master_sheet[f'D{master_row}'] = description  # ShortDescription
        # Columns E-J: Size, Colour, Season, Custom1, Custom2, Custom3
        product_master_sheet[f'K{master_row}'] = None  # SupplierBuy
        product_master_sheet[f'L{master_row}'] = unit_price if unit_price else 0  # BuyPriceEx
        product_master_sheet[f'M{master_row}'] = None  # DirectCosts
        product_master_sheet[f'N{master_row}'] = None  # RRP
        product_master_sheet[f'O{master_row}'] = 0  # POSPriceMarkupTarget
        product_master_sheet[f'P{master_row}'] = 0  # POSPrice
        # Column Q-S: WebPrice, DiscountPrice, DiscountEnd
        product_master_sheet[f'T{master_row}'] = 'Product'  # ProductType
        # Columns U-AB: WebstoreMenuID, LongDescription, WarrantyDetails, LeadTime, CartonQty, CoreProduct, Manufacturer, Brand
        product_master_sheet[f'AC{master_row}'] = supplier_code  # SupplierCode
        # Columns AD-AN: Length, Depth, Breadth, ShippingCubic, Weight, Freight, RequiresAssembly, Disabled, ExportToWebService, Attribute:Secondary Brand, Channel:Store1
        product_master_sheet[f'AO{master_row}'] = supplier_sku  # SupplierSKU2

        written_skus.add(supplier_sku)
        master_row += 1

    # Write data to Supplier sheet (starting from row 11)
    supplier_row = 11

    for unmatched in unmatched_items:
        article = unmatched.get('article', '')
        sku = unmatched.get('sku', '')
        description = unmatched.get('description', '')
        supplier_sku = sku if sku else article

        inv_item = invoice_item_lookup.get((article, sku))
        quantity = inv_item.quantity if inv_item else 0
        unit_price = inv_item.unit_price_nzd if inv_item else 0

        supplier_sheet[f'A{supplier_row}'] = None  # ProductId
        supplier_sheet[f'B{supplier_row}'] = article  # ManufacturerSKU
        supplier_sheet[f'C{supplier_row}'] = supplier_sku  # SupplierSKU
        supplier_sheet[f'D{supplier_row}'] = description  # ShortDescription
        supplier_sheet[f'E{supplier_row}'] = supplier_sku  # SupplierSKU2
        supplier_sheet[f'F{supplier_row}'] = quantity  # Qty from invoice
        supplier_sheet[f'G{supplier_row}'] = unit_price  # SupplierBuy

        supplier_row += 1

    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(
        delete=False,
        suffix='.xlsx',
        prefix=f'{supplier_code}_unmatched_'
    )
    wb.save(temp_file.name)
    temp_file.close()

    return temp_file.name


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

        # Save matched Excel to temporary file
        matched_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix='.xlsx',
            prefix=f'{supplier_code}_matched_'
        )
        wb.save(matched_file.name)
        matched_file.close()

        logger.info(f"Matched export file created: {matched_file.name}")

        # Generate unmatched Excel in inventory-upload format
        unmatched_items = match_result['unmatched_items']
        unmatched_file_path = None

        if unmatched_items:
            unmatched_file_path = _generate_unmatched_excel(
                unmatched_items, supplier_code, invoice_ids, db, user_id, outlet_name
            )
            logger.info(f"Unmatched export file created: {unmatched_file_path}")

        # Bundle into ZIP
        zip_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix='.zip',
            prefix=f'PO_{supplier_code}_'
        )
        zip_file.close()

        with zipfile.ZipFile(zip_file.name, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(matched_file.name, f'{supplier_code}_matched.xlsx')
            if unmatched_file_path:
                zf.write(unmatched_file_path, f'{supplier_code}_unmatched.xlsx')

        # Clean up individual Excel files
        os.unlink(matched_file.name)
        if unmatched_file_path:
            os.unlink(unmatched_file_path)

        logger.info(f"ZIP export file created: {zip_file.name}")

        return {
            'success': True,
            'file_path': zip_file.name,
            'matched_count': len(matched_items),
            'unique_products': len(written_skus),
            'unmatched_count': len(unmatched_items),
            'unmatched_items': unmatched_items,
            'supplier_code': supplier_code
        }

    except Exception as e:
        logger.error(f"Error generating export Excel: {str(e)}")
        return {
            'success': False,
            'error': f'Failed to generate Excel file: {str(e)}'
        }
