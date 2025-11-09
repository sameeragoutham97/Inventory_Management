from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class InventoryItemCreate(BaseModel):
    product_id: Optional[str] = None
    supplier_product_id: Optional[str] = None
    price_pos: Optional[float] = None
    supplier: Optional[str] = None
    supplier_code: Optional[str] = None
    cost_price_ex: Optional[float] = None


class InventoryItemResponse(BaseModel):
    id: int
    user_id: int
    product_id: Optional[str]
    supplier_product_id: Optional[str]
    price_pos: Optional[float]
    supplier: Optional[str]
    supplier_code: Optional[str]
    cost_price_ex: Optional[float]
    original_filename: Optional[str]
    upload_batch_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InventoryUploadResponse(BaseModel):
    success: bool
    message: str
    total_rows: int
    imported_rows: int
    skipped_rows: int
    inventory_ids: list[int]
    errors: list[str] = []
