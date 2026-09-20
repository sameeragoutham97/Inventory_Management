import React, { useState, useEffect } from 'react';
import { fetchInvoices, fetchInvoiceById, deleteInvoice } from '../services/fileProcessor';
import InvoiceUploadModal from '../components/InvoiceUploadModal';

const InvoicesPage = () => {
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedInvoice, setSelectedInvoice] = useState(null);
  const [showDetails, setShowDetails] = useState(false);
  const [showUploadModal, setShowUploadModal] = useState(false);

  useEffect(() => {
    loadInvoices();
  }, []);

  const loadInvoices = async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchInvoices();
      setInvoices(response.invoices || []);
    } catch (err) {
      setError('Failed to load invoices. Please try again.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetails = async (invoiceId) => {
    try {
      const response = await fetchInvoiceById(invoiceId);
      console.log('Invoice response:', response);
      console.log('Invoice items:', response.invoice?.items);
      setSelectedInvoice(response.invoice);
      setShowDetails(true);
    } catch (err) {
      alert('Failed to load invoice details');
      console.error(err);
    }
  };

  const handleDelete = async (invoiceId) => {
    if (!window.confirm('Are you sure you want to delete this invoice?')) {
      return;
    }

    try {
      await deleteInvoice(invoiceId);
      alert('Invoice deleted successfully');
      loadInvoices();
      if (selectedInvoice && selectedInvoice.id === invoiceId) {
        setShowDetails(false);
        setSelectedInvoice(null);
      }
    } catch (err) {
      alert('Failed to delete invoice');
      console.error(err);
    }
  };

  const formatCurrency = (amount) => {
    return amount ? `$${parseFloat(amount).toFixed(2)}` : 'N/A';
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString();
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 py-12 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="text-center">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600"></div>
            <p className="mt-4 text-gray-600">Loading invoices...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 py-12 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
            <p className="text-red-600">{error}</p>
            <button
              onClick={loadInvoices}
              className="mt-4 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 py-12 px-4">
      <div className="max-w-7xl mx-auto">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold text-gray-800 mb-2">Invoices Database</h1>
            <p className="text-gray-600">View and manage all processed invoices</p>
          </div>
          <button
            onClick={() => setShowUploadModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-brand-600 to-brand-700 text-white text-sm font-semibold rounded-lg hover:shadow-glow transition-all"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 4a2 2 0 012-2h2a2 2 0 012 2v6a2 2 0 00-2 2H4a2 2 0 00-2-2v-6a2 2 0 012-2m0 0V9a2 2 0 012-2h2a2 2 0 012 2v6a2 2 0 00-2 2H4a2 2 0 00-2-2v-6a2 2 0 012-2" />
            </svg>
            Upload Invoice
          </button>
        </div>

        {invoices.length === 0 ? (
          <div className="bg-white rounded-lg shadow-md p-12 text-center">
            <svg
              className="mx-auto h-12 w-12 text-gray-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
            <h3 className="mt-2 text-xl font-medium text-gray-900">No invoices yet</h3>
            <p className="mt-1 text-gray-500">
              Upload PDFs to start extracting and storing invoice data.
            </p>
            <div className="mt-6">
              <a
                href="/upload"
                className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700"
              >
                Upload Invoices
              </a>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Invoice List */}
            <div className="bg-white rounded-lg shadow-md overflow-hidden">
              <div className="bg-indigo-600 px-6 py-4">
                <h2 className="text-xl font-semibold text-white">
                  All Invoices ({invoices.length})
                </h2>
              </div>
              <div className="divide-y divide-gray-200 max-h-[600px] overflow-y-auto">
                {invoices.map((invoice) => (
                  <div
                    key={invoice.id}
                    className={`p-4 hover:bg-gray-50 cursor-pointer transition-colors ${
                      selectedInvoice && selectedInvoice.id === invoice.id
                        ? 'bg-indigo-50'
                        : ''
                    }`}
                    onClick={() => handleViewDetails(invoice.id)}
                  >
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <h3 className="text-lg font-semibold text-gray-800">
                          {invoice.company_name || 'Unknown Company'}
                        </h3>
                        <p className="text-sm text-gray-600 mt-1">
                          Invoice #{invoice.tax_invoice_no || 'N/A'}
                        </p>
                        <div className="mt-2 flex items-center gap-4 text-sm text-gray-500">
                          <span>{formatDate(invoice.invoice_date)}</span>
                          <span className="font-semibold text-green-600">
                            {formatCurrency(invoice.amount_incl_gst)}
                          </span>
                        </div>
                        <p className="text-xs text-gray-400 mt-2">
                          {invoice.items_count} item(s) • {invoice.original_filename}
                        </p>
                      </div>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(invoice.id);
                        }}
                        className="ml-2 text-red-600 hover:text-red-800"
                        title="Delete invoice"
                      >
                        <svg
                          className="h-5 w-5"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                          />
                        </svg>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Invoice Details */}
            <div className="bg-white rounded-lg shadow-md overflow-hidden">
              <div className="bg-gray-800 px-6 py-4">
                <h2 className="text-xl font-semibold text-white">Invoice Details</h2>
              </div>
              {!showDetails ? (
                <div className="p-12 text-center text-gray-500">
                  <svg
                    className="mx-auto h-12 w-12 text-gray-400"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                    />
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
                    />
                  </svg>
                  <p className="mt-2">Select an invoice to view details</p>
                </div>
              ) : (
                <div className="p-6 max-h-[600px] overflow-y-auto">
                  {/* Company Info */}
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-800 mb-3">
                      Company Information
                    </h3>
                    <p className="text-gray-700">{selectedInvoice.company_name}</p>
                  </div>

                  {/* Order Details */}
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-800 mb-3">
                      Order Details
                    </h3>
                    <div className="grid grid-cols-2 gap-3 text-sm">
                      <div>
                        <span className="text-gray-500">Order Reference:</span>
                        <p className="font-medium">{selectedInvoice.order_reference || 'N/A'}</p>
                      </div>
                      <div>
                        <span className="text-gray-500">Order No:</span>
                        <p className="font-medium">{selectedInvoice.order_no || 'N/A'}</p>
                      </div>
                      <div>
                        <span className="text-gray-500">Order Date:</span>
                        <p className="font-medium">{formatDate(selectedInvoice.order_date)}</p>
                      </div>
                      <div>
                        <span className="text-gray-500">Invoice Date:</span>
                        <p className="font-medium">{formatDate(selectedInvoice.invoice_date)}</p>
                      </div>
                      <div>
                        <span className="text-gray-500">Tax Invoice No:</span>
                        <p className="font-medium">{selectedInvoice.tax_invoice_no || 'N/A'}</p>
                      </div>
                      <div>
                        <span className="text-gray-500">Due Date:</span>
                        <p className="font-medium">{formatDate(selectedInvoice.due_date)}</p>
                      </div>
                    </div>
                  </div>

                  {/* Items */}
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-800 mb-3">Line Items</h3>
                    <div className="overflow-x-auto">
                      <table className="min-w-full divide-y divide-gray-200">
                        <thead className="bg-gray-50">
                          <tr>
                            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">
                              Article
                            </th>
                            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">
                              SKU Code
                            </th>
                            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">
                              Description
                            </th>
                            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">
                              Qty
                            </th>
                            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">
                              Unit Price
                            </th>
                            <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">
                              Amount
                            </th>
                          </tr>
                        </thead>
                        <tbody className="bg-white divide-y divide-gray-200">
                          {selectedInvoice.items.map((item) => (
                            <tr key={item.id}>
                              <td className="px-3 py-2 text-sm text-gray-900">
                                {item.article || 'N/A'}
                              </td>
                              <td className="px-3 py-2 text-sm text-gray-900">
                                {item.sku_code || 'N/A'}
                              </td>
                              <td className="px-3 py-2 text-sm text-gray-900">
                                {item.description}
                              </td>
                              <td className="px-3 py-2 text-sm text-gray-900">
                                {item.quantity}
                              </td>
                              <td className="px-3 py-2 text-sm text-gray-900">
                                {formatCurrency(item.unit_price_nzd)}
                              </td>
                              <td className="px-3 py-2 text-sm text-gray-900">
                                {formatCurrency(item.net_amount_nzd)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Totals */}
                  <div className="border-t pt-4">
                    <h3 className="text-lg font-semibold text-gray-800 mb-3">Totals</h3>
                    <div className="space-y-2 text-sm">
                      <div className="flex justify-between">
                        <span className="text-gray-600">Amount (excl. GST):</span>
                        <span className="font-medium">
                          {formatCurrency(selectedInvoice.amount_excl_gst)}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-600">
                          GST ({selectedInvoice.gst_rate ? `${selectedInvoice.gst_rate * 100}%` : 'N/A'}):
                        </span>
                        <span className="font-medium">
                          {formatCurrency(selectedInvoice.gst_amount)}
                        </span>
                      </div>
                      <div className="flex justify-between text-lg font-bold border-t pt-2">
                        <span className="text-gray-800">Total (incl. GST):</span>
                        <span className="text-green-600">
                          {formatCurrency(selectedInvoice.amount_incl_gst)}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Upload Invoice Modal */}
      {showUploadModal && (
        <InvoiceUploadModal
          onClose={() => setShowUploadModal(false)}
          onUploaded={loadInvoices}
        />
      )}
    </div>
  );
};

export default InvoicesPage;