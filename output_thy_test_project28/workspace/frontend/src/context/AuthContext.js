import React, { createContext, useContext, useState, useEffect } from 'react';
import { message } from 'antd';
import api from '../api/client';

// 创建认证上下文
const AuthContext = createContext(null);

// 认证Provider组件
export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem('token'));

  // 初始化时检查用户状态
  useEffect(() => {
    checkAuth();
  }, []);

  // 检查认证状态
  const checkAuth = async () => {
    try {
      const token = localStorage.getItem('token');
      if (token) {
        const response = await api.get('/auth/me');
        setUser(response.data);
        setToken(token);
      }
    } catch (error) {
      localStorage.removeItem('token');
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  // 登录
  const login = async (credentials) => {
    try {
      const response = await api.post('/auth/login', credentials);
      const { access_token, user } = response.data;
      localStorage.setItem('token', access_token);
      setToken(access_token);
      setUser(user);
      message.success('登录成功！');
      return true;
    } catch (error) {
      message.error(error.response?.data?.detail || '登录失败，请检查用户名和密码');
      return false;
    }
  };

  // 注册
  const register = async (userData) => {
    try {
      const response = await api.post('/auth/register', userData);
      message.success('注册成功！请登录');
      return true;
    } catch (error) {
      message.error(error.response?.data?.detail || '注册失败，请稍后重试');
      return false;
    }
  };

  // 登出
  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    message.success('已退出登录');
  };

  // 更新用户信息
  const updateUser = async (userData) => {
    try {
      const response = await api.put('/users/profile', userData);
      setUser(response.data);
      message.success('个人信息更新成功！');
      return true;
    } catch (error) {
      message.error(error.response?.data?.detail || '更新失败');
      return false;
    }
  };

  const value = {
    user,
    token,
    loading,
    login,
    register,
    logout,
    updateUser,
    isAuthenticated: !!user,
    isAdmin: user?.role === 'admin',
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

// 自定义Hook用于使用认证上下文
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export default AuthContext;