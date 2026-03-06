import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const resume = {
    upload: (formData: FormData) => api.post('/resume/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
    list: (userId: string) => api.get(`/resume?user_id=${userId}`),
    get: (id: string) => api.get(`/resume/${id}`),
}

export const jobs = {
    list: (params?: Record<string, string | number>) => api.get('/jobs', { params }),
    get: (id: string) => api.get(`/jobs/${id}`),
    fetch: (body: object) => api.post('/jobs/fetch', body),
    parse: (id: string) => api.post(`/jobs/${id}/parse`),
    tailorResume: (id: string, body: object) => api.post(`/jobs/${id}/tailor-resume`, body),
    getDiff: (id: string) => api.get(`/jobs/${id}/resume/diff`),
    updateWorkflow: (id: string, state: string) => api.patch(`/jobs/${id}/workflow`, { state }),
    approve: (id: string) => api.post(`/jobs/${id}/approve`),
    export: (id: string, resumeId: string) => api.post(`/jobs/${id}/export?resume_id=${resumeId}`),
}

export const scoring = {
    score: (jobId: string, body: object) => api.post(`/jobs/${jobId}/score`, body),
    getScores: (jobId: string) => api.get(`/jobs/${jobId}/score`),
}

export const contacts = {
    discover: (jobId: string, body: object) => api.post(`/jobs/${jobId}/contacts/discover`, body),
    list: (jobId: string) => api.get(`/jobs/${jobId}/contacts`),
}

export const outreach = {
    generate: (jobId: string, body: object) => api.post(`/jobs/${jobId}/outreach/generate`, body),
    list: (jobId: string) => api.get(`/jobs/${jobId}/outreach`),
    approve: (jobId: string, draftId: string) => api.post(`/jobs/${jobId}/outreach/${draftId}/approve`),
}

export const sources = {
    list: () => api.get('/sources'),
    create: (body: object) => api.post('/sources', body),
}

export default api
