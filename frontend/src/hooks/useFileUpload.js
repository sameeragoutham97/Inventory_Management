import { useState } from 'react';
import axios from 'axios';
import { API_CONFIG } from '../config/api';

export const useFileUpload = () => {
  const [files, setFiles] = useState([]);
  const [dragOver, setDragOver] = useState(false);
  const [processing, setIsProcessing] = useState(false);
  const [status, setProcessingStatus] = useState('');
  const [results, setProcessedResults] = useState([]);

  const handleFileSelect = (e) => {
    const selected = Array.from(e.target.files);
    setFiles((prev) => [...prev, ...selected]);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = Array.from(e.dataTransfer.files).filter(
      (file) => file.type === "application/pdf"
    );
    setFiles((prev) => [...prev, ...dropped]);
  };

  const clearFiles = () => {
    setFiles([]);
    setProcessedResults([]);
    setProcessingStatus('');
  };

  const removeFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const processFiles = async () => {
    setIsProcessing(true);
    setProcessedResults([]);
    setProcessingStatus('Starting processing...');

    const results = [];

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      setProcessingStatus(
        `Processing ${file.name} (${i + 1} of ${files.length})`
      );

      try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await axios.post(
          API_CONFIG.ENDPOINTS.UPLOAD_PDF,
          formData,
          {
            headers: { 'Content-Type': 'multipart/form-data' },
          }
        );

        // Check for error status in response (legacy error handling)
        if (response.data.status === 'error') {
          console.error(`Error processing ${file.name}:`, response.data.message);
          results.push({
            fileName: file.name,
            status: 'error',
            error: response.data.message || 'Unknown error occurred',
          });
        } else {
          results.push({
            fileName: file.name,
            status: 'success',
            data: response.data,
            invoiceId: response.data.invoice_id,
          });
          console.log(`Processed ${file.name}:`, response.data);

          // Log invoice save status
          if (response.data.saved_to_db && response.data.invoice_id) {
            console.log(`Invoice saved to database with ID: ${response.data.invoice_id}`);
          } else if (response.data.saved_to_db && !response.data.invoice_id) {
            console.warn(`Invoice was supposed to be saved but no ID returned for: ${file.name}`);
          }
        }
      } catch (error) {
        console.error(`Error processing ${file.name}:`, error);
        results.push({
          fileName: file.name,
          status: 'error',
          error:
            error.response?.data?.detail ||
            error.response?.data?.message ||
            error.message ||
            'Failed to process file',
        });
      }
    }

    setProcessedResults(results);
    setIsProcessing(false);
    setProcessingStatus('Processing complete!');

    // Clear files after processing is complete to avoid duplicate uploads
    setFiles([]);
  };

  return {
    files,
    dragOver,
    processing,
    status,
    results,
    setDragOver,
    handleFileSelect,
    handleDrop,
    clearFiles,
    removeFile,
    processFiles
  };
};
