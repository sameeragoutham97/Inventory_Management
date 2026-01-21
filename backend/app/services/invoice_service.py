import json
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from ..models.invoice import Invoice, InvoiceItem

logger = logging.getLogger(__name__)


def save_invoice_to_db(db: Session, invoice_data: dict, filename: str = None, user_id: int = None) -> Invoice:
    """
    Save extracted invoice data to database.
    Handles both old schema format (invoice.company.name) and new fields format (seller_info.name).

    Args:
        db: Database session
        invoice_data: Extracted invoice data from DocStrange API
        filename: Original PDF filename
        user_id: ID of the user who owns this invoice

    Returns:
        Invoice: Created invoice record
    """
    logger.info(f"Starting invoice save for file: {filename}, user_id: {user_id}")
    logger.debug(f"Raw invoice data keys: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")

    # Detect format and normalize the data
    normalized_data = _normalize_invoice_data(invoice_data)
    logger.info(f"Normalized invoice data - company: {normalized_data.get('company_name')}, items: {len(normalized_data.get('items', []))}")

    # Parse dates
    order_date = _parse_date_flexible(normalized_data.get("order_date"))
    invoice_date = _parse_date_flexible(normalized_data.get("invoice_date"))
    due_date = _parse_date_flexible(normalized_data.get("due_date"))

    # Create invoice record
    invoice = Invoice(
        user_id=user_id,
        company_name=normalized_data.get("company_name"),
        order_reference=normalized_data.get("order_reference"),
        order_no=normalized_data.get("order_no"),
        order_date=order_date,
        invoice_date=invoice_date,
        tax_invoice_no=normalized_data.get("tax_invoice_no"),
        amount_excl_gst=normalized_data.get("amount_excl_gst"),
        gst_rate=normalized_data.get("gst_rate"),
        gst_amount=normalized_data.get("gst_amount"),
        amount_incl_gst=normalized_data.get("amount_incl_gst"),
        due_date=due_date,
        original_filename=filename,
        extracted_data=json.dumps(invoice_data)
    )

    db.add(invoice)
    db.flush()  # Get the invoice ID before adding items

    # Create invoice items
    for item_data in normalized_data.get("items", []):
        item = InvoiceItem(
            invoice_id=invoice.id,
            article=item_data.get("article"),
            sku_code=item_data.get("sku_code"),
            description=item_data.get("description"),
            quantity=item_data.get("quantity"),
            unit_price_nzd=item_data.get("unit_price_nzd"),
            net_amount_nzd=item_data.get("net_amount_nzd")
        )
        db.add(item)

    db.commit()
    db.refresh(invoice)

    logger.info(f"Invoice saved successfully - ID: {invoice.id}, company: {invoice.company_name}, items: {len(invoice.items)}")
    return invoice


def _normalize_invoice_data(invoice_data: dict) -> dict:
    """
    Normalize invoice data from different API formats into a consistent structure.
    Handles both 'fields' output format and 'specified-json' format.
    """
    logger.debug(f"Normalizing invoice data with keys: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")

    # Handle DocStrange 'fields' format (success/content wrapper)
    if "success" in invoice_data and "content" in invoice_data:
        try:
            content = invoice_data["content"]
            if isinstance(content, str):
                # Clean up content - remove HTML comments from multi-page PDFs
                # Example: <!-- Page Break - Batch 2 -->
                import re
                content = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
                content = content.strip()

                # Try to parse the JSON
                # If there are multiple JSON objects (from page breaks), parse the first one
                try:
                    invoice_data = json.loads(content)
                    logger.debug(f"Parsed JSON content, new keys: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")
                except json.JSONDecodeError as e:
                    # If we get "Extra data" error, it means multiple JSON objects
                    # Extract just the first complete JSON object
                    if "Extra data" in str(e):
                        # Use JSONDecoder to parse only the first object
                        decoder = json.JSONDecoder()
                        invoice_data, idx = decoder.raw_decode(content)
                        logger.info(f"Multi-page PDF detected - parsed first JSON object (size: {idx} chars)")
                    else:
                        raise
            else:
                invoice_data = content
        except Exception as e:
            logger.error(f"Error parsing invoice content: {e}")
            logger.error(f"Content preview: {content[:500] if isinstance(content, str) else 'Not a string'}")
            pass

    # Handle double-nested content wrapper: {"content": {"invoice": {...}}}
    if "content" in invoice_data and isinstance(invoice_data["content"], dict):
        logger.debug("Found nested 'content' wrapper, unwrapping...")
        invoice_data = invoice_data["content"]

    # Check if this is the 'fields' format (has seller_info/seller_information, line_items, etc)
    if "seller_info" in invoice_data or "seller_information" in invoice_data or "line_items" in invoice_data:
        logger.debug("Detected 'fields' format")
        return _normalize_fields_format(invoice_data)

    # Otherwise assume it's the old schema format (has invoice.company, etc)
    if "invoice" in invoice_data:
        logger.debug("Detected 'invoice' schema format, extracting invoice object")
        invoice_data = invoice_data["invoice"]
    else:
        logger.warning(f"Unknown invoice format. Keys present: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")

    logger.debug("Using schema format normalization")
    return _normalize_schema_format(invoice_data)


def _normalize_fields_format(data: dict) -> dict:
    """Normalize the 'fields' API output format"""
    # Get nested structures if available
    invoice_details = data.get("invoice_details", {})
    identifiers = data.get("identifiers", {})
    dates = data.get("dates", {})

    # Parse invoice number (format: "579284/01" -> 579284 or from various locations)
    invoice_num = (data.get("invoice_number") or
                   invoice_details.get("tax_invoice_no") or
                   identifiers.get("tax_invoice_no") or "")
    tax_invoice_no = None
    if invoice_num:
        try:
            # Handle both "579284/01" format and plain numbers
            invoice_num_str = str(invoice_num).split("/")[0]
            tax_invoice_no = int(invoice_num_str)
        except:
            pass

    # Parse customer number as order_no (check multiple locations)
    order_no = None
    customer_num = (data.get("customer_number") or
                    invoice_details.get("customer_no") or
                    identifiers.get("customer_no"))
    if customer_num:
        try:
            order_no = int(customer_num)
        except:
            pass

    # Get order reference from multiple possible locations
    order_reference = (data.get("order_number") or
                      invoice_details.get("your_order_reference") or
                      identifiers.get("your_order_reference") or
                      identifiers.get("lego_order_no"))

    # Get dates from dates object, invoice_details, or top level
    invoice_date = (dates.get("invoice_date") or
                   invoice_details.get("invoice_date") or
                   data.get("invoice_date"))
    order_date = (dates.get("order_date") or
                 invoice_details.get("order_date") or
                 data.get("order_date") or
                 invoice_date)

    # Get totals from summary_amounts, summary, or top-level fields
    summary = data.get("summary_amounts") or data.get("summary") or {}

    # Try multiple field name variations for subtotal
    subtotal = None
    for field in ["total_amount_excl_gst", "subtotal"]:
        if summary.get(field):
            subtotal = float(summary.get(field))
            break
    if not subtotal and data.get("subtotal"):
        subtotal = float(data.get("subtotal"))

    # Try multiple field name variations for total
    total = None
    for field in ["total_amount_nzd", "total_amount", "total"]:
        if summary.get(field):
            total = float(summary.get(field))
            break
    if not total and data.get("total_amount"):
        total = float(data.get("total_amount"))

    # Try multiple field name variations for GST
    gst_amount = None
    for field in ["gst_amount", "gst", "tax_amount"]:
        if summary.get(field):
            gst_amount = float(summary.get(field))
            break
    if not gst_amount and data.get("tax_amount"):
        gst_amount = float(data.get("tax_amount"))

    # Get due date from multiple possible locations
    due_date = (dates.get("due_date") or
               invoice_details.get("due_date") or
               data.get("payment_due_date"))
    if not due_date:
        payment_terms = data.get("delivery_and_payment_terms", {})
        due_date = payment_terms.get("payment_due_date")

    # Calculate GST if not present
    if subtotal and total and not gst_amount:
        gst_amount = total - subtotal

    # Handle both seller_info and seller_information
    seller_info = data.get("seller_info") or data.get("seller_information") or {}

    return {
        "company_name": seller_info.get("name"),
        "order_reference": order_reference,
        "order_no": order_no,
        "order_date": order_date,
        "invoice_date": invoice_date,
        "tax_invoice_no": tax_invoice_no,
        "amount_excl_gst": subtotal,
        "gst_rate": 0.15,  # NZ GST rate
        "gst_amount": gst_amount,
        "amount_incl_gst": total,
        "due_date": due_date,
        "items": [
            {
                "article": str(item.get("item")) if item.get("item") else None,
                "sku_code": str(item.get("sku_code")) if item.get("sku_code") else None,
                "description": item.get("description"),
                "quantity": float(item.get("quantity")) if item.get("quantity") else None,
                "unit_price_nzd": float(item.get("unit_price")) if item.get("unit_price") else None,
                "net_amount_nzd": float(item.get("line_total")) if item.get("line_total") else None
            }
            for item in data.get("line_items", [])
        ]
    }


def _normalize_schema_format(data: dict) -> dict:
    """Normalize the old schema format (invoice.company.name, etc)"""
    logger.debug(f"Schema format input keys: {data.keys() if isinstance(data, dict) else 'Not a dict'}")
    logger.debug(f"Company data: {data.get('company')}")
    logger.debug(f"Order details: {data.get('order_details')}")
    logger.debug(f"Items count: {len(data.get('items', []))}")

    result = {
        "company_name": data.get("company", {}).get("name"),
        "order_reference": data.get("order_details", {}).get("order_reference"),
        "order_no": data.get("order_details", {}).get("order_no"),
        "order_date": data.get("order_details", {}).get("order_date"),
        "invoice_date": data.get("order_details", {}).get("invoice_date"),
        "tax_invoice_no": data.get("order_details", {}).get("tax_invoice_no"),
        "amount_excl_gst": data.get("totals", {}).get("amount_excl_gst"),
        "gst_rate": data.get("totals", {}).get("gst_rate"),
        "gst_amount": data.get("totals", {}).get("gst_amount"),
        "amount_incl_gst": data.get("totals", {}).get("amount_incl_gst"),
        "due_date": data.get("payment_terms", {}).get("due_date"),
        "items": [
            {
                "article": item.get("article"),
                "sku_code": item.get("sku_code"),
                "description": item.get("description"),
                "quantity": item.get("quantity"),
                "unit_price_nzd": item.get("unit_price_nzd"),
                "net_amount_nzd": item.get("net_amount_nzd")
            }
            for item in data.get("items", [])
        ]
    }

    logger.info(f"Normalized result - company: {result.get('company_name')}, items: {len(result.get('items', []))}")
    return result


def _parse_date_flexible(date_str):
    """Parse date string in various formats to date object"""
    if not date_str:
        return None

    # List of date formats to try
    formats_to_try = [
        ("%d-%B-%Y", '-'),  # "12-October-2025" (full month name with dash)
        ("%d-%b-%Y", '-'),  # "13-Aug-2025" (abbreviated month with dash)
        ("%d %b %Y", ' '),  # "26 Jun 2025" (abbreviated month with space)
        ("%d %B %Y", ' '),  # "26 June 2025" (full month name with space)
        ("%Y-%m-%d", '-'),  # "2025-08-13" (ISO format)
    ]

    for date_format, separator in formats_to_try:
        if separator in date_str:
            try:
                return datetime.strptime(date_str, date_format).date()
            except (ValueError, AttributeError):
                continue

    return None


def get_invoice_by_id(db: Session, invoice_id: int) -> Invoice:
    """Get invoice by ID with all items loaded"""
    return db.query(Invoice).filter(Invoice.id == invoice_id).first()


def get_all_invoices(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    """Get all invoices for a specific user with pagination"""
    return db.query(Invoice).filter(Invoice.user_id == user_id).offset(skip).limit(limit).all()


def delete_invoice(db: Session, invoice_id: int) -> bool:
    """Delete invoice and its items (cascade)"""
    invoice = get_invoice_by_id(db, invoice_id)
    if invoice:
        db.delete(invoice)
        db.commit()
        return True
    return False