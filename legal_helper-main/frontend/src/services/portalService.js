import api from "./api";

export const portalService = {
  async list(domain) {
    const { data } = await api.get("/portals", { params: { domain } });
    return data;
  },
  async route({ domain, q }) {
    const { data } = await api.get("/portals/route", { params: { domain, q } });
    return data;
  },
};
