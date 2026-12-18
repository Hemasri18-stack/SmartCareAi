import axios from 'axios';
export const apiUrlConfigured = false;
export const apiConfigured = false;
export const api = axios.create({ timeout: 10000, headers: { 'Content-Type': 'application/json' } });
api.interceptors.response.use((response) => response, (error) => {
  const detail = error.response?.data?.detail;
  const message = Array.isArray(detail)
    ? detail.map(item => item.msg || item.message || String(item)).join('; ')
    : detail || error.message || 'API request failed';
  return Promise.reject(new Error(message));
});

const notConfigured = () => Promise.reject(new Error(
  !apiUrlConfigured
    ? 'No backend URL is configured. Start the MedQ backend and set VITE_API_BASE_URL.'
    : 'Backend features are unavailable in demonstration mode.',
));
export const healthService = {
  check: async () => {
    if (!apiUrlConfigured) return notConfigured();
    const [healthResponse, authResponse] = await Promise.all([
      api.get('/health'),
      api.get('/auth/oidc-config'),
    ]);
    return {
      healthy: healthResponse.data?.status === 'ok',
      authenticationEnabled: authResponse.data?.enabled === true,
    };
  },
};
export const authenticatedProfileService = {
  get: (accessToken) => apiConfigured
    ? api.get('/auth/me', { headers: { Authorization: `Bearer ${accessToken}` } })
    : notConfigured(),
};
export const triageService = {
  assess: (payload, assessmentId = crypto.randomUUID()) => apiConfigured
    ? api.post('/predict', payload, { headers: { 'Idempotency-Key': assessmentId } })
    : notConfigured(),
};
export const assessmentSessionService = {
  create: (payload) => apiConfigured ? api.post('/assessment-sessions', payload) : notConfigured(),
  get: (id, token) => apiConfigured
    ? api.get(`/assessment-sessions/${encodeURIComponent(id)}`, { headers: { 'X-Assessment-Token': token } })
    : notConfigured(),
  answer: (id, token, payload) => apiConfigured
    ? api.post(`/assessment-sessions/${encodeURIComponent(id)}/answers`, payload, {
      headers: { 'X-Assessment-Token': token },
    })
    : notConfigured(),
};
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
  linkPatient: (id, patientId) => apiConfigured
    ? api.patch(`/nurse-alerts/${encodeURIComponent(id)}/link`, { patient_id: patientId })
    : notConfigured(),
};
