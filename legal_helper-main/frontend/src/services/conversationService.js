import api from "./api";

// A question can take a while (retrieval + verification + translation), but never forever.
// On a CPU laptop (Ollama) the backend waits up to ML_SERVICE_TIMEOUT=600 s, so the page must wait a little
// longer than that or it reports a timeout while the answer is still being written: set
// VITE_ASK_TIMEOUT_MS=660000 in frontend/.env there (setup_once.ps1 does this). GPU default unchanged.
const ASK_TIMEOUT_MS = Number(import.meta.env.VITE_ASK_TIMEOUT_MS) || 150000;

export const conversationService = {
  async list() {
    const { data } = await api.get("/conversations");
    return data;
  },
  async get(id) {
    const { data } = await api.get(`/conversations/${id}`);
    return data;
  },
  async create(payload) {
    const { data } = await api.post("/conversations", payload, { timeout: ASK_TIMEOUT_MS });
    return data;
  },
  async remove(id) {
    await api.delete(`/conversations/${id}`);
  },
  async sendMessage(id, content) {
    const { data } = await api.post(`/conversations/${id}/messages`, { content }, { timeout: ASK_TIMEOUT_MS });
    return data;
  },
};
