import os
from docstrange import DocumentExtractor
from pathlib import Path
import json

API_KEY = os.getenv("DOCSTRANGE_API_KEY")

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
json_path = BASE_DIR / "templates" / "invoice_template.json"

with open(json_path, "r") as f:
    invoice_schema = json.load(f)

def get_extractor():
    if not API_KEY:
        raise ValueError("API_KEY environment variable is required")
    return DocumentExtractor(api_key=API_KEY)


def extract_pdf_to_markdown(file_path: str) -> str:
    extractor = get_extractor()
    result = extractor.extract(file_path)
    return result.extract_markdown()

def extract_pdf_to_json(file_path: str) -> str:
    extractor = get_extractor()
    result = extractor.extract(file_path)
    return result.extract_json()

def extract_pdf_to_html(file_path: str) -> str:
    extractor = get_extractor()
    result = extractor.extract(file_path)
    return result.extract_html()

def extract_pdf_to_csv(file_path: str) -> str:
    extractor = get_extractor()
    result = extractor.extract(file_path)
    return result.extract_csv()

def extract_invoice_data(file_path: str):
    extractor = get_extractor()
    result = extractor.extract(file_path)
    data = result.extract_data(json_schema=invoice_schema)
    return data