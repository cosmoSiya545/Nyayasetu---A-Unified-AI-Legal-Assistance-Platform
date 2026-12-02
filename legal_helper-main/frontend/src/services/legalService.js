import api from "./api";

export const legalService = {
  async list(domain) {
    const { data } = await api.get("/legal-information", { params: { domain } });
    return data;
  },
  async search(q, domain) {
    const { data } = await api.get("/legal-information/search", { params: { q, domain } });
    return data;
  },
  async get(id) {
    const { data } = await api.get(`/legal-information/${id}`);
    return data;
  },
  async domains() {
    const { data } = await api.get("/legal-information/domains");
    return data;
  },
};
