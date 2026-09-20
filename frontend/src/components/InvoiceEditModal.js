import React, { useState, useEffect } from 'react';
import { updateInvoice } from '../services/fileProcessor';

const inputClass =
  'w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500';

const InvoiceEditModal = ({ invoice, onClose, onSaved }) => {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  // Header fields
  const [companyName, setCompanyName] = useState(invoice.company_name || '');
  const [orderReference, setOrderReference] = useState(invoice.order_reference || '');
  const [orderNo, setOrderNo] = useState(invoice.order_no || '');
  const [orderDate, setOrderDate] = useState(invoice.order_date || '');
  const [invoiceDate, setInvoiceDate] = useState(invoice.invoice_date || '');
  const [taxInvoiceNo, setTaxInvoiceNo] = useState(invoice.tax_invoice_no || '');
  const [amountExclGst, setAmountExclGst] = useState(invoice.amount_excl_gst || '');
  const [gstRate, setGstRate] = useState(invoice.gst_rate || '');
  const [gstAmount, setGstAmount] = useState(invoice.gst_amount || '');
  const [amountInclGst, setAmountInclGst] = useState(invoice.amount_incl_gst || '');
  const [dueDate, setDueDate] = useState(invoice.due_date || '');

  // Line items
  const [items, setItems] = useState(
    (invoice.items || []).map((item) => ({
      article: item.article || '',
      sku_code: item.sku_code || '',
      description: item.description || '',
      quantity: item.quantity || '',
      unit_price_nzd: item.unit_price_nzd || '',
      net_amount_nzd: item.net_amount_nzd || '',
    }))
  );

  // Sync state when the invoice prop changes (e.g. full details load in after mount)
  useEffect(() => {
    setCompanyName(invoice.company_name || '');
    setOrderReference(invoice.order_reference || '');
    setOrderNo(invoice.order_no || '');
    setOrderDate(invoice.order_date || '');
    setInvoiceDate(invoice.invoice_date || '');
    setTaxInvoiceNo(invoice.tax_invoice_no || '');
    setAmountExclGst(invoice.amount_excl_gst || '');
    setGstRate(invoice.gst_rate || '');
    setGstAmount(invoice.gst_amount || '');
    setAmountInclGst(invoice.amount_incl_gst || '');
    setDueDate(invoice.due_date || '');
    setItems(
      (invoice.items || []).map((item) => ({
        article: item.article || '',
        sku_code: item.sku_code || '',
        description: item.description || '',
        quantity: item.quantity || '',
        unit_price_nzd: item.unit_price_nzd || '',
        net_amount_nzd: item.net_amount_nzd || '',
      }))
    );
  }, [invoice]);

  const updateItem = (index, field, value) => {
    const next = [...items];
    next[index][field] = value;
    setItems(next);
  };

  const addItem = () => {
    setItems([
      ...items,
      {
        article: '',
        sku_code: '',
        description: '',
        quantity: '',
        unit_price_nzd: '',
        net_amount_nzd: '',
      },
    ]);
  };

  const removeItem = (index) => {
    setItems(items.filter((_, i) => i !== index));
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      const payload = {
        company_name: companyName,
        order_reference: orderReference,
        order_no: orderNo,
        order_date: orderDate,
        invoice_date: invoiceDate,
        tax_invoice_no: taxInvoiceNo,
        amount_excl_gst: amountExclGst ? parseFloat(amountExclGst) : null,
        gst_rate: gstRate ? parseFloat(gstRate) : null,
        gst_amount: gstAmount ? parseFloat(gstAmount) : null,
        amount_incl_gst: amountInclGst ? parseFloat(amountInclGst) : null,
        due_date: dueDate,
        items: items.map((item) => ({
          article: item.article,
          sku_code: item.sku_code,
          description: item.description,
          quantity: item.quantity ? parseFloat(item.quantity) : null,
          unit_price_nzd: item.unit_price_nzd ? parseFloat(item.unit_price_nzd) : null,
          net_amount_nzd: item.net_amount_nzd ? parseFloat(item.net_amount_nzd) : null,
        })),
      };
      await updateInvoice(invoice.id, payload);
      if (onSaved) onSaved();
      if (onClose) onClose();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update invoice');
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm animate-fade-in"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-2xl shadow-card-hover border border-gray-100 w-full max-w-5xl max-h-[90vh] overflow-y-auto p-6 animate-slide-up"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-xl font-bold text-gray-900 font-display">Edit Invoice</h2>
            <p className="text-sm text-gray-500">
              {invoice.company_name || 'Unknown Company'} · {invoice.tax_invoice_no || 'N/A'}
            </p>
          </div>
          <button
            onClick={onClose}
            className="w-9 h-9 rounded-lg bg-gray-100 hover:bg-gray-200 flex items-center justify-center text-gray-600 text-xl transition-colors"
            title="Close"
          >
            ×
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-lg bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* Header fields */}
        <div className="mb-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-1">Invoice Details</h3>
          <p className="text-xs text-gray-400 mb-3">Edit the header information extracted from the invoice.</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Company Name</label>
              <input className={inputClass} value={companyName} onChange={(e) => setCompanyName(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Supplier / seller company name</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Tax Invoice No</label>
              <input className={inputClass} value={taxInvoiceNo} onChange={(e) => setTaxInvoiceNo(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Invoice number as printed on the document</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Order Reference</label>
              <input className={inputClass} value={orderReference} onChange={(e) => setOrderReference(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Your reference / PO number on the invoice</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Order No</label>
              <input className={inputClass} value={orderNo} onChange={(e) => setOrderNo(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Supplier's order number</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Order Date</label>
              <input type="date" className={inputClass} value={orderDate} onChange={(e) => setOrderDate(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Date the order was placed</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Invoice Date</label>
              <input type="date" className={inputClass} value={invoiceDate} onChange={(e) => setInvoiceDate(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Date the invoice was issued</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Due Date</label>
              <input type="date" className={inputClass} value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Payment due date</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Amount (excl. GST)</label>
              <input type="number" step="0.01" className={inputClass} value={amountExclGst} onChange={(e) => setAmountExclGst(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Subtotal before GST</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">GST Rate</label>
              <input type="number" step="0.01" className={inputClass} value={gstRate} onChange={(e) => setGstRate(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">GST percentage (e.g. 0.15)</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">GST Amount</label>
              <input type="number" step="0.01" className={inputClass} value={gstAmount} onChange={(e) => setGstAmount(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Total GST charged</p>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1">Total (incl. GST)</label>
              <input type="number" step="0.01" className={inputClass} value={amountInclGst} onChange={(e) => setAmountInclGst(e.target.value)} />
              <p className="text-[11px] text-gray-400 mt-1">Grand total including GST</p>
            </div>
          </div>
        </div>

        {/* Line items */}
        <div className="mb-5">
          <div className="flex items-center justify-between mb-1">
            <h3 className="text-sm font-semibold text-gray-700">Line Items ({items.length})</h3>
            <button
              onClick={addItem}
              className="text-sm font-medium text-brand-600 hover:text-brand-700"
            >
              + Add Item
            </button>
          </div>
          <p className="text-xs text-gray-400 mb-3">Edit the individual products or services listed on the invoice.</p>
          {items.length === 0 ? (
            <p className="text-sm text-gray-400">No line items.</p>
          ) : (
            <div className="space-y-3">
              {/* Column headings */}
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 px-3 pb-1 text-xs font-semibold text-gray-500">
                <span>Article</span>
                <span>SKU Code</span>
                <span>Description</span>
                <span>Qty</span>
                <span>Unit Price</span>
                <span>Net Amount</span>
              </div>
              {items.map((item, index) => (
                <div key={index} className="rounded-lg border border-gray-200 p-3">
                  <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
                    <input
                      className={inputClass}
                      placeholder="Article"
                      value={item.article}
                      onChange={(e) => updateItem(index, 'article', e.target.value)}
                    />
                    <input
                      className={inputClass}
                      placeholder="SKU Code"
                      value={item.sku_code}
                      onChange={(e) => updateItem(index, 'sku_code', e.target.value)}
                    />
                    <input
                      className={inputClass}
                      placeholder="Description"
                      value={item.description}
                      onChange={(e) => updateItem(index, 'description', e.target.value)}
                    />
                    <input
                      type="number"
                      step="0.01"
                      className={inputClass}
                      placeholder="Qty"
                      value={item.quantity}
                      onChange={(e) => updateItem(index, 'quantity', e.target.value)}
                    />
                    <input
                      type="number"
                      step="0.01"
                      className={inputClass}
                      placeholder="Unit Price"
                      value={item.unit_price_nzd}
                      onChange={(e) => updateItem(index, 'unit_price_nzd', e.target.value)}
                    />
                    <input
                      type="number"
                      step="0.01"
                      className={inputClass}
                      placeholder="Net Amount"
                      value={item.net_amount_nzd}
                      onChange={(e) => updateItem(index, 'net_amount_nzd', e.target.value)}
                    />
                  </div>
                  <button
                    onClick={() => removeItem(index)}
                    className="mt-2 text-xs font-medium text-red-600 hover:text-red-800"
                  >
                    Remove item
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-lg border border-gray-300 text-sm font-medium text-gray-700 hover:bg-gray-100 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-4 py-2 rounded-lg bg-brand-600 text-white text-sm font-medium hover:bg-brand-700 transition-colors disabled:opacity-50"
          >
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default InvoiceEditModal;