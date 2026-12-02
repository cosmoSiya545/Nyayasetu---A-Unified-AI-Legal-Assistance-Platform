import api from "./api";

export const documentService = {
  async upload(file, onProgress) {
    const form = new FormData();
    form.append("file", file);
    const { data } = await api.post("/documents/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (e) => {
        if (onProgress && e.total) onProgress(Math.round((e.loaded * 100) / e.total));
      },
    });
    return data;
  },
  async list() {
    const { data } = await api.get("/documents");
    return data;
  },
  async get(id) {
    const { data } = await api.get(`/documents/${id}`);
    return data;
  },
  async simplify(id) {
    const { data } = await api.post(`/documents/${id}/simplify`);
    return data;
  },
  async remove(id) {
    await api.delete(`/documents/${id}`);
  },
};
