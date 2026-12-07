import { api } from '@/services/api';
import type {
  LoginRequest,
  ProfileUpdateRequest,
  RegisterRequest,
  Token,
  UserProfile,
} from '@/types';

export const authService = {
  async login(payload: LoginRequest): Promise<Token> {
    const { data } = await api.post<Token>('/api/auth/login', payload);
    return data;
  },

  async register(payload: RegisterRequest): Promise<Token> {
    const { data } = await api.post<Token>('/api/auth/register', payload);
    return data;
  },

  async getProfile(): Promise<UserProfile> {
    const { data } = await api.get<UserProfile>('/api/users/me');
    return data;
  },

  async updateProfile(payload: ProfileUpdateRequest): Promise<UserProfile> {
    const { data } = await api.put<UserProfile>('/api/users/me', payload);
    return data;
  },
};
