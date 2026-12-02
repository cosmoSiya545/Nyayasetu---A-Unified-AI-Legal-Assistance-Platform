import api from "./api";

export const bookmarkService = {
  async list() {
    const { data } = await api.get("/bookmarks");
    return data;
  },
  async create(message_id) {
    const { data } = await api.post("/bookmarks", { message_id });
    return data;
  },
  async remove(id) {
    await api.delete(`/bookmarks/${id}`);
  },
};
