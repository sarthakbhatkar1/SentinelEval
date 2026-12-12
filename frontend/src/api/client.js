import axios from "axios";

// VITE_API_BASE_URL is set at build time for production/Railway deployments.
// In local dev (npm run dev) it falls back to http://localhost:8000, which
// reaches the backend directly (no nginx proxy required).
const base = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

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
