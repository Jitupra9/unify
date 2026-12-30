import axios from "axios";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    "Content-Type": "application/json",
  },
});

export type StoredUser = {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  is_premium: boolean;
  is_online?: boolean;
  avatar_url?: string | null;
  job_role?: string;
  bio?: string;
};

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("unify_access_token");
}

export function getStoredUser(): StoredUser | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("unify_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw) as StoredUser;
  } catch {
    return null;
  }
}

export function setAuthSession(data: {
  access_token: string;
  refresh_token: string;
  user: StoredUser;
}) {
  if (typeof window === "undefined") return;
  localStorage.setItem("unify_access_token", data.access_token);
  localStorage.setItem("unify_refresh_token", data.refresh_token);
  localStorage.setItem("unify_user", JSON.stringify(data.user));
  document.cookie = `token=${data.access_token}; path=/; SameSite=Lax`;
  window.dispatchEvent(new Event("unify-auth-change"));
}

export function clearAuthSession() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("unify_access_token");
  localStorage.removeItem("unify_refresh_token");
  localStorage.removeItem("unify_user");
  document.cookie =
    "token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 UTC;";
  window.dispatchEvent(new Event("unify-auth-change"));
}

api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (
      error.response?.status === 401 &&
      !originalRequest?._retry &&
      typeof window !== "undefined"
    ) {
      const refreshToken = localStorage.getItem("unify_refresh_token");
      if (refreshToken) {
        originalRequest._retry = true;
        try {
          const res = await axios.post(`${API_BASE_URL}/api/v1/auth/refresh`, {
            refresh_token: refreshToken,
          });
          setAuthSession(res.data);
          originalRequest.headers.Authorization = `Bearer ${res.data.access_token}`;
          return api(originalRequest);
        } catch {
          clearAuthSession();
        }
      }
    }
    return Promise.reject(error);
  },
);

export function resolveMediaUrl(url?: string | null): string {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  if (url.startsWith("/uploads/")) return `${API_BASE_URL}${url}`;
  return url;
}
