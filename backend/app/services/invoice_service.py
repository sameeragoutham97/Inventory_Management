import json
import logging
import re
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
    Handles multiple formats: unified template, LEGO format, Mattel format, etc.
    """
    logger.debug(f"Normalizing invoice data with keys: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")

    # Handle DocStrange 'fields' format (success/content wrapper)
    if "success" in invoice_data and "content" in invoice_data:
        try:
            content = invoice_data["content"]
            if isinstance(content, str) and content.strip():
                # Clean up content - remove HTML comments and markdown page headers
                content = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
                # Remove markdown page headers like "## Page 1\n\n" that break JSON parsing
                content = re.sub(r'##\s*Page\s*\d+\s*\n*', '', content, flags=re.IGNORECASE)
                content = content.strip()

                # Store original content for fallback totals extraction
                original_content = content

                # Try to parse the JSON
                logger.info(f"Content length: {len(content)}, first 200 chars: {content[:200]}")
                try:
                    # Use raw_decode to check if there's more content after first JSON
                    decoder = json.JSONDecoder()
                    invoice_data, first_end = decoder.raw_decode(content)
                    remaining = content[first_end:].strip()

                    logger.info(f"First JSON parsed, keys: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")
                    logger.info(f"Remaining content after first JSON: {len(remaining)} chars")

                    # If there's more content, we have multi-page
                    if remaining:
                        logger.info("Additional content found - treating as multi-page PDF")
                        all_pages = [invoice_data]
                        idx = 0
                        while idx < len(remaining):
                            while idx < len(remaining) and remaining[idx] in ' \t\n\r':
                                idx += 1
                            if idx >= len(remaining):
                                break
                            try:
                                page_data, end_idx = decoder.raw_decode(remaining[idx:])
                                all_pages.append(page_data)
                                logger.info(f"Parsed additional page, total pages: {len(all_pages)}")
                                idx += end_idx
                            except json.JSONDecodeError:
                                break

                        if len(all_pages) > 1:
                            logger.info(f"Multi-page PDF: {len(all_pages)} pages found")

                            # Merge line items from all pages
                            all_line_items = []
                            for i, page in enumerate(all_pages):
                                page_content = page.get("content", page) if isinstance(page, dict) else page
                                if isinstance(page_content, dict):
                                    items = page_content.get("line_items", [])
                                    all_line_items.extend(items)
                                    logger.info(f"Page {i+1}: {len(items)} line items")

                            # Find totals from last page (search backwards)
                            last_page_totals = None
                            for i, page in enumerate(reversed(all_pages)):
                                page_content = page.get("content", page) if isinstance(page, dict) else page
                                if isinstance(page_content, dict):
                                    totals = page_content.get("totals")
                                    if totals and isinstance(totals, dict):
                                        has_values = any(v is not None and v != 0 for v in totals.values() if not isinstance(v, str))
                                        if has_values:
                                            last_page_totals = totals
                                            logger.info(f"Using totals from page {len(all_pages)-i}: {totals}")
                                            break

                            # Update invoice_data with merged items and last page totals
                            if "content" in invoice_data and isinstance(invoice_data["content"], dict):
                                invoice_data["content"]["line_items"] = all_line_items
                                if last_page_totals:
                                    invoice_data["content"]["totals"] = last_page_totals
                            else:
                                invoice_data["line_items"] = all_line_items
                                if last_page_totals:
                                    invoice_data["totals"] = last_page_totals

                            logger.info(f"Merged {len(all_line_items)} items, totals: {last_page_totals}")
                    else:
                        # Single page - check totals
                        if isinstance(invoice_data, dict):
                            content_obj = invoice_data.get("content", invoice_data)
                            if isinstance(content_obj, dict) and "totals" in content_obj:
                                logger.info(f"Single page totals: {content_obj.get('totals')}")
                except json.JSONDecodeError as e:
                    logger.error(f"JSON decode error: {e}")
                    raise
            elif isinstance(content, dict):
                invoice_data = content
            else:
                logger.warning(f"Empty or invalid content in API response")
        except Exception as e:
            logger.error(f"Error parsing invoice content: {e}")
            pass

    # Handle double-nested content wrapper: {"content": {"invoice": {...}}} or {"content": {"supplier": {...}}}
    if "content" in invoice_data and isinstance(invoice_data["content"], dict):
        logger.debug("Found nested 'content' wrapper, unwrapping...")
        invoice_data = invoice_data["content"]

    # Log available keys for debugging
    logger.info(f"Invoice data keys after unwrapping: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")
    if "invoice" in invoice_data:
        logger.info(f"Invoice object found with keys: {invoice_data['invoice'].keys() if isinstance(invoice_data.get('invoice'), dict) else invoice_data.get('invoice')}")

    # Detect format and normalize
    # Format 1: New unified template (has supplier, invoice_details, line_items)
    if "supplier" in invoice_data or "invoice_details" in invoice_data:
        logger.debug("Detected unified template format")
        return _normalize_unified_format(invoice_data)

    # Format 2: Fields format (has seller_info/seller_information)
    if "seller_info" in invoice_data or "seller_information" in invoice_data:
        logger.debug("Detected 'fields' format")
        return _normalize_fields_format(invoice_data)

    # Format 3: Old LEGO schema format (has invoice.company, etc)
    if "invoice" in invoice_data:
        logger.debug("Detected 'invoice' schema format, extracting invoice object")
        invoice_data = invoice_data["invoice"]
        return _normalize_schema_format(invoice_data)

    # Format 4: Direct line_items format (Mattel-style without nesting)
    if "line_items" in invoice_data:
        logger.debug("Detected direct line_items format")
        return _normalize_unified_format(invoice_data)

    logger.warning(f"Unknown invoice format. Keys present: {invoice_data.keys() if isinstance(invoice_data, dict) else 'Not a dict'}")
    return _normalize_schema_format(invoice_data)


def _normalize_unified_format(data: dict) -> dict:
    """Normalize the unified template format (works for LEGO, Mattel, Holdson, etc.)"""
    logger.debug(f"Unified format input keys: {data.keys()}")

    # Get nested structures - handle both 'invoice' and 'invoice_details' keys
    supplier = data.get("supplier") or {}
    invoice_details = data.get("invoice_details") or data.get("invoice") or {}
    totals = data.get("totals") or {}
    customer = data.get("customer") or {}
    ship_to = data.get("ship_to") or {}

    # Debug logging for invoice details
    logger.info(f"invoice_details keys: {invoice_details.keys() if isinstance(invoice_details, dict) else 'Not a dict'}")
    logger.info(f"invoice_details content: {invoice_details}")

    # Extract company name from multiple possible locations
    company_name = (
        supplier.get("name") or
        data.get("company", {}).get("name") or
        data.get("seller_name") or
        None
    )

    # Extract invoice number from multiple possible locations
    invoice_num = (
        invoice_details.get("invoice_number") or
        invoice_details.get("invoice_no") or  # Sweetpea uses this
        invoice_details.get("tax_invoice_no") or
        data.get("invoice_number") or
        data.get("invoice_no") or  # Sweetpea fallback
        None
    )
    # Keep invoice number as-is (string) - preserve separators like "301424-01" or "579284/01"
    tax_invoice_no = str(invoice_num).strip() if invoice_num else None

    # Extract order number/reference - check multiple fields
    order_reference = (
        invoice_details.get("order_number") or
        invoice_details.get("customer_order_reference") or  # New LEGO template field
        invoice_details.get("customer_po_number") or  # Holdson uses this
        invoice_details.get("purchase_order_number") or  # Voodle uses this
        invoice_details.get("reference") or  # Holdson fallback
        invoice_details.get("order_reference") or
        data.get("order_number") or
        None
    )

    # Extract customer number as order_no
    order_no = None
    customer_num = (
        invoice_details.get("customer_number") or
        customer.get("customer_number") or
        customer.get("customer_code") or  # Modern Brands uses this
        customer.get("store_number") or  # Harvey uses customer.store_number
        ship_to.get("store_number") or  # Holdson uses ship_to.store_number
        data.get("customer_number")
    )
    if customer_num:
        try:
            order_no = int(customer_num) if str(customer_num).isdigit() else None
        except:
            pass

    # Extract dates
    invoice_date = invoice_details.get("invoice_date") or data.get("invoice_date")
    order_date = invoice_details.get("order_date") or data.get("order_date") or invoice_date
    due_date = (
        invoice_details.get("due_date") or
        invoice_details.get("payment_due_date") or  # Croftminster uses this
        data.get("due_date") or
        data.get("payment_due_date")
    )

    # Extract totals - use _first_valid to avoid Python's `or` treating 0 as falsy
    subtotal = _first_valid(
        totals.get("total_amount_excl_gst"),  # Unified/LEGO template field
        totals.get("subtotal"),
        totals.get("subtotal_excluding_gst"),  # Holdson uses this
        totals.get("product_cost"),  # Holdson alternative
        totals.get("amount_excl_gst"),
    )
    gst_amount = totals.get("gst_amount")
    total = _first_valid(
        totals.get("total_amount_incl_gst"),  # Unified/LEGO template field
        totals.get("total"),
        totals.get("invoice_total"),  # Holdson uses this
        totals.get("total_amount_payable"),
        totals.get("amount_incl_gst"),
        totals.get("outstanding_amount"),  # Holdson fallback
    )

    # Get GST rate - handle percentage (15) vs decimal (0.15)
    gst_rate = _safe_float(_first_valid(totals.get("gst_rate"), totals.get("gst_percentage")))
    if gst_rate is not None and gst_rate > 1:
        gst_rate = gst_rate / 100  # Convert 15 to 0.15
    elif gst_rate is None:
        gst_rate = 0.15  # Default NZ GST rate

    logger.info(f"API extracted totals - subtotal: {subtotal}, gst: {gst_amount}, total: {total}")

    # Fill in missing values from available data (never overwrite what the API provided)
    if subtotal is not None and total is not None and gst_amount is None:
        try:
            gst_amount = round(float(total) - float(subtotal), 2)
            logger.info(f"Calculated GST from total - subtotal: {gst_amount}")
        except (ValueError, TypeError):
            pass
    elif subtotal is not None and gst_amount is not None and total is None:
        try:
            total = round(float(subtotal) + float(gst_amount), 2)
            logger.info(f"Calculated total from subtotal + GST: {total}")
        except (ValueError, TypeError):
            pass
    elif total is not None and gst_amount is not None and subtotal is None:
        try:
            subtotal = round(float(total) - float(gst_amount), 2)
            logger.info(f"Calculated subtotal from total - GST: {subtotal}")
        except (ValueError, TypeError):
            pass

    # Normalize line items - handle all field name variations
    line_items = data.get("line_items", [])
    normalized_items = []

    # Log the first item's keys to help debug field mapping issues
    if line_items and len(line_items) > 0:
        first_item = line_items[0]
        logger.info(f"First line item keys: {first_item.keys() if isinstance(first_item, dict) else 'Not a dict'}")
        logger.debug(f"First line item content: {first_item}")

    for item in line_items:
        # Get product_code value to determine if it's a barcode or item code
        product_code_val = item.get("product_code")
        product_code_is_barcode = False
        if product_code_val:
            # Check if product_code looks like a barcode (12-13 digits = EAN/UPC)
            product_code_str = str(product_code_val)
            product_code_is_barcode = product_code_str.isdigit() and len(product_code_str) >= 12

        # Get article/item code from multiple possible fields
        article = (
            item.get("article_number") or  # Unified/LEGO template field
            item.get("item_code") or
            item.get("supplier_item_code") or  # Unified template alternative
            item.get("supplier_code") or  # Croftminster uses this
            item.get("article")
        )
        if not article and product_code_val and not product_code_is_barcode:
            # Use product_code as article only if it's not a barcode (Holdson format)
            article = product_code_val

        # Get SKU/barcode - only accept actual barcode values (12-14 digit EAN/UPC)
        sku_code = (
            item.get("ean_barcode") or
            item.get("barcode") or
            item.get("ean") or
            item.get("ean_code") or
            item.get("upc") or
            item.get("upc_code") or
            item.get("gtin") or
            item.get("your_art_no") or
            item.get("your_article_no") or
            item.get("customer_sku") or
            item.get("customer_article_no")
        )
        # Also check sku_code from API, but only if it looks like a barcode (not an article code)
        if not sku_code and item.get("sku_code"):
            api_sku = str(item.get("sku_code"))
            if api_sku.isdigit() and len(api_sku) >= 12:
                sku_code = api_sku
        if not sku_code and product_code_val and product_code_is_barcode:
            sku_code = product_code_val
        # Clear sku_code if it matches the article number (not a real barcode)
        if sku_code and article and str(sku_code) == str(article):
            sku_code = None

        # Get description from multiple possible fields
        description = (
            item.get("description") or
            item.get("product_description") or  # Croftminster uses this
            item.get("product_name") or  # Holdson uses this
            None
        )

        # Get quantity from multiple possible fields
        quantity = (
            item.get("quantity") or
            item.get("quantity_each") or  # Croftminster uses this
            item.get("quantity_ordered") or  # Modern Brands uses this
            item.get("quantity_delivered") or  # Modern Brands alternative
            item.get("quantity_supplied") or  # Voodle uses this
            item.get("shipped_quantity") or  # Croftminster alternative
            None
        )

        # Fallback: Calculate quantity from line_total and unit_price if missing
        # This handles Modern Brands API inconsistency where quantity is sometimes omitted
        if quantity is None:
            line_total_for_calc = item.get("line_total_excl_gst") or item.get("line_total")
            unit_price_for_calc = item.get("unit_price_excl_gst") or item.get("unit_price")
            discount_pct = item.get("discount_percentage") or item.get("discount_percent") or 0

            if line_total_for_calc and unit_price_for_calc:
                try:
                    # Apply discount to unit price if present
                    effective_unit_price = float(unit_price_for_calc) * (1 - float(discount_pct) / 100)
                    if effective_unit_price > 0:
                        calculated_qty = float(line_total_for_calc) / effective_unit_price
                        # Round to nearest integer if close to a whole number
                        rounded_qty = round(calculated_qty)
                        if abs(calculated_qty - rounded_qty) < 0.01:
                            quantity = rounded_qty
                            logger.debug(f"Calculated quantity {quantity} from line_total={line_total_for_calc}, unit_price={unit_price_for_calc}, discount={discount_pct}%")
                        else:
                            quantity = calculated_qty
                            logger.debug(f"Calculated non-integer quantity {quantity}")
                except (ValueError, TypeError, ZeroDivisionError) as e:
                    logger.warning(f"Could not calculate quantity: {e}")

        # Get line total from multiple possible fields (prefer excl GST for consistency)
        # IMPORTANT: Check excl_gst fields FIRST before generic line_total
        line_total = (
            item.get("net_amount") or  # New LEGO template field
            item.get("line_total_excl_gst") or  # Modern Brands - prefer this for consistency
            item.get("extended_price") or  # Croftminster uses this
            item.get("line_subtotal") or  # Holdson uses this
            item.get("net_amount_nzd") or
            item.get("line_total") or  # Generic fallback (may be incl or excl GST)
            item.get("amount") or
            None
        )

        # Get unit price from multiple possible fields
        # Prefer net_unit_price (after discount) over list/base price
        unit_price = (
            item.get("net_unit_price") or  # Voodle uses this (price after discount)
            item.get("unit_price") or
            item.get("unit_price_excl_gst") or  # Modern Brands uses this
            item.get("list_price") or  # Croftminster uses this
            item.get("unit_price_nzd") or
            None
        )

        # If the article field contains spaces it's a product name, not a code.
        # Move it to description and clear article so the item is still saved.
        if article and ' ' in str(article):
            if not description:
                description = article
            article = None

        # Reject rows whose "article" is clearly a row header — colon-separated
        # labels or very long strings that slipped through the HTML-table parser.
        if article and (':' in str(article) or len(str(article)) > 50):
            logger.info(f"Skipping line item — article looks like a row header: '{str(article)[:60]}'")
            continue

        # Skip only rows that have no article, no description, and no price at all
        # (e.g. blank separator rows). Keep items with an article number even if
        # prices are missing so they appear in the UI for manual review.
        if not article and not description and _safe_float(unit_price) is None and _safe_float(line_total) is None:
            continue
        if _safe_float(unit_price) is None and _safe_float(line_total) is None and not article:
            logger.info(f"Skipping line item '{description}' - no article number or price")
            continue

        normalized_items.append({
            "article": str(article) if article else None,
            "sku_code": str(sku_code) if sku_code else None,
            "description": description,
            "quantity": _safe_float(quantity),
            "unit_price_nzd": _safe_float(unit_price),
            "net_amount_nzd": _safe_float(line_total)
        })

    # Calculate subtotal from line items as a fallback reference
    calculated_subtotal = sum(
        item.get("net_amount_nzd") or 0
        for item in normalized_items
        if item.get("net_amount_nzd") is not None
    )

    api_subtotal = _safe_float(subtotal)
    api_gst = _safe_float(gst_amount)
    api_total = _safe_float(total)

    # Only use line-item calculation when API returned NO subtotal at all
    if api_subtotal is None and calculated_subtotal > 0:
        logger.info(f"No API subtotal found, using line items sum: {calculated_subtotal}")
        subtotal = calculated_subtotal
        api_subtotal = calculated_subtotal
    elif api_subtotal is not None and calculated_subtotal > 0:
        # Log discrepancy for debugging but trust API value
        diff = abs(api_subtotal - calculated_subtotal)
        if diff > 1:
            logger.warning(f"API subtotal ({api_subtotal}) differs from line items sum ({calculated_subtotal}) by {diff:.2f}")

    # Fill in GST if still missing (only when subtotal is known but GST and total are not)
    if api_subtotal is not None and api_gst is None and api_total is None:
        gst_amount = round(api_subtotal * gst_rate, 2)
        total = round(api_subtotal + gst_amount, 2)
        logger.info(f"No GST or total from API. Calculated at {gst_rate*100}%: GST={gst_amount}, total={total}")
    elif api_subtotal is not None and api_total is not None:
        # Both subtotal and total are available - trust the API values
        if api_gst is None:
            gst_amount = round(api_total - api_subtotal, 2)
            logger.info(f"Calculated GST from API total - subtotal: {gst_amount}")
        logger.info(f"Using API totals: subtotal={api_subtotal}, gst={_safe_float(gst_amount)}, total={api_total}")
    elif api_total is not None and api_subtotal is None:
        # Only total is available - back-calculate subtotal from total
        if api_gst is not None:
            subtotal = round(api_total - api_gst, 2)
        else:
            subtotal = round(api_total / (1 + gst_rate), 2)
            gst_amount = round(api_total - subtotal, 2)
        logger.info(f"Back-calculated from total: subtotal={subtotal}, gst={_safe_float(gst_amount)}")

    result = {
        "company_name": company_name,
        "order_reference": order_reference,
        "order_no": order_no,
        "order_date": order_date,
        "invoice_date": invoice_date,
        "tax_invoice_no": tax_invoice_no,
        "amount_excl_gst": _safe_float(subtotal),
        "gst_rate": gst_rate,
        "gst_amount": _safe_float(gst_amount),
        "amount_incl_gst": _safe_float(total),
        "due_date": due_date,
        "items": normalized_items
    }

    logger.info(f"Unified normalized result - company: {result.get('company_name')}, invoice#: {result.get('tax_invoice_no')}, items: {len(result.get('items', []))}, total: {result.get('amount_incl_gst')}")
    return result


def _safe_float(value):
    """Safely convert a value to float, returning None if not possible"""
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def _first_valid(*values):
    """Return the first value that is not None. Unlike `or`, this treats 0 as a valid value."""
    for v in values:
        if v is not None:
            return v
    return None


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
    # Keep invoice number as-is (string) - preserve separators
    tax_invoice_no = str(invoice_num).strip() if invoice_num else None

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

    # Normalize the date string (handle uppercase months like "31-JAN-2026")
    date_str_normalized = date_str.strip()

    # List of date formats to try
    formats_to_try = [
        "%d-%B-%Y",      # "12-October-2025" (full month name with dash)
        "%d-%b-%Y",      # "13-Aug-2025" or "31-JAN-2026" (abbreviated month with dash)
        "%d-%m-%y",      # "29-04-25" (2-digit year with dash)
        "%d/%m/%y",      # "29/04/25" (2-digit year with slash)
        "%d %b %Y",      # "26 Jun 2025" (abbreviated month with space)
        "%d %B %Y",      # "26 June 2025" (full month name with space)
        "%Y-%m-%d",      # "2025-08-13" (ISO format)
        "%d/%m/%Y",      # "31/01/2026" (DD/MM/YYYY)
        "%m/%d/%Y",      # "01/31/2026" (MM/DD/YYYY)
        "%d.%m.%Y",      # "31.01.2026" (European with dots)
        "%d.%m.%y",      # "31.01.26" (European with dots, 2-digit year)
        "%B %d, %Y",     # "January 31, 2026" (US format)
        "%b %d, %Y",     # "Jan 31, 2026" (US short format)
    ]

    for date_format in formats_to_try:
        try:
            # Try with original case
            return datetime.strptime(date_str_normalized, date_format).date()
        except (ValueError, AttributeError):
            pass

        try:
            # Try with title case (for uppercase months like "JAN" -> "Jan")
            return datetime.strptime(date_str_normalized.title(), date_format).date()
        except (ValueError, AttributeError):
            pass

        try:
            # Try with lowercase
            return datetime.strptime(date_str_normalized.lower(), date_format).date()
        except (ValueError, AttributeError):
            continue

    logger.warning(f"Could not parse date: {date_str}")
    return None


def get_invoice_by_id(db: Session, invoice_id: int) -> Invoice:
    """Get invoice by ID with all items loaded"""
    return db.query(Invoice).filter(Invoice.id == invoice_id).first()


def update_invoice(db: Session, invoice_id: int, data: dict) -> Invoice:
    """
    Update an existing invoice's header fields and line items.

    Args:
        db: Database session
        invoice_id: ID of the invoice to update
        data: Dictionary of fields to update. Supports header fields plus
              an optional "items" list to replace the line items.

    Returns:
        Invoice: The updated invoice record
    """
    invoice = get_invoice_by_id(db, invoice_id)
    if not invoice:
        return None

    # Update header fields (only those provided)
    header_fields = [
        "company_name", "order_reference", "order_no", "order_date",
        "invoice_date", "tax_invoice_no", "amount_excl_gst", "gst_rate",
        "gst_amount", "amount_incl_gst", "due_date",
    ]
    for field in header_fields:
        if field in data and data[field] is not None:
            value = data[field]
            if field in ("order_date", "invoice_date", "due_date"):
                value = _parse_date_flexible(value)
            setattr(invoice, field, value)

    # Replace line items if provided
    if "items" in data and isinstance(data["items"], list):
        # Remove existing items
        for item in list(invoice.items):
            db.delete(item)
        db.flush()

        # Add new items
        for item_data in data["items"]:
            item = InvoiceItem(
                invoice_id=invoice.id,
                article=item_data.get("article"),
                sku_code=item_data.get("sku_code"),
                description=item_data.get("description"),
                quantity=item_data.get("quantity"),
                unit_price_nzd=item_data.get("unit_price_nzd"),
                net_amount_nzd=item_data.get("net_amount_nzd"),
            )
            db.add(item)

    db.commit()
    db.refresh(invoice)
    logger.info(f"Invoice updated successfully - ID: {invoice.id}")
    return invoice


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