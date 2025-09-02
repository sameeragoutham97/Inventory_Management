from fastapi import APIRouter, UploadFile, File
from ..services import pdf_extracts, excel_utils

router = APIRouter()

@router.post("/upload/pdf")
async def upload_pdf(file: UploadFile = File(...)):
    data = pdf_extracts.extract(file.file)
    return {"extracted_data": data}

@router.post("/upload/excel")
async def upload_excel(file: UploadFile = File(...)):
    updated_excel = excel_utils.process(file.file)
    return {"status": "excel processed"}
