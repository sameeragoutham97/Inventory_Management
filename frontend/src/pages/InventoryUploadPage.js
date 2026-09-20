import React, { useState } from 'react';
import axios from 'axios';
import { API_CONFIG } from '../config/api';

// ─── Excel Upload Tab ──────────────────────────────────────────────────────────

const ExcelUploadTab = () => {
  const [file, setFile] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadStatus, setUploadStatus] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleFileSelect = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      const validExtensions = ['.xlsx', '.xls'];
      const fileExtension = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
      if (validExtensions.includes(fileExtension)) {
        setFile(selectedFile);
        setError(null);
        setResult(null);
      } else {
        setError('Please select a valid Excel file (.xlsx or .xls)');
        setFile(null);
      }
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      const validExtensions = ['.xlsx', '.xls'];
      const fileExtension = droppedFile.name.substring(droppedFile.name.lastIndexOf('.')).toLowerCase();
      if (validExtensions.includes(fileExtension)) {
        setFile(droppedFile);
        setError(null);
        setResult(null);
      } else {
        setError('Please select a valid Excel file (.xlsx or .xls)');
        setFile(null);
      }
    }
  };

  const handleUpload = async () => {
    if (!file) { setError('Please select a file first'); return; }
    setUploading(true);
    setError(null);
    setResult(null);
    setUploadProgress(0);
    setUploadStatus('Uploading file...');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(API_CONFIG.ENDPOINTS.UPLOAD_INVENTORY, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (progressEvent) => {
          const pct = Math.round((progressEvent.loaded * 50) / progressEvent.total);
          setUploadProgress(pct);
          if (pct === 50) setUploadStatus('Processing Excel file...');
        },
      });

      setUploadProgress(75);
      setUploadStatus('Saving to database...');
      await new Promise(resolve => setTimeout(resolve, 500));
      setUploadProgress(100);
      setUploadStatus('Complete!');
      setResult(response.data);
      setFile(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload inventory file');
      setUploadProgress(0);
      setUploadStatus('');
    } finally {
      setTimeout(() => { setUploading(false); setUploadProgress(0); setUploadStatus(''); }, 1000);
    }
  };

  return (
    <div>
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <h2 className="text-xl font-semibold mb-4">Select Excel File</h2>

        <div className="mb-4 p-4 bg-blue-50 rounded-md border border-blue-200">
          <h3 className="text-sm font-semibold text-blue-900 mb-2">Required Excel</h3>
          <p className="text-sm text-blue-800">
            Please download the excel by using Mass Download option.
          </p>
        </div>

        {/* Drag and Drop Area */}
        <div
          onDrop={handleDrop}
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={(e) => { e.preventDefault(); setDragOver(false); }}
          className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
            dragOver ? 'border-blue-500 bg-blue-50' : 'border-gray-300 bg-gray-50'
          }`}
        >
          <div className="space-y-4">
            <div className="flex justify-center">
              <svg className="w-16 h-16 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
            </div>
            <div>
              <p className="text-lg font-medium text-gray-900">Drop your Excel file here, or click to browse</p>
              <p className="text-sm text-gray-500 mt-1">Supports .xlsx and .xls files</p>
            </div>
            <label className="cursor-pointer inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700">
              <span>Choose File</span>
              <input type="file" className="hidden" accept=".xlsx,.xls" onChange={handleFileSelect} />
            </label>
          </div>
        </div>

        {/* Selected file */}
        {file && (
          <div className="mt-4 p-4 bg-gray-50 rounded-md border border-gray-200">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <svg className="w-8 h-8 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd"
                    d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4zm2 6a1 1 0 011-1h6a1 1 0 110 2H7a1 1 0 01-1-1zm1 3a1 1 0 100 2h6a1 1 0 100-2H7z"
                    clipRule="evenodd" />
                </svg>
                <div>
                  <p className="text-sm font-medium text-gray-900">{file.name}</p>
                  <p className="text-xs text-gray-500">{(file.size / 1024).toFixed(2)} KB</p>
                </div>
              </div>
              <button onClick={() => { setFile(null); setResult(null); setError(null); }}
                className="text-red-600 hover:text-red-800 text-sm font-medium">
                Remove
              </button>
            </div>
          </div>
        )}

        {file && !uploading && (
          <div className="mt-6">
            <button onClick={handleUpload}
              className="w-full py-3 px-4 rounded-md text-white font-medium transition-colors bg-green-600 hover:bg-green-700">
              Upload Inventory
            </button>
          </div>
        )}

        {uploading && (
          <div className="mt-6">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-sm font-medium text-blue-700">{uploadStatus}</span>
              <span className="text-sm font-semibold text-blue-700">{uploadProgress}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
              <div className="bg-blue-600 h-3 rounded-full transition-all duration-300 ease-out"
                style={{ width: `${uploadProgress}%` }}>
                <div className="h-full w-full bg-gradient-to-r from-blue-400 to-blue-600 animate-pulse"></div>
              </div>
            </div>
            <p className="text-xs text-gray-600 mt-2 text-center">Please wait while we process your inventory file...</p>
          </div>
        )}
      </div>

      <ResultPanel result={result} error={error} />
    </div>
  );
};

// ─── API Sync Tab ──────────────────────────────────────────────────────────────

const ApiSyncTab = () => {
  const [syncing, setSyncing] = useState(false);
  const [previewing, setPreviewing] = useState(false);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [keysConfigured, setKeysConfigured] = useState(null); // null = loading

  React.useEffect(() => {
    const token = localStorage.getItem('access_token');
    axios.get(API_CONFIG.ENDPOINTS.AUTH.API_KEYS, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((res) => {
        setKeysConfigured(res.data.has_subscription_key && res.data.has_api_key);
      })
      .catch(() => setKeysConfigured(false));
  }, []);

  const handlePreview = async () => {
    setPreviewing(true);
    setError(null);
    setPreview(null);
    try {
      const response = await axios.get(API_CONFIG.ENDPOINTS.INVENTORY_API_PREVIEW);
      setPreview(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to connect to inventory API');
    } finally {
      setPreviewing(false);
    }
  };

  const handleSync = async () => {
    setSyncing(true);
    setError(null);
    setResult(null);
    try {
      const response = await axios.post(API_CONFIG.ENDPOINTS.INVENTORY_API_SYNC);
      setResult(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Sync failed');
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div>
      {/* Keys not configured warning */}
      {keysConfigured === false && (
        <div className="mb-4 p-4 bg-orange-50 border border-orange-300 rounded-md flex items-start gap-3">
          <svg className="h-5 w-5 text-orange-500 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd"
              d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
              clipRule="evenodd" />
          </svg>
          <div>
            <p className="text-sm font-medium text-orange-800">API keys not configured</p>
            <p className="text-sm text-orange-700 mt-1">
              Go to <a href="/profile" className="underline font-semibold hover:text-orange-900">Profile Settings</a> to add your Subscription Key and x-api-key. They will be encrypted before being saved.
            </p>
          </div>
        </div>
      )}

      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <h2 className="text-xl font-semibold mb-2">Sync from Inventory API</h2>
        <p className="text-sm text-gray-500 mb-6">
          Fetch all products from the external inventory API and save them to your local database.
          Existing products are updated; new ones are added.
        </p>

        <div className="mb-4 p-4 bg-yellow-50 rounded-md border border-yellow-200">
          <p className="text-sm text-yellow-800">
            <strong>Tip:</strong> Click <strong>Preview</strong> first to verify the API is reachable
            and check how fields are mapped before running a full sync.
          </p>
        </div>

        <div className="flex gap-4">
          <button
            onClick={handlePreview}
            disabled={previewing || syncing || !keysConfigured}
            className="flex-1 py-3 px-4 rounded-md font-medium transition-colors border border-blue-600 text-blue-600 hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {previewing ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
                </svg>
                Connecting...
              </span>
            ) : 'Preview API Data'}
          </button>

          <button
            onClick={handleSync}
            disabled={syncing || previewing || !keysConfigured}
            className="flex-1 py-3 px-4 rounded-md text-white font-medium transition-colors bg-green-600 hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {syncing ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
                </svg>
                Syncing... this may take a moment
              </span>
            ) : 'Sync All Products'}
          </button>
        </div>
      </div>

      {/* Preview panel */}
      {preview && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h3 className="text-lg font-semibold mb-3 text-green-700">API Connected</h3>
          <div className="grid grid-cols-2 gap-3 mb-4">
            <div className="bg-gray-50 rounded-md p-3 border">
              <p className="text-xs text-gray-500">Total products in API</p>
              <p className="text-2xl font-bold text-gray-900">
                {preview.total_from_api > 0 ? preview.total_from_api.toLocaleString() : 'Unknown'}
              </p>
            </div>
            <div className="bg-gray-50 rounded-md p-3 border">
              <p className="text-xs text-gray-500">Items in first page</p>
              <p className="text-2xl font-bold text-gray-900">{preview.page_size_returned}</p>
            </div>
          </div>

          {preview.mapped_sample && preview.mapped_sample.length > 0 && (
            <div>
              <p className="text-sm font-medium text-gray-700 mb-2">Field mapping preview (first item):</p>
              <div className="overflow-x-auto">
                <table className="min-w-full text-xs border rounded-md">
                  <thead className="bg-gray-100">
                    <tr>
                      {['ProductId', 'ManufacturerSKU', 'SupplierSKU', 'ShortDescription', 'BuyPriceEx', 'POSPrice', 'ProductType', 'SupplierCode'].map(h => (
                        <th key={h} className="px-3 py-2 text-left font-medium text-gray-600 border-b">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.mapped_sample.map((item, i) => (
                      <tr key={i} className="border-b last:border-0 hover:bg-gray-50">
                        <td className="px-3 py-2">{item.ProductId || '—'}</td>
                        <td className="px-3 py-2">{item.ManufacturerSKU || '—'}</td>
                        <td className="px-3 py-2">{item.SupplierSKU || '—'}</td>
                        <td className="px-3 py-2 max-w-xs truncate">{item.ShortDescription || '—'}</td>
                        <td className="px-3 py-2">{item.BuyPriceEx ?? '—'}</td>
                        <td className="px-3 py-2">{item.POSPrice ?? '—'}</td>
                        <td className="px-3 py-2">{item.ProductType || '—'}</td>
                        <td className="px-3 py-2">{item.SupplierCode || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="text-xs text-gray-400 mt-2">
                Fields showing '—' weren't found in the API response. Contact support to adjust the field mapping if needed.
              </p>
            </div>
          )}
        </div>
      )}

      <ResultPanel result={result} error={error} />
    </div>
  );
};

// ─── Shared result / error panel ──────────────────────────────────────────────

const ResultPanel = ({ result, error }) => (
  <>
    {error && (
      <div className="bg-red-50 border-l-4 border-red-500 p-4 rounded-md shadow mb-6">
        <div className="flex items-start">
          <svg className="h-5 w-5 text-red-500 flex-shrink-0" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
              clipRule="evenodd" />
          </svg>
          <p className="ml-3 text-sm font-medium text-red-800">{error}</p>
        </div>
      </div>
    )}

    {result && result.success && (
      <div className="bg-green-50 border-l-4 border-green-500 p-4 rounded-md shadow">
        <div className="flex items-start">
          <svg className="h-5 w-5 text-green-500 flex-shrink-0" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
              clipRule="evenodd" />
          </svg>
          <div className="ml-3 flex-1">
            <p className="text-sm font-medium text-green-800">{result.message}</p>
            <div className="mt-3 grid grid-cols-2 gap-3">
              <div className="bg-white rounded-md p-3 border border-green-200">
                <p className="text-xs text-gray-600 mb-1">Total Rows</p>
                <p className="text-2xl font-bold text-gray-900">{result.total_rows}</p>
              </div>
              {result.new_items > 0 && (
                <div className="bg-white rounded-md p-3 border border-green-200">
                  <p className="text-xs text-gray-600 mb-1">New Items Added</p>
                  <p className="text-2xl font-bold text-green-600">{result.new_items}</p>
                </div>
              )}
              {result.updated_items > 0 && (
                <div className="bg-white rounded-md p-3 border border-blue-200">
                  <p className="text-xs text-gray-600 mb-1">Items Updated</p>
                  <p className="text-2xl font-bold text-blue-600">{result.updated_items}</p>
                </div>
              )}
              {result.skipped_rows > 0 && (
                <div className="bg-white rounded-md p-3 border border-yellow-200">
                  <p className="text-xs text-gray-600 mb-1">Skipped (Missing Data)</p>
                  <p className="text-2xl font-bold text-yellow-600">{result.skipped_rows}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    )}
  </>
);

// ─── Main Page ─────────────────────────────────────────────────────────────────

const InventoryUploadPage = ({ embedded = false }) => {
  const [activeTab, setActiveTab] = useState('excel');

  return (
    <div className={embedded ? '' : 'min-h-screen bg-gray-50 p-8'}>
      <div className="max-w-4xl mx-auto">
        {!embedded && (
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">Upload Inventory</h1>
            <p className="text-gray-600 mt-2">
              Upload an Excel file or sync directly from the inventory API.
            </p>
          </div>
        )}

        {/* Tab switcher */}
        <div className="flex border-b border-gray-200 mb-6">
          <button
            onClick={() => setActiveTab('excel')}
            className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
              activeTab === 'excel'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            Excel Upload
          </button>
          <button
            onClick={() => setActiveTab('api')}
            className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
              activeTab === 'api'
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            Sync from API
          </button>
        </div>

        {activeTab === 'excel' ? <ExcelUploadTab /> : <ApiSyncTab />}
      </div>
    </div>
  );
};

export default InventoryUploadPage;
export { ExcelUploadTab };
