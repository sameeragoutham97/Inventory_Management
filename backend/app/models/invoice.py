from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)

    # User relationship
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Company information
    company_name = Column(String, nullable=True)

    # Order details
    order_reference = Column(String, nullable=True)
    order_no = Column(Integer, nullable=True)
    order_date = Column(Date, nullable=True)
    invoice_date = Column(Date, nullable=True)
    tax_invoice_no = Column(String, nullable=True)  # Keep full invoice number with separators

    # Totals
    amount_excl_gst = Column(Float, nullable=True)
    gst_rate = Column(Float, nullable=True)
    gst_amount = Column(Float, nullable=True)
    amount_incl_gst = Column(Float, nullable=True)

    # Payment terms
    due_date = Column(Date, nullable=True)

    # Metadata
    original_filename = Column(String, nullable=True)
    extracted_data = Column(Text, nullable=True)  # Store full JSON for reference
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship to invoice items
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Invoice(id={self.id}, company={self.company_name}, invoice_no={self.tax_invoice_no})>"


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)

    # Item details
    article = Column(String, nullable=True)  # Supplier's article/item number (alphanumeric)
    sku_code = Column(String, nullable=True)  # Customer's SKU code / EAN (Your Art. No. / EAN column)
    description = Column(String, nullable=True)
    quantity = Column(Float, nullable=True)
    unit_price_nzd = Column(Float, nullable=True)
    net_amount_nzd = Column(Float, nullable=True)

    # Relationship back to invoice
    invoice = relationship("Invoice", back_populates="items")

    def __repr__(self):
        return f"<InvoiceItem(id={self.id}, article={self.article}, description={self.description[:30]})>"