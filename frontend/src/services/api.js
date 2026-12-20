import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 120000,
});

export const extractError = (err) => {
  if (err?.response?.data?.error) return err.response.data.error;
  if (err?.response?.data?.message) return err.response.data.message;
  if (err?.message) return err.message;
  return 'An unexpected error occurred.';
};

export const getHealth = () => api.get('/health').then((r) => r.data);

export const getDashboardStats = () => api.get('/dashboard/stats').then((r) => r.data);

export const getDocuments = (params = {}) =>
  api.get('/documents', { params }).then((r) => r.data);

export const getDocumentDetail = (docId) =>
  api.get(`/documents/${encodeURIComponent(docId)}`).then((r) => r.data);

export const uploadDocument = (formData, onUploadProgress) =>
  api
    .post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress,
    })
    .then((r) => r.data);

export const deleteDocument = (docId) =>
  api.delete(`/documents/${encodeURIComponent(docId)}`).then((r) => r.data);

export const reindexDocuments = () =>
  api.post('/documents/reindex').then((r) => r.data);

export const loadSampleDataset = () =>
  api.post('/documents/load-samples').then((r) => r.data);

export const checkEligibility = (payload) =>
  api.post('/eligibility/check', payload).then((r) => r.data);

export const getEligibilityHistory = (params = {}) =>
  api.get('/eligibility/history', { params }).then((r) => r.data);

export const getHistoryDetail = (id) =>
  api.get(`/eligibility/history/${encodeURIComponent(id)}`).then((r) => r.data);

export const clearEligibilityHistory = () =>
  api.delete('/eligibility/history').then((r) => r.data);

export const getSettings = () => api.get('/settings').then((r) => r.data);

export const updateSettings = (payload) =>
  api.post('/settings', payload).then((r) => r.data);

export const testGroqConnection = () =>
  api.post('/settings/test-groq').then((r) => r.data);

export default api;
