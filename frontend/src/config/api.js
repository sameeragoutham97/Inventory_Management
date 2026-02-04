// API Configuration
// This file centralizes all API endpoint configurations

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const API_CONFIG = {
  BASE_URL: API_BASE_URL,

  // Endpoints
  ENDPOINTS: {
    UPLOAD_PDF: `${API_BASE_URL}/upload/pdf`,
    UPLOAD_INVENTORY: `${API_BASE_URL}/upload/inventory`,
    INVOICES: `${API_BASE_URL}/invoices`,
    INVENTORY: `${API_BASE_URL}/inventory`,
    LOGS: `${API_BASE_URL}/logs`,
    HEALTH: `${API_BASE_URL}/health`,
    AUTH: {
      LOGIN: `${API_BASE_URL}/auth/login`,
      SIGNUP: `${API_BASE_URL}/auth/signup`,
      REFRESH: `${API_BASE_URL}/auth/refresh`,
      ME: `${API_BASE_URL}/auth/me`,
      PROFILE: `${API_BASE_URL}/auth/profile`,
      SOAP_SETTINGS: `${API_BASE_URL}/auth/soap-settings`,
      SOAP_CREDENTIALS: `${API_BASE_URL}/auth/soap-settings/credentials`,
    },
    EXPORT: {
      SUPPLIERS: `${API_BASE_URL}/export/suppliers`,
      GENERATE: `${API_BASE_URL}/export/generate`,
      UPDATE_SYSTEM: `${API_BASE_URL}/export/update-system`,
      TEST_SOAP_CONNECTION: `${API_BASE_URL}/export/test-soap-connection`,
    },
  },
};

export default API_CONFIG;
