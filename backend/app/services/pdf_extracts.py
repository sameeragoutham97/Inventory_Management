import os
import re
import requests
import time
import logging
from pathlib import Path
import json

logger = logging.getLogger(__name__)

API_KEY = os.getenv("DOCSTRANGE_API_KEY")
API_URL = "https://extraction-api.nanonets.com/api/v1/extract/sync"
API_URL_ASYNC = "https://extraction-api.nanonets.com/api/v1/extract/async"
API_URL_RESULTS = "https://extraction-api.nanonets.com/api/v1/extract/results/{record_id}"

# Polling configuration
MAX_POLL_ATTEMPTS = 30  # Maximum number of polling attempts
POLL_INTERVAL = 2  # Seconds between polls

# Map old output_type values to new output_format values
OUTPUT_FORMAT_MAP = {
    'markdown': 'markdown',
    'flat-json': 'json',
    'specified-json': 'json',
    'html': 'html',
    'csv': 'csv',
    'json': 'json',
}

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/
json_path = BASE_DIR / "templates" / "invoice_template.json"

with open(json_path, "r") as f:
    invoice_schema = json.load(f)


def _poll_for_result(record_id: str) -> dict:
    """Poll the API until processing is complete using the results endpoint."""
    headers = {'Authorization': f'Bearer {API_KEY}'}
    endpoint = API_URL_RESULTS.format(record_id=record_id)

    for attempt in range(MAX_POLL_ATTEMPTS):
        try:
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


def _normalize_api_response(result: dict) -> dict:
    """Normalize the new DocStrange API response into the format the rest of the code expects.

    The new /api/v1/extract/sync endpoint returns content nested under:
        result["result"]["json"]["content"]  (a dict with supplier/invoice/line_items/totals)

    The rest of the codebase expects the invoice data at:
        result["content"]  (a JSON string or dict)

    This function extracts the nested content and re-wraps it as result["content"].
    """
    if not isinstance(result, dict):
        return result

    # If content is already present at top level, nothing to do
    if result.get('content'):
        return result

    # New format: result["result"]["json"]["content"]
    inner = result.get('result')
    if isinstance(inner, dict):
        json_result = inner.get('json')
        if isinstance(json_result, dict) and json_result.get('content'):
            content = json_result['content']
            # Re-wrap as a JSON string (matching old format) so downstream parsing works
            result = dict(result)
            result['content'] = json.dumps(content)
            logger.info(f"Extracted content from new nested format (result.result.json.content)")
            return result

    # New format: result["result"]["markdown"] / ["html"] / ["csv"]
    if isinstance(inner, dict):
        for fmt in ('markdown', 'html', 'csv'):
            if inner.get(fmt):
                result = dict(result)
                result['content'] = inner[fmt]
                logger.info(f"Extracted content from new nested format (result.result.{fmt})")
                return result

    return result


def _call_api(file_path: str, output_type: str = 'flat-json', schema: dict = None):
    """Call DocStrange API via HTTP (new /api/v1/extract/sync endpoint)."""
    if not API_KEY:
        raise ValueError("DOCSTRANGE_API_KEY environment variable is required")

    headers = {'Authorization': f'Bearer {API_KEY}'}

    # Map old output_type to new output_format
    output_format = OUTPUT_FORMAT_MAP.get(output_type, output_type)

    try:
        with open(file_path, 'rb') as f:
            # Get filename for the upload
            filename = os.path.basename(file_path)

            # Use tuple format for file to include filename and content type
            files = {'file': (filename, f, 'application/pdf')}
            data = {'output_format': output_format}

            # Add schema via json_options if specified-json output type
            if output_type == 'specified-json' and schema:
                data['json_options'] = json.dumps({'schema': schema})

            logger.info(f"Calling DocStrange API: output_format={output_format}, file={filename}")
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

            # If sync endpoint returns 400 "exceeding the maximum limit", fall back to async
            if response.status_code == 400 and 'exceeding the maximum limit' in response.text:
                logger.info("Sync endpoint page limit exceeded — falling back to async endpoint")
                return _call_api_async(file_path, output_format=output_format, schema=schema)

            response.raise_for_status()
            result = response.json()

            # Normalize the new nested response format into the expected shape
            result = _normalize_api_response(result)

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
                    result = _normalize_api_response(result)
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
                        result2 = _normalize_api_response(result2)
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


def _call_api_async(file_path: str, output_format: str = 'json', schema: dict = None):
    """Call the DocStrange async endpoint and poll for the result."""
    if not API_KEY:
        raise ValueError("DOCSTRANGE_API_KEY environment variable is required")

    headers = {'Authorization': f'Bearer {API_KEY}'}

    with open(file_path, 'rb') as f:
        filename = os.path.basename(file_path)
        files = {'file': (filename, f, 'application/pdf')}
        data = {'output_format': output_format}

        if schema:
            data['json_options'] = json.dumps({'schema': schema})

        logger.info(f"Calling DocStrange async API: output_format={output_format}, file={filename}")

        response = requests.post(
            API_URL_ASYNC,
            headers=headers,
            files=files,
            data=data,
            timeout=180
        )

        logger.info(f"DocStrange async API Status: {response.status_code}")
        logger.info(f"DocStrange async API Response: {response.text[:1000]}")

        response.raise_for_status()
        result = response.json()

        record_id = result.get('record_id')
        if not record_id:
            raise ValueError(f"Async endpoint returned no record_id. Response: {json.dumps(result, indent=2)}")

        logger.info(f"Async extraction submitted, record_id: {record_id}")
        result = _poll_for_result(str(record_id))
        return _normalize_api_response(result)


def extract_pdf_to_markdown(file_path: str) -> str:
    result = _call_api(file_path, output_type='markdown')
    return result

def extract_pdf_to_json(file_path: str) -> str:
    result = _call_api(file_path, output_type='json')
    return result

def extract_pdf_to_html(file_path: str) -> str:
    result = _call_api(file_path, output_type='html')
    return result

def extract_pdf_to_csv(file_path: str) -> str:
    result = _call_api(file_path, output_type='csv')
    return result

def _unwrap_value_wrappers(data):
    """Recursively unwrap DocStrange value/page/confidence wrapper dicts to plain values.

    DocStrange's structured extraction sometimes returns every field as:
        {"value": <actual_value>, "page": N, "confidence": N}

    This function strips those wrappers throughout the entire nested structure so
    that the result looks like the plain JSON our normalisation code expects.
    """
    if isinstance(data, dict):
        # A value-wrapper dict has ≤3 keys, must include 'value', rest are metadata
        if (
            'value' in data
            and len(data) <= 3
            and all(k in ('value', 'page', 'confidence') for k in data)
        ):
            inner = data['value']
            return _unwrap_value_wrappers(inner) if inner is not None else None
        return {k: _unwrap_value_wrappers(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [_unwrap_value_wrappers(item) for item in data]
    return data


def _try_parse_truncated_json(s: str) -> dict:
    """Parse a JSON string that may be cut off mid-way through a large array.

    Tries a full parse first.  If that fails (truncated JSON), strips everything
    from the first '"line_items"' onward, closes any open braces, and retries.
    This lets us recover the header section even when line_items are cut off.
    """
    if not s or not isinstance(s, str):
        return {}
    s = s.strip()
    try:
        result = json.loads(s)
        return result if isinstance(result, dict) else {}
    except json.JSONDecodeError:
        pass

    for key in ['"line_items"', '"extraction_notes"']:
        idx = s.find(key)
        if idx > 0:
            partial = s[:idx].rstrip().rstrip(',')
            open_braces = partial.count('{') - partial.count('}')
            if 0 < open_braces <= 15:
                try:
                    result = json.loads(partial + '}' * open_braces)
                    if isinstance(result, dict):
                        logger.info(f"Parsed truncated _raw_response (salvaged header before {key})")
                        return result
                except json.JSONDecodeError:
                    pass
    return {}


def _normalize_raw_response_format(result: dict) -> dict:
    """Detect and flatten the _raw_response / value-page-confidence format.

    Recent DocStrange API calls sometimes store the full structured extraction
    inside a "_raw_response" key in the inner content dict, with every field
    wrapped as {"value": X, "page": N, "confidence": N}.

    Wire format:
        result["content"] =
            '{"content": {"_raw_response": "{...full JSON with wrappers...}",
                          "line_items": [...injected by fallback...],
                          "totals":     {...injected by fallback...}},
              "metadata": {...}}'

    This function:
    1. Detects the _raw_response key.
    2. Parses _raw_response (handles truncation at line_items).
    3. Unwraps all value/page/confidence wrappers.
    4. Rebuilds the inner content in the flat format invoice_service expects.
    5. Preserves any outer-level line_items / totals already injected by
       earlier fallback passes (they are preferred when they have more items).
    """
    content = result.get('content', '')
    if not isinstance(content, str) or not content.strip():
        return result

    try:
        clean = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
        clean = re.sub(r'##\s*Page\s*\d+\s*\n*', '', clean, flags=re.IGNORECASE).strip()
        outer = json.loads(clean)
    except (json.JSONDecodeError, AttributeError):
        return result

    # Locate the inner content dict (double-nested format)
    if 'content' in outer and isinstance(outer['content'], dict):
        inner = outer['content']
    else:
        inner = outer

    if '_raw_response' not in inner:
        return result  # Standard flat format — nothing to do

    logger.info("Detected _raw_response format — unwrapping value/page/confidence wrappers")

    raw_str = inner.get('_raw_response', '')
    raw_parsed = _try_parse_truncated_json(raw_str) if isinstance(raw_str, str) else {}
    merged = _unwrap_value_wrappers(raw_parsed) if raw_parsed else {}
    merged.pop('_raw_response', None)  # Never keep this key in the flat result

    # Line items: prefer whichever source is more complete
    outer_items = inner.get('line_items') or []
    raw_items   = merged.get('line_items') or []
    if outer_items and len(outer_items) >= len(raw_items):
        merged['line_items'] = outer_items
        logger.info(f"Using outer line_items ({len(outer_items)}) over _raw_response ({len(raw_items)})")
    else:
        logger.info(f"Using _raw_response line_items ({len(raw_items)})")

    # Totals: prefer outer (arithmetic fallback) when available
    outer_totals = inner.get('totals')
    if outer_totals and isinstance(outer_totals, dict):
        merged['totals'] = outer_totals
        logger.info(f"Using outer totals: {outer_totals}")
    elif not merged.get('totals'):
        logger.info("No totals in _raw_response or outer content — will use arithmetic fallback")

    # Rebuild the content string in the expected flat format
    if 'content' in outer and isinstance(outer['content'], dict):
        outer['content'] = merged
    else:
        outer = merged

    result = dict(result)
    result['content'] = json.dumps(outer)
    logger.info(f"_raw_response flattened — top-level keys: {list(merged.keys())}")
    return result


def _extract_totals_by_gst_arithmetic(text: str) -> dict:
    """
    Find (subtotal, gst, total) by pure arithmetic — no text label matching.

    For any NZ invoice with 15% GST the three totals must satisfy:
        gst   ≈ subtotal × 0.15
        total ≈ subtotal + gst

    Strategy:
    1. Collect all dollar amounts from the LAST 3 000 chars of the markdown
       (the last page is where totals always appear).
    2. Walk amounts from largest to smallest.  The actual totals are always
       the three largest amounts that form a valid GST triple.
    3. Return the first matching triple, or {} if none is found.

    This is supplier-agnostic — it works for LEGO, Mattel, Holdson, etc.
    without depending on label wording or table formatting.
    """
    scan_text = text[-3000:] if len(text) > 3000 else text

    raw = re.findall(r'[\d,]+\.\d{2}', scan_text)
    amounts = sorted(
        {float(v.replace(',', '')) for v in raw if float(v.replace(',', '')) > 0},
        reverse=True,
    )

    GST_RATE = 0.15
    TOLERANCE = 0.02  # 2-cent rounding tolerance

    for subtotal in amounts:
        expected_gst   = round(subtotal * GST_RATE, 2)
        expected_total = round(subtotal + expected_gst, 2)

        gst_match   = next((v for v in amounts if v != subtotal and abs(v - expected_gst)   <= TOLERANCE), None)
        total_match = next((v for v in amounts if v != subtotal and abs(v - expected_total) <= TOLERANCE), None)

        if gst_match is not None and total_match is not None and gst_match != total_match:
            return {
                'total_amount_excl_gst': subtotal,
                'gst_amount':            gst_match,
                'total_amount_incl_gst': total_match,
            }

    return {}


def _extract_totals_from_text(text: str) -> dict:
    """Extract invoice totals from raw markdown text.

    Primary method: GST arithmetic (supplier-agnostic, format-agnostic).
    Fallback: simple regex for corner cases where arithmetic fails.
    """
    # --- Primary: arithmetic ---
    result = _extract_totals_by_gst_arithmetic(text)
    if result:
        logger.info(f"Totals recovered via GST arithmetic: {result}")
        return result

    # --- Fallback: regex label matching ---
    _SEP = r'\s*(?:[|:]\s*|[ \t]{2,})\$?'
    _AMT = r'([\d,]+\.\d{2})'
    patterns = {
        'total_amount_excl_gst': [
            rf'goods\s+value{_SEP}{_AMT}',
            rf'total\s+excl?\.?\s*gst{_SEP}{_AMT}',
            rf'total\s+ex\.?\s*gst{_SEP}{_AMT}',
            rf'subtotal{_SEP}{_AMT}',
        ],
        'gst_amount': [
            rf'gst\s+\d+\.?\d*\s*%{_SEP}{_AMT}',
            rf'gst\s+amount{_SEP}{_AMT}',
        ],
        'total_amount_incl_gst': [
            rf'invoice\s+total{_SEP}{_AMT}',
            rf'total\s+incl?\.?\s*gst{_SEP}{_AMT}',
            rf'total\s+amount\s+payable{_SEP}{_AMT}',
            rf'amount\s+(?:due|payable){_SEP}{_AMT}',
        ],
    }
    totals = {}
    for field, pats in patterns.items():
        for pat in pats:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                try:
                    v = float(m.group(1).replace(',', ''))
                    if v > 0:
                        totals[field] = v
                        break
                except (ValueError, IndexError):
                    continue
    if totals:
        logger.info(f"Totals recovered via regex fallback: {totals}")
    return totals


def _parse_content_dict(content) -> dict:
    """Parse the API content value into a dict, handling string and dict inputs.
    Unwraps double-nested format: {"content": {...invoice...}, "metadata": {...}} → inner dict.
    """
    content_dict = {}
    if isinstance(content, str) and content.strip():
        try:
            clean = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
            clean = re.sub(r'##\s*Page\s*\d+\s*\n*', '', clean, flags=re.IGNORECASE).strip()
            content_dict = json.loads(clean)
        except (json.JSONDecodeError, AttributeError):
            return {}
    elif isinstance(content, dict):
        content_dict = content

    # Unwrap double-nested format: {"content": {...invoice data...}, "metadata": {...}}
    if "content" in content_dict and isinstance(content_dict["content"], dict):
        return content_dict["content"]
    return content_dict


def _check_has_totals(content) -> bool:
    """Return True if the API result content already contains non-null totals."""
    invoice_dict = _parse_content_dict(content)
    totals = invoice_dict.get('totals', {})
    if not isinstance(totals, dict):
        return False
    return any(
        v is not None and v != 0
        for k, v in totals.items()
        if k not in ('currency',) and not isinstance(v, str)
    )


def _check_has_line_items(content) -> bool:
    """Return True if the API result content contains at least one line item."""
    invoice_dict = _parse_content_dict(content)
    items = invoice_dict.get('line_items', [])
    return isinstance(items, list) and len(items) > 0


def _check_has_header_data(content) -> bool:
    """Return True if the API result has meaningful invoice header data.

    Checks for at least one of: invoice_number, invoice_date, or supplier name.
    When all three are absent it strongly suggests the specified-json call
    failed to extract page-1 header content for this PDF.
    """
    invoice_dict = _parse_content_dict(content)
    invoice_section = invoice_dict.get('invoice') or {}
    supplier_section = invoice_dict.get('supplier') or {}
    return bool(
        (isinstance(invoice_section, dict) and (
            invoice_section.get('invoice_number') or
            invoice_section.get('invoice_date')
        )) or
        (isinstance(supplier_section, dict) and supplier_section.get('name'))
    )


def _extract_header_from_text(text: str) -> dict:
    """Extract key invoice header fields from raw markdown text.

    Scans only the FIRST 3 000 characters (the header is always at the top
    of the document; product tables come later).

    Returns a dict shaped like the inner invoice content dict, e.g.:
        {
            "invoice": {"invoice_number": "...", "invoice_date": "...", ...},
        }
    Only fields that are actually found are included.
    """
    # Header is always in the first portion of the document
    scan_text = text[:3000] if len(text) > 3000 else text

    invoice_section = {}

    # --- Tax Invoice Number ---
    for pat in [
        r'Tax\s+Invoice\s+No\.?\s*:?\s*([\d][\d\-/]+)',
        r'Invoice\s+No\.?\s*:?\s*([\d][\d\-/]+)',
        r'Invoice\s*#\s*:?\s*([\d][\d\-/]+)',
    ]:
        m = re.search(pat, scan_text, re.IGNORECASE)
        if m:
            invoice_section['invoice_number'] = m.group(1).strip()
            break

    # --- Date value pattern (reused below) ---
    _DATE = r'(\d{1,2}[-/\.]\w+[-/\.]\d{2,4}|\d{4}-\d{2}-\d{2}|\d{1,2}\s+\w{3,9}\s+\d{4})'

    # --- Invoice Date ---
    for pat in [
        rf'Invoice\s+Date\s*:?\s*{_DATE}',
        rf'(?<!\w)Date\s*:?\s*{_DATE}',
    ]:
        m = re.search(pat, scan_text, re.IGNORECASE)
        if m:
            invoice_section['invoice_date'] = m.group(1).strip()
            break

    # --- Order / Customer Order Reference ---
    for pat in [
        r'Customer\s+Order\s+Ref\.?\s*:?\s*([A-Z0-9][\w\-/]{2,})',
        r'Your\s+Order(?:\s+No\.?)?\s*:?\s*([A-Z0-9][\w\-/]{2,})',
        r'Customer\s+PO\s*(?:No\.?|Number)?\s*:?\s*([A-Z0-9][\w\-/]{2,})',
        r'Order\s+No\.?\s*:?\s*([A-Z0-9][\w\-/]{2,})',
        r'PO\s*(?:No\.?|Number)\s*:?\s*([A-Z0-9][\w\-/]{2,})',
    ]:
        m = re.search(pat, scan_text, re.IGNORECASE)
        if m:
            val = m.group(1).strip()
            # Sanity check: skip very short values that are likely noise
            if len(val) >= 3:
                invoice_section['customer_order_reference'] = val
                break

    # --- Customer Number ---
    for pat in [
        r'Customer\s+No\.?\s*:?\s*(\d{3,})',
        r'Customer\s*#\s*:?\s*(\d{3,})',
        r'Cust(?:omer)?\s+No\.?\s*:?\s*(\d{3,})',
    ]:
        m = re.search(pat, scan_text, re.IGNORECASE)
        if m:
            invoice_section['customer_number'] = m.group(1).strip()
            break

    # --- Due Date ---
    for pat in [
        rf'Due\s+Date\s*:?\s*{_DATE}',
        rf'Payment\s+Due\s*:?\s*{_DATE}',
    ]:
        m = re.search(pat, scan_text, re.IGNORECASE)
        if m:
            invoice_section['due_date'] = m.group(1).strip()
            break

    result = {}
    if invoice_section:
        result['invoice'] = invoice_section
        logger.info(f"Recovered header from markdown: {invoice_section}")

    return result


def _inject_header_into_result(result: dict, header_data: dict) -> dict:
    """Merge fallback header data into the API result (only fills missing/null values).

    Works the same way as _inject_totals_into_result — targets the INNER
    content dict to survive the double-nested unwrapping in invoice_service.
    """
    content = result.get('content', '')
    try:
        if isinstance(content, str) and content.strip():
            clean = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
            clean = re.sub(r'##\s*Page\s*\d+\s*\n*', '', clean, flags=re.IGNORECASE).strip()
            outer = json.loads(clean)
            target = outer["content"] if "content" in outer and isinstance(outer["content"], dict) else outer

            for section_key, section_data in header_data.items():
                if not isinstance(section_data, dict):
                    continue
                existing = target.get(section_key)
                if existing is None:
                    target[section_key] = section_data
                elif isinstance(existing, dict):
                    for field, value in section_data.items():
                        if existing.get(field) is None and value:
                            existing[field] = value

            result = dict(result)
            result['content'] = json.dumps(outer)
        elif isinstance(content, dict):
            target = content["content"] if "content" in content and isinstance(content["content"], dict) else content
            for section_key, section_data in header_data.items():
                if not isinstance(section_data, dict):
                    continue
                existing = target.get(section_key)
                if existing is None:
                    target[section_key] = section_data
                elif isinstance(existing, dict):
                    for field, value in section_data.items():
                        if existing.get(field) is None and value:
                            existing[field] = value
    except (json.JSONDecodeError, AttributeError) as e:
        logger.warning(f"Could not inject header data into result: {e}")
    return result


def _extract_line_items_from_html(html_text: str) -> list:
    """
    Extract line items by parsing HTML <table> elements in the markdown.
    Used when specified-json misses line items (e.g. all items on page 2).

    Identifies the product table by requiring BOTH an article-like column
    AND a price/amount column in the headers. Skips header/reference tables.
    """
    tables = re.findall(r'<table[^>]*>.*?</table>', html_text, re.DOTALL | re.IGNORECASE)
    all_items = []

    for table_html in tables:
        # Parse <th> headers
        headers_raw = re.findall(r'<th[^>]*>(.*?)</th>', table_html, re.DOTALL | re.IGNORECASE)
        headers = [re.sub(r'<[^>]+>', '', h).strip().lower().replace('\n', ' ') for h in headers_raw]

        if not headers:
            continue

        # Must look like a product table
        has_article = any(any(k in h for k in ['article', 'item', 'material', 'art. no', 'product code', 'code']) for h in headers)
        has_price   = any(any(k in h for k in ['price', 'amount', 'value', 'net']) for h in headers)

        if not has_article or not has_price:
            continue

        # Map column index → field name (first match wins)
        col_map = {}
        for i, h in enumerate(headers):
            if 'article' in h or 'art. no' in h or 'art no' in h or 'material' in h:
                col_map.setdefault('article', i)
            if 'description' in h or 'product name' in h or 'name' in h:
                col_map.setdefault('description', i)
            if 'ean' in h or 'barcode' in h or 'your art' in h or 'gtin' in h or 'upc' in h:
                col_map.setdefault('ean', i)
            if 'qty' in h or 'quantity' in h or 'units' in h or 'inv. qty' in h:
                col_map.setdefault('quantity', i)
            if 'unit' in h and ('price' in h or 'net' in h):
                col_map.setdefault('unit_price', i)
            if 'net amount' in h or 'line total' in h or 'extended' in h:
                col_map.setdefault('net_amount', i)
            elif 'amount' in h or ('net' in h and 'unit' not in h):
                col_map.setdefault('net_amount', i)

        # Parse tbody rows
        tbody = re.search(r'<tbody[^>]*>(.*?)</tbody>', table_html, re.DOTALL | re.IGNORECASE)
        body_html = tbody.group(1) if tbody else table_html
        rows = re.findall(r'<tr[^>]*>(.*?)</tr>', body_html, re.DOTALL | re.IGNORECASE)

        items = []
        for row in rows:
            cells_raw = re.findall(r'<td[^>]*>(.*?)</td>', row, re.DOTALL | re.IGNORECASE)
            if not cells_raw:
                continue
            cells = [re.sub(r'<[^>]+>', '', c).strip().replace('\n', ' ') for c in cells_raw]

            def _cell(key):
                idx = col_map.get(key)
                return cells[idx].strip() if idx is not None and idx < len(cells) else None

            def _num(val):
                if not val:
                    return None
                try:
                    return float(val.replace(',', '').strip())
                except ValueError:
                    return None

            article     = _cell('article')
            description = _cell('description')
            ean         = _cell('ean')
            quantity    = _num(_cell('quantity'))
            unit_price  = _num(_cell('unit_price'))
            net_amount  = _num(_cell('net_amount'))

            # If net_amount is missing but we have unit_price and quantity, calculate it
            if net_amount is None and unit_price is not None and quantity is not None:
                net_amount = round(unit_price * quantity, 2)

            # --- Filter out non-product rows ---
            # Real product article codes:
            #   • Always contain at least one digit  (e.g. "6526776", "21588")
            #   • Never contain spaces               (they are compact machine codes)
            #   • Never contain colons               (those are label/value separators)
            #   • Are short (≤ 30 chars)
            # Rows that fail these checks are header repetitions, totals rows, or
            # reference text rows like "Your Order Reference: Jurassic, Icons & Minecraft…"
            article_str = str(article).strip() if article else ''
            if (
                not article_str
                or not any(c.isdigit() for c in article_str)
                or ' ' in article_str
                or ':' in article_str
                or len(article_str) > 30
            ):
                continue

            items.append({
                'article_number': article,
                'ean_barcode':    ean,
                'description':    description,
                'quantity':       quantity,
                'unit_price':     unit_price,
                'net_amount':     net_amount,
            })

        if items:
            logger.info(f"Extracted {len(items)} line items from HTML table (headers: {headers})")
            all_items.extend(items)

    if all_items:
        # Deduplicate by article_number in case the same item appeared in multiple tables
        seen = set()
        unique = []
        for item in all_items:
            key = (item.get('article_number'), item.get('description'))
            if key not in seen:
                seen.add(key)
                unique.append(item)
        logger.info(f"Total line items extracted from HTML: {len(unique)}")
        return unique

    return []


def _inject_line_items_into_result(result: dict, line_items: list) -> dict:
    """Inject extracted line items into the inner invoice content dict."""
    content = result.get('content', '')
    try:
        if isinstance(content, str) and content.strip():
            clean = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
            clean = re.sub(r'##\s*Page\s*\d+\s*\n*', '', clean, flags=re.IGNORECASE).strip()
            outer = json.loads(clean)
            target = outer["content"] if "content" in outer and isinstance(outer["content"], dict) else outer
            if not target.get('line_items'):
                target['line_items'] = line_items
            result = dict(result)
            result['content'] = json.dumps(outer)
        elif isinstance(content, dict):
            target = content["content"] if "content" in content and isinstance(content["content"], dict) else content
            if not target.get('line_items'):
                target['line_items'] = line_items
    except (json.JSONDecodeError, AttributeError) as e:
        logger.warning(f"Could not inject line items into result: {e}")
    return result


def _inject_totals_into_result(result: dict, totals: dict) -> dict:
    """Merge fallback totals into the API result content (only fills missing values).
    Handles double-nested format: the outer content string wraps {"content": {...invoice...}, "metadata": {...}}.
    Totals must be injected into the INNER content dict, not the outer wrapper.
    """
    content = result.get('content', '')
    try:
        if isinstance(content, str) and content.strip():
            clean = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
            clean = re.sub(r'##\s*Page\s*\d+\s*\n*', '', clean, flags=re.IGNORECASE).strip()
            outer = json.loads(clean)

            # Determine the actual invoice dict to inject into:
            # Double-nested: {"content": {...invoice...}, "metadata": {...}} → inject into outer["content"]
            # Flat: {...invoice fields...} → inject directly
            if "content" in outer and isinstance(outer["content"], dict):
                target = outer["content"]
            else:
                target = outer

            existing = target.get('totals') or {}
            for k, v in totals.items():
                if existing.get(k) is None:
                    existing[k] = v
            target['totals'] = existing

            result = dict(result)
            result['content'] = json.dumps(outer)
        elif isinstance(content, dict):
            if "content" in content and isinstance(content["content"], dict):
                target = content["content"]
            else:
                target = content
            existing = target.get('totals') or {}
            for k, v in totals.items():
                if existing.get(k) is None:
                    existing[k] = v
            target['totals'] = existing
    except (json.JSONDecodeError, AttributeError) as e:
        logger.warning(f"Could not inject fallback totals into result: {e}")
    return result


def extract_invoice_data(file_path: str):
    """Extract invoice data using JSON schema"""
    # Log the schema being sent
    logger.debug(f"Schema being sent to API: {json.dumps(invoice_schema, indent=2)}")

    # Use 'specified-json' output type with our invoice schema template
    result = _call_api(file_path, output_type='specified-json', schema=invoice_schema)

    # DocStrange sometimes returns structured data wrapped in value/page/confidence
    # objects inside a "_raw_response" key.  Flatten it to the plain format that
    # invoice_service.py expects before running any completeness checks.
    result = _normalize_raw_response_format(result)

    # For multi-page PDFs the specified-json call sometimes misses totals and/or
    # line items (e.g. when everything is on page 2). Fetch the full markdown once
    # and use it to recover whatever is missing.
    raw_content    = result.get('content', '')
    missing_totals = not _check_has_totals(raw_content)
    missing_items  = not _check_has_line_items(raw_content)
    missing_header = not _check_has_header_data(raw_content)

    if missing_totals or missing_items or missing_header:
        logger.info(
            f"Incomplete specified-json response "
            f"(missing_totals={missing_totals}, missing_items={missing_items}, "
            f"missing_header={missing_header}) "
            f"— fetching markdown to recover missing data..."
        )
        try:
            md_result = _call_api(file_path, output_type='markdown')
            md_text   = md_result.get('content', '')
            if md_text:
                if missing_totals:
                    fallback_totals = _extract_totals_from_text(md_text)
                    if fallback_totals:
                        result = _inject_totals_into_result(result, fallback_totals)
                    else:
                        logger.warning("Could not recover totals from markdown")

                if missing_items:
                    fallback_items = _extract_line_items_from_html(md_text)
                    if fallback_items:
                        result = _inject_line_items_into_result(result, fallback_items)
                    else:
                        logger.warning(
                            "Could not extract line items from markdown — "
                            "PDF may use an unrecognised table format"
                        )

                if missing_header:
                    fallback_header = _extract_header_from_text(md_text)
                    if fallback_header:
                        result = _inject_header_into_result(result, fallback_header)
                    else:
                        logger.warning("Could not recover header data from markdown")
        except Exception as e:
            logger.warning(f"Markdown fallback failed: {e}")

    # Log the response for debugging
    logger.info(f"Full API response keys: {result.keys() if isinstance(result, dict) else 'Not a dict'}")
    logger.debug(f"Full API response: {json.dumps(result, indent=2)[:1000]}")

    return result


def extract_invoice_data_debug(file_path: str, output_type: str = 'markdown'):
    """
    Debug extraction - try different output types to diagnose issues.

    Args:
        file_path: Path to the PDF file
        output_type: One of 'markdown', 'json', 'html', 'csv', 'specified-json'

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