import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { API_CONFIG } from '../config/api';

const ProfilePage = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  // Profile data
  const [profile, setProfile] = useState(null);

  // SOAP settings form
  const [soapSettings, setSoapSettings] = useState({
    wsdl_url: '',
    username: '',
    password: '',
    client_id: '',
  });
  const [hasExistingPassword, setHasExistingPassword] = useState(false);

  // Inventory API key form
  const [apiKeys, setApiKeys] = useState({ subscription_key: '', api_key: '' });
  const [apiKeyStatus, setApiKeyStatus] = useState({ has_subscription_key: false, has_api_key: false });
  const [savingApiKeys, setSavingApiKeys] = useState(false);
  const [testingApiKeys, setTestingApiKeys] = useState(false);

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.get(API_CONFIG.ENDPOINTS.AUTH.PROFILE, {
        headers: { Authorization: `Bearer ${token}` },
      });

      setProfile(response.data);

      // Set SOAP settings from profile
      const soap = response.data.soap_settings || {};
      setSoapSettings({
        wsdl_url: soap.wsdl_url || '',
        username: soap.username || '',
        password: '', // Never returned from server
        client_id: soap.client_id || '',
      });
      setHasExistingPassword(soap.has_password || false);

      // Set API key status from profile (values never returned)
      const apiKeyInfo = response.data.api_key_settings || {};
      setApiKeyStatus({
        has_subscription_key: apiKeyInfo.has_subscription_key || false,
        has_api_key: apiKeyInfo.has_api_key || false,
      });
    } catch (err) {
      setError('Failed to load profile');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSoapSettingChange = (field, value) => {
    setSoapSettings((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleSaveSoapSettings = async () => {
    setSaving(true);
    setError(null);
    setSuccess(null);

    try {
      const token = localStorage.getItem('access_token');

      // Only send password if it was changed (not empty)
      const dataToSend = {
        wsdl_url: soapSettings.wsdl_url,
        username: soapSettings.username,
        client_id: soapSettings.client_id,
      };

      // Only include password if user entered a new one
      if (soapSettings.password) {
        dataToSend.password = soapSettings.password;
      }

      await axios.put(API_CONFIG.ENDPOINTS.AUTH.SOAP_SETTINGS, dataToSend, {
        headers: { Authorization: `Bearer ${token}` },
      });

      setSuccess('SOAP settings saved successfully!');
      setHasExistingPassword(dataToSend.password ? true : hasExistingPassword);
      setSoapSettings((prev) => ({ ...prev, password: '' })); // Clear password field
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save SOAP settings');
    } finally {
      setSaving(false);
    }
  };

  const handleTestConnection = async () => {
    if (!soapSettings.wsdl_url || !soapSettings.username) {
      setError('WSDL URL and Username are required to test connection');
      return;
    }

    // Need password - either from form or existing
    if (!soapSettings.password && !hasExistingPassword) {
      setError('Password is required to test connection');
      return;
    }

    setTesting(true);
    setError(null);
    setSuccess(null);

    try {
      const token = localStorage.getItem('access_token');

      // If password is provided, use it; otherwise fetch stored credentials
      let credentials = {
        wsdl_url: soapSettings.wsdl_url,
        username: soapSettings.username,
        password: soapSettings.password,
        client_id: soapSettings.client_id,
      };

      if (!soapSettings.password && hasExistingPassword) {
        // Fetch stored credentials
        const credResponse = await axios.get(
          API_CONFIG.ENDPOINTS.AUTH.SOAP_CREDENTIALS,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        if (credResponse.data.configured) {
          credentials.password = credResponse.data.credentials.password;
        }
      }

      await axios.post(
        API_CONFIG.ENDPOINTS.EXPORT.TEST_SOAP_CONNECTION,
        credentials,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      setSuccess('SOAP connection test successful!');
    } catch (err) {
      setError(err.response?.data?.detail || 'SOAP connection test failed');
    } finally {
      setTesting(false);
    }
  };

  const handleSaveApiKeys = async () => {
    if (!apiKeys.subscription_key && !apiKeys.api_key) {
      setError('Enter at least one key to save');
      return;
    }
    setSavingApiKeys(true);
    setError(null);
    setSuccess(null);
    try {
      const token = localStorage.getItem('access_token');
      const payload = {};
      if (apiKeys.subscription_key) payload.subscription_key = apiKeys.subscription_key;
      if (apiKeys.api_key) payload.api_key = apiKeys.api_key;

      const response = await axios.put(API_CONFIG.ENDPOINTS.AUTH.API_KEYS, payload, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setApiKeyStatus(response.data);
      setApiKeys({ subscription_key: '', api_key: '' });
      setSuccess('Retail Express RESTful API keys saved and encrypted successfully!');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save API keys');
    } finally {
      setSavingApiKeys(false);
    }
  };

  const handleClearApiKeys = async () => {
    if (!window.confirm('Are you sure you want to clear your Retail Express RESTful API keys?')) return;
    setSavingApiKeys(true);
    setError(null);
    try {
      const token = localStorage.getItem('access_token');
      await axios.delete(API_CONFIG.ENDPOINTS.AUTH.API_KEYS, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setApiKeyStatus({ has_subscription_key: false, has_api_key: false });
      setApiKeys({ subscription_key: '', api_key: '' });
      setSuccess('Retail Express RESTful API keys cleared');
    } catch (err) {
      setError('Failed to clear API keys');
    } finally {
      setSavingApiKeys(false);
    }
  };

  const handleTestApiConnection = async () => {
    // Need keys either from form fields or already stored
    const hasFormKeys = apiKeys.subscription_key && apiKeys.api_key;
    const hasStoredKeys = apiKeyStatus.has_subscription_key && apiKeyStatus.has_api_key;

    if (!hasFormKeys && !hasStoredKeys) {
      setError('Enter both keys, or save them first, before testing the connection.');
      return;
    }

    setTestingApiKeys(true);
    setError(null);
    setSuccess(null);

    try {
      const token = localStorage.getItem('access_token');
      // Send form keys if entered; backend falls back to stored keys if fields are empty
      const response = await axios.post(
        API_CONFIG.ENDPOINTS.AUTH.API_KEYS_TEST,
        {
          subscription_key: apiKeys.subscription_key || null,
          api_key: apiKeys.api_key || null,
        },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setSuccess(response.data.message);
    } catch (err) {
      setError(err.response?.data?.detail || 'Connection test failed');
    } finally {
      setTestingApiKeys(false);
    }
  };

  const handleClearSettings = async () => {
    if (!window.confirm('Are you sure you want to clear all SOAP settings?')) {
      return;
    }

    setSaving(true);
    setError(null);

    try {
      const token = localStorage.getItem('access_token');
      await axios.delete(API_CONFIG.ENDPOINTS.AUTH.SOAP_SETTINGS, {
        headers: { Authorization: `Bearer ${token}` },
      });

      setSoapSettings({
        wsdl_url: '',
        username: '',
        password: '',
        client_id: '',
      });
      setHasExistingPassword(false);
      setSuccess('SOAP settings cleared');
    } catch (err) {
      setError('Failed to clear settings');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <svg
            className="animate-spin h-12 w-12 text-blue-500 mx-auto"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            ></circle>
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            ></path>
          </svg>
          <p className="text-gray-600 mt-4">Loading profile...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-3xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Profile Settings</h1>
            <p className="text-gray-600 mt-1">Manage your account and API settings</p>
          </div>
          <button
            onClick={() => navigate('/dashboard')}
            className="flex items-center text-blue-600 hover:text-blue-800 transition font-semibold"
          >
            <svg
              className="w-5 h-5 mr-2"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M15 19l-7-7 7-7"
              />
            </svg>
            Back to Dashboard
          </button>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border-l-4 border-red-500 p-4 rounded-md shadow mb-6">
            <div className="flex items-start">
              <svg
                className="h-5 w-5 text-red-500 flex-shrink-0"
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
              <p className="ml-3 text-sm font-medium text-red-800">{error}</p>
            </div>
          </div>
        )}

        {/* Success Message */}
        {success && (
          <div className="bg-green-50 border-l-4 border-green-500 p-4 rounded-md shadow mb-6">
            <div className="flex items-start">
              <svg
                className="h-5 w-5 text-green-500 flex-shrink-0"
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
              <p className="ml-3 text-sm font-medium text-green-800">{success}</p>
            </div>
          </div>
        )}

        {/* Account Info Card */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Account Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-500">Email</label>
              <p className="text-gray-900">{profile?.email}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-500">Full Name</label>
              <p className="text-gray-900">{profile?.full_name || '-'}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-500">Member Since</label>
              <p className="text-gray-900">
                {profile?.created_at
                  ? new Date(profile.created_at).toLocaleDateString()
                  : '-'}
              </p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-500">Status</label>
              <span
                className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                  profile?.is_active
                    ? 'bg-green-100 text-green-800'
                    : 'bg-red-100 text-red-800'
                }`}
              >
                {profile?.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
          </div>
        </div>

        {/* Retail Express RESTful API Card */}
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-xl font-semibold text-gray-900">Retail Express RESTful API</h2>
              <p className="text-sm text-gray-500 mt-1">
                Keys are encrypted with AES-256 (Fernet) before being stored — the plain values are never saved.
              </p>
            </div>
            {(apiKeyStatus.has_subscription_key && apiKeyStatus.has_api_key) && (
              <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">
                Configured
              </span>
            )}
          </div>

          {/* Status badges */}
          <div className="flex gap-3 mb-4">
            <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium ${
              apiKeyStatus.has_subscription_key ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'
            }`}>
              <span className={`w-2 h-2 rounded-full ${apiKeyStatus.has_subscription_key ? 'bg-green-500' : 'bg-gray-400'}`}></span>
              Subscription Key {apiKeyStatus.has_subscription_key ? 'saved' : 'not set'}
            </span>
            <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium ${
              apiKeyStatus.has_api_key ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'
            }`}>
              <span className={`w-2 h-2 rounded-full ${apiKeyStatus.has_api_key ? 'bg-green-500' : 'bg-gray-400'}`}></span>
              x-api-key {apiKeyStatus.has_api_key ? 'saved' : 'not set'}
            </span>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Subscription Key (Ocp-Apim-Subscription-Key)
                {apiKeyStatus.has_subscription_key && (
                  <span className="ml-2 text-xs text-green-600">(saved — leave blank to keep current)</span>
                )}
              </label>
              <input
                type="password"
                value={apiKeys.subscription_key}
                onChange={(e) => setApiKeys((prev) => ({ ...prev, subscription_key: e.target.value }))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder={apiKeyStatus.has_subscription_key ? '••••••••' : 'Enter subscription key'}
                autoComplete="new-password"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                API Key (x-api-key)
                {apiKeyStatus.has_api_key && (
                  <span className="ml-2 text-xs text-green-600">(saved — leave blank to keep current)</span>
                )}
              </label>
              <input
                type="password"
                value={apiKeys.api_key}
                onChange={(e) => setApiKeys((prev) => ({ ...prev, api_key: e.target.value }))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder={apiKeyStatus.has_api_key ? '••••••••' : 'Enter x-api-key'}
                autoComplete="new-password"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-3 mt-6 pt-4 border-t border-gray-200">
            <button
              onClick={handleSaveApiKeys}
              disabled={savingApiKeys || testingApiKeys}
              className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {savingApiKeys ? 'Saving...' : 'Save & Encrypt Keys'}
            </button>
            <button
              onClick={handleTestApiConnection}
              disabled={
                testingApiKeys ||
                savingApiKeys ||
                (!apiKeys.subscription_key && !apiKeyStatus.has_subscription_key) ||
                (!apiKeys.api_key && !apiKeyStatus.has_api_key)
              }
              className="px-6 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {testingApiKeys ? 'Testing...' : 'Test Connection'}
            </button>
            {(apiKeyStatus.has_subscription_key || apiKeyStatus.has_api_key) && (
              <button
                onClick={handleClearApiKeys}
                disabled={savingApiKeys || testingApiKeys}
                className="px-6 py-2 bg-red-100 text-red-700 rounded-md hover:bg-red-200 transition-colors disabled:opacity-50"
              >
                Clear Keys
              </button>
            )}
          </div>
        </div>

        {/* SOAP API Settings Card */}
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-xl font-semibold text-gray-900">Retail Express SOAP API Keys</h2>
              <p className="text-sm text-gray-500 mt-1">
                Keys are encrypted with AES-256 (Fernet) before being stored — the plain values are never saved.
              </p>
            </div>
            {(soapSettings.wsdl_url || hasExistingPassword) && (
              <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-800">
                Configured
              </span>
            )}
          </div>

          <div className="space-y-4">
            {/* WSDL URL */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                WSDL URL *
              </label>
              <input
                type="url"
                value={soapSettings.wsdl_url}
                onChange={(e) => handleSoapSettingChange('wsdl_url', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="https://..."
              />
            </div>

            {/* Username */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Username *
              </label>
              <input
                type="text"
                value={soapSettings.username}
                onChange={(e) => handleSoapSettingChange('username', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="API username"
              />
            </div>

            {/* Password */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Password *
                {hasExistingPassword && (
                  <span className="ml-2 text-xs text-green-600">(saved - leave blank to keep current)</span>
                )}
              </label>
              <input
                type="password"
                value={soapSettings.password}
                onChange={(e) => handleSoapSettingChange('password', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder={hasExistingPassword ? '••••••••' : 'API password'}
              />
            </div>

            {/* Client ID */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Client ID (Optional)
              </label>
              <input
                type="text"
                value={soapSettings.client_id}
                onChange={(e) => handleSoapSettingChange('client_id', e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="Retail Express Client ID"
              />
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap gap-3 mt-6 pt-4 border-t border-gray-200">
            <button
              onClick={handleSaveSoapSettings}
              disabled={saving}
              className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {saving ? 'Saving...' : 'Save Settings'}
            </button>
            <button
              onClick={handleTestConnection}
              disabled={testing || !soapSettings.wsdl_url || !soapSettings.username}
              className="px-6 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {testing ? 'Testing...' : 'Test Connection'}
            </button>
            {(soapSettings.wsdl_url || hasExistingPassword) && (
              <button
                onClick={handleClearSettings}
                disabled={saving}
                className="px-6 py-2 bg-red-100 text-red-700 rounded-md hover:bg-red-200 transition-colors disabled:opacity-50"
              >
                Clear Settings
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProfilePage;
