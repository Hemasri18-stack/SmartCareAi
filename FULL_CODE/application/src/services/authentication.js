import axios from 'axios';
import { authenticatedProfileService } from './api.js';
import {
  beginOidcLogout,
  getOidcUser,
  mapOidcProfile,
  oidcConfigured,
} from './auth.js';

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();
const authApi = axios.create({
  baseURL: apiBaseUrl || undefined,
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' },
});

function serviceUnavailable(message = 'The MedQ authentication service is not yet connected. No account or session was created.') {
  return Promise.reject(new Error(message));
}

async function request(action, unavailableMessage, notConfiguredMessage = unavailableMessage) {
  if (!apiBaseUrl) return serviceUnavailable(notConfiguredMessage);
  try {
    return await action();
  } catch (error) {
    const status = error.response?.status;
    if (status === 404) return serviceUnavailable(unavailableMessage);
    if (!error.response) {
      return serviceUnavailable('Could not reach the MedQ authentication service. Check the backend connection and try again.');
    }
    const detail = error.response.data?.detail;
    const message = Array.isArray(detail)
      ? detail.map(item => item.msg || item.message || String(item)).join('; ')
      : detail || error.message;
    throw new Error(message);
  }
}

export function login(credentials) {
  return request(
    () => authApi.post('/auth/login', credentials),
    'The MedQ password sign-in endpoint is not connected. No credentials were accepted and no session was created.',
  );
}

export function register(details) {
  return request(
    () => authApi.post('/auth/register', details),
    'The MedQ registration endpoint is not connected. No account was created.',
  );
}

export function logout() {
  if (oidcConfigured) return beginOidcLogout();
  return request(
    () => authApi.post('/auth/logout'),
    'The MedQ sign-out service is not connected.',
  );
}

export async function forgotPassword(details) {
  const unavailableMessage = 'Password recovery is not connected to MedQ. No reset email was sent.';
  return request(
    () => authApi.post('/auth/forgot-password', details),
    unavailableMessage,
    unavailableMessage,
  );
}

export async function getCurrentUser() {
  const oidcUser = await getOidcUser();
  if (!oidcUser || oidcUser.expired) return null;
  const response = await authenticatedProfileService.get(oidcUser.access_token);
  const profile = mapOidcProfile(oidcUser, response.data);
  if (!profile) {
    throw new Error('The validated API identity does not match the signed-in identity or a valid MedQ role.');
  }
  return profile;
}
