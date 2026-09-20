import axios from 'axios';
import { API_CONFIG } from '../config/api';

export const processFile = async (file, onProgress) => {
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
      return {
        fileName: file.name,
        status: 'error',
        error: response.data.message || 'Unknown error occurred',
      };
    }

    // Log invoice save status
    if (response.data.saved_to_db && response.data.invoice_id) {
      console.log(`Invoice saved to database with ID: ${response.data.invoice_id}`);
    }

    return {
      fileName: file.name,
      status: 'success',
      data: response.data,
      invoiceId: response.data.invoice_id,
    };
  } catch (error) {
    console.error(`Error processing ${file.name}:`, error);
    return {
      fileName: file.name,
      status: 'error',
      error:
        error.response?.data?.detail ||
        error.response?.data?.message ||
        error.message ||
        'Failed to process file',
    };
  }
};

export const processBatchFiles = async (files, onProgress, onStatusUpdate) => {
  onStatusUpdate('Starting processing...');
  const results = [];

  for (let i = 0; i < files.length; i++) {
    const file = files[i];
    onStatusUpdate(`Processing ${file.name} (${i + 1} of ${files.length})`);

    const result = await processFile(file);
    results.push(result);

    if (onProgress) {
      onProgress(i + 1, files.length);
    }
  }

  onStatusUpdate('Processing complete!');
  return results;
};

export const fetchInvoices = async () => {
  try {
    const response = await axios.get(API_CONFIG.ENDPOINTS.INVOICES);
    return response.data;
  } catch (error) {
    console.error('Error fetching invoices:', error);
    throw error;
  }
};

export const fetchInvoiceById = async (invoiceId) => {
  try {
    const response = await axios.get(`${API_CONFIG.ENDPOINTS.INVOICES}/${invoiceId}`);
    return response.data;
  } catch (error) {
    console.error(`Error fetching invoice ${invoiceId}:`, error);
    throw error;
  }
};

export const deleteInvoice = async (invoiceId) => {
  try {
    const response = await axios.delete(`${API_CONFIG.ENDPOINTS.INVOICES}/${invoiceId}`);
    return response.data;
  } catch (error) {
    console.error(`Error deleting invoice ${invoiceId}:`, error);
    throw error;
  }
};

export const updateInvoice = async (invoiceId, data) => {
  try {
    const response = await axios.put(`${API_CONFIG.ENDPOINTS.INVOICES}/${invoiceId}`, data);
    return response.data;
  } catch (error) {
    console.error(`Error updating invoice ${invoiceId}:`, error);
    throw error;
  }
};