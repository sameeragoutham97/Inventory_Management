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

        results.push({
          fileName: file.name,
          status: 'success',
          data: response.data,
        });

        console.log(`Processed ${file.name}:`, response.data);
      } catch (error) {
        console.error(`Error processing ${file.name}:`, error);
        results.push({
          fileName: file.name,
          status: 'error',
          error:
            error.response && error.response.data && error.response.data.message
              ? error.response.data.message
              : error.message,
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
