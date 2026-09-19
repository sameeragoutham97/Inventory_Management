import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import UploadArea from '../components/UploadArea';
import FileList from '../components/FileList';
import ProcessButton from '../components/ProcessButton';
import { useFileUpload } from '../hooks/useFileUpload';
import InvoicesPage from './InvoicesPage';
import InventoryUploadPage from './InventoryUploadPage';
import InventoryListPage from './InventoryListPage';
import ExportPage from './ExportPage';

const DashboardPage = () => {
  const navigate = useNavigate();
  const { user, logout, isAdmin } = useAuth();
  const [activeTab, setActiveTab] = useState('upload');
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const {
    files,
    dragOver,
    setDragOver,
    processing,
    status,
    results,
    handleFileSelect,
    handleDrop,
    clearFiles,
    removeFile,
    processFiles
  } = useFileUpload();

  const handleLogout = () => {
    logout();
    navigate('/home');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-indigo-50">
      {/* Dashboard Header */}
      <header className="bg-white/80 backdrop-blur-md shadow-sm border-b border-gray-100 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center shadow-glow">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900 font-display">Invoice Management Dashboard</h1>
                <p className="text-xs text-gray-500">
                  Welcome back, {user?.full_name || user?.email}
                </p>
              </div>
            </div>

            {/* Right corner: Hub + User menu */}
            <div className="flex items-center gap-3">

              {/* User dropdown */}
              <div className="relative">
                <button
                  onClick={() => setUserMenuOpen(!userMenuOpen)}
                  className="flex items-center gap-2 px-3 py-2 rounded-xl bg-gray-100 hover:bg-gray-200 transition-all text-sm font-medium"
                >
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center text-white font-semibold text-sm">
                    {(user?.full_name || user?.email || '?')[0].toUpperCase()}
                  </div>
                  <span className="text-gray-700 font-medium hidden sm:inline">{user?.full_name || user?.email}</span>
                  <svg className={`w-4 h-4 text-gray-500 transition-transform ${userMenuOpen ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 9l6 6m0 0l-6 6" />
                  </svg>
                </button>

                {userMenuOpen && (
                  <div className="absolute right-0 mt-2 w-72 rounded-2xl bg-white shadow-card-hover border border-gray-100 z-20 animate-fade-in">
                    {/* User card */}
                    <div className="p-4 border-b border-gray-100">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-12 rounded-full bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center text-white font-bold text-lg">
                          {(user?.full_name || user?.email || '?')[0].toUpperCase()}
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-semibold text-gray-900 truncate">{user?.full_name || 'User'}</p>
                          <p className="text-xs text-gray-500 truncate">{user?.email}</p>
                        </div>
                      </div>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                          user?.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {user?.is_active ? 'Active' : 'Inactive'}
                        </span>
                        {user?.is_verified && (
                          <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                            Verified
                          </span>
                        )}
                        {isAdmin && (
                          <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-violet-100 text-violet-800">
                            Admin
                          </span>
                        )}
                        <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-600">
                          Since {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}
                        </span>
                      </div>
                    </div>

                    {/* Menu items */}
                    <div className="p-2 space-y-1">
                      <button
                        onClick={() => { setUserMenuOpen(false); navigate('/profile'); }}
                        className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-gray-700 hover:bg-gray-100 transition-colors"
                      >
                        <svg className="w-4 h-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                            d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                            d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        </svg>
                        Settings
                      </button>
                      <button
                        onClick={handleLogout}
                        className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-red-600 hover:bg-red-50 transition-colors"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                        Logout
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Tabs + Content: vertical sidebar layout */}
      <div className="mx-auto px-4 sm:px-6 lg:px-8 mt-6">
        <div className="flex gap-6">
          {/* Vertical tab sidebar - collapsible */}
          <aside className={`${sidebarCollapsed ? 'w-14' : 'w-56'} shrink-0 bg-white/60 backdrop-blur rounded-2xl shadow-card border border-gray-100 flex flex-col gap-1.5 transition-all duration-300`}>
            {[
              { key: 'upload', label: 'Upload Invoice', icon: '📤' },
              { key: 'invoices', label: 'My Invoices', icon: '🧾' },
              { key: 'upload-inventory', label: 'Upload Inventory', icon: '📦' },
              { key: 'my-inventory', label: 'My Inventory', icon: '🗃️' },
              { key: 'export', label: 'Export', icon: '📤' },
              ...(isAdmin ? [{ key: 'logs', label: 'Logs', icon: '📜' }] : []),
              ...(isAdmin ? [{ key: 'admin', label: 'Admin', icon: '🛡️' }] : []),
            ].map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                title={tab.label}
                className={`w-full flex items-center justify-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  activeTab === tab.key
                    ? 'bg-gradient-to-r from-brand-600 to-brand-700 text-white shadow-card'
                    : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }`}
              >
                <span className="text-lg w-6 text-center shrink-0">{tab.icon}</span>
                {!sidebarCollapsed && (
                  <>
                    <span className="flex-1 text-left">{tab.label}</span>
                    {activeTab === tab.key && (
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                    )}
                  </>
                )}
              </button>
            ))}

            {/* Toggle button pinned to the bottom */}
            <button
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
              className="mt-auto self-end w-8 h-8 rounded-lg bg-gray-100 hover:bg-gray-200 flex items-center justify-center text-gray-600 text-lg transition-all"
              title={sidebarCollapsed ? 'Expand menu' : 'Collapse menu'}
            >
              {sidebarCollapsed ? '→' : '←'}
            </button>
          </aside>

          {/* Tab Content */}
          <div className="flex-1 min-w-0">
        {activeTab === 'upload' && (
          <div className="space-y-6">
            <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6">
              <h2 className="text-xl font-semibold mb-4">Upload PDF Invoices</h2>
              <UploadArea
                dragOver={dragOver}
                setDragOver={setDragOver}
                onDrop={handleDrop}
                onFileSelect={handleFileSelect}
              />
            </div>

            {/* Supported Suppliers */}
            <div className="bg-brand-50 border border-brand-200 rounded-2xl p-4">
              <h3 className="text-sm font-semibold text-brand-900 mb-2">Supported Supplier Invoices</h3>
              <div className="flex flex-wrap gap-2">
                {[
                  'LEGO',
                  'Mattel',
                  'Holdson',
                  'Harvey Wholesale',
                  'Croftminster',
                  'Modern Brands',
                  'Voodle',
                  'SSS Toys / K&K Wholesale',
                  'Sweetpea',
                  'Triton Sourcing',
                  'Logicali',
                ].map((supplier) => (
                  <span
                    key={supplier}
                    className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800"
                  >
                    {supplier}
                  </span>
                ))}
              </div>
              <p className="text-xs text-blue-700 mt-2">
                Only PDF invoices from these suppliers are currently supported.
              </p>
            </div>

            {/* Selected Files Section - Only show when files are selected */}
            {files.length > 0 && (
              <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6">
                <h2 className="text-xl font-semibold mb-4">Selected Files</h2>
                <FileList files={files} onRemove={removeFile} />
                <div className="mt-6">
                  <ProcessButton
                    files={files}
                    onProcess={processFiles}
                    processing={processing}
                  />
                </div>
              </div>
            )}

            {/* Notifications for processing status and results - Always show when there are results */}
            {(processing || results.length > 0) && (
              <div className="space-y-3">
                {/* Processing notification */}
                {processing && (
                  <div className="bg-blue-50 border-l-4 border-blue-500 p-4 rounded-md shadow">
                    <div className="flex items-start">
                      <div className="flex-shrink-0">
                        <svg className="h-5 w-5 text-blue-500 animate-spin" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                        </svg>
                      </div>
                      <div className="ml-3 flex-1">
                        <p className="text-sm font-medium text-blue-800">Processing invoices...</p>
                        <p className="text-sm text-blue-700 mt-1">{status}</p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Success/Error notifications for each result */}
                {results.map((result, index) => (
                  <div
                    key={index}
                    className={`border-l-4 p-4 rounded-md shadow ${
                      result.status === 'success'
                        ? 'bg-green-50 border-green-500'
                        : 'bg-red-50 border-red-500'
                    }`}
                  >
                    <div className="flex items-start">
                      <div className="flex-shrink-0">
                        {result.status === 'success' ? (
                          <svg className="h-5 w-5 text-green-500" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                          </svg>
                        ) : (
                          <svg className="h-5 w-5 text-red-500" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                          </svg>
                        )}
                      </div>
                      <div className="ml-3 flex-1">
                        <p className={`text-sm font-medium ${
                          result.status === 'success' ? 'text-green-800' : 'text-red-800'
                        }`}>
                          {result.fileName}
                        </p>
                        {result.status === 'success' ? (
                          <p className="text-sm text-green-700 mt-1">
                            Successfully processed and saved to database
                          </p>
                        ) : (
                          <p className="text-sm text-red-700 mt-1">
                            {result.error || 'Failed to process'}
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}

                {/* Completion notification */}
                {!processing && results.length > 0 && (
                  <div className="bg-blue-50 border-l-4 border-blue-500 p-4 rounded-md shadow">
                    <div className="flex items-start">
                      <div className="flex-shrink-0">
                        <svg className="h-5 w-5 text-blue-500" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                          <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                        </svg>
                      </div>
                      <div className="ml-3">
                        <p className="text-sm font-medium text-blue-800">Processing complete!</p>
                        <p className="text-sm text-blue-700 mt-1">
                          All invoices have been processed. View them in the "My Invoices" tab.
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {activeTab === 'invoices' && (
          <div className="bg-white rounded-2xl shadow-card border border-gray-100">
            <InvoicesPage embedded={true} />
          </div>
        )}

        {activeTab === 'upload-inventory' && (
          <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6">
            <InventoryUploadPage embedded={true} />
          </div>
        )}

        {activeTab === 'my-inventory' && (
          <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6">
            <InventoryListPage embedded={true} />
          </div>
        )}

        {activeTab === 'export' && (
          <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6">
            <ExportPage embedded={true} />
          </div>
        )}
          </div>{/* end content */}
        </div>{/* end flex sidebar+content */}
      </div>{/* end max-w container */}
    </div>
  );
};

export default DashboardPage;
