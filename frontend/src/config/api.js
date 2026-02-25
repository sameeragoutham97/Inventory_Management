// API Configuration
// This file centralizes all API endpoint configurations

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const API_CONFIG = {
  BASE_URL: API_BASE_URL,

  // Endpoints
  ENDPOINTS: {
    UPLOAD_PDF: `${API_BASE_URL}/upload/pdf`,
    UPLOAD_INVENTORY: `${API_BASE_URL}/upload/inventory`,
    INVENTORY_API_PREVIEW: `${API_BASE_URL}/inventory/api-preview`,
    INVENTORY_API_SYNC: `${API_BASE_URL}/inventory/api-sync`,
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
      API_KEYS: `${API_BASE_URL}/auth/api-keys`,
      API_KEYS_TEST: `${API_BASE_URL}/auth/api-keys/test`,
      ADMIN_USERS: `${API_BASE_URL}/auth/admin/users`,
      ADMIN_SET_ADMIN: (id) => `${API_BASE_URL}/auth/admin/users/${id}/set-admin`,
      ADMIN_SET_ACTIVE: (id) => `${API_BASE_URL}/auth/admin/users/${id}/set-active`,
    },
    ADMIN: {
      INVOICES: `${API_BASE_URL}/admin/invoices`,
      INVOICE_RAW_DATA: (id) => `${API_BASE_URL}/admin/invoices/${id}/raw-data`,
      DEBUG_EXTRACT: `${API_BASE_URL}/admin/debug/extract`,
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
