const API_BASE = '/api';

export const getAuthToken = () => localStorage.getItem('token');
export const setAuthToken = (token) => localStorage.setItem('token', token);
export const removeAuthToken = () => localStorage.removeItem('token');

export const apiFetch = async (endpoint, options = {}) => {
  const token = getAuthToken();
  const headers = {
    ...options.headers,
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    removeAuthToken();
    window.dispatchEvent(new Event('auth:unauthorized'));
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const errorMsg = data.detail || 'An error occurred while communicating with the server.';
    throw new Error(errorMsg);
  }

  return data;
};

export const api = {
  // Auth & Account
  register: (body) => apiFetch('/auth/register', { method: 'POST', body: JSON.stringify(body) }),
  login: (body) => apiFetch('/auth/login', { method: 'POST', body: JSON.stringify(body) }),
  logout: () => apiFetch('/auth/logout', { method: 'POST' }),
  getAccount: () => apiFetch('/users/me'),

  // Profile
  getProfile: () => apiFetch('/profiles/me'),
  saveProfile: (body) => apiFetch('/profiles/', { method: 'POST', body: JSON.stringify(body) }),
  updateProfile: (body) => apiFetch('/profiles/me', { method: 'PUT', body: JSON.stringify(body) }),
  deleteProfile: () => apiFetch('/profiles/me', { method: 'DELETE' }),

  // Resumes
  listResumes: () => apiFetch('/resumes/'),
  getResume: (id) => apiFetch(`/resumes/${id}`),
  deleteResume: (id) => apiFetch(`/resumes/${id}`, { method: 'DELETE' }),
  uploadResume: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return apiFetch('/resumes/upload', { method: 'POST', body: formData });
  },
  reviewResume: (id) => apiFetch(`/resumes/${id}/review`, { method: 'POST' }),

  // Internships
  listInternships: () => apiFetch('/internships/'),
  getInternship: (id) => apiFetch(`/internships/${id}`),
  getRecommendations: () => apiFetch('/internships/recommendations'),
  getResumeBasedInternships: (refresh = false) => apiFetch(`/internships/for-resume?refresh=${refresh}`),

  // Skill Gap Analysis
  analyzeSkillGap: (body) => apiFetch('/skills/analyze', { method: 'POST', body: JSON.stringify(body) }),

  // Cover Letter
  generateCoverLetter: (body) => apiFetch('/cover-letters/generate', { method: 'POST', body: JSON.stringify(body) }),
  listCoverLetters: () => apiFetch('/cover-letters/'),
  getCoverLetter: (id) => apiFetch(`/cover-letters/${id}`),
  updateCoverLetter: (id, body) => apiFetch(`/cover-letters/${id}`, { method: 'PUT', body: JSON.stringify(body) }),
  deleteCoverLetter: (id) => apiFetch(`/cover-letters/${id}`, { method: 'DELETE' }),

  // Interviews
  generateInterview: (body) => apiFetch('/interviews/generate', { method: 'POST', body: JSON.stringify(body) }),
  listInterviewSessions: () => apiFetch('/interviews/'),
  getInterviewSession: (id) => apiFetch(`/interviews/${id}`),
  submitInterviewAnswer: (sessionId, body) => apiFetch(`/interviews/${sessionId}/answers`, { method: 'POST', body: JSON.stringify(body) }),
  getInterviewFeedback: (sessionId) => apiFetch(`/interviews/${sessionId}/feedback`),

  // Application Tracker
  listApplications: () => apiFetch('/applications/'),
  createApplication: (body) => apiFetch('/applications/', { method: 'POST', body: JSON.stringify(body) }),
  updateApplication: (id, body) => apiFetch(`/applications/${id}`, { method: 'PUT', body: JSON.stringify(body) }),
  deleteApplication: (id) => apiFetch(`/applications/${id}`, { method: 'DELETE' }),

  // Resume & CV Builder (Module 6)
  getCvData: () => apiFetch('/resume-builder/cv-data'),
  tailorResume: (body) => apiFetch('/resume-builder/tailor', { method: 'POST', body: JSON.stringify(body) }),
  generateCustomCoverLetter: (body) => apiFetch('/resume-builder/cover-letter', { method: 'POST', body: JSON.stringify(body) }),
  exportBuilderPdf: async (body) => {
    const token = getAuthToken();
    const headers = { 'Content-Type': 'application/json' };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const res = await fetch(`${API_BASE}/resume-builder/export-pdf`, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to export PDF.');
    }
    const disposition = res.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="?([^"]+)"?/i);
    const filename = match ? match[1] : `Career_Companion_${body.mode || 'CV'}.pdf`;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    return filename;
  },

  // Chatbot
  sendChatMessage: (body) => apiFetch('/chat/', { method: 'POST', body: JSON.stringify(body) }),
  uploadChatDocument: (file, sessionId = null) => {
    const formData = new FormData();
    formData.append('file', file);
    if (sessionId) formData.append('session_id', String(sessionId));
    return apiFetch('/chat/upload-document', { method: 'POST', body: formData });
  },
  createChatSession: (body) => apiFetch('/chat/sessions', { method: 'POST', body: JSON.stringify(body || {}) }),
  listChatSessions: () => apiFetch('/chat/sessions'),
  getChatHistory: (sessionId) => apiFetch(`/chat/history/${sessionId}`),
  deleteChatSession: (sessionId) => apiFetch(`/chat/history/${sessionId}`, { method: 'DELETE' }),
  clearAllChatHistory: () => apiFetch('/chat/history', { method: 'DELETE' }),
  reindexKnowledge: () => apiFetch('/chat/knowledge/reindex', { method: 'POST' }),
  getKnowledgeInfo: () => apiFetch('/chat/knowledge/info'),
};

