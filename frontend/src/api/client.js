import axios from "axios";

// VITE_API_BASE_URL is set at build time for hosted deployments. The dev server
// proxies /api (see vite.config.js); other builds default to a local backend.
const base =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? "" : "http://localhost:8000");

const api = axios.create({
  baseURL: `${base}/api/v1`,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const message = err.response?.data?.error || err.response?.data?.detail || err.message;
    return Promise.reject(new Error(message));
  },
);

export default api;
