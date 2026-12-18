// API client for Career Platform Gateway
// Access token is kept strictly in JS memory (never localStorage) while refresh token lives in an HttpOnly cookie.

const API_BASE = '/api/v1';
let _accessToken = '';

export function getStoredToken() {
  return _accessToken;
}

export function setStoredToken(token) {
  _accessToken = token || '';
}

async function parseResponse(res) {
  if (!res.ok) {
    let errorDetail = 'Request failed';
    try {
      const errJson = await res.json();
      errorDetail = errJson.detail || JSON.stringify(errJson);
    } catch (_) {
      errorDetail = `HTTP ${res.status}: ${res.statusText}`;
    }
    throw new Error(errorDetail);
  }

  const contentType = res.headers.get('content-type') || '';
  if (
    contentType.includes('text/csv') ||
    contentType.includes('application/pdf') ||
    contentType.includes('application/octet-stream') ||
    contentType.includes('application/vnd') ||
    contentType.includes('text/html')
  ) {
    return res.blob();
  }
  if (res.status === 204) return null;
  return res.json();
}

export async function request(endpoint, options = {}) {
  const token = getStoredToken();
  const headers = {
    ...options.headers
  };

  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  let res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    credentials: 'include',
    headers
  });

  if (res.status === 401 && endpoint !== '/auth/refresh') {
    // Attempt token refresh via HttpOnly cookie
    try {
      const refreshRes = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        credentials: 'include'
      });
      if (refreshRes.ok) {
        const data = await refreshRes.json();
        setStoredToken(data.access_token);
        headers['Authorization'] = `Bearer ${data.access_token}`;
        res = await fetch(`${API_BASE}${endpoint}`, {
          ...options,
          credentials: 'include',
          headers
        });
      }
    } catch (e) {
      setStoredToken('');
    }
  }

  return parseResponse(res);
}

export const api = {
  // Auth
  register: (email, password) => request('/auth/register', { method: 'POST', body: JSON.stringify({ email, password }) }),
  login: (email, password) => request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  refresh: () => request('/auth/refresh', { method: 'POST' }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  getMe: () => request('/auth/me'),
  updateProfile: (profile) => request('/auth/me', { method: 'PATCH', body: JSON.stringify(profile) }),
  deleteAccount: () => request('/auth/me', { method: 'DELETE' }),

  // Dashboard
  getDashboardSummary: () => request('/dashboard/summary'),
  getDashboardTrends: () => request('/dashboard/trends'),

  // Resumes
  listResumes: () => request('/resumes'),
  getResume: (id) => request(`/resumes/${id}`),
  uploadResume: (formData) => request('/resumes', { method: 'POST', body: formData }),
  updateResume: (id, parsed) => request(`/resumes/${id}`, { method: 'PATCH', body: JSON.stringify(parsed) }),
  deleteResume: (id) => request(`/resumes/${id}`, { method: 'DELETE' }),

  // JDs
  listJDs: () => request('/jds'),
  createJD: (data) => request('/jds', { method: 'POST', body: JSON.stringify(data) }),
  deleteJD: (id) => request(`/jds/${id}`, { method: 'DELETE' }),

  // Analyses
  createAnalysis: (resume_id, jd_id) => request('/analyses', { method: 'POST', body: JSON.stringify({ resume_id, jd_id }) }),
  getAnalysis: (id) => request(`/analyses/${id}`),
  rewriteBullet: (analysis_id, bullet_text, job_context, resume_id = null) =>
    request(`/analyses/${analysis_id}/rewrite`, { method: 'POST', body: JSON.stringify({ bullet_text, job_context, resume_id }) }),
  rewriteResumeBullet: (resume_id, bullet_text, job_context) =>
    request(`/resumes/${resume_id}/rewrite`, { method: 'POST', body: JSON.stringify({ bullet_text, job_context, resume_id }) }),
  saveTailoredResume: (analysis_id, content) =>
    request(`/analyses/${analysis_id}/tailor`, { method: 'POST', body: JSON.stringify(content) }),
  generateCoverLetter: (analysis_id) => request(`/analyses/${analysis_id}/cover-letter`, { method: 'POST' }),
  exportResume: (analysis_id, format) =>
    request(`/analyses/${analysis_id}/export?format=${encodeURIComponent(format)}`, { method: 'POST' }),
  exportResumeDirect: (resume_id, format, company = 'Tailored') =>
    request(`/resumes/${resume_id}/export?format=${encodeURIComponent(format)}&company=${encodeURIComponent(company)}`, { method: 'POST' }),

  // Interviews
  createInterview: (payload) => request('/interviews', { method: 'POST', body: JSON.stringify(payload) }),
  listInterviews: () => request('/interviews'),
  getInterview: (id) => request(`/interviews/${id}`),
  submitAnswer: (id, answer) => request(`/interviews/${id}/answer`, { method: 'POST', body: JSON.stringify({ answer }) }),
  finishInterview: (id) => request(`/interviews/${id}/finish`, { method: 'POST' }),

  // Applications
  listApplications: () => request('/applications'),
  createApplication: (data) => request('/applications', { method: 'POST', body: JSON.stringify(data) }),
  updateApplication: (id, data) => request(`/applications/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  updateApplicationStatus: (id, new_status) => request(`/applications/${id}/status?new_status=${encodeURIComponent(new_status)}`, { method: 'PATCH' }),
  deleteApplication: (id) => request(`/applications/${id}`, { method: 'DELETE' }),
  exportApplicationsCSV: () => request('/applications/export/csv'),

  // Question Intelligence
  searchCompanies: (q) => request(`/companies?q=${encodeURIComponent(q)}`),
  searchRoles: (q) => request(`/roles?q=${encodeURIComponent(q)}`),
  getQuestions: (company, role, round) => request(`/questions?company=${encodeURIComponent(company || '')}&role=${encodeURIComponent(role || '')}&round_type=${encodeURIComponent(round || 'all')}`),
  submitQuestionReport: (data) => request('/question-reports', { method: 'POST', body: JSON.stringify(data) }),
  getMyQuestionReports: () => request('/question-reports/mine'),
  getPendingReports: () => request('/admin/question-reports'),
  moderateReport: (id, action) => request(`/admin/question-reports/${id}?action=${action}`, { method: 'PATCH' })
};
