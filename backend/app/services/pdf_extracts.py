import os
from docstrange import DocumentExtractor

API_KEY = os.getenv("DOCSTRANGE_API_KEY")

invoice_schema = {
    "invoice": {
        "company": {"name": {"type": "string"}},
        "order_details": {
            "order_reference": {"type": "string"},
            "order_no": {"type": "number"},
            "order_date": {"type": "string", "format": "date"},
            "invoice_date": {"type": "string", "format": "date"},
            "tax_invoice_no": {"type": "number"}
        },
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "article": {"type": "number"},
                    "ean": {"type": "number"},
                    "description": {"type": "string"},
                    "quantity": {"type": "number"},
                    "unit_price_nzd": {"type": "number"},
                    "net_amount_nzd": {"type": "number"}
                },
                "required": ["article", "description", "quantity", "unit_price_nzd", "net_amount_nzd"]
            }
        },
        "totals": {
            "type": "object",
            "properties": {
                "amount_excl_gst": {"type": "number"},
                "gst_rate": {"type": "number"},
                "gst_amount": {"type": "number"},
                "amount_incl_gst": {"type": "number"}
            }
        },
        "payment_terms": {
            "type": "object",
            "properties": {"due_date": {"type": "string", "format": "date"}}
        }
    }
}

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