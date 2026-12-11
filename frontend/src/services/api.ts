import axios, { AxiosError } from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export const TOKEN_STORAGE_KEY = "ps1_access_token";

let onUnauthorizedCallback: (() => void) | null = null;

export function registerUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorizedCallback = handler;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 25000,
});

apiClient.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const status = error.response?.status;
    const requestUrl = error.config?.url || "";
    // Clear expired/revoked tokens on 401 except during login attempt itself
    if (status === 401 && !requestUrl.includes("/auth/login")) {
      sessionStorage.removeItem(TOKEN_STORAGE_KEY);
      if (onUnauthorizedCallback) {
        onUnauthorizedCallback();
      }
    }
    return Promise.reject(error);
  }
);

interface ValidationDetailItem {
  loc?: Array<string | number>;
  msg?: string;
}

export function extractApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status;
    const data = error.response?.data as
      | { detail?: string | ValidationDetailItem[]; message?: string }
      | undefined;

    if (status === 401) {
      return typeof data?.detail === "string"
        ? data.detail
        : "Authentication failed or session expired. Please log in again.";
    }
    if (status === 403) {
      return typeof data?.detail === "string"
        ? data.detail
        : "Access denied: your account does not have permission for this resource.";
    }
    if (data?.detail) {
      if (typeof data.detail === "string") {
        return data.detail;
      }
      if (Array.isArray(data.detail)) {
        return data.detail
          .map((item) => {
            const field = item.loc ? item.loc.slice(1).join(".") : "field";
            return `${field}: ${item.msg || "Invalid value"}`;
          })
          .join("; ");
      }
    }
    if (data?.message) {
      return data.message;
    }
    if (error.code === "ERR_NETWORK") {
      return `Cannot reach FastAPI backend at ${API_BASE_URL}. Verify the backend server is running.`;
    }
    return error.message || "Unexpected API error occurred.";
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "An unexpected error occurred.";
}
