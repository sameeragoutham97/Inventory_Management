from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List, Dict, Tuple
from datetime import datetime
from ..models.inventory import Inventory


def save_inventory_items_to_db(
    db: Session,
    items_data: List[dict],
    user_id: int
) -> Dict[str, int]:
    """
    Save multiple inventory items to database with duplicate detection.
    Updates existing items and inserts new ones.

    Args:
        db: Database session
        items_data: List of inventory item dictionaries
        user_id: ID of the user who owns these items

    Returns:
        Dict with counts: {'new': int, 'updated': int, 'skipped': int}
    """
    if not items_data:
        return {'new': 0, 'updated': 0, 'skipped': 0}

    now = datetime.utcnow()
    new_items = []
    updated_count = 0
    skipped_count = 0

    # Get all existing inventory for this user to check duplicates
    # Build a lookup dict for fast checking: (ProductId, SupplierCode) -> Inventory object
    existing_items_query = db.query(Inventory).filter(Inventory.user_id == user_id)
    existing_items_dict = {
        (item.ProductId, item.SupplierCode): item
        for item in existing_items_query.all()
    }

    for item_data in items_data:
        ProductId = item_data.get("ProductId")
        SupplierCode = item_data.get("SupplierCode")

        # Skip items without ProductId or SupplierCode (can't determine uniqueness)
        if not ProductId or not SupplierCode:
            skipped_count += 1
            continue

        key = (ProductId, SupplierCode)

        if key in existing_items_dict:
            # Update existing item with new data (prices may have changed)
            existing_item = existing_items_dict[key]
            existing_item.ManufacturerSKU = item_data.get("ManufacturerSKU")
            existing_item.SupplierSKU = item_data.get("SupplierSKU")
            existing_item.ShortDescription = item_data.get("ShortDescription")
            existing_item.BuyPriceEx = item_data.get("BuyPriceEx")
            existing_item.POSPrice = item_data.get("POSPrice")
            existing_item.ProductType = item_data.get("ProductType")
            existing_item.row_number = item_data.get("row_number")
            existing_item.original_filename = item_data.get("original_filename")
            existing_item.upload_batch_id = item_data.get("upload_batch_id")
            existing_item.updated_at = now
            updated_count += 1
        else:
            # New item - prepare for bulk insert
            new_items.append({
                'user_id': user_id,
                'ProductId': ProductId,
                'ManufacturerSKU': item_data.get("ManufacturerSKU"),
                'SupplierSKU': item_data.get("SupplierSKU"),
                'ShortDescription': item_data.get("ShortDescription"),
                'BuyPriceEx': item_data.get("BuyPriceEx"),
                'POSPrice': item_data.get("POSPrice"),
                'ProductType': item_data.get("ProductType"),
                'SupplierCode': SupplierCode,
                'row_number': item_data.get("row_number"),
                'original_filename': item_data.get("original_filename"),
                'upload_batch_id': item_data.get("upload_batch_id"),
                'created_at': now,
                'updated_at': now
            })

    # Bulk insert new items for performance
    if new_items:
        db.bulk_insert_mappings(Inventory, new_items)

    db.commit()

    return {
        'new': len(new_items),
        'updated': updated_count,
        'skipped': skipped_count
    }


def get_inventory_by_id(db: Session, inventory_id: int) -> Inventory:
    """Get inventory item by ID"""
    return db.query(Inventory).filter(Inventory.id == inventory_id).first()


def get_all_inventory(db: Session, user_id: int, skip: int = 0, limit: int = 10000):
    """Get all inventory items for a specific user with pagination"""
    return db.query(Inventory).filter(Inventory.user_id == user_id).offset(skip).limit(limit).all()


def get_inventory_count(db: Session, user_id: int) -> int:
    """Get total count of inventory items for a specific user"""
    return db.query(Inventory).filter(Inventory.user_id == user_id).count()


def get_inventory_by_batch(db: Session, user_id: int, batch_id: str):
    """Get all inventory items from a specific upload batch"""
    return db.query(Inventory).filter(
        Inventory.user_id == user_id,
        Inventory.upload_batch_id == batch_id
    ).all()


def delete_inventory_item(db: Session, inventory_id: int) -> bool:
    """Delete a single inventory item"""
    item = get_inventory_by_id(db, inventory_id)
    if item:
        db.delete(item)
        db.commit()
        return True
    return False


def delete_inventory_batch(db: Session, user_id: int, batch_id: str) -> int:
    """Delete all inventory items from a specific upload batch. Returns count of deleted items."""
    items = get_inventory_by_batch(db, user_id, batch_id)
    count = len(items)
    for item in items:
        db.delete(item)
    db.commit()
    return count


def search_inventory(
    db: Session,
    user_id: int,
    product_id: str = None,
    supplier: str = None,
    skip: int = 0,
    limit: int = 10000
):
    """Search inventory by ProductId or SupplierCode/SupplierSKU"""
    query = db.query(Inventory).filter(Inventory.user_id == user_id)

    if product_id:
        query = query.filter(Inventory.ProductId.ilike(f"%{product_id}%"))

    if supplier:
        # Search in both SupplierCode and SupplierSKU
        query = query.filter(
            (Inventory.SupplierCode.ilike(f"%{supplier}%")) |
            (Inventory.SupplierSKU.ilike(f"%{supplier}%"))
        )

    return query.offset(skip).limit(limit).all()
