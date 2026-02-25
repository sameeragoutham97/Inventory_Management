import requests
import logging
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)

INVENTORY_API_BASE = "https://prdinfamsapi001.azure-api.net/v2.1/inventory"


def _build_headers(subscription_key: str, api_key: str) -> dict:
    """Build request headers from the caller-supplied (already decrypted) keys."""
    headers = {"Accept": "application/json"}
    if subscription_key:
        headers["Ocp-Apim-Subscription-Key"] = subscription_key
    if api_key:
        headers["x-api-key"] = api_key
    return headers


def _get_field(item: dict, *keys, default=None):
    """Try multiple field name variants and return the first match."""
    for key in keys:
        if key in item and item[key] is not None:
            return item[key]
    return default


def map_api_item(item: dict, batch_id: str, row_number: int) -> dict:
    """Map an API response item to inventory DB model fields."""
    return {
        "ProductId": str(_get_field(item, "product_id", "ProductId", "id") or ""),
        "ManufacturerSKU": _get_field(
            item, "sku", "manufacturer_sku", "ManufacturerSKU", "manufacturer_code"
        ),
        "SupplierSKU": _get_field(
            item, "supplier_sku", "SupplierSKU", "supplier_product_code"
        ),
        "ShortDescription": _get_field(
            item,
            "description",
            "short_description",
            "ShortDescription",
            "name",
            "product_name",
        ),
        "BuyPriceEx": _get_field(
            item, "buy_price_ex", "BuyPriceEx", "cost_price", "cost", "buy_price"
        ),
        "POSPrice": _get_field(
            item, "pos_price", "POSPrice", "sell_price", "price", "retail_price"
        ),
        "ProductType": _get_field(
            item, "product_type", "ProductType", "type", "category"
        ),
        # Default to "API" so the (ProductId, SupplierCode) unique key always has a value
        "SupplierCode": _get_field(
            item, "supplier_code", "SupplierCode", "supplier", "vendor_code"
        ) or "API",
        "row_number": row_number,
        "original_filename": "api_sync",
        "upload_batch_id": batch_id,
    }


def _extract_items(data) -> list:
    """Extract item list from various API response structures."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "items", "result", "products", "inventory", "records"):
            if key in data and isinstance(data[key], list):
                return data[key]
    return []


def _get_total(data) -> int:
    """Extract total record count from API response if present."""
    if isinstance(data, dict):
        for key in ("total_count", "total", "count", "total_records"):
            if key in data and isinstance(data[key], int):
                return data[key]
    return 0


def fetch_page(
    subscription_key: str,
    api_key: str,
    page_number: int = 1,
    page_size: int = 100,
) -> dict:
    """Fetch a single page of inventory from the external API."""
    response = requests.get(
        INVENTORY_API_BASE,
        headers=_build_headers(subscription_key, api_key),
        params={"page_number": page_number, "page_size": page_size},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def fetch_preview(subscription_key: str, api_key: str) -> dict:
    """Fetch the first page and return raw + mapped samples for review."""
    data = fetch_page(subscription_key, api_key, page_number=1, page_size=10)
    raw_items = _extract_items(data)
    batch_id = f"api_sync_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    mapped = [map_api_item(item, batch_id, i + 1) for i, item in enumerate(raw_items)]
    return {
        "raw_sample": raw_items[:3],
        "mapped_sample": mapped[:3],
        "total_from_api": _get_total(data),
        "page_size_returned": len(raw_items),
    }


def fetch_all(subscription_key: str, api_key: str, page_size: int = 100) -> tuple:
    """Fetch all inventory pages. Returns (mapped_items, batch_id)."""
    batch_id = (
        f"api_sync_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        f"_{uuid.uuid4().hex[:6]}"
    )
    all_items = []
    page = 1

    while True:
        logger.info(f"Fetching inventory API page {page}")
        data = fetch_page(subscription_key, api_key, page_number=page, page_size=page_size)
        items = _extract_items(data)

        if not items:
            break

        for idx, item in enumerate(items):
            mapped = map_api_item(item, batch_id, len(all_items) + idx + 1)
            all_items.append(mapped)

        logger.info(f"Page {page}: {len(items)} items (total so far: {len(all_items)})")

        # Last page reached when fewer items returned than requested
        if len(items) < page_size:
            break

        page += 1

    logger.info(f"API sync complete: {len(all_items)} total items, batch {batch_id}")
    return all_items, batch_id