import axios from 'axios';

// const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://192.168.121.20:8000';
const API_BASE_URL = 'http://192.168.121.20:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const sendMessage = async (data) => {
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

export default api;
