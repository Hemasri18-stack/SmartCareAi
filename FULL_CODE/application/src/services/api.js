import axios from 'axios';

const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();
export const apiConfigured = Boolean(configuredBaseUrl);
export const api = axios.create({ baseURL: configuredBaseUrl || undefined, timeout: 10000, headers: { 'Content-Type': 'application/json' } });
api.interceptors.response.use((response) => response, (error) => {
  const detail = error.response?.data?.detail;
  const message = Array.isArray(detail)
    ? detail.map(item => item.msg || item.message || String(item)).join('; ')
    : detail || error.message || 'API request failed';
  return Promise.reject(new Error(message));
});

const notConfigured = () => Promise.reject(new Error('No backend URL is configured. Start the MedQ backend and set VITE_API_BASE_URL.'));
export const healthService = { check: () => apiConfigured ? api.get('/health') : notConfigured() };
export const triageService = { assess: (payload) => apiConfigured ? api.post('/predict', payload) : notConfigured() };
export const patientService = {
  list: () => apiConfigured ? api.get('/patients') : notConfigured(),
  create: (payload) => apiConfigured ? api.post('/patients', payload) : notConfigured(),
  updateStatus: (id, status) => apiConfigured ? api.patch(`/patients/${encodeURIComponent(id)}/status`, { status }) : notConfigured(),
};
export const queueService = {
  list: () => apiConfigured ? api.get('/queue') : notConfigured(),
  nurseReview: () => apiConfigured ? api.get('/nurse-review-queue') : notConfigured(),
};
export const analyticsService = { get: () => apiConfigured ? api.get('/analytics') : notConfigured() };
export const evaluationService = { get: () => apiConfigured ? api.get('/evaluation') : notConfigured() };
export const safetyPolicyService = { get: () => apiConfigured ? api.get('/safety-policy') : notConfigured() };
export const nurseAlertService = {
  list: () => apiConfigured ? api.get('/nurse-alerts') : notConfigured(),
  create: (payload) => apiConfigured ? api.post('/nurse-alerts', payload) : notConfigured(),
  acknowledge: (id) => apiConfigured ? api.patch(`/nurse-alerts/${encodeURIComponent(id)}/acknowledge`) : notConfigured(),
};
