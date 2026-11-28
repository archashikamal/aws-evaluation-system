// Shared Axios instance. The backend URL comes from VITE_API_URL (see .env.example).
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  timeout: 60000, // AI evaluation can take a while
});

export default api;
