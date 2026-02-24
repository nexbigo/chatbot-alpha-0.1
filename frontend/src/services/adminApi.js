import axios from 'axios';
import { getAdminToken, setAdminToken, clearAdminAuth } from '../utils/adminAuth';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const adminApi = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

adminApi.interceptors.request.use((config) => {
  const token = getAdminToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Sliding expiry: if response has X-New-Admin-Token, save it
adminApi.interceptors.response.use(
  (response) => {
    const newToken = response.headers['x-new-admin-token'];
    if (newToken) {
      setAdminToken(newToken);
    }
    return response;
  },
  (error) => {
    if (error.response && error.response.status === 401) {
      clearAdminAuth();
      if (window.location.pathname.startsWith('/admin') && !window.location.pathname.includes('/admin/login')) {
        window.location.href = '/admin/login';
      }
    }
    return Promise.reject(error);
  }
);

export const adminSignIn = async (email, password) => {
  const { data } = await adminApi.post('/api/admin/signin', { email, password });
  return data;
};

export const adminMe = async () => {
  const { data } = await adminApi.get('/api/admin/me');
  return data;
};

export const getDashboardStats = async (windowDays = 7) => {
  const params = { window_days: windowDays };
  const { data } = await adminApi.get('/api/admin/stats/dashboard', { params });
  return data;
};

export const getAdminUsers = async (options = {}) => {
  const {
    type,
    q,
    plan,
    minTokens,
    maxTokens,
    createdFrom,
    createdTo,
    lastLoginFrom,
    lastLoginTo,
    limit,
    offset,
    sortBy,
    sortDir,
  } = options;
  const params = {};
  if (type) params.type = type;
  if (q) params.q = q;
  if (plan) params.plan = plan;
  if (minTokens != null && minTokens !== '') params.min_tokens = minTokens;
  if (maxTokens != null && maxTokens !== '') params.max_tokens = maxTokens;
  if (createdFrom) params.created_from = createdFrom;
  if (createdTo) params.created_to = createdTo;
  if (lastLoginFrom) params.last_login_from = lastLoginFrom;
  if (lastLoginTo) params.last_login_to = lastLoginTo;
  if (limit != null) params.limit = limit;
  if (offset != null) params.offset = offset;
  if (sortBy) params.sort_by = sortBy;
  if (sortDir) params.sort_dir = sortDir;
  const { data } = await adminApi.get('/api/admin/users', { params });
  return data;
};

export const getAdminUserDetail = async (userId) => {
  const { data } = await adminApi.get(`/api/admin/users/${userId}`);
  return data;
};

export const getAdminSessionMessages = async (userId, sessionId) => {
  const { data } = await adminApi.get(`/api/admin/users/${userId}/sessions/${sessionId}/messages`);
  return data;
};

export const getAdminAttachmentBlobUrl = async (attachmentId) => {
  const response = await adminApi.get(`/api/admin/attachments/${attachmentId}/content`, {
    responseType: 'blob',
  });
  return URL.createObjectURL(response.data);
};

export const getAdminReports = async (userId, reportType, limit = 100, offset = 0) => {
  const params = { limit, offset };
  if (userId != null) params.user_id = userId;
  if (reportType) params.report_type = reportType;
  const { data } = await adminApi.get('/api/admin/reports', { params });
  return data;
};

export const searchAdminConversations = async (query, userId, limit = 50, offset = 0) => {
  const params = { q: query, limit, offset };
  if (userId != null) params.user_id = userId;
  const { data } = await adminApi.get('/api/admin/search/conversations', { params });
  return data;
};

export default adminApi;
