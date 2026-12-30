import axios from "axios";
import { Platform } from "react-native";

const DEFAULT_HOST =
  Platform.OS === "android" ? "http://10.0.2.2:8000" : "http://localhost:8000";

export const API_BASE_URL =
  process.env.EXPO_PUBLIC_API_URL || DEFAULT_HOST;

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: { "Content-Type": "application/json" },
});

export type MobileUser = {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  is_premium: boolean;
  job_role?: string;
  bio?: string;
};

let memoryToken: string | null = null;
let memoryRefresh: string | null = null;
let memoryUser: MobileUser | null = null;

function getStorage() {
  if (typeof window !== "undefined" && window.localStorage) {
    return window.localStorage;
  }
  return null;
}

export function getToken(): string | null {
  if (memoryToken) return memoryToken;
  const st = getStorage();
  if (st) {
    memoryToken = st.getItem("unify_mobile_token");
  }
  return memoryToken;
}

export function getUser(): MobileUser | null {
  if (memoryUser) return memoryUser;
  const st = getStorage();
  if (st) {
    const raw = st.getItem("unify_mobile_user");
    if (raw) {
      try {
        memoryUser = JSON.parse(raw);
      } catch {}
    }
  }
  return memoryUser;
}

export function setSession(data: {
  access_token: string;
  refresh_token: string;
  user: MobileUser;
}) {
  memoryToken = data.access_token;
  memoryRefresh = data.refresh_token;
  memoryUser = data.user;
  const st = getStorage();
  if (st) {
    st.setItem("unify_mobile_token", data.access_token);
    st.setItem("unify_mobile_refresh", data.refresh_token);
    st.setItem("unify_mobile_user", JSON.stringify(data.user));
  }
}

export function clearSession() {
  memoryToken = null;
  memoryRefresh = null;
  memoryUser = null;
  const st = getStorage();
  if (st) {
    st.removeItem("unify_mobile_token");
    st.removeItem("unify_mobile_refresh");
    st.removeItem("unify_mobile_user");
  }
}

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (r) => r,
  async (err) => {
    const orig = err.config;
    if (err.response?.status === 401 && !orig?._retry && memoryRefresh) {
      orig._retry = true;
      try {
        const res = await axios.post(`${API_BASE_URL}/api/v1/auth/refresh`, {
          refresh_token: memoryRefresh,
        });
        setSession(res.data);
        orig.headers.Authorization = `Bearer ${res.data.access_token}`;
        return api(orig);
      } catch {
        clearSession();
      }
    }
    return Promise.reject(err);
  },
);
