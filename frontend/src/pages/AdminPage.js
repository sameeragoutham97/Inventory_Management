import React, { useState, useEffect, useCallback, useRef } from 'react';
import axios from 'axios';
import { API_CONFIG } from '../config/api';
import { useAuth } from '../contexts/AuthContext';

// ---------------------------------------------------------------------------
// JSON Viewer — syntax-highlighted, scrollable, with copy button
// ---------------------------------------------------------------------------
const JsonViewer = ({ data, title, maxHeight = '500px' }) => {
  const [copied, setCopied] = useState(false);

  if (data === null || data === undefined) {
    return (
      <div className="rounded-md bg-gray-900 border border-gray-700 overflow-hidden">
        <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
          <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">{title}</span>
        </div>
        <div className="px-4 py-6 text-center text-gray-500 text-sm">No data</div>
      </div>
    );
  }

  const formatted = JSON.stringify(data, null, 2);

  // Basic syntax colouring via regex replacements
  const highlight = (src) =>
    src
      // string values (must come before keys to avoid double-matching)
      .replace(/: ("(?:[^"\\]|\\.)*")/g, ': <span style="color:#86efac">$1</span>')
      // keys
      .replace(/^(\s*)("(?:[^"\\]|\\.)*")(\s*:)/gm,
        '$1<span style="color:#93c5fd">$2</span>$3')
      // numbers
      .replace(/: (-?\d+\.?\d*)/g, ': <span style="color:#fde68a">$1</span>')
      // booleans / null
      .replace(/: (true|false|null)/g, ': <span style="color:#c084fc">$1</span>');

  const copy = () => {
    navigator.clipboard.writeText(formatted);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="rounded-md bg-gray-900 border border-gray-700 overflow-hidden flex flex-col">
      <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700 flex-shrink-0">
        <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">{title}</span>
        <button
          onClick={copy}
          className="text-xs px-2 py-1 rounded bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
        >
          {copied ? '✓ Copied' : 'Copy'}
        </button>
      </div>
      <div style={{ maxHeight, overflowY: 'auto' }}>
        <pre
          className="text-xs font-mono p-4 leading-5 whitespace-pre-wrap break-words"
          style={{ color: '#e5e7eb' }}
          dangerouslySetInnerHTML={{ __html: highlight(formatted) }}
        />
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Field status table — compares DocStrange vs Our Code side-by-side
// ---------------------------------------------------------------------------
const FieldStatusTable = ({ rows }) => {
  if (!rows || rows.length === 0) return null;

  const StatusCell = ({ value }) => {
    if (value === null || value === undefined || value === 'None' || value === 'null') {
      return <span className="inline-flex items-center gap-1 text-red-400 font-medium">✗ null</span>;
    }
    return <span className="inline-flex items-center gap-1 text-green-400 font-medium">✓ {value}</span>;
  };

  return (
    <div className="rounded-md border border-gray-700 overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-gray-800">
            <th className="px-4 py-2 text-left text-xs font-semibold text-gray-400 uppercase tracking-wider w-1/3">Field</th>
            <th className="px-4 py-2 text-left text-xs font-semibold text-blue-400 uppercase tracking-wider w-1/3">DocStrange</th>
            <th className="px-4 py-2 text-left text-xs font-semibold text-purple-400 uppercase tracking-wider w-1/3">Our Code</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-800">
          {rows.map((row, i) => {
            const dsNull = !row.docstrange || row.docstrange === 'None' || row.docstrange === 'null';
            const ourNull = !row.our_code || row.our_code === 'None' || row.our_code === 'null';
            const recovered = dsNull && !ourNull;  // our fallback filled in the gap
            const lost = !dsNull && ourNull;        // DS had it but our code lost it

            return (
              <tr key={i} className={`${recovered ? 'bg-yellow-900/20' : lost ? 'bg-red-900/20' : 'bg-gray-900'}`}>
                <td className="px-4 py-2 text-gray-300 font-medium">
                  {row.field}
                  {recovered && <span className="ml-2 text-xs text-yellow-400">(recovered)</span>}
                  {lost && <span className="ml-2 text-xs text-red-400">(lost!)</span>}
                </td>
                <td className="px-4 py-2"><StatusCell value={row.docstrange} /></td>
                <td className="px-4 py-2"><StatusCell value={row.our_code} /></td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};

// ---------------------------------------------------------------------------
// DocStrange Inspector panel — shown inside the Inspector tab
// ---------------------------------------------------------------------------
const InspectorPanel = ({ result, loading }) => {
  const [view, setView] = useState('inner');  // 'inner' | 'normalized' | 'raw'

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <svg className="animate-spin h-8 w-8 text-blue-500" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
        </svg>
        <span className="ml-3 text-gray-400">Running extraction...</span>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-gray-500">
        <svg className="h-12 w-12 mb-3 text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <p className="text-sm">Upload a PDF or select a stored invoice to inspect</p>
      </div>
    );
  }

  const tabs = [
    { key: 'inner', label: 'Inner Content', color: 'blue' },
    { key: 'normalized', label: 'Normalized Data', color: 'purple' },
    { key: 'raw', label: 'Raw API Response', color: 'gray' },
  ];

  return (
    <div className="space-y-4">
      {/* Filename badge */}
      {result.filename && (
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">Inspecting:</span>
          <span className="px-2 py-0.5 rounded bg-gray-700 text-gray-200 text-xs font-mono">
            {result.filename}
          </span>
        </div>
      )}

      {/* Field status */}
      <div>
        <h3 className="text-sm font-semibold text-gray-300 mb-2">
          Field Status
          <span className="ml-2 text-xs font-normal text-gray-500">
            — yellow = our fallback filled the gap, red = DocStrange had it but our code lost it
          </span>
        </h3>
        <FieldStatusTable rows={result.field_status} />
      </div>

      {/* JSON view tabs */}
      <div>
        <div className="flex gap-1 mb-2">
          {tabs.map(t => (
            <button
              key={t.key}
              onClick={() => setView(t.key)}
              className={`px-3 py-1.5 text-xs rounded-md font-medium transition-colors ${
                view === t.key
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {view === 'inner' && (
          <JsonViewer
            data={result.inner_content}
            title="Inner Content — parsed invoice dict from DocStrange"
            maxHeight="480px"
          />
        )}
        {view === 'normalized' && (
          <JsonViewer
            data={result.normalized_data}
            title="Normalized Data — what our code extracts and stores"
            maxHeight="480px"
          />
        )}
        {view === 'raw' && (
          <JsonViewer
            data={result.raw_api_response}
            title="Raw API Response — full DocStrange wrapper"
            maxHeight="480px"
          />
        )}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// DocStrange Inspector tab
// ---------------------------------------------------------------------------
const DocStrangeInspector = () => {
  const [mode, setMode] = useState('upload');          // 'upload' | 'stored'
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const [invoices, setInvoices] = useState([]);
  const [invoicesLoading, setInvoicesLoading] = useState(false);
  const [selectedInvoiceId, setSelectedInvoiceId] = useState('');

  const fileInputRef = useRef(null);

  // Load stored invoices when switching to 'stored' mode
  useEffect(() => {
    if (mode === 'stored' && invoices.length === 0) {
      setInvoicesLoading(true);
      axios.get(API_CONFIG.ENDPOINTS.ADMIN.INVOICES)
        .then(r => setInvoices(r.data.invoices || []))
        .catch(() => setError('Failed to load stored invoices'))
        .finally(() => setInvoicesLoading(false));
    }
  }, [mode, invoices.length]);

  const handleFileChange = (e) => {
    setFile(e.target.files[0] || null);
    setResult(null);
    setError(null);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const dropped = e.dataTransfer.files[0];
    if (dropped && dropped.type === 'application/pdf') {
      setFile(dropped);
      setResult(null);
      setError(null);
    }
  };

  const handleExtract = async () => {
    if (!file) return;
    setLoading(true);
    setResult(null);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const r = await axios.post(API_CONFIG.ENDPOINTS.ADMIN.DEBUG_EXTRACT, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 300000,  // 5 min — API calls can be slow
      });
      setResult(r.data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Extraction failed');
    } finally {
      setLoading(false);
    }
  };

  const handleLoadStored = async () => {
    if (!selectedInvoiceId) return;
    setLoading(true);
    setResult(null);
    setError(null);
    try {
      const r = await axios.get(API_CONFIG.ENDPOINTS.ADMIN.INVOICE_RAW_DATA(selectedInvoiceId));
      // Adapt stored response to same shape as live extraction
      setResult({
        filename: r.data.filename,
        raw_api_response: r.data.raw_api_response,
        inner_content: r.data.inner_content,
        normalized_data: null,   // not available for stored invoices
        field_status: r.data.field_status,
      });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load invoice data');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* ---- Left sidebar ---- */}
      <div className="space-y-4">
        {/* Mode toggle */}
        <div className="bg-gray-800 rounded-lg p-1 flex gap-1">
          {[['upload', 'Live Upload'], ['stored', 'Stored Invoice']].map(([key, label]) => (
            <button
              key={key}
              onClick={() => { setMode(key); setResult(null); setError(null); }}
              className={`flex-1 py-2 text-xs font-medium rounded-md transition-colors ${
                mode === key ? 'bg-blue-600 text-white' : 'text-gray-400 hover:text-gray-200'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Live Upload card */}
        {mode === 'upload' && (
          <div className="bg-gray-800 rounded-lg p-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-200">Upload PDF</h3>
            <p className="text-xs text-gray-400">
              Runs the full extraction pipeline (specified-json + markdown fallback) and shows exactly
              what DocStrange returned vs what our normalization code produces.
            </p>

            {/* Drop zone */}
            <div
              onDrop={handleDrop}
              onDragOver={e => e.preventDefault()}
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-gray-600 rounded-lg p-4 text-center cursor-pointer hover:border-blue-500 transition-colors"
            >
              {file ? (
                <div>
                  <p className="text-sm text-blue-300 font-medium">{file.name}</p>
                  <p className="text-xs text-gray-500 mt-1">{(file.size / 1024).toFixed(1)} KB</p>
                </div>
              ) : (
                <div>
                  <svg className="mx-auto h-8 w-8 text-gray-500 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                      d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                  </svg>
                  <p className="text-xs text-gray-400">Drop PDF here or click to browse</p>
                </div>
              )}
              <input ref={fileInputRef} type="file" accept=".pdf" className="hidden" onChange={handleFileChange} />
            </div>

            <button
              onClick={handleExtract}
              disabled={!file || loading}
              className="w-full py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Extracting…' : 'Run Extraction'}
            </button>
          </div>
        )}

        {/* Stored Invoice card */}
        {mode === 'stored' && (
          <div className="bg-gray-800 rounded-lg p-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-200">Inspect Stored Invoice</h3>
            <p className="text-xs text-gray-400">
              Shows the DocStrange response that was saved when the invoice was first uploaded.
            </p>

            {invoicesLoading ? (
              <div className="text-center py-4">
                <svg className="animate-spin h-5 w-5 text-blue-500 mx-auto" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
                </svg>
              </div>
            ) : (
              <select
                value={selectedInvoiceId}
                onChange={e => setSelectedInvoiceId(e.target.value)}
                className="w-full bg-gray-700 text-gray-200 text-sm rounded-md px-3 py-2 border border-gray-600 focus:outline-none focus:border-blue-500"
              >
                <option value="">-- Select invoice --</option>
                {invoices.map(inv => (
                  <option key={inv.id} value={inv.id}>
                    #{inv.id} — {inv.company_name || 'Unknown'} ({inv.original_filename})
                  </option>
                ))}
              </select>
            )}

            <button
              onClick={handleLoadStored}
              disabled={!selectedInvoiceId || loading}
              className="w-full py-2 bg-purple-600 text-white text-sm font-medium rounded-lg hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Loading…' : 'Inspect'}
            </button>

            <button
              onClick={() => {
                setInvoices([]);
                setInvoicesLoading(true);
                axios.get(API_CONFIG.ENDPOINTS.ADMIN.INVOICES)
                  .then(r => setInvoices(r.data.invoices || []))
                  .catch(() => setError('Failed to refresh'))
                  .finally(() => setInvoicesLoading(false));
              }}
              className="w-full py-1.5 text-xs text-gray-400 hover:text-gray-200 transition-colors"
            >
              Refresh list
            </button>
          </div>
        )}

        {/* Legend */}
        <div className="bg-gray-800 rounded-lg p-4 space-y-2 text-xs text-gray-400">
          <p className="font-semibold text-gray-300">Legend</p>
          <div className="space-y-1">
            <p><span className="text-green-400">✓</span> Value present</p>
            <p><span className="text-red-400">✗ null</span> Field missing</p>
            <p><span className="text-yellow-400">recovered</span> Our fallback filled the gap</p>
            <p><span className="text-red-400">lost!</span> DocStrange had it but our code dropped it</p>
          </div>
          <hr className="border-gray-700 mt-2 mb-2" />
          <p className="text-gray-500">
            <span className="font-medium text-blue-300">Inner Content</span> = the parsed invoice dict
            DocStrange returned (after unwrapping).
          </p>
          <p className="text-gray-500 mt-1">
            <span className="font-medium text-purple-300">Normalized Data</span> = what our application
            code stores in the database (live test only).
          </p>
        </div>
      </div>

      {/* ---- Main panel ---- */}
      <div className="lg:col-span-2 bg-gray-900 rounded-lg border border-gray-700 p-4">
        {error && (
          <div className="mb-4 p-3 bg-red-900/40 border border-red-700 rounded-md text-sm text-red-300">
            {error}
          </div>
        )}
        <InspectorPanel result={result} loading={loading} />
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Users tab (unchanged logic, just extracted)
// ---------------------------------------------------------------------------
const UsersTab = () => {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [actionLoading, setActionLoading] = useState(null);

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.get(API_CONFIG.ENDPOINTS.AUTH.ADMIN_USERS);
      setUsers(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load users');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchUsers(); }, [fetchUsers]);

  const handleSetAdmin = async (userId, grant) => {
    setActionLoading(userId); setError(null); setSuccess(null);
    try {
      const response = await axios.put(API_CONFIG.ENDPOINTS.AUTH.ADMIN_SET_ADMIN(userId), { is_admin: grant });
      setUsers(prev => prev.map(u => u.id === userId ? response.data : u));
      setSuccess(`Admin privileges ${grant ? 'granted to' : 'revoked from'} ${response.data.email}.`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Action failed');
    } finally {
      setActionLoading(null);
    }
  };

  const handleSetActive = async (userId, activate) => {
    setActionLoading(userId); setError(null); setSuccess(null);
    try {
      const response = await axios.put(API_CONFIG.ENDPOINTS.AUTH.ADMIN_SET_ACTIVE(userId), { is_active: activate });
      setUsers(prev => prev.map(u => u.id === userId ? response.data : u));
      setSuccess(`User ${response.data.email} ${activate ? 'activated' : 'deactivated'}.`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Action failed');
    } finally {
      setActionLoading(null);
    }
  };

  return (
    <div>
      {error && (
        <div className="mb-4 p-4 bg-red-50 border-l-4 border-red-500 rounded-md">
          <p className="text-sm font-medium text-red-800">{error}</p>
        </div>
      )}
      {success && (
        <div className="mb-4 p-4 bg-green-50 border-l-4 border-green-500 rounded-md">
          <p className="text-sm font-medium text-green-800">{success}</p>
        </div>
      )}

      <div className="bg-white rounded-lg shadow overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">All Users</h2>
            <p className="text-sm text-gray-500 mt-0.5">{users.length} registered user{users.length !== 1 ? 's' : ''}</p>
          </div>
          <button
            onClick={fetchUsers}
            className="inline-flex items-center gap-2 px-3 py-1.5 text-sm border border-gray-300 rounded-md text-gray-600 hover:bg-gray-50 transition-colors"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Refresh
          </button>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-16">
            <svg className="animate-spin h-8 w-8 text-blue-500" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
            </svg>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">User</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Joined</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Role</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {users.map((user) => {
                  const busy = actionLoading === user.id;
                  return (
                    <tr key={user.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          <div className="w-9 h-9 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                            <span className="text-sm font-semibold text-blue-700">
                              {(user.full_name || user.email)[0].toUpperCase()}
                            </span>
                          </div>
                          <div>
                            <p className="text-sm font-medium text-gray-900">{user.full_name || '—'}</p>
                            <p className="text-xs text-gray-500">{user.email}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-500 whitespace-nowrap">
                        {new Date(user.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-6 py-4">
                        <span className={`inline-flex px-2 py-0.5 text-xs font-semibold rounded-full ${
                          user.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {user.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <span className={`inline-flex px-2 py-0.5 text-xs font-semibold rounded-full ${
                          user.is_admin ? 'bg-purple-100 text-purple-800' : 'bg-gray-100 text-gray-600'
                        }`}>
                          {user.is_admin ? 'Admin' : 'User'}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => handleSetAdmin(user.id, !user.is_admin)}
                            disabled={busy}
                            className={`px-3 py-1 text-xs font-medium rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                              user.is_admin
                                ? 'bg-purple-100 text-purple-700 hover:bg-purple-200'
                                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                            }`}
                          >
                            {busy ? '...' : user.is_admin ? 'Revoke Admin' : 'Grant Admin'}
                          </button>
                          <button
                            onClick={() => handleSetActive(user.id, !user.is_active)}
                            disabled={busy}
                            className={`px-3 py-1 text-xs font-medium rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                              user.is_active
                                ? 'bg-red-100 text-red-700 hover:bg-red-200'
                                : 'bg-green-100 text-green-700 hover:bg-green-200'
                            }`}
                          >
                            {busy ? '...' : user.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Main AdminPage — tabbed
// ---------------------------------------------------------------------------
const AdminPage = ({ embedded = false }) => {
  const { isAdmin } = useAuth();
  const [activeTab, setActiveTab] = useState('inspector');

  const tabs = [
    { key: 'inspector', label: 'DocStrange Inspector', icon: '🔍' },
    ...(isAdmin ? [{ key: 'users', label: 'Users', icon: '👥' }] : []),
  ];

  return (
    <div className={embedded ? '' : 'min-h-screen bg-gradient-to-br from-slate-50 via-white to-indigo-50 p-8'}>
      <div className="max-w-7xl mx-auto">
        {!embedded && (
          <div className="mb-6">
            <h1 className="text-3xl font-bold text-gray-900 font-display">Admin Panel</h1>
            <p className="text-gray-500 mt-1">Manage users and inspect DocStrange extractions</p>
          </div>
        )}

        {/* Tab bar */}
        <div className="flex gap-1 mb-6 bg-white/60 backdrop-blur rounded-2xl shadow-card border border-gray-100 p-1.5 w-fit">
          {tabs.map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-5 py-2 text-sm font-medium rounded-xl transition-all ${
                activeTab === tab.key
                  ? 'bg-gradient-to-r from-brand-600 to-brand-700 text-white shadow-card'
                  : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
              }`}
            >
              <span className="mr-1.5">{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab content */}
        {activeTab === 'users' && <UsersTab />}
        {activeTab === 'inspector' && (
          <div className="bg-gray-900 rounded-2xl border border-gray-700 shadow-card p-6">
            <div className="mb-5">
              <h2 className="text-lg font-semibold text-gray-100">DocStrange Inspector</h2>
              <p className="text-sm text-gray-400 mt-1">
                Upload a PDF to run a live extraction test, or pick a stored invoice to see its original
                DocStrange response. Use the Field Status table to quickly spot whether an issue is with
                the DocStrange output (template/schema) or our normalization code.
              </p>
            </div>
            <DocStrangeInspector />
          </div>
        )}
      </div>
    </div>
  );
};

export default AdminPage;
