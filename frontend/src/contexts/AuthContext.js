import React, { createContext, useState, useContext, useEffect } from 'react';
import axios from 'axios';
import { API_CONFIG } from '../config/api';

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [accessToken, setAccessToken] = useState(localStorage.getItem('access_token'));
  const [refreshToken, setRefreshToken] = useState(localStorage.getItem('refresh_token'));

  // Configure axios interceptor to add JWT token to all requests
  useEffect(() => {
    const requestInterceptor = axios.interceptors.request.use(
      (config) => {
        if (accessToken) {
          config.headers.Authorization = `Bearer ${accessToken}`;
        }
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor to handle token refresh on 401
    const responseInterceptor = axios.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config;

        // If 401 and we have a refresh token, try to refresh
        if (error.response?.status === 401 && refreshToken && !originalRequest._retry) {
          originalRequest._retry = true;

          try {
            const response = await axios.post(API_CONFIG.ENDPOINTS.AUTH.REFRESH, null, {
              params: { refresh_token: refreshToken }
            });

            const { access_token } = response.data;
            setAccessToken(access_token);
            localStorage.setItem('access_token', access_token);

            // Retry original request with new token
            originalRequest.headers.Authorization = `Bearer ${access_token}`;
            return axios(originalRequest);
          } catch (refreshError) {
            // Refresh failed, logout user
            logout();
            return Promise.reject(refreshError);
          }
        }

        return Promise.reject(error);
      }
    );

    // Cleanup interceptors on unmount
    return () => {
      axios.interceptors.request.eject(requestInterceptor);
      axios.interceptors.response.eject(responseInterceptor);
    };
  }, [accessToken, refreshToken]);

  // Load user info on mount if we have a token
  useEffect(() => {
    const loadUser = async () => {
      if (accessToken) {
        try {
          const response = await axios.get(API_CONFIG.ENDPOINTS.AUTH.ME, {
            headers: { Authorization: `Bearer ${accessToken}` }
          });
          setUser(response.data);
        } catch (error) {
          console.error('Failed to load user:', error);
          // If token is invalid, clear it
          if (error.response?.status === 401) {
            logout();
          }
        }
      }
      setLoading(false);
    };

    loadUser();
  }, [accessToken]);

  const login = async (email, password, rememberMe = false) => {
    try {
      const response = await axios.post(API_CONFIG.ENDPOINTS.AUTH.LOGIN, {
        email,
        password,
        remember_me: rememberMe
      });

      const { access_token, refresh_token } = response.data;

      // Store tokens
      setAccessToken(access_token);
      localStorage.setItem('access_token', access_token);

      if (refresh_token) {
        setRefreshToken(refresh_token);
        localStorage.setItem('refresh_token', refresh_token);
      }

      // Load user info
      const userResponse = await axios.get(API_CONFIG.ENDPOINTS.AUTH.ME, {
        headers: { Authorization: `Bearer ${access_token}` }
      });
      setUser(userResponse.data);

      return { success: true };
    } catch (error) {
      console.error('Login failed:', error);
      return {
        success: false,
        error: error.response?.data?.detail || 'Login failed. Please try again.'
      };
    }
  };

  const signup = async (email, password, fullName) => {
    try {
      // Create account
      await axios.post(API_CONFIG.ENDPOINTS.AUTH.SIGNUP, {
        email,
        password,
        full_name: fullName
      });

      // Auto-login after signup
      return await login(email, password, false);
    } catch (error) {
      console.error('Signup failed:', error);
      return {
        success: false,
        error: error.response?.data?.detail || 'Signup failed. Please try again.'
      };
    }
  };

  const logout = () => {
    setUser(null);
    setAccessToken(null);
    setRefreshToken(null);
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  };

  const value = {
    user,
    loading,
    login,
    signup,
    logout,
    isAuthenticated: !!user,
    isAdmin: !!user?.is_admin,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
