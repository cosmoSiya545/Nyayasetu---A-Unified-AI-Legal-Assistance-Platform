import api from "./api";

export const feedbackService = {
  async submit(payload) {
    const { data } = await api.post("/feedback", payload);
    return data;
  },
};
