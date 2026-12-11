import { apiClient } from "./api";
import type {
  LoginRequest,
  StudentRegisterRequest,
  TokenResponse,
  User,
} from "../types/auth";

export const authService = {
  async register(payload: StudentRegisterRequest): Promise<User> {
    const { data } = await apiClient.post<User>("/auth/register", payload);
    return data;
  },

  async login(payload: LoginRequest): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
    return data;
  },

  async getMe(): Promise<User> {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  },

  async logout(): Promise<void> {
    await apiClient.post("/auth/logout");
  },
};
