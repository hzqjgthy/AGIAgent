import React from 'react';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import App from '../App';

test('renders app component', () => {
  render(
    <BrowserRouter>
      <App />
    </BrowserRouter>
  );
  // 测试应用是否正确渲染
  const appElement = document.querySelector('.min-h-screen');
  expect(appElement).toBeInTheDocument();
});

test('renders navigation', () => {
  render(
    <BrowserRouter>
      <App />
    </BrowserRouter>
  );
  // 测试导航是否存在
  const navElement = document.querySelector('aside');
  expect(navElement).toBeInTheDocument();
});