import { UserManager, WebStorageStateStore } from 'oidc-client-ts';

const authority = import.meta.env.VITE_OIDC_AUTHORITY?.trim();
const clientId = import.meta.env.VITE_OIDC_CLIENT_ID?.trim();
const apiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();
const canonicalRoles = new Set(['patient', 'nurse', 'doctor', 'admin']);
const oidcProvider = import.meta.env.VITE_OIDC_PROVIDER?.trim().toLowerCase();

export const oidcConfigured = Boolean(authority && clientId && apiBaseUrl);

const origin = typeof window === 'undefined' ? '' : window.location.origin;
const userManager = oidcConfigured && origin
  ? new UserManager({
    authority,
    client_id: clientId,
    redirect_uri: `${origin}/auth/callback`,
    post_logout_redirect_uri: `${origin}/login`,
    response_type: 'code',
    scope: import.meta.env.VITE_OIDC_SCOPE?.trim() || 'openid profile email',
    automaticSilentRenew: false,
    loadUserInfo: false,
    userStore: new WebStorageStateStore({ store: window.sessionStorage }),
    stateStore: new WebStorageStateStore({ store: window.sessionStorage }),
  })
  : null;

export async function getOidcUser() {
  return userManager ? userManager.getUser() : null;
}

export async function beginOidcLogin() {
  if (!userManager) throw new Error('OIDC sign-in is not fully configured.');
  await userManager.signinRedirect();
}

export async function beginOidcLoginWithHint(email) {
  if (!userManager) throw new Error('OIDC sign-in is not fully configured.');
  const loginHint = typeof email === 'string' ? email.trim() : '';
  await userManager.signinRedirect(loginHint ? { extraQueryParams: { login_hint: loginHint } } : undefined);
}

export async function beginOidcRegistration(email) {
  if (!userManager) throw new Error('OIDC sign-in is not fully configured.');
  if (oidcProvider !== 'keycloak') {
    throw new Error('Hosted registration is only enabled for the configured Keycloak provider.');
  }
  const extraQueryParams = {};
  if (typeof email === 'string' && email.trim()) extraQueryParams.login_hint = email.trim();
  await userManager.signinRedirect({ prompt: 'create', extraQueryParams });
}

export async function completeOidcLogin() {
  if (!userManager) throw new Error('OIDC sign-in is not fully configured.');
  const user = await userManager.signinRedirectCallback();
  if (!user || user.expired || !user.access_token || !user.profile?.sub) {
    await userManager.removeUser();
    throw new Error('The identity provider did not return a valid sign-in session.');
  }
  return user;
}

export async function removeOidcUser() {
  if (userManager) await userManager.removeUser();
}

export async function beginOidcLogout() {
  if (!userManager) return;
  await userManager.signoutRedirect();
}

export function mapOidcProfile(user, apiProfile) {
  if (!user || user.expired || !user.profile || !apiProfile) return null;
  const subject = user.profile.sub;
  if (
    typeof subject !== 'string'
    || !subject
    || apiProfile.sub !== subject
    || !canonicalRoles.has(apiProfile.role)
  ) {
    return null;
  }
  if (
    apiProfile.role === 'patient'
    && (typeof apiProfile.patient_id !== 'string' || !apiProfile.patient_id.trim())
  ) {
    return null;
  }
  return {
    id: subject,
    name: typeof user.profile.name === 'string'
      ? user.profile.name
      : typeof apiProfile.name === 'string' ? apiProfile.name : 'MedQ user',
    email: typeof user.profile.email === 'string'
      ? user.profile.email
      : typeof apiProfile.email === 'string' ? apiProfile.email : '',
    role: apiProfile.role,
    patientId: typeof apiProfile.patient_id === 'string' ? apiProfile.patient_id : null,
    authType: 'oidc',
  };
}
