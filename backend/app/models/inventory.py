from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, UniqueConstraint, Index
from datetime import datetime
from ..core.database import Base


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)

    # User relationship
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Excel columns - Using exact names from Excel file (Row 10 headers, data from Row 11)
    ProductId = Column(String, nullable=True, index=True)
    ManufacturerSKU = Column(String, nullable=True)
    SupplierSKU = Column(String, nullable=True, index=True)
    ShortDescription = Column(String, nullable=True)
    BuyPriceEx = Column(Float, nullable=True)
    POSPrice = Column(Float, nullable=True)
    ProductType = Column(String, nullable=True)
    SupplierCode = Column(String, nullable=True, index=True)

    # Row number from Excel (starting from Row 11)
    row_number = Column(Integer, nullable=True)

    # Metadata
    original_filename = Column(String, nullable=True)
    upload_batch_id = Column(String, nullable=True)  # To track items from same upload
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Composite unique constraint: same ProductId from same SupplierCode for same user is a duplicate
    __table_args__ = (
        UniqueConstraint('user_id', 'ProductId', 'SupplierCode', name='uix_user_product_supplier'),
        Index('idx_user_product', 'user_id', 'ProductId'),
        Index('idx_user_supplier_sku', 'user_id', 'SupplierSKU'),
    )

    def __repr__(self):
        return f"<Inventory(id={self.id}, ProductId={self.ProductId}, SupplierCode={self.SupplierCode})>"
