import api from './api'
import type { LoginRequest, RegisterRequest, AuthResponse } from '@/types'

export const authService = {
  // 用户登录
  login: async (data: LoginRequest): Promise<AuthResponse> => {
    return api.post('/auth/login', data)
  },

  // 用户注册
  register: async (data: RegisterRequest): Promise<AuthResponse> => {
    return api.post('/auth/register', data)
  },

  // 获取当前用户信息
  getCurrentUser: async () => {
    return api.get('/auth/me')
  }
}