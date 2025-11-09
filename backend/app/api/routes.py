import tempfile, os
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from ..services import pdf_extracts, excel_utils, invoice_service, log_service
from ..core.database import get_database
from ..core.auth import get_current_active_user
from ..models.user import User

router = APIRouter()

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
        data = pdf_extracts.extract_invoice_data(tmp_file_path)

        # Save to database if requested
        invoice_id = None
        if save_to_db:
            invoice = invoice_service.save_invoice_to_db(db, data, filename=file.filename, user_id=current_user.id)
            invoice_id = invoice.id

        return {
            "status": "success",
            "data": data,
            "invoice_id": invoice_id,
            "saved_to_db": save_to_db
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        # Clean up the temporary file
        if os.path.exists(tmp_file_path):
            os.remove(tmp_file_path)

@router.post("/upload/excel")
async def upload_excel(file: UploadFile = File(...)):
    updated_excel = excel_utils.process(file.file)
    return {"status": "excel processed"}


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
    invoices = invoice_service.get_all_invoices(db, user_id=current_user.id, skip=skip, limit=limit)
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
async def get_logs(source: str = "backend", lines: int = 100):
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
