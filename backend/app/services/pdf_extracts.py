import os
import requests
import time
import logging
from pathlib import Path
import json

logger = logging.getLogger(__name__)

API_KEY = os.getenv("DOCSTRANGE_API_KEY")
API_URL = "https://extraction-api.nanonets.com/extract"

# Polling configuration
MAX_POLL_ATTEMPTS = 30  # Maximum number of polling attempts
POLL_INTERVAL = 2  # Seconds between polls

# Possible status endpoint patterns to try
STATUS_ENDPOINTS = [
    "https://extraction-api.nanonets.com/extract/result/{record_id}",
    "https://extraction-api.nanonets.com/result/{record_id}",
    "https://extraction-api.nanonets.com/extract/{record_id}",
    "https://extraction-api.nanonets.com/extract/status/{record_id}",
]

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
json_path = BASE_DIR / "templates" / "invoice_template.json"

with open(json_path, "r") as f:
    invoice_schema = json.load(f)


def _poll_for_result(record_id: str) -> dict:
    """Poll the API until processing is complete, trying multiple endpoint patterns"""
    headers = {'Authorization': f'Bearer {API_KEY}'}

    # First, find a working status endpoint
    working_endpoint = None
    for endpoint_template in STATUS_ENDPOINTS:
        endpoint = endpoint_template.format(record_id=record_id)
        try:
            response = requests.get(endpoint, headers=headers)
            if response.status_code == 200:
                working_endpoint = endpoint_template
                logger.info(f"Found working status endpoint: {endpoint_template}")
                break
            elif response.status_code != 404:
                logger.warning(f"Endpoint {endpoint} returned status {response.status_code}")
        except Exception as e:
            logger.warning(f"Error trying endpoint {endpoint}: {e}")
            continue

    if not working_endpoint:
        logger.error("Could not find a working status endpoint. API may not support async polling.")
        raise ValueError("Could not find status endpoint. The API may require synchronous processing.")

    # Now poll the working endpoint
    for attempt in range(MAX_POLL_ATTEMPTS):
        try:
            endpoint = working_endpoint.format(record_id=record_id)
            response = requests.get(endpoint, headers=headers)
            response.raise_for_status()
            result = response.json()

            status = result.get('processing_status', result.get('status', ''))
            content = result.get('content', '')
            logger.info(f"Poll attempt {attempt + 1}: status={status}, pages_processed={result.get('pages_processed', 0)}, has_content={bool(content)}")

            # Check if processing is complete
            if status in ['completed', 'success', 'done'] or (content and status != 'processing'):
                logger.info(f"Processing completed for record {record_id}")
                return result
            elif status in ['failed', 'error']:
                raise ValueError(f"API processing failed: {result.get('error', 'Unknown error')}")

            # Still processing, wait and retry
            time.sleep(POLL_INTERVAL)

        except requests.exceptions.HTTPError as e:
            logger.error(f"Error polling status: {e}")
            raise

    raise ValueError(f"Timeout waiting for processing to complete after {MAX_POLL_ATTEMPTS * POLL_INTERVAL} seconds")


def _call_api(file_path: str, output_type: str = 'flat-json', schema: dict = None):
    """Call DocStrange API via HTTP"""
    if not API_KEY:
        raise ValueError("DOCSTRANGE_API_KEY environment variable is required")

    headers = {'Authorization': f'Bearer {API_KEY}'}

    try:
        with open(file_path, 'rb') as f:
            # Get filename for the upload
            filename = os.path.basename(file_path)

            # Use tuple format for file to include filename and content type
            files = {'file': (filename, f, 'application/pdf')}
            data = {'output_type': output_type}

            # Add schema if specified-json output type
            if output_type == 'specified-json' and schema:
                data['json_schema'] = json.dumps(schema)

            logger.info(f"Calling DocStrange API: output_type={output_type}, file={filename}")
            logger.debug(f"API URL: {API_URL}")
            logger.debug(f"Request data keys: {data.keys()}")

            # Use longer timeout for processing (180 seconds)
            response = requests.post(
                API_URL,
                headers=headers,
                files=files,
                data=data,
                timeout=180
            )

            # Log response for debugging
            logger.info(f"DocStrange API Status: {response.status_code}")
            logger.info(f"DocStrange API Response: {response.text[:1000]}")

            response.raise_for_status()
            result = response.json()

            # Log full result details
            processing_status = result.get('processing_status', 'unknown')
            content = result.get('content', '')
            pages = result.get('pages_processed', 0)
            record_id = result.get('record_id')

            logger.info(f"API result: status={processing_status}, has_content={bool(content)}, content_length={len(content) if content else 0}, pages={pages}, record_id={record_id}")

            # If we got content, return it
            if content:
                logger.info("Got content from API response")
                return result

            # If processing is async and no content, try polling
            if processing_status == 'processing' and record_id:
                logger.info(f"Async processing detected, polling for record_id: {record_id}")
                try:
                    result = _poll_for_result(str(record_id))
                    if result.get('content'):
                        return result
                except Exception as poll_error:
                    logger.warning(f"Polling failed: {poll_error}")

            # If still no content, try alternative: wait and retry the same request
            if not result.get('content') and pages == 0:
                logger.info("No content received, waiting 5 seconds and retrying...")
                time.sleep(5)

                # Retry with fresh file handle
                with open(file_path, 'rb') as f2:
                    files2 = {'file': (filename, f2, 'application/pdf')}
                    response2 = requests.post(
                        API_URL,
                        headers=headers,
                        files=files2,
                        data=data,
                        timeout=180
                    )
                    if response2.status_code == 200:
                        result2 = response2.json()
                        logger.info(f"Retry result: status={result2.get('processing_status')}, has_content={bool(result2.get('content'))}")
                        if result2.get('content'):
                            return result2

            # Final check
            if not result.get('content'):
                logger.error(f"Failed to get content from API. Full response: {json.dumps(result, indent=2)}")
                raise ValueError(f"PDF processing returned no content. Status: {processing_status}, Pages: {pages}. Please check the file format.")

            return result

    except requests.exceptions.Timeout:
        logger.error(f"Request timeout for file: {file_path}")
        raise ValueError("PDF processing timed out. The file may be too large.")
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTPError: {e.response.text if hasattr(e, 'response') else str(e)}")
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
    logger.debug(f"Schema being sent to API: {json.dumps(invoice_schema, indent=2)}")

    # Use 'specified-json' output type with our invoice schema template
    result = _call_api(file_path, output_type='specified-json', schema=invoice_schema)

    # Log the response for debugging
    logger.info(f"Full API response keys: {result.keys() if isinstance(result, dict) else 'Not a dict'}")
    logger.debug(f"Full API response: {json.dumps(result, indent=2)[:1000]}")

    return result


def extract_invoice_data_debug(file_path: str, output_type: str = 'markdown'):
    """
    Debug extraction - try different output types to diagnose issues.

    Args:
        file_path: Path to the PDF file
        output_type: One of 'markdown', 'flat-json', 'html', 'csv', 'specified-json'

    Returns:
        Raw API result
    """
    logger.info(f"Debug extraction with output_type={output_type}")

    if output_type == 'specified-json':
        result = _call_api(file_path, output_type='specified-json', schema=invoice_schema)
    else:
        result = _call_api(file_path, output_type=output_type)

    logger.info(f"Debug result keys: {result.keys() if isinstance(result, dict) else 'Not a dict'}")
    logger.info(f"Debug result content length: {len(result.get('content', '')) if isinstance(result, dict) else 0}")

    return result