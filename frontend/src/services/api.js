import axios from 'axios';
import { getGuestId, getAccessToken } from '../utils/auth';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const getAttachmentContentUrl = (attachmentId) =>
  `${API_BASE_URL}/api/attachments/${attachmentId}/content`;

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach auth: Bearer token when signed in, else X-Guest-Id for every request
api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  } else {
    config.headers['X-Guest-Id'] = getGuestId();
  }
  return config;
});

export const sendMessage = async (data, files = null) => {
  if (files && files.length > 0) {
    const formData = new FormData();
    formData.append('message', data.message || '');
    if (data.session_id != null) formData.append('session_id', data.session_id);
    formData.append('model_id', data.model_id || 'qwen3-software');
    for (let i = 0; i < files.length; i++) {
      formData.append('files', files[i]);
    }
    const response = await api.post('/api/chat/upload', formData);
    return response.data;
  }
  const response = await api.post('/api/chat/', data);
  return response.data;
};

export const getSessions = async () => {
  const response = await api.get('/api/sessions/');
  return response.data;
};

export const getSession = async (sessionId) => {
  const response = await api.get(`/api/sessions/${sessionId}`);
  return response.data;
};

export const deleteSession = async (sessionId) => {
  const response = await api.delete(`/api/sessions/${sessionId}`);
  return response.data;
};

export const getModels = async () => {
  const response = await api.get('/api/models');
  return response.data;
};

export const addReaction = async (messageId, reactionType, meta_data = {}) => {
  const response = await api.post(`/api/reactions/messages/${messageId}/reactions`, {
    reaction_type: reactionType,
    meta_data,
  });
  return response.data;
};

export const regenerateMessage = async (messageId) => {
  const response = await api.post(`/api/reactions/messages/${messageId}/regenerate`);
  return response.data;
};

// Auth
export const signIn = async (email, password) => {
  const response = await api.post('/api/auth/signin', { email, password });
  return response.data;
};

export const registerUser = async (body) => {
  const response = await api.post('/api/auth/register', body);
  return response.data;
};

export const getMe = async () => {
  const response = await api.get('/api/auth/me');
  return response.data;
};

/** Fetch attachment content with auth headers; returns blob URL (caller should revoke when done). */
export const getAttachmentBlobUrl = async (attachmentId) => {
  const response = await api.get(`/api/attachments/${attachmentId}/content`, {
    responseType: 'blob',
  });
  return URL.createObjectURL(response.data);
};

export const subscribeUser = async (planId) => {
  const response = await api.post('/api/auth/subscribe', { plan_id: planId });
  return response.data;
};

export default api;
