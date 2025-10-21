import os
import requests
from pathlib import Path
import json

API_KEY = os.getenv("DOCSTRANGE_API_KEY")
API_URL = "https://extraction-api.nanonets.com/extract"

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
json_path = BASE_DIR / "templates" / "invoice_template.json"

with open(json_path, "r") as f:
    invoice_schema = json.load(f)

def _call_api(file_path: str, output_type: str = 'flat-json', schema: dict = None):
    """Call DocStrange API via HTTP"""
    if not API_KEY:
        raise ValueError("DOCSTRANGE_API_KEY environment variable is required")

    headers = {'Authorization': f'Bearer {API_KEY}'}

    try:
        with open(file_path, 'rb') as f:
            files = {'file': f}
            data = {'output_type': output_type}

            # Add schema if specified-json output type
            if output_type == 'specified-json' and schema:
                data['json_schema'] = json.dumps(schema)

            response = requests.post(API_URL, headers=headers, files=files, data=data)

            # Log response for debugging
            print(f"DocStrange API Status: {response.status_code}")
            print(f"DocStrange API Response: {response.text[:500]}")

            response.raise_for_status()
            return response.json()
    except requests.exceptions.HTTPError as e:
        print(f"HTTPError details: {e.response.text if hasattr(e, 'response') else str(e)}")
        raise ValueError(f"DocStrange API error ({e.response.status_code}): {e.response.text[:200]}")


def extract_pdf_to_markdown(file_path: str) -> str:
    result = _call_api(file_path, output_type='markdown')
    return result

def extract_pdf_to_json(file_path: str) -> str:
    result = _call_api(file_path, output_type='flat-json')
    return result

def extract_pdf_to_html(file_path: str) -> str:
    result = _call_api(file_path, output_type='html')
    return result

def extract_pdf_to_csv(file_path: str) -> str:
    result = _call_api(file_path, output_type='csv')
    return result

def extract_invoice_data(file_path: str):
    """Extract invoice data using JSON schema"""
    # Log the schema being sent
    print(f"Schema being sent to API:")
    print(json.dumps(invoice_schema, indent=2))

    # Use 'specified-json' output type with our invoice schema template
    result = _call_api(file_path, output_type='specified-json', schema=invoice_schema)

    # Log the response for debugging
    print(f"Full API response keys: {result.keys() if isinstance(result, dict) else 'Not a dict'}")
    print(f"Full API response: {json.dumps(result, indent=2)[:1000]}")

    return result