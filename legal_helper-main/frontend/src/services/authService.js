import api from "./api";

export const authService = {
  async register(payload) {
    const { data } = await api.post("/auth/register", payload);
    return data;
  },
  async login({ email, password }) {
    const body = new URLSearchParams();
    body.append("username", email);
    body.append("password", password);
    const { data } = await api.post("/auth/login", body, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
    return data;
  },
  async me() {
    const { data } = await api.get("/auth/me");
    return data;
  },
  async logout() {
    try {
      await api.post("/auth/logout");
    } catch (_) {
      /* stateless logout; ignore */
    }
  },
  async updateProfile(payload) {
    const { data } = await api.patch("/auth/profile", payload);
    return data;
  },
  async changePassword(payload) {
    const { data } = await api.post("/auth/change-password", payload);
    return data;
  },
  async forgotPassword(payload) {
    const { data } = await api.post("/auth/forgot-password", payload);
    return data;
  },
  async resetPassword(payload) {
    const { data } = await api.post("/auth/reset-password", payload);
    return data;
  },
};
