import axios from 'axios';

const normalizeConfiguredApiUrl = (rawUrl) => {
  const trimmed = String(rawUrl || '').trim().replace(/\/+$/, '');
  if (!trimmed) return '';
  if (trimmed.endsWith('/api')) {
    return trimmed;
  }
  return `${trimmed}/api`;
};

const resolveApiBaseUrl = () => {
  if (import.meta.env.VITE_API_URL) {
    const normalized = normalizeConfiguredApiUrl(import.meta.env.VITE_API_URL);
    if (normalized) return normalized;
  }
  if (typeof window !== 'undefined' && window.location) {
    const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:';
    const host = window.location.hostname || 'localhost';
    if (protocol === 'https:' && !window.location.port) {
      return '/api';
    }
    return `${protocol}//${host}:8000/api`;
  }
  return 'http://localhost:8000/api';
};

const API_BASE_URL = resolveApiBaseUrl();

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Attach JWT token and browser IANA timezone to every request
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    try {
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (tz) {
        config.headers['X-Timezone'] = tz;
      }
    } catch {
      // Ignore if Intl is unavailable
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Global response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      const currentPath = window.location.pathname;
      if (!currentPath.includes('/login') && !currentPath.includes('/register') && !currentPath.includes('/forgot-password')) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = currentPath.startsWith('/admin')
          ? '/admin/login?expired=true'
          : '/login?expired=true';
      }
    }
    return Promise.reject(error);
  }
);

export default api;
