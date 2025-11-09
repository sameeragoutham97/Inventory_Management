import React, { useState } from 'react';
import axios from 'axios';
import { API_CONFIG } from '../config/api';

const InventoryUploadPage = ({ embedded = false }) => {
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
      // Check if file is Excel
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

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setDragOver(false);
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file first');
      return;
    }

    setUploading(true);
    setError(null);
    setResult(null);
    setUploadProgress(0);
    setUploadStatus('Uploading file...');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(API_CONFIG.ENDPOINTS.UPLOAD_INVENTORY, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          const percentCompleted = Math.round((progressEvent.loaded * 50) / progressEvent.total);
          setUploadProgress(percentCompleted);
          if (percentCompleted === 50) {
            setUploadStatus('Processing Excel file...');
          }
        },
      });

      // Simulate processing progress
      setUploadProgress(75);
      setUploadStatus('Saving to database...');

      await new Promise(resolve => setTimeout(resolve, 500));

      setUploadProgress(100);
      setUploadStatus('Complete!');

      setResult(response.data);
      setFile(null); // Clear the file after successful upload
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload inventory file');
      setUploadProgress(0);
      setUploadStatus('');
    } finally {
      setTimeout(() => {
        setUploading(false);
        setUploadProgress(0);
        setUploadStatus('');
      }, 1000);
    }
  };

  const handleClearFile = () => {
    setFile(null);
    setResult(null);
    setError(null);
  };

  return (
    <div className={embedded ? '' : 'min-h-screen bg-gray-50 p-8'}>
      <div className="max-w-4xl mx-auto">
        {!embedded && (
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">Upload Inventory</h1>
            <p className="text-gray-600 mt-2">
              Upload your Excel file with inventory data
            </p>
          </div>
        )}

        {/* Upload Area */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4">Select Excel File</h2>

          {/* Info about expected columns */}
          <div className="mb-4 p-4 bg-blue-50 rounded-md border border-blue-200">
            <h3 className="text-sm font-semibold text-blue-900 mb-2">Required Excel</h3>
            <p className="text-sm text-blue-800 mb-2">
              Please download the excel by using Mass Download option.
            </p>
          </div>

          {/* Drag and Drop Area */}
          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
              dragOver
                ? 'border-blue-500 bg-blue-50'
                : 'border-gray-300 bg-gray-50'
            }`}
          >
            <div className="space-y-4">
              <div className="flex justify-center">
                <svg
                  className="w-16 h-16 text-gray-400"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                  />
                </svg>
              </div>
              <div>
                <p className="text-lg font-medium text-gray-900">
                  Drop your Excel file here, or click to browse
                </p>
                <p className="text-sm text-gray-500 mt-1">
                  Supports .xlsx and .xls files
                </p>
              </div>
              <div>
                <label className="cursor-pointer inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500">
                  <span>Choose File</span>
                  <input
                    type="file"
                    className="hidden"
                    accept=".xlsx,.xls"
                    onChange={handleFileSelect}
                  />
                </label>
              </div>
            </div>
          </div>

          {/* Selected File Display */}
          {file && (
            <div className="mt-4 p-4 bg-gray-50 rounded-md border border-gray-200">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <svg
                    className="w-8 h-8 text-green-500"
                    fill="currentColor"
                    viewBox="0 0 20 20"
                  >
                    <path
                      fillRule="evenodd"
                      d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4zm2 6a1 1 0 011-1h6a1 1 0 110 2H7a1 1 0 01-1-1zm1 3a1 1 0 100 2h6a1 1 0 100-2H7z"
                      clipRule="evenodd"
                    />
                  </svg>
                  <div>
                    <p className="text-sm font-medium text-gray-900">{file.name}</p>
                    <p className="text-xs text-gray-500">
                      {(file.size / 1024).toFixed(2)} KB
                    </p>
                  </div>
                </div>
                <button
                  onClick={handleClearFile}
                  className="text-red-600 hover:text-red-800 text-sm font-medium"
                >
                  Remove
                </button>
              </div>
            </div>
          )}

          {/* Upload Button */}
          {file && !uploading && (
            <div className="mt-6">
              <button
                onClick={handleUpload}
                className="w-full py-3 px-4 rounded-md text-white font-medium transition-colors bg-green-600 hover:bg-green-700"
              >
                Upload Inventory
              </button>
            </div>
          )}

          {/* Progress Bar */}
          {uploading && (
            <div className="mt-6">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-sm font-medium text-blue-700">{uploadStatus}</span>
                <span className="text-sm font-semibold text-blue-700">{uploadProgress}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                <div
                  className="bg-blue-600 h-3 rounded-full transition-all duration-300 ease-out"
                  style={{ width: `${uploadProgress}%` }}
                >
                  <div className="h-full w-full bg-gradient-to-r from-blue-400 to-blue-600 animate-pulse"></div>
                </div>
              </div>
              <p className="text-xs text-gray-600 mt-2 text-center">
                Please wait while we process your inventory file...
              </p>
            </div>
          )}
        </div>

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

        {/* Success Result */}
        {result && result.success && (
          <div className="bg-green-50 border-l-4 border-green-500 p-4 rounded-md shadow">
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
                      <p className="text-xs text-gray-600 mb-1">Items Updated (Duplicates)</p>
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
                {result.updated_items > 0 && (
                  <div className="mt-3 p-2 bg-blue-50 rounded-md border border-blue-200">
                    <p className="text-xs text-blue-800">
                      <strong>Note:</strong> {result.updated_items} duplicate item(s) were found and updated with the latest data from your file. Duplicates are identified by matching ProductId and SupplierCode.
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default InventoryUploadPage;
