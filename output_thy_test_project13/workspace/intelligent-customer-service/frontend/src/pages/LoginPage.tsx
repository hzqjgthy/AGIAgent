import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Form, Input, Button, Card, message, Tabs } from 'antd';
import { UserOutlined, LockOutlined, RobotOutlined } from '@ant-design/icons';
import { useAuthStore } from '../store/authStore';
import { authAPI } from '../services/api';

const LoginPage = () => {
  const navigate = useNavigate();
  const { setAuth } = useAuthStore();
  const [loading, setLoading] = useState(false);

  const onFinish = async (values: any) => {
    setLoading(true);
    try {
      const response = await authAPI.login(values.username, values.password);
      const { access_token, user } = response.data;
      
      localStorage.setItem('access_token', access_token);
      setAuth(user, access_token);
      
      message.success('登录成功！');
      navigate('/dashboard');
    } catch (error: any) {
      message.error(error.response?.data?.detail || '登录失败，请检查用户名和密码');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen gradient-bg flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 text-white text-3xl mb-4">
            <RobotOutlined />
          </div>
          <h1 className="text-3xl font-bold text-gray-800 mb-2">智能客服系统</h1>
          <p className="text-gray-600">基于 RAG 和 GraphRAG 的企业级客服解决方案</p>
        </div>

        <Card className="card-shadow">
          <Tabs defaultActiveKey="login" centered>
            <Tabs.TabPane tab="登录" key="login">
              <Form
                name="login"
                onFinish={onFinish}
                size="large"
                autoComplete="off"
              >
                <Form.Item
                  name="username"
                  rules={[{ required: true, message: '请输入用户名' }]}
                >
                  <Input 
                    prefix={<UserOutlined />} 
                    placeholder="用户名" 
                  />
                </Form.Item>

                <Form.Item
                  name="password"
                  rules={[{ required: true, message: '请输入密码' }]}
                >
                  <Input.Password
                    prefix={<LockOutlined />}
                    placeholder="密码"
                  />
                </Form.Item>

                <Form.Item>
                  <Button 
                    type="primary" 
                    htmlType="submit" 
                    loading={loading}
                    block
                    className="h-12 text-base font-medium"
                  >
                    登录
                  </Button>
                </Form.Item>
              </Form>
            </Tabs.TabPane>
            
            <Tabs.TabPane tab="注册" key="register">
              <div className="text-center py-4">
                <p className="text-gray-600 mb-4">还没有账号？</p>
                <Link to="/register">
                  <Button type="primary" size="large" block>
                    立即注册
                  </Button>
                </Link>
              </div>
            </Tabs.TabPane>
          </Tabs>
        </Card>

        <div className="text-center mt-6 text-sm text-gray-500">
          <p>默认测试账号：admin / admin123</p>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;