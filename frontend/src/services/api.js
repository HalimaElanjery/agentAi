import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
})

export const startSession = () => api.post('/sessions/start')

export const startConsultation = (patientCase) =>
  api.post('/consultation/start', { patient_case: patientCase })

export const resumeConsultation = (data) =>
  api.post('/consultation/resume', data)

export const getConsultation = (threadId) =>
  api.get(`/consultation/${threadId}`)

export const getReport = (threadId) =>
  api.get(`/consultation/${threadId}/report`)

export const healthCheck = () => api.get('/health')

export default api
