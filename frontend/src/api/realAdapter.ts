import type { Adapter, ApiResponse } from '../types';
import { providerHeader } from './client';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8765';

async function request<T>(method: string, path: string, body?: unknown): Promise<ApiResponse<T>> {
  const headers: Record<string, string> = { ...providerHeader() };
  if (method !== 'GET') {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  return res.json() as Promise<ApiResponse<T>>;
}

export const realAdapter: Adapter = {
  health: () => request('GET', '/health'),
  dashboard: () => request('GET', '/dashboard'),
  listCourses: () => request('GET', '/courses'),
  createCourse: (body) => request('POST', '/courses', body),
  updateCourse: (id, body) => request('PATCH', `/courses/${id}`, body),
  importCourse: (id, body) => request('POST', `/courses/${id}/import`, body),
  getCourse: (id) => request('GET', `/courses/${id}`),
  archiveCourse: (id) => request('POST', `/courses/${id}/archive`),
  createModule: (courseId, body) => request('POST', `/courses/${courseId}/modules`, body),
  updateModule: (id, body) => request('PATCH', `/modules/${id}`, body),
  createKnowledgePoint: (moduleId, body) => request('POST', `/modules/${moduleId}/knowledge-points`, body),
  updateKnowledgePoint: (id, body) => request('PATCH', `/knowledge-points/${id}`, body),
  generateQuestions: (courseId, req) => request('POST', `/courses/${courseId}/generate-questions`, req),
  getQuestion: (id) => request('GET', `/questions/${id}`),
  updateQuestion: (id, body) => request('PATCH', `/questions/${id}`, body),
  publishQuestion: (id) => request('POST', `/questions/${id}/publish`),
  createAttempt: (questionId, body) => request('POST', `/questions/${questionId}/attempts`, body),
  reviewAttempt: (attemptId) => request('POST', `/attempts/${attemptId}/review`),
  getAttempt: (id) => request('GET', `/attempts/${id}`),
  listReviewToday: () => request('GET', '/review/today'),
  completeReview: (taskId, body) => request('POST', `/review/${taskId}/complete`, body),
  skipReview: (taskId, body) => request('POST', `/review/${taskId}/skip`, body),
  listRecords: () => request('GET', '/records'),
  createEvidence: (body) => request('POST', '/evidence', body),
};
