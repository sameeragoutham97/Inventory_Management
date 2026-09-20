import tempfile, os, json, re
import logging
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from ..services import pdf_extracts, excel_utils, invoice_service, log_service, inventory_service, inventory_excel_service, soap_service, inventory_api_service

# Configure logging
logger = logging.getLogger(__name__)
try:
    from ..services import export_service
except ImportError:
    export_service = None
from ..core.database import get_database
from ..core.auth import get_current_active_user, get_current_admin_user
from ..models.user import User
from ..version import __version__

router = APIRouter()


@router.get("/version")
async def get_version():
    """Get application version information."""
    return {
        "status": "success",
        "version": __version__
    }


@router.get("/debug/invoices")
async def debug_invoices(
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """Debug endpoint to check all invoices in database."""
    from ..models.invoice import Invoice

    # Get all invoices (not filtered by user)
    all_invoices = db.query(Invoice).all()

    # Get current user's invoices
    user_invoices = db.query(Invoice).filter(Invoice.user_id == current_user.id).all()

    return {
        "status": "success",
        "current_user_id": current_user.id,
        "current_user_email": current_user.email,
        "total_invoices_in_db": len(all_invoices),
        "invoices_for_current_user": len(user_invoices),
        "all_invoices": [
            {
                "id": inv.id,
                "user_id": inv.user_id,
                "company_name": inv.company_name,
                "original_filename": inv.original_filename,
                "created_at": inv.created_at.isoformat() if inv.created_at else None
            }
            for inv in all_invoices
        ]
    }


@router.post("/debug/extract")
async def debug_extract_pdf(
    file: UploadFile,
    output_format: str = "markdown",
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Debug endpoint to test PDF extraction with different output formats.

    Args:
        file: PDF file to upload
        output_format: One of 'markdown', 'json', 'html', 'csv', 'specified-json'

    Returns:
        Raw API extraction result
    """
    # Create a temporary file to save the uploaded content
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name

    try:
        logger.info(f"Debug extraction for {file.filename} with output_format={output_format}")

        # Use debug extraction function
        result = pdf_extracts.extract_invoice_data_debug(tmp_file_path, output_type=output_format)

        return {
            "status": "success",
            "filename": file.filename,
            "output_format": output_format,
            "result": result
        }
    except Exception as e:
        logger.error(f"Debug extraction error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)


@router.post("/upload/pdf")
async def upload_pdf(
    file: UploadFile,
    save_to_db: bool = True,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Upload and extract data from PDF invoice.

    Args:
        file: PDF file to upload
        save_to_db: Whether to save extracted data to database (default: True)
        db: Database session (injected)

    Returns:
        Extracted invoice data and database ID (if saved)
    """
    # Create a temporary file to save the uploaded content
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name

    try:
        # Extract data from PDF
        logger.info(f"Extracting data from PDF: {file.filename}")
        data = pdf_extracts.extract_invoice_data(tmp_file_path)
        logger.info(f"PDF extraction completed for: {file.filename}")

        # Save to database if requested
        invoice_id = None
        if save_to_db:
            try:
                logger.info(f"Saving invoice to database for user {current_user.id}")
                invoice = invoice_service.save_invoice_to_db(db, data, filename=file.filename, user_id=current_user.id)
                invoice_id = invoice.id
                logger.info(f"Invoice saved successfully with ID: {invoice_id}")
            except Exception as db_error:
                logger.error(f"Failed to save invoice to database: {str(db_error)}")
                db.rollback()
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to save invoice to database: {str(db_error)}"
                )

        return {
            "status": "success",
            "data": data,
            "invoice_id": invoice_id,
            "saved_to_db": save_to_db
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing PDF {file.filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")
    finally:
        # Clean up the temporary file
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)

@router.post("/upload/excel")
async def upload_excel(file: UploadFile = File(...)):
    updated_excel = excel_utils.process(file.file)
    return {"status": "excel processed"}


@router.post("/upload/inventory")
async def upload_inventory(
    file: UploadFile,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Upload and process inventory Excel file.

    Args:
        file: Excel file (.xlsx or .xls) with inventory data
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        Processing results with imported item count
    """
    # Validate file extension
    if not inventory_excel_service.InventoryExcelParser.validate_file_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Please upload an Excel file (.xlsx or .xls)"
        )

    # Create a temporary file to save the uploaded content
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name

    try:
        # Parse Excel file
        parse_result = inventory_excel_service.parse_inventory_excel(
            tmp_file_path,
            file.filename
        )

        if not parse_result['success']:
            raise HTTPException(status_code=400, detail=parse_result.get('error', 'Failed to parse Excel file'))

        # Save to database with duplicate detection (optimized for large files)
        save_stats = inventory_service.save_inventory_items_to_db(
            db,
            parse_result['data'],
            current_user.id
        )

        # Build success message
        message_parts = []
        if save_stats['new'] > 0:
            message_parts.append(f"{save_stats['new']} new items added")
        if save_stats['updated'] > 0:
            message_parts.append(f"{save_stats['updated']} items updated")
        if save_stats['skipped'] > 0:
            message_parts.append(f"{save_stats['skipped']} items skipped (missing data)")

        message = "Successfully processed inventory: " + ", ".join(message_parts) if message_parts else "No items to process"

        return {
            "success": True,
            "message": message,
            "total_rows": parse_result['total_rows'],
            "new_items": save_stats['new'],
            "updated_items": save_stats['updated'],
            "skipped_rows": parse_result['skipped_rows'] + save_stats['skipped'],
            "duplicate_items": save_stats['updated'],  # Items that already existed
            "batch_id": parse_result.get('batch_id'),
            "errors": []
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing inventory file: {str(e)}")
    finally:
        # Clean up the temporary file
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)


@router.get("/invoices")
async def get_invoices(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get all invoices with pagination.

    Args:
        skip: Number of records to skip (default: 0)
        limit: Maximum number of records to return (default: 100)
        db: Database session (injected)

    Returns:
        List of invoices
    """
    logger.info(f"Fetching invoices for user_id: {current_user.id}")
    invoices = invoice_service.get_all_invoices(db, user_id=current_user.id, skip=skip, limit=limit)
    logger.info(f"Found {len(invoices)} invoices for user_id: {current_user.id}")
    return {
        "status": "success",
        "count": len(invoices),
        "invoices": [
            {
                "id": inv.id,
                "company_name": inv.company_name,
                "tax_invoice_no": inv.tax_invoice_no,
                "invoice_date": inv.invoice_date.isoformat() if inv.invoice_date else None,
                "amount_incl_gst": inv.amount_incl_gst,
                "original_filename": inv.original_filename,
                "created_at": inv.created_at.isoformat() if inv.created_at else None,
                "items_count": len(inv.items)
            }
            for inv in invoices
        ]
    }


@router.get("/invoices/{invoice_id}")
async def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get a specific invoice by ID with all items.

    Args:
        invoice_id: Invoice ID
        db: Database session (injected)

    Returns:
        Complete invoice data including items
    """
    invoice = invoice_service.get_invoice_by_id(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    # Ensure user can only access their own invoices
    if invoice.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this invoice")

    return {
        "status": "success",
        "invoice": {
            "id": invoice.id,
            "company_name": invoice.company_name,
            "order_reference": invoice.order_reference,
            "order_no": invoice.order_no,
            "order_date": invoice.order_date.isoformat() if invoice.order_date else None,
            "invoice_date": invoice.invoice_date.isoformat() if invoice.invoice_date else None,
            "tax_invoice_no": invoice.tax_invoice_no,
            "amount_excl_gst": invoice.amount_excl_gst,
            "gst_rate": invoice.gst_rate,
            "gst_amount": invoice.gst_amount,
            "amount_incl_gst": invoice.amount_incl_gst,
            "due_date": invoice.due_date.isoformat() if invoice.due_date else None,
            "original_filename": invoice.original_filename,
            "created_at": invoice.created_at.isoformat() if invoice.created_at else None,
            "items": [
                {
                    "id": item.id,
                    "article": item.article,
                    "sku_code": item.sku_code,
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price_nzd": item.unit_price_nzd,
                    "net_amount_nzd": item.net_amount_nzd
                }
                for item in invoice.items
            ]
        }
    }


@router.put("/invoices/{invoice_id}")
async def update_invoice(
    invoice_id: int,
    payload: dict,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update an existing invoice's header fields and line items.

    Args:
        invoice_id: Invoice ID to update
        payload: Fields to update (header fields + optional "items" list)

    Returns:
        Updated invoice data
    """
    invoice = invoice_service.get_invoice_by_id(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if invoice.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this invoice")

    updated = invoice_service.update_invoice(db, invoice_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail="Invoice not found")

    return {
        "status": "success",
        "invoice": {
            "id": updated.id,
            "company_name": updated.company_name,
            "order_reference": updated.order_reference,
            "order_no": updated.order_no,
            "order_date": updated.order_date.isoformat() if updated.order_date else None,
            "invoice_date": updated.invoice_date.isoformat() if updated.invoice_date else None,
            "tax_invoice_no": updated.tax_invoice_no,
            "amount_excl_gst": updated.amount_excl_gst,
            "gst_rate": updated.gst_rate,
            "gst_amount": updated.gst_amount,
            "amount_incl_gst": updated.amount_incl_gst,
            "due_date": updated.due_date.isoformat() if updated.due_date else None,
            "original_filename": updated.original_filename,
            "created_at": updated.created_at.isoformat() if updated.created_at else None,
            "items": [
                {
                    "id": item.id,
                    "article": item.article,
                    "sku_code": item.sku_code,
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price_nzd": item.unit_price_nzd,
                    "net_amount_nzd": item.net_amount_nzd
                }
                for item in updated.items
            ]
        }
    }


@router.delete("/invoices/{invoice_id}")
async def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete an invoice and its items.

    Args:
        invoice_id: Invoice ID to delete
        db: Database session (injected)

    Returns:
        Success status
    """
    # First check if invoice exists and belongs to user
    invoice = invoice_service.get_invoice_by_id(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if invoice.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this invoice")

    deleted = invoice_service.delete_invoice(db, invoice_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Invoice not found")

    return {"status": "success", "message": f"Invoice {invoice_id} deleted"}


@router.get("/logs")
async def get_logs(source: str = "backend", lines: int = 100, _: User = Depends(get_current_admin_user)):
    """
    Get logs from Docker container or log files.

    Args:
        source: Log source (backend, frontend, sqlite-browser)
        lines: Number of lines to retrieve (default: 100)

    Returns:
        Log lines
    """
    logs = log_service.get_container_logs(container_name=source, lines=lines)
    return {
        "status": "success",
        "source": source,
        "lines": lines,
        "logs": logs
    }


@router.delete("/logs")
async def clear_logs(source: str = "backend", _: User = Depends(get_current_admin_user)):
    """
    Clear logs for a specific source.

    Args:
        source: Log source to clear (backend, frontend, sqlite-browser)

    Returns:
        Success status
    """
    result = log_service.clear_logs(source)
    if result["success"]:
        return {"status": "success", "message": result["message"]}
    else:
        raise HTTPException(status_code=400, detail=result["message"])


@router.get("/logs/sources")
async def get_log_sources():
    """
    Get available log sources.

    Returns:
        Available log sources (containers and files)
    """
    sources = log_service.get_available_logs()
    return {
        "status": "success",
        "sources": sources
    }


@router.get("/inventory")
async def get_inventory(
    skip: int = 0,
    limit: int = 10000,
    product_id: str = None,
    supplier: str = None,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get all inventory items with optional search and pagination.

    Args:
        skip: Number of records to skip (default: 0)
        limit: Maximum number of records to return (default: 10000)
        product_id: Filter by product ID (optional)
        supplier: Filter by supplier (optional)
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        List of inventory items with total count
    """
    # Get total count for pagination
    total_count = inventory_service.get_inventory_count(db, current_user.id)

    if product_id or supplier:
        items = inventory_service.search_inventory(
            db,
            user_id=current_user.id,
            product_id=product_id,
            supplier=supplier,
            skip=skip,
            limit=limit
        )
    else:
        items = inventory_service.get_all_inventory(db, user_id=current_user.id, skip=skip, limit=limit)

    return {
        "status": "success",
        "count": len(items),
        "total_count": total_count,
        "inventory": [
            {
                "id": item.id,
                "ProductId": item.ProductId,
                "ManufacturerSKU": item.ManufacturerSKU,
                "SupplierSKU": item.SupplierSKU,
                "ShortDescription": item.ShortDescription,
                "BuyPriceEx": item.BuyPriceEx,
                "POSPrice": item.POSPrice,
                "ProductType": item.ProductType,
                "SupplierCode": item.SupplierCode,
                "row_number": item.row_number,
                "original_filename": item.original_filename,
                "upload_batch_id": item.upload_batch_id,
                "created_at": item.created_at.isoformat() if item.created_at else None
            }
            for item in items
        ]
    }


@router.get("/inventory/api-preview")
async def preview_inventory_api(
    current_user: User = Depends(get_current_active_user)
):
    """
    Test the external inventory API connection and return a preview of the first items.
    Shows both the raw API response and the mapped fields so you can verify the data.
    Requires the user to have saved their API keys in Profile Settings.
    """
    from ..core.encryption import decrypt

    if not current_user.inventory_api_subscription_key_encrypted or not current_user.inventory_api_key_encrypted:
        raise HTTPException(
            status_code=400,
            detail="Inventory API keys not configured. Please add them in Profile Settings."
        )

    sub_key = decrypt(current_user.inventory_api_subscription_key_encrypted)
    api_key = decrypt(current_user.inventory_api_key_encrypted)

    try:
        preview = inventory_api_service.fetch_preview(sub_key, api_key)
        return {
            "success": True,
            "total_from_api": preview["total_from_api"],
            "page_size_returned": preview["page_size_returned"],
            "raw_sample": preview["raw_sample"],
            "mapped_sample": preview["mapped_sample"],
        }
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to connect to inventory API: {str(e)}")


@router.post("/inventory/api-sync")
async def sync_inventory_from_api(
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Fetch all inventory from the external API and upsert into the local database.
    Uses the same duplicate-detection logic as the Excel upload.
    Requires the user to have saved their API keys in Profile Settings.
    """
    from ..core.encryption import decrypt

    if not current_user.inventory_api_subscription_key_encrypted or not current_user.inventory_api_key_encrypted:
        raise HTTPException(
            status_code=400,
            detail="Inventory API keys not configured. Please add them in Profile Settings."
        )

    sub_key = decrypt(current_user.inventory_api_subscription_key_encrypted)
    api_key = decrypt(current_user.inventory_api_key_encrypted)

    try:
        items, batch_id = inventory_api_service.fetch_all(sub_key, api_key)

        if not items:
            return {
                "success": True,
                "message": "No items returned from API",
                "total_rows": 0,
                "new_items": 0,
                "updated_items": 0,
                "skipped_rows": 0,
                "batch_id": batch_id,
            }

        save_stats = inventory_service.save_inventory_items_to_db(db, items, current_user.id)

        message_parts = []
        if save_stats["new"] > 0:
            message_parts.append(f"{save_stats['new']} new items added")
        if save_stats["updated"] > 0:
            message_parts.append(f"{save_stats['updated']} items updated")
        if save_stats["skipped"] > 0:
            message_parts.append(f"{save_stats['skipped']} items skipped (missing data)")

        message = "Successfully synced from API: " + ", ".join(message_parts) if message_parts else "Sync complete, no changes"

        return {
            "success": True,
            "message": message,
            "total_rows": len(items),
            "new_items": save_stats["new"],
            "updated_items": save_stats["updated"],
            "skipped_rows": save_stats["skipped"],
            "batch_id": batch_id,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"API sync failed: {str(e)}")


@router.get("/inventory/{inventory_id}")
async def get_inventory_item(
    inventory_id: int,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get a specific inventory item by ID.

    Args:
        inventory_id: Inventory item ID
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        Inventory item details
    """
    item = inventory_service.get_inventory_by_id(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    # Ensure user can only access their own inventory
    if item.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this inventory item")

    return {
        "status": "success",
        "inventory": {
            "id": item.id,
            "ProductId": item.ProductId,
            "ManufacturerSKU": item.ManufacturerSKU,
            "SupplierSKU": item.SupplierSKU,
            "ShortDescription": item.ShortDescription,
            "BuyPriceEx": item.BuyPriceEx,
            "POSPrice": item.POSPrice,
            "ProductType": item.ProductType,
            "SupplierCode": item.SupplierCode,
            "row_number": item.row_number,
            "original_filename": item.original_filename,
            "upload_batch_id": item.upload_batch_id,
            "created_at": item.created_at.isoformat() if item.created_at else None,
            "updated_at": item.updated_at.isoformat() if item.updated_at else None
        }
    }


@router.delete("/inventory/{inventory_id}")
async def delete_inventory_item(
    inventory_id: int,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a single inventory item.

    Args:
        inventory_id: Inventory item ID to delete
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        Success status
    """
    # First check if item exists and belongs to user
    item = inventory_service.get_inventory_by_id(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    if item.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this inventory item")

    deleted = inventory_service.delete_inventory_item(db, inventory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    return {"status": "success", "message": f"Inventory item {inventory_id} deleted"}


@router.delete("/inventory/batch/{batch_id}")
async def delete_inventory_batch(
    batch_id: str,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete all inventory items from a specific upload batch.

    Args:
        batch_id: Upload batch ID
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        Success status with count of deleted items
    """
    count = inventory_service.delete_inventory_batch(db, user_id=current_user.id, batch_id=batch_id)

    return {
        "status": "success",
        "message": f"Deleted {count} inventory items from batch {batch_id}",
        "deleted_count": count
    }


# Export routes

@router.get("/export/suppliers")
async def get_supplier_codes(
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get unique supplier codes from user's inventory.

    Args:
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        List of unique supplier codes
    """
    supplier_codes = export_service.get_unique_supplier_codes(db, current_user.id)

    return {
        "status": "success",
        "supplier_codes": supplier_codes,
        "count": len(supplier_codes)
    }


class ExportRequest(BaseModel):
    """Request model for export generation"""
    invoice_ids: List[int]
    supplier_code: str
    outlet_name: str = "Toyworld Whangarei"


class SoapCredentialsModel(BaseModel):
    """SOAP API credentials for Retail Express"""
    wsdl_url: str
    username: str
    password: str
    client_id: str = ""  # Optional client ID for Retail Express


class UpdateSystemRequest(BaseModel):
    """Request model for update system (SOAP API) operation"""
    invoice_ids: List[int]
    supplier_code: str
    outlet_name: str = "Toyworld Whangarei"
    update_prices: bool = False
    soap_credentials: SoapCredentialsModel


@router.post("/export/generate")
async def generate_export(
    request: ExportRequest,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Generate Excel export file by matching invoices with inventory.

    Args:
        request: Export request with invoice IDs and supplier code
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        Excel file download
    """
    if not request.invoice_ids:
        raise HTTPException(status_code=400, detail="No invoice IDs provided")

    if not request.supplier_code:
        raise HTTPException(status_code=400, detail="Supplier code is required")

    # Generate export file
    result = export_service.generate_export_excel(
        db,
        current_user.id,
        request.invoice_ids,
        request.supplier_code,
        request.outlet_name
    )

    if not result['success']:
        raise HTTPException(status_code=400, detail=result.get('error', 'Export generation failed'))

    # Return ZIP file download
    filename = f"PO_{result['supplier_code']}.zip"

    return FileResponse(
        path=result['file_path'],
        filename=filename,
        media_type='application/zip',
        headers={
            "X-Matched-Count": str(result['matched_count']),
            "X-Unmatched-Count": str(result['unmatched_count'])
        }
    )


@router.post("/export/update-system")
async def update_system(
    request: UpdateSystemRequest,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Send matched invoice/inventory data to Retail Express via SOAP API.

    This endpoint bypasses the Excel download and directly updates the
    inventory system with product data.

    Args:
        request: Update system request with invoice IDs, supplier code, and SOAP credentials
        db: Database session (injected)
        current_user: Currently authenticated user (injected)

    Returns:
        Operation result with counts of created/updated products
    """
    if not request.invoice_ids:
        raise HTTPException(status_code=400, detail="No invoice IDs provided")

    if not request.supplier_code:
        raise HTTPException(status_code=400, detail="Supplier code is required")

    # Validate SOAP credentials are provided
    if not request.soap_credentials.wsdl_url:
        raise HTTPException(status_code=400, detail="SOAP WSDL URL is required")
    if not request.soap_credentials.username:
        raise HTTPException(status_code=400, detail="SOAP username is required")
    if not request.soap_credentials.password:
        raise HTTPException(status_code=400, detail="SOAP password is required")

    # Match invoice items with inventory (reuse existing logic)
    match_result = export_service.match_invoice_items_with_inventory(
        db,
        current_user.id,
        request.invoice_ids,
        request.supplier_code
    )

    if not match_result['success']:
        raise HTTPException(status_code=400, detail=match_result.get('error', 'Matching failed'))

    matched_items = match_result['matched_items']

    if not matched_items:
        return {
            "success": False,
            "error": "No matching items found between invoices and inventory",
            "products_sent": 0,
            "products_created": 0,
            "products_updated": 0,
            "unmatched_items": match_result.get('unmatched_items', [])
        }

    # Create SOAP credentials object
    credentials = soap_service.SoapCredentials(
        wsdl_url=request.soap_credentials.wsdl_url,
        username=request.soap_credentials.username,
        password=request.soap_credentials.password,
        client_id=request.soap_credentials.client_id
    )

    # Send products to Retail Express
    result = soap_service.send_products_to_retail_express(
        credentials,
        matched_items,
        update_prices=request.update_prices
    )

    if not result['success']:
        raise HTTPException(
            status_code=500,
            detail=result.get('error', 'Failed to send products to Retail Express')
        )

    return {
        "success": True,
        "products_sent": result.get('products_sent', 0),
        "products_created": result.get('products_created', 0),
        "products_updated": result.get('products_updated', 0),
        "errors": result.get('errors', []),
        "matched_count": len(matched_items),
        "unmatched_count": len(match_result.get('unmatched_items', []))
    }


@router.post("/export/test-soap-connection")
async def test_soap_connection(
    soap_credentials: SoapCredentialsModel,
    current_user: User = Depends(get_current_active_user)
):
    """
    Test SOAP connection and credentials without sending any data.

    Args:
        soap_credentials: SOAP API credentials to test
        current_user: Currently authenticated user (injected)

    Returns:
        Connection test result
    """
    if not soap_credentials.wsdl_url:
        raise HTTPException(status_code=400, detail="SOAP WSDL URL is required")
    if not soap_credentials.username:
        raise HTTPException(status_code=400, detail="SOAP username is required")
    if not soap_credentials.password:
        raise HTTPException(status_code=400, detail="SOAP password is required")

    credentials = soap_service.SoapCredentials(
        wsdl_url=soap_credentials.wsdl_url,
        username=soap_credentials.username,
        password=soap_credentials.password,
        client_id=soap_credentials.client_id
    )

    client = soap_service.RetailExpressClient(credentials)
    result = client.test_connection()

    if not result['success']:
        raise HTTPException(status_code=400, detail=result.get('error', 'Connection test failed'))

    return {
        "success": True,
        "message": result.get('message', 'Connection successful'),
        "wsdl_url": soap_credentials.wsdl_url
    }


# ---------------------------------------------------------------------------
# Admin — DocStrange Inspector endpoints
# ---------------------------------------------------------------------------

def _unwrap_docstrange_content(raw_result: dict):
    """Parse and fully unwrap the DocStrange API content to the actual invoice dict.

    DocStrange wraps data as:
      raw_result["content"] = '{"content": {...invoice...}, "metadata": {...}}'
    Returns the innermost dict (with supplier, invoice, line_items, totals …)
    or None if parsing fails.
    """
    raw_content = raw_result.get("content", "") if isinstance(raw_result, dict) else ""
    if isinstance(raw_content, str) and raw_content.strip():
        try:
            clean = re.sub(r"<!--.*?-->", "", raw_content, flags=re.DOTALL)
            clean = re.sub(r"##\s*Page\s*\d+\s*\n*", "", clean, flags=re.IGNORECASE).strip()
            parsed = json.loads(clean)
            # Unwrap double-nested {"content": {...}, "metadata": {...}}
            if "content" in parsed and isinstance(parsed["content"], dict):
                return parsed["content"]
            return parsed
        except Exception:
            return None
    elif isinstance(raw_content, dict):
        if "content" in raw_content and isinstance(raw_content["content"], dict):
            return raw_content["content"]
        return raw_content
    return None


@router.get("/admin/invoices")
async def admin_list_invoices(
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_database),
):
    """List ALL invoices across every user (for the DocStrange Inspector)."""
    from ..models.invoice import Invoice as InvoiceModel
    invoices = (
        db.query(InvoiceModel)
        .order_by(InvoiceModel.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {
        "count": len(invoices),
        "invoices": [
            {
                "id": inv.id,
                "user_id": inv.user_id,
                "company_name": inv.company_name,
                "tax_invoice_no": inv.tax_invoice_no,
                "invoice_date": inv.invoice_date.isoformat() if inv.invoice_date else None,
                "amount_incl_gst": inv.amount_incl_gst,
                "original_filename": inv.original_filename,
                "created_at": inv.created_at.isoformat() if inv.created_at else None,
                "items_count": len(inv.items),
            }
            for inv in invoices
        ],
    }


@router.get("/admin/invoices/{invoice_id}/raw-data")
async def admin_get_invoice_raw_data(
    invoice_id: int,
    db: Session = Depends(get_database),
):
    """Return the raw DocStrange API response stored for an invoice,
    plus the fully-unwrapped inner content dict."""
    from ..models.invoice import Invoice as InvoiceModel

    invoice = db.query(InvoiceModel).filter(InvoiceModel.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    raw_result = json.loads(invoice.extracted_data) if invoice.extracted_data else None
    inner_content = _unwrap_docstrange_content(raw_result) if raw_result else None

    # Build a summary of which key fields were populated
    field_status = _build_field_status(inner_content, invoice)

    return {
        "invoice_id": invoice_id,
        "company_name": invoice.company_name,
        "filename": invoice.original_filename,
        "created_at": invoice.created_at.isoformat() if invoice.created_at else None,
        "raw_api_response": raw_result,
        "inner_content": inner_content,
        "field_status": field_status,
    }


@router.post("/admin/debug/extract")
async def admin_debug_extract_pdf(
    file: UploadFile,
):
    """Run the full extraction pipeline on an uploaded PDF and return
    the raw DocStrange response, the unwrapped inner content, and the normalized data
    our application would produce — without saving anything to the database."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name

    try:
        # Full pipeline: specified-json + markdown fallback
        raw_result = pdf_extracts.extract_invoice_data(tmp_file_path)
        inner_content = _unwrap_docstrange_content(raw_result)

        # What our normalization code would store
        try:
            normalized = invoice_service._normalize_invoice_data(raw_result.copy())
            # Convert any non-serialisable objects to strings
            normalized = {k: str(v) if not isinstance(v, (str, int, float, bool, list, dict, type(None))) else v
                          for k, v in normalized.items()}
        except Exception as exc:
            normalized = {"error": str(exc)}

        field_status = _build_field_status(inner_content, normalized_dict=normalized)

        return {
            "filename": file.filename,
            "raw_api_response": raw_result,
            "inner_content": inner_content,
            "normalized_data": normalized,
            "field_status": field_status,
        }
    except Exception as exc:
        logger.error(f"Admin debug extraction failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)


def _build_field_status(inner_content: dict, invoice=None, normalized_dict: dict = None) -> list:
    """Build a list of key-field status rows for the Inspector UI.

    Each row has: field, docstrange_value, our_code_value.
    'invoice' can be an ORM Invoice object or None.
    'normalized_dict' is the output of _normalize_invoice_data (for live extractions).
    """
    ic = inner_content or {}
    supplier = ic.get("supplier") or {}
    inv_section = ic.get("invoice") or {}
    totals = ic.get("totals") or {}
    line_items = ic.get("line_items") or []

    def _v(val):
        """Stringify a value for display."""
        if val is None:
            return None
        if isinstance(val, (list,)):
            return f"{len(val)} items"
        return str(val)

    # Build 'our code' column from ORM object or normalized dict
    def _ours(attr, norm_key=None):
        if invoice is not None and hasattr(invoice, attr):
            return _v(getattr(invoice, attr))
        if normalized_dict and norm_key:
            return _v(normalized_dict.get(norm_key))
        if normalized_dict and attr:
            return _v(normalized_dict.get(attr))
        return None

    rows = [
        {
            "field": "Supplier Name",
            "docstrange": _v(supplier.get("name")),
            "our_code": _ours("company_name"),
        },
        {
            "field": "Invoice Number",
            "docstrange": _v(inv_section.get("invoice_number")),
            "our_code": _ours("tax_invoice_no"),
        },
        {
            "field": "Invoice Date",
            "docstrange": _v(inv_section.get("invoice_date")),
            "our_code": _ours("invoice_date"),
        },
        {
            "field": "Order Reference",
            "docstrange": _v(inv_section.get("order_number") or inv_section.get("customer_order_reference")),
            "our_code": _ours("order_reference"),
        },
        {
            "field": "Customer Number",
            "docstrange": _v(inv_section.get("customer_number")),
            "our_code": _ours("order_no"),
        },
        {
            "field": "Due Date",
            "docstrange": _v(inv_section.get("due_date")),
            "our_code": _ours("due_date"),
        },
        {
            "field": "Line Items",
            "docstrange": _v(line_items),
            "our_code": _ours("items", "items"),
        },
        {
            "field": "Subtotal (excl. GST)",
            "docstrange": _v(totals.get("total_amount_excl_gst")),
            "our_code": _ours("amount_excl_gst"),
        },
        {
            "field": "GST Amount",
            "docstrange": _v(totals.get("gst_amount")),
            "our_code": _ours("gst_amount"),
        },
        {
            "field": "Total (incl. GST)",
            "docstrange": _v(totals.get("total_amount_incl_gst")),
            "our_code": _ours("amount_incl_gst"),
        },
    ]
    return rows
