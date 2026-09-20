import React, { useState, useEffect } from 'react';
import { fetchInvoices, fetchInvoiceById, deleteInvoice } from '../services/fileProcessor';
import InvoiceUploadModal from '../components/InvoiceUploadModal';
import InvoiceEditModal from '../components/InvoiceEditModal';

const InvoicesPage = () => {
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [expandedId, setExpandedId] = useState(null);
  const [expandedData, setExpandedData] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [sortField, setSortField] = useState('invoice_date');
  const [sortDir, setSortDir] = useState('desc');
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [editInvoice, setEditInvoice] = useState(null);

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

  const handleToggleExpand = async (invoiceId) => {
    // If already expanded, collapse it
    if (expandedId === invoiceId) {
      setExpandedId(null);
      setExpandedData(null);
      return;
    }

    try {
      const response = await fetchInvoiceById(invoiceId);
      setExpandedId(invoiceId);
      setExpandedData(response.invoice);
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
      if (expandedId === invoiceId) {
        setExpandedId(null);
        setExpandedData(null);
      }
    } catch (err) {
      alert('Failed to delete invoice');
      console.error(err);
    }
  };

  const handleEdit = async (invoice) => {
    // Open the modal instantly with the row data already in memory,
    // then fetch full details (including line items) in the background.
    setEditInvoice(invoice);
    try {
      const response = await fetchInvoiceById(invoice.id);
      setEditInvoice(response.invoice);
    } catch (err) {
      // Keep the row data; items just won't be pre-filled.
      console.error('Failed to load full invoice details', err);
    }
  };

  const handleEditSaved = () => {
    loadInvoices();
    // Refresh expanded data if this invoice is currently expanded
    if (expandedId === editInvoice?.id) {
      handleToggleExpand(editInvoice.id);
    }
  };

  const formatCurrency = (amount) => {
    return amount ? `$${parseFloat(amount).toFixed(2)}` : 'N/A';
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString();
  };

  // Search filter
  const filteredInvoices = invoices.filter((inv) => {
    if (!searchTerm) return true;
    const q = searchTerm.toLowerCase();
    return (
      (inv.company_name && inv.company_name.toLowerCase().includes(q)) ||
      (inv.tax_invoice_no && inv.tax_invoice_no.toLowerCase().includes(q)) ||
      (inv.original_filename && inv.original_filename.toLowerCase().includes(q))
    );
  });

  // Sort
  const sortedInvoices = [...filteredInvoices].sort((a, b) => {
    let valA = a[sortField];
    let valB = b[sortField];
    if (sortField === 'amount_incl_gst') {
      valA = valA || 0;
      valB = valB || 0;
    } else if (sortField === 'invoice_date') {
      valA = valA ? new Date(valA).getTime() : 0;
      valB = valB ? new Date(valB).getTime() : 0;
    } else {
      valA = (valA || '').toString().toLowerCase();
      valB = (valB || '').toString().toLowerCase();
    }
    if (valA < valB) return sortDir === 'asc' ? -1 : 1;
    if (valA > valB) return sortDir === 'asc' ? 1 : -1;
    return 0;
  });

  const handleSort = (field) => {
    if (sortField === field) {
      setSortDir(sortDir === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDir('asc');
    }
  };

  const SortIcon = ({ field }) => (
    <span className="ml-1 text-xs">
      {sortField === field ? (sortDir === 'asc' ? '▲' : '▼') : '↕'}
    </span>
  );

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
              <button
                onClick={() => setShowUploadModal(true)}
                className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700"
              >
                Upload Invoices
              </button>
            </div>
          </div>
        ) : (
          <div className="bg-white rounded-2xl shadow-card border border-gray-100 overflow-hidden">
            {/* Toolbar: search + count */}
            <div className="px-4 py-3 flex flex-wrap items-center gap-3 bg-gray-50 border-b border-gray-200">
              <div className="flex-1 min-w-[200px]">
                <div className="relative">
                  <svg className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                      d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                      d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                  <input
                    type="text"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    placeholder="Search by company, invoice #, or filename..."
                    className="w-full pl-9 pr-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
                  />
                </div>
              </div>
              <span className="text-sm text-gray-500 font-medium">
                {sortedInvoices.length} of {invoices.length} invoices
              </span>
            </div>

            {/* Table */}
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 w-10"></th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider cursor-pointer hover:text-brand-600" onClick={() => handleSort('company_name')}>
                      Company {<SortIcon field="company_name" />}
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider cursor-pointer hover:text-brand-600" onClick={() => handleSort('tax_invoice_no')}>
                      Invoice # {<SortIcon field="tax_invoice_no" />}
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider cursor-pointer hover:text-brand-600" onClick={() => handleSort('invoice_date')}>
                      Date {<SortIcon field="invoice_date" />}
                    </th>
                    <th className="px-4 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider cursor-pointer hover:text-brand-600" onClick={() => handleSort('amount_incl_gst')}>
                      Amount {<SortIcon field="amount_incl_gst" />}
                    </th>
                    <th className="px-4 py-3 text-center text-xs font-semibold text-gray-500 uppercase tracking-wider">
                      Items
                    </th>
                    <th className="px-4 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {sortedInvoices.map((invoice) => (
                    <React.Fragment key={invoice.id}>
                      {/* Main row */}
                      <tr
                        className={`cursor-pointer hover:bg-gray-50 transition-colors ${
                          expandedId === invoice.id ? 'bg-brand-50' : ''
                        }`}
                        onClick={() => handleToggleExpand(invoice.id)}
                      >
                        <td className="px-4 py-3">
                          <svg className={`w-4 h-4 text-gray-500 transition-transform ${expandedId === invoice.id ? 'rotate-90' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                          </svg>
                        </td>
                        <td className="px-4 py-3 text-sm font-medium text-gray-900">
                          {invoice.company_name || 'Unknown Company'}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-600">
                          {invoice.tax_invoice_no || 'N/A'}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-600 whitespace-nowrap">
                          {formatDate(invoice.invoice_date)}
                        </td>
                        <td className="px-4 py-3 text-sm font-semibold text-green-600 text-right whitespace-nowrap">
                          {formatCurrency(invoice.amount_incl_gst)}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-600 text-center">
                          <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-gray-100 text-gray-700 text-xs font-semibold">
                            {invoice.items_count}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-2">
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleEdit(invoice);
                              }}
                              className="text-brand-600 hover:text-brand-800"
                              title="Edit invoice"
                            >
                              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                                  d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>
                              </svg>
                            </button>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleDelete(invoice.id);
                              }}
                              className="text-red-600 hover:text-red-800"
                              title="Delete invoice"
                            >
                              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                                  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                              </svg>
                            </button>
                          </div>
                        </td>
                      </tr>

                      {/* Expanded detail row */}
                      {expandedId === invoice.id && expandedData && (
                        <tr className="bg-gray-50">
                          <td colSpan={7} className="px-6 py-4">
                            <div className="space-y-4">
                              {/* Company & Order info - as rows */}
                              <div className="bg-white rounded-xl border border-gray-200 p-4">
                                <h4 className="text-sm font-semibold text-gray-700 mb-3">Company & Order</h4>
                                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-x-6 gap-y-2 text-sm">
                                  <div>
                                    <span className="text-gray-500 block text-xs">Company</span>
                                    <span className="font-medium">{expandedData.company_name || 'N/A'}</span>
                                  </div>
                                  <div>
                                    <span className="text-gray-500 block text-xs">Order Reference</span>
                                    {expandedData.order_reference || 'N/A'}
                                  </div>
                                  <div>
                                    <span className="text-gray-500 block text-xs">Order No</span>
                                    {expandedData.order_no || 'N/A'}
                                  </div>
                                  <div>
                                    <span className="text-gray-500 block text-xs">Order Date</span>
                                    {formatDate(expandedData.order_date)}
                                  </div>
                                  <div>
                                    <span className="text-gray-500 block text-xs">Invoice Date</span>
                                    {formatDate(expandedData.invoice_date)}
                                  </div>
                                  <div>
                                    <span className="text-gray-500 block text-xs">Due Date</span>
                                    {formatDate(expandedData.due_date)}
                                  </div>
                                </div>
                              </div>

                              {/* Line items - as a table */}
                              <div className="bg-white rounded-xl border border-gray-200 p-4">
                                <h4 className="text-sm font-semibold text-gray-700 mb-3">Line Items ({expandedData.items?.length || 0})</h4>
                                <div className="overflow-x-auto">
                                  <table className="min-w-full text-sm">
                                    <thead className="bg-gray-100">
                                      <tr>
                                        <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Article</th>
                                        <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Description</th>
                                        <th className="px-3 py-2 text-right text-xs font-medium text-gray-500 uppercase">Qty</th>
                                        <th className="px-3 py-2 text-right text-xs font-medium text-gray-500 uppercase">Unit Price</th>
                                        <th className="px-3 py-2 text-right text-xs font-medium text-gray-500 uppercase">Amount</th>
                                      </tr>
                                    </thead>
                                    <tbody className="divide-y divide-gray-200">
                                      {expandedData.items?.map((item) => (
                                        <tr key={item.id}>
                                          <td className="px-3 py-2 text-gray-900">{item.article || 'N/A'}</td>
                                          <td className="px-3 py-2 text-gray-700">{item.description}</td>
                                          <td className="px-3 py-2 text-right text-gray-700">{item.quantity}</td>
                                          <td className="px-3 py-2 text-right text-gray-700">{formatCurrency(item.unit_price_nzd)}</td>
                                          <td className="px-3 py-2 text-right text-gray-900">{formatCurrency(item.net_amount_nzd)}</td>
                                        </tr>
                                      ))}
                                    </tbody>
                                  </table>
                                </div>
                              </div>

                              {/* Totals - as rows */}
                              <div className="bg-white rounded-xl border border-gray-200 p-4">
                                <h4 className="text-sm font-semibold text-gray-700 mb-3">Totals</h4>
                                <div className="space-y-2 text-sm">
                                  <div className="flex justify-between">
                                    <span className="text-gray-500">Amount (excl. GST):</span>
                                    <span className="font-medium">{formatCurrency(expandedData.amount_excl_gst)}</span>
                                  </div>
                                  <div className="flex justify-between">
                                    <span className="text-gray-500">GST ({expandedData.gst_rate ? `${expandedData.gst_rate * 100}%` : 'N/A'}):</span>
                                    <span className="font-medium">{formatCurrency(expandedData.gst_amount)}</span>
                                  </div>
                                  <div className="flex justify-between text-base font-bold border-t pt-2">
                                    <span className="text-gray-800">Total (incl. GST):</span>
                                    <span className="text-green-600">{formatCurrency(expandedData.amount_incl_gst)}</span>
                                  </div>
                                </div>
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  ))}
                </tbody>
              </table>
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

      {/* Edit Invoice Modal */}
      {editInvoice && (
        <InvoiceEditModal
          invoice={editInvoice}
          onClose={() => setEditInvoice(null)}
          onSaved={handleEditSaved}
        />
      )}
    </div>
  );
};

export default InvoicesPage;