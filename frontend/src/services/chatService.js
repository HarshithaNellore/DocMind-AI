import api from './api'

/**
 * Chat & RAG API client mapped to FastAPI /api/chat endpoints.
 */
export const chatService = {
  async listDocuments() {
    const { data } = await api.get('/chat/documents')
    return data
  },

  async listHistory(params = {}) {
    const { data } = await api.get('/chat/history', { params })
    return data
  },

  async getDocumentHistory(documentId) {
    const { data } = await api.get(`/chat/${documentId}/history`)
    return data
  },

  async sendMessage(documentId, message) {
    const { data } = await api.post(
      `/chat/${documentId}/messages`,
      { message },
      { timeout: 120000 }
    )
    return data
  },

  async summarizeDocument(documentId) {
    const { data } = await api.post(
      `/chat/${documentId}/summarize`,
      {},
      { timeout: 120000 }
    )
    return data
  },

  async clearHistory(documentId) {
    const { data } = await api.delete(`/chat/${documentId}/history`)
    return data
  },
}
