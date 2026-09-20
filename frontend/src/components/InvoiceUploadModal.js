import React from 'react';
import { useFileUpload } from '../hooks/useFileUpload';
import UploadArea from './UploadArea';
import FileList from './FileList';
import ProcessButton from './ProcessButton';

const InvoiceUploadModal = ({ onClose, onUploaded }) => {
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
    processFiles
  } = useFileUpload();

  const handleProcess = async () => {
    await processFiles();
    // Close the popup once processing is completed
    if (onUploaded) onUploaded();
    if (onClose) onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm animate-fade-in" onClick={onClose}>
      <div
        className="bg-white rounded-2xl shadow-card-hover border border-gray-100 w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6 animate-slide-up"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-xl font-bold text-gray-900 font-display">Upload PDF Invoices</h2>
            <p className="text-sm text-gray-500">Select one or more PDF invoices to extract and store</p>
          </div>
          <button
            onClick={onClose}
            className="w-9 h-9 rounded-lg bg-gray-100 hover:bg-gray-200 flex items-center justify-center text-gray-600 text-xl transition-colors"
            title="Close"
          >
            ×
          </button>
        </div>

        {/* Upload area + Selected Files - horizontal layout */}
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1">
            <UploadArea
              dragOver={dragOver}
              setDragOver={setDragOver}
              onDrop={handleDrop}
              onFileSelect={handleFileSelect}
            />
          </div>

          {/* Selected Files - shown once files are selected */}
          <div className="flex-1">
            {files.length > 0 && (
              <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6 h-full">
                <FileList files={files} onClear={clearFiles} />
                <div className="mt-6">
                  <ProcessButton
                    files={files}
                    onProcess={handleProcess}
                    processing={processing}
                  />
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="mt-4 bg-brand-50 border border-brand-200 rounded-2xl p-4">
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

        {/* Processing status */}
        {processing && (
          <div className="mt-4 bg-blue-50 border-l-4 border-blue-500 p-4 rounded-md shadow">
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

        {/* Results */}
        {results.length > 0 && (
          <div className="mt-4 space-y-3">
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
          </div>
        )}
      </div>
    </div>
  );
};

export default InvoiceUploadModal;