import tempfile , os
from fastapi import APIRouter, UploadFile, File
from ..services import pdf_extracts, excel_utils

router = APIRouter()

# @router.post("/upload/pdf")
# async def upload_pdf(file: UploadFile = File(...)):
#     data = pdf_extracts.extract_invoice_data(file.file)
#     return {"extracted_data": data}

@router.post("/upload/pdf")
async def upload_pdf(file: UploadFile):
    # Create a temporary file to save the uploaded content
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_file_path = tmp_file.name
    
    try:
        data = pdf_extracts.extract_invoice_data(tmp_file_path)
        return {"status": "success", "data": data}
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
