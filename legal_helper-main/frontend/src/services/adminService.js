import api from "./api";

export const adminService = {
  async analytics() {
    const { data } = await api.get("/admin/analytics");
    return data;
  },
  legalInfo: {
    async list() {
      const { data } = await api.get("/admin/legal-information");
      return data;
    },
    async create(payload) {
      const { data } = await api.post("/admin/legal-information", payload);
      return data;
    },
    async update(id, payload) {
      const { data } = await api.put(`/admin/legal-information/${id}`, payload);
      return data;
    },
    async remove(id) {
      await api.delete(`/admin/legal-information/${id}`);
    },
  },
  portals: {
    async list() {
      const { data } = await api.get("/admin/portals");
      return data;
    },
    async create(payload) {
      const { data } = await api.post("/admin/portals", payload);
      return data;
    },
    async update(id, payload) {
      const { data } = await api.put(`/admin/portals/${id}`, payload);
      return data;
    },
    async remove(id) {
      await api.delete(`/admin/portals/${id}`);
    },
  },
  async users() {
    const { data } = await api.get("/admin/users");
    return data;
  },
  async documents() {
    const { data } = await api.get("/admin/documents");
    return data;
  },
};
