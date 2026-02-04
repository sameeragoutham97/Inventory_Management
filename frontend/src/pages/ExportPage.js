import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { API_CONFIG } from '../config/api';

const ExportPage = ({ embedded = false }) => {
  const navigate = useNavigate();
  const [suppliers, setSuppliers] = useState([]);
  const [selectedSupplier, setSelectedSupplier] = useState('');
  const [invoices, setInvoices] = useState([]);
  const [selectedInvoices, setSelectedInvoices] = useState([]);
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [updating, setUpdating] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [outletName, setOutletName] = useState('Toyworld Whangarei');

  // SOAP credentials modal state
  const [showSoapModal, setShowSoapModal] = useState(false);
  const [soapCredentials, setSoapCredentials] = useState({
    wsdl_url: '',
    username: '',
    password: '',
    client_id: '',
  });
  const [updatePrices, setUpdatePrices] = useState(false);
  const [testingConnection, setTestingConnection] = useState(false);
  const [savedCredentialsLoaded, setSavedCredentialsLoaded] = useState(false);
  const [hasSavedCredentials, setHasSavedCredentials] = useState(false);

  useEffect(() => {
    fetchSuppliers();
    fetchInvoices();
  }, []);

  const fetchSuppliers = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.get(API_CONFIG.ENDPOINTS.EXPORT.SUPPLIERS, {
        headers: { Authorization: `Bearer ${token}` },
      });

      setSuppliers(response.data.supplier_codes || []);
    } catch (err) {
      setError('Failed to load supplier codes');
      console.error(err);
    }
  };

  const fetchInvoices = async () => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.get(API_CONFIG.ENDPOINTS.INVOICES, {
        headers: { Authorization: `Bearer ${token}` },
        params: { skip: 0, limit: 1000 },
      });

      setInvoices(response.data.invoices || []);
    } catch (err) {
      setError('Failed to load invoices');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleInvoiceToggle = (invoiceId) => {
    setSelectedInvoices((prev) =>
      prev.includes(invoiceId)
        ? prev.filter((id) => id !== invoiceId)
        : [...prev, invoiceId]
    );
  };

  const handleSelectAll = () => {
    if (selectedInvoices.length === invoices.length) {
      setSelectedInvoices([]);
    } else {
      setSelectedInvoices(invoices.map((inv) => inv.id));
    }
  };

  const handleExport = async () => {
    if (!selectedSupplier) {
      setError('Please select a supplier code');
      return;
    }

    if (selectedInvoices.length === 0) {
      setError('Please select at least one invoice');
      return;
    }

    setExporting(true);
    setError(null);
    setSuccess(null);

    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.post(
        API_CONFIG.ENDPOINTS.EXPORT.GENERATE,
        {
          invoice_ids: selectedInvoices,
          supplier_code: selectedSupplier,
          outlet_name: outletName,
        },
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
          responseType: 'blob', // Important for file download
        }
      );

      // Get matched/unmatched counts from headers
      const matchedCount = response.headers['x-matched-count'] || 'unknown';
      const unmatchedCount = response.headers['x-unmatched-count'] || 'unknown';

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute(
        'download',
        `PO_${selectedSupplier}_${selectedInvoices.join('-')}.xlsx`
      );
      document.body.appendChild(link);
      link.click();
      link.remove();

      setSuccess(
        `Export successful! Matched: ${matchedCount} items, Unmatched: ${unmatchedCount} items`
      );
      setSelectedInvoices([]); // Clear selection after export
    } catch (err) {
      const errorMessage =
        err.response?.data?.detail || 'Failed to generate export file';
      setError(errorMessage);
      console.error(err);
    } finally {
      setExporting(false);
    }
  };

  const fetchSavedCredentials = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.get(API_CONFIG.ENDPOINTS.AUTH.SOAP_CREDENTIALS, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (response.data.configured && response.data.credentials) {
        const creds = response.data.credentials;
        setSoapCredentials({
          wsdl_url: creds.wsdl_url || '',
          username: creds.username || '',
          password: creds.password || '',
          client_id: creds.client_id || '',
        });
        setHasSavedCredentials(true);
        return true;
      }
      return false;
    } catch (err) {
      console.error('Failed to load saved credentials:', err);
      return false;
    }
  };

  const handleOpenSoapModal = async () => {
    if (!selectedSupplier) {
      setError('Please select a supplier code');
      return;
    }

    if (selectedInvoices.length === 0) {
      setError('Please select at least one invoice');
      return;
    }

    setError(null);

    // Load saved credentials if not already loaded
    if (!savedCredentialsLoaded) {
      const hasCredentials = await fetchSavedCredentials();
      setSavedCredentialsLoaded(true);
      if (hasCredentials) {
        setSuccess('Loaded saved API credentials from your profile');
      }
    }

    setShowSoapModal(true);
  };

  const handleCloseSoapModal = () => {
    setShowSoapModal(false);
  };

  const handleSoapCredentialChange = (field, value) => {
    setSoapCredentials((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleTestConnection = async () => {
    if (!soapCredentials.wsdl_url || !soapCredentials.username || !soapCredentials.password) {
      setError('Please fill in all SOAP credentials');
      return;
    }

    setTestingConnection(true);
    setError(null);

    try {
      const token = localStorage.getItem('access_token');
      await axios.post(
        API_CONFIG.ENDPOINTS.EXPORT.TEST_SOAP_CONNECTION,
        soapCredentials,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      setSuccess('SOAP connection successful!');
    } catch (err) {
      const errorMessage =
        err.response?.data?.detail || 'SOAP connection test failed';
      setError(errorMessage);
    } finally {
      setTestingConnection(false);
    }
  };

  const handleUpdateSystem = async () => {
    if (!soapCredentials.wsdl_url || !soapCredentials.username || !soapCredentials.password) {
      setError('Please fill in all SOAP credentials');
      return;
    }

    setUpdating(true);
    setError(null);
    setSuccess(null);

    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.post(
        API_CONFIG.ENDPOINTS.EXPORT.UPDATE_SYSTEM,
        {
          invoice_ids: selectedInvoices,
          supplier_code: selectedSupplier,
          outlet_name: outletName,
          update_prices: updatePrices,
          soap_credentials: soapCredentials,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      const { products_sent, products_created, products_updated, matched_count, unmatched_count } = response.data;

      setSuccess(
        `Update successful! Sent: ${products_sent} products, Created: ${products_created}, Updated: ${products_updated}. Matched: ${matched_count}, Unmatched: ${unmatched_count}`
      );
      setSelectedInvoices([]); // Clear selection after update
      setShowSoapModal(false);
    } catch (err) {
      const errorMessage =
        err.response?.data?.detail || 'Failed to update system';
      setError(errorMessage);
    } finally {
      setUpdating(false);
    }
  };

  return (
    <div className={embedded ? '' : 'min-h-screen bg-gray-50 p-8'}>
      <div className={embedded ? '' : 'max-w-7xl mx-auto'}>
        {!embedded && (
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">
              Export Purchase Orders
            </h1>
            <p className="text-gray-600 mt-2">
              Select a supplier and invoices to generate purchase order Excel
              file or update the system directly
            </p>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border-l-4 border-red-500 p-4 rounded-md shadow mb-6">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <svg
                  className="h-5 w-5 text-red-500"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <div className="ml-3">
                <p className="text-sm font-medium text-red-800">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Success Message */}
        {success && (
          <div className="bg-green-50 border-l-4 border-green-500 p-4 rounded-md shadow mb-6">
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <svg
                  className="h-5 w-5 text-green-500"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <div className="ml-3">
                <p className="text-sm font-medium text-green-800">{success}</p>
              </div>
            </div>
          </div>
        )}

        {/* Configuration Section */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Export Configuration
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Supplier Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Supplier Code *
              </label>
              <select
                value={selectedSupplier}
                onChange={(e) => setSelectedSupplier(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              >
                <option value="">-- Select Supplier --</option>
                {suppliers.map((supplier) => (
                  <option key={supplier} value={supplier}>
                    {supplier}
                  </option>
                ))}
              </select>
              <p className="text-xs text-gray-500 mt-1">
                {suppliers.length} supplier(s) available from inventory
              </p>
            </div>

            {/* Outlet Name */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Outlet Name
              </label>
              <input
                type="text"
                value={outletName}
                onChange={(e) => setOutletName(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="Outlet name for purchase order"
              />
            </div>
          </div>
        </div>

        {/* Invoices Selection */}
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200 flex items-center justify-between flex-wrap gap-4">
            <div>
              <h2 className="text-xl font-semibold text-gray-900">
                Select Invoices
              </h2>
              <p className="text-sm text-gray-600 mt-1">
                {selectedInvoices.length} of {invoices.length} invoice(s)
                selected
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={handleSelectAll}
                className="px-4 py-2 text-sm bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 transition-colors"
              >
                {selectedInvoices.length === invoices.length
                  ? 'Deselect All'
                  : 'Select All'}
              </button>
              <button
                onClick={handleExport}
                disabled={
                  exporting ||
                  !selectedSupplier ||
                  selectedInvoices.length === 0
                }
                className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {exporting ? (
                  <span className="flex items-center">
                    <svg
                      className="animate-spin -ml-1 mr-3 h-5 w-5 text-white"
                      xmlns="http://www.w3.org/2000/svg"
                      fill="none"
                      viewBox="0 0 24 24"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      ></circle>
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      ></path>
                    </svg>
                    Exporting...
                  </span>
                ) : (
                  'Download Excel'
                )}
              </button>
              <button
                onClick={handleOpenSoapModal}
                disabled={
                  !selectedSupplier ||
                  selectedInvoices.length === 0
                }
                className="px-6 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Update System
              </button>
            </div>
          </div>

          {/* Loading State */}
          {loading && (
            <div className="p-12 text-center">
              <svg
                className="animate-spin h-12 w-12 text-blue-500 mx-auto"
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                ></circle>
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                ></path>
              </svg>
              <p className="text-gray-600 mt-4">Loading invoices...</p>
            </div>
          )}

          {/* Invoices List */}
          {!loading && invoices.length === 0 && (
            <div className="p-12 text-center">
              <svg
                className="w-16 h-16 text-gray-400 mx-auto mb-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                No invoices found
              </h3>
              <p className="text-gray-600">
                Upload PDF invoices to get started
              </p>
            </div>
          )}

          {!loading && invoices.length > 0 && (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Select
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Invoice #
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Company
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Date
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Amount
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Items
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {invoices.map((invoice, index) => (
                    <tr
                      key={invoice.id}
                      className={`${
                        index % 2 === 0 ? 'bg-white' : 'bg-gray-50'
                      } ${
                        selectedInvoices.includes(invoice.id)
                          ? 'ring-2 ring-blue-500'
                          : ''
                      }`}
                    >
                      <td className="px-6 py-4 whitespace-nowrap">
                        <input
                          type="checkbox"
                          checked={selectedInvoices.includes(invoice.id)}
                          onChange={() => handleInvoiceToggle(invoice.id)}
                          className="h-5 w-5 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                        />
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                        {invoice.tax_invoice_no || '-'}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {invoice.company_name || '-'}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {invoice.invoice_date
                          ? new Date(invoice.invoice_date).toLocaleDateString()
                          : '-'}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        {invoice.amount_incl_gst
                          ? `$${invoice.amount_incl_gst.toFixed(2)}`
                          : '-'}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {invoice.items_count || 0} items
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* SOAP Credentials Modal */}
      {showSoapModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-semibold text-gray-900">
                Update System - SOAP Credentials
              </h3>
              <p className="text-sm text-gray-600 mt-1">
                {hasSavedCredentials ? (
                  <>
                    Using saved credentials from your profile.{' '}
                    <button
                      onClick={() => navigate('/profile')}
                      className="text-blue-600 hover:text-blue-800 underline"
                    >
                      Manage in Profile
                    </button>
                  </>
                ) : (
                  <>
                    Enter your Retail Express API credentials.{' '}
                    <button
                      onClick={() => navigate('/profile')}
                      className="text-blue-600 hover:text-blue-800 underline"
                    >
                      Save permanently in Profile
                    </button>
                  </>
                )}
              </p>
            </div>

            <div className="px-6 py-4 space-y-4">
              {/* WSDL URL */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  WSDL URL *
                </label>
                <input
                  type="url"
                  value={soapCredentials.wsdl_url}
                  onChange={(e) => handleSoapCredentialChange('wsdl_url', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500"
                  placeholder="https://..."
                />
              </div>

              {/* Username */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Username *
                </label>
                <input
                  type="text"
                  value={soapCredentials.username}
                  onChange={(e) => handleSoapCredentialChange('username', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500"
                  placeholder="API username"
                />
              </div>

              {/* Password */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Password *
                </label>
                <input
                  type="password"
                  value={soapCredentials.password}
                  onChange={(e) => handleSoapCredentialChange('password', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500"
                  placeholder="API password"
                />
              </div>

              {/* Client ID (Optional) */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Client ID (Optional)
                </label>
                <input
                  type="text"
                  value={soapCredentials.client_id}
                  onChange={(e) => handleSoapCredentialChange('client_id', e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-green-500 focus:border-green-500"
                  placeholder="Retail Express Client ID"
                />
              </div>

              {/* Update Prices Checkbox */}
              <div className="flex items-center">
                <input
                  type="checkbox"
                  id="updatePrices"
                  checked={updatePrices}
                  onChange={(e) => setUpdatePrices(e.target.checked)}
                  className="h-4 w-4 text-green-600 border-gray-300 rounded focus:ring-green-500"
                />
                <label htmlFor="updatePrices" className="ml-2 text-sm text-gray-700">
                  Update prices from invoice (BuyPriceEx)
                </label>
              </div>

              {/* Summary */}
              <div className="bg-gray-50 rounded-md p-3 text-sm text-gray-600">
                <p><strong>Supplier:</strong> {selectedSupplier}</p>
                <p><strong>Invoices:</strong> {selectedInvoices.length} selected</p>
                <p><strong>Outlet:</strong> {outletName}</p>
              </div>
            </div>

            <div className="px-6 py-4 border-t border-gray-200 flex justify-between">
              <button
                onClick={handleTestConnection}
                disabled={testingConnection || !soapCredentials.wsdl_url || !soapCredentials.username || !soapCredentials.password}
                className="px-4 py-2 text-sm bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {testingConnection ? 'Testing...' : 'Test Connection'}
              </button>
              <div className="flex gap-2">
                <button
                  onClick={handleCloseSoapModal}
                  className="px-4 py-2 text-sm bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleUpdateSystem}
                  disabled={updating || !soapCredentials.wsdl_url || !soapCredentials.username || !soapCredentials.password}
                  className="px-6 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {updating ? (
                    <span className="flex items-center">
                      <svg
                        className="animate-spin -ml-1 mr-2 h-4 w-4 text-white"
                        xmlns="http://www.w3.org/2000/svg"
                        fill="none"
                        viewBox="0 0 24 24"
                      >
                        <circle
                          className="opacity-25"
                          cx="12"
                          cy="12"
                          r="10"
                          stroke="currentColor"
                          strokeWidth="4"
                        ></circle>
                        <path
                          className="opacity-75"
                          fill="currentColor"
                          d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                        ></path>
                      </svg>
                      Updating...
                    </span>
                  ) : (
                    'Update System'
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ExportPage;
