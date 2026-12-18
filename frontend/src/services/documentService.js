import api from './api'

/**
 * Document API client mapped to FastAPI /api/documents endpoints.
 */
export const documentService = {
  async list(params = {}) {
    const { data } = await api.get('/documents', { params })
    return data
  },

  async getById(documentId) {
    const { data } = await api.get(`/documents/${documentId}`)
    return data
  },

  async upload(fileOrFormData, onUploadProgress) {
    const formData =
      fileOrFormData instanceof FormData
        ? fileOrFormData
        : (() => {
            const payload = new FormData()
            payload.append('file', fileOrFormData)
            return payload
          })()

    const { data } = await api.post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
      onUploadProgress,
    })
    return data
  },

  async remove(documentId) {
    const { data } = await api.delete(`/documents/${documentId}`)
    return data
  },
}
