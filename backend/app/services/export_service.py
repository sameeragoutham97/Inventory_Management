"""
Export service to generate purchase order Excel files by matching invoices with inventory.
"""

import math
import os
import re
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
TEMPLATE_PATH = "/app/templates/MassUploadPurchaseOrder.xlsx"


def _sanitize_sheet_name(name: str) -> str:
    """Create a valid Excel sheet name (max 31 chars, no special chars)."""
    name = re.sub(r'[\/\\?\*\[\]:]', '-', str(name))
    return name[:31].strip()


def _unmerge_all(ws) -> None:
    """Remove all merged cell ranges from a worksheet so every cell is writable."""
    for merge_range in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(merge_range))


def _pos_price(buy_price) -> float:
    """
    Calculate POS price: buy_price × 2.5, then round UP to the nearest $5
    that is greater than or equal to the raw markup.

    Examples:
        $10.00 × 2.5 = $25.00  → $25.00
        $10.50 × 2.5 = $26.25  → $30.00
        $9.00  × 2.5 = $22.50  → $25.00
        $11.00 × 2.5 = $27.50  → $30.00
    """
    if not buy_price or buy_price <= 0:
        return 0.0
    raw = buy_price * 2.5
    return float(math.ceil(raw / 5) * 5)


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
    Generate an Excel file for unmatched invoice items using the new multi-invoice template.
    Creates one sheet per invoice named by invoice number.

    Args:
        unmatched_items: List of unmatched item dicts from matching (each has invoice_id)
        supplier_code: Supplier code
        invoice_ids: List of invoice IDs
        db: Database session
        user_id: User ID
        outlet_name: Outlet name for the purchase order

    Returns:
        Path to the generated Excel file
    """
    wb = openpyxl.load_workbook(TEMPLATE_PATH)
    product_master_sheet = wb['Product Master']
    # Merged ranges (e.g. D1:J6) span into the data area — unmerge so cells are writable
    _unmerge_all(product_master_sheet)

    # The template has example invoice sheets — remember their names to delete after copying
    original_invoice_sheet_names = wb.sheetnames[1:]
    invoice_template_sheet = wb[wb.sheetnames[1]]

    # Get invoices
    invoices = db.query(Invoice).filter(
        Invoice.id.in_(invoice_ids),
        Invoice.user_id == user_id
    ).all()
    invoice_map = {inv.id: inv for inv in invoices}

    # Build lookup of invoice items by (article, sku_code) for quantity/price data.
    # Normalise None → '' so the key always matches the same normalisation used at lookup time.
    invoice_item_lookup = {}
    for invoice in invoices:
        for item in invoice.items:
            key = (item.article or '', item.sku_code or '')
            invoice_item_lookup[key] = item

    # Group unmatched items by invoice_id
    unmatched_by_invoice: Dict[int, list] = {}
    for unmatched in unmatched_items:
        inv_id = unmatched.get('invoice_id')
        if inv_id not in unmatched_by_invoice:
            unmatched_by_invoice[inv_id] = []
        unmatched_by_invoice[inv_id].append(unmatched)

    # Create one sheet per invoice that has unmatched items
    created_sheets: Dict[int, tuple] = {}
    for inv_id in invoice_ids:
        if inv_id not in unmatched_by_invoice:
            continue
        invoice = invoice_map.get(inv_id)
        if not invoice:
            continue
        invoice_no = invoice.tax_invoice_no or str(invoice.id)
        sheet_name = _sanitize_sheet_name(invoice_no)
        ws = wb.copy_worksheet(invoice_template_sheet)
        _unmerge_all(ws)  # unmerge copied sheet (e.g. E1:K6) so header/data cells are writable
        ws.title = sheet_name
        created_sheets[inv_id] = (ws, invoice_no)

    # Delete the original example invoice sheets from the template
    for name in original_invoice_sheet_names:
        if name in wb.sheetnames:
            del wb[name]

    # Write data to Product Master sheet (row 10 = column headers, data from row 11)
    master_row = 11
    written_skus = set()

    for unmatched in unmatched_items:
        article = unmatched.get('article', '') or ''
        sku = unmatched.get('sku', '') or ''       # barcode / EAN from invoice
        description = unmatched.get('description', '')

        # SupplierSKU = supplier's article code (primary key for the system)
        # Fall back to barcode only when there is no article code at all
        supplier_sku = article if article else sku
        # SupplierSKU2 = barcode / EAN as secondary reference
        supplier_sku2 = sku if sku else article

        if supplier_sku in written_skus:
            continue

        inv_item = invoice_item_lookup.get((article, sku))
        unit_price = inv_item.unit_price_nzd if inv_item else None

        buy_price = unit_price if unit_price else 0
        pos_price = _pos_price(buy_price)

        product_master_sheet[f'A{master_row}'] = sku or article or None  # ProductId: barcode then article from invoice
        product_master_sheet[f'B{master_row}'] = article  # ManufacturerSKU
        product_master_sheet[f'C{master_row}'] = supplier_sku  # SupplierSKU (article code)
        product_master_sheet[f'D{master_row}'] = description  # ShortDescription
        # Columns E-J: Size, Colour, Season, Custom1, Custom2, Custom3
        product_master_sheet[f'K{master_row}'] = None  # SupplierBuy
        product_master_sheet[f'L{master_row}'] = buy_price   # BuyPriceEx (from invoice)
        product_master_sheet[f'M{master_row}'] = None  # DirectCosts
        product_master_sheet[f'N{master_row}'] = None  # RRP
        product_master_sheet[f'O{master_row}'] = pos_price   # POSPriceMarkupTarget (buy × 2.5, ↑ nearest $5)
        product_master_sheet[f'P{master_row}'] = pos_price   # POSPrice (same)
        # Column Q-S: WebPrice, DiscountPrice, DiscountEnd
        product_master_sheet[f'T{master_row}'] = 'Product'  # ProductType
        # Columns U-AB: WebstoreMenuID, LongDescription, WarrantyDetails, LeadTime, CartonQty, CoreProduct, Manufacturer, Brand
        product_master_sheet[f'AC{master_row}'] = supplier_code  # SupplierCode
        # Columns AD-AN: Length, Depth, Breadth, ShippingCubic, Weight, Freight, RequiresAssembly, Disabled, ExportToWebService, Attribute:Secondary Brand, Channel:Store1
        product_master_sheet[f'AO{master_row}'] = supplier_sku2  # SupplierSKU2 (barcode/EAN)

        written_skus.add(supplier_sku)
        master_row += 1

    # Write each invoice sheet (B3=outlet, B4=supplier, B5=invoice_no, data from row 11)
    for inv_id, (ws, invoice_no) in created_sheets.items():
        ws['B3'] = outlet_name
        ws['B4'] = supplier_code
        ws['B5'] = invoice_no

        row = 11
        for unmatched in unmatched_by_invoice.get(inv_id, []):
            article = unmatched.get('article', '') or ''
            sku = unmatched.get('sku', '') or ''   # barcode / EAN
            description = unmatched.get('description', '')

            # Same split as Product Master: article → SupplierSKU, barcode → SupplierSKU2
            supplier_sku = article if article else sku
            supplier_sku2 = sku if sku else article

            inv_item = invoice_item_lookup.get((article, sku))
            quantity = inv_item.quantity if inv_item else 0
            unit_price = inv_item.unit_price_nzd if inv_item else 0

            ws[f'A{row}'] = sku or article or None  # ProductId: barcode then article from invoice
            ws[f'B{row}'] = article       # ManufacturerSKU
            ws[f'C{row}'] = supplier_sku  # SupplierSKU  (article code)
            ws[f'D{row}'] = description   # ShortDescription
            ws[f'E{row}'] = supplier_sku2 # SupplierSKU2 (barcode/EAN)
            ws[f'F{row}'] = quantity      # Qty from invoice
            ws[f'G{row}'] = unit_price    # SupplierBuy

            row += 1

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
    Creates one sheet per invoice named by invoice number, plus a shared Product Master.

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
        # Get invoices so we can look up invoice numbers
        invoices = db.query(Invoice).filter(
            Invoice.id.in_(invoice_ids),
            Invoice.user_id == user_id
        ).all()
        invoice_map = {inv.id: inv for inv in invoices}

        # Group matched items by invoice_id
        items_by_invoice: Dict[int, list] = {}
        for item in matched_items:
            inv_id = item['invoice_id']
            if inv_id not in items_by_invoice:
                items_by_invoice[inv_id] = []
            items_by_invoice[inv_id].append(item)

        # Load template
        wb = openpyxl.load_workbook(TEMPLATE_PATH)
        product_master_sheet = wb['Product Master']
        # Merged ranges (e.g. D1:J6) span into the data area — unmerge so cells are writable
        _unmerge_all(product_master_sheet)

        # The template has example invoice sheets — remember their names to delete after copying
        original_invoice_sheet_names = wb.sheetnames[1:]
        invoice_template_sheet = wb[wb.sheetnames[1]]

        # Create one sheet per invoice that has matched items (preserving selection order)
        created_sheets: Dict[int, tuple] = {}
        for inv_id in invoice_ids:
            if inv_id not in items_by_invoice:
                continue  # skip invoices with no matched items
            invoice = invoice_map.get(inv_id)
            if not invoice:
                continue
            invoice_no = invoice.tax_invoice_no or str(inv_id)
            sheet_name = _sanitize_sheet_name(invoice_no)
            ws = wb.copy_worksheet(invoice_template_sheet)
            _unmerge_all(ws)  # unmerge copied sheet (e.g. E1:K6) so header/data cells are writable
            ws.title = sheet_name
            created_sheets[inv_id] = (ws, invoice_no)

        # Delete the original example invoice sheets from the template
        for name in original_invoice_sheet_names:
            if name in wb.sheetnames:
                del wb[name]

        # Write data to Product Master sheet (row 10 = column headers, data from row 11)
        master_row = 11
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
                product_master_sheet[f'AO{master_row}'] = inv.SupplierSKU  # SupplierSKU2

                written_skus.add(inv.SupplierSKU)
                master_row += 1

        # Write each invoice sheet (B3=outlet, B4=supplier, B5=invoice_no, data from row 11)
        for inv_id, (ws, invoice_no) in created_sheets.items():
            ws['B3'] = outlet_name
            ws['B4'] = supplier_code
            ws['B5'] = invoice_no

            row = 11
            for item in items_by_invoice.get(inv_id, []):
                inv = item['inventory_item']
                quantity = item['quantity']

                ws[f'A{row}'] = inv.ProductId
                ws[f'B{row}'] = inv.ManufacturerSKU
                ws[f'C{row}'] = inv.SupplierSKU
                ws[f'D{row}'] = inv.ShortDescription
                ws[f'E{row}'] = inv.SupplierSKU  # SupplierSKU2
                ws[f'F{row}'] = quantity  # From invoice
                ws[f'G{row}'] = inv.BuyPriceEx  # SupplierBuy

                row += 1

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
