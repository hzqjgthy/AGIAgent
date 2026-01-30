import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { ConfigProvider } from 'antd'
import App from '../App'

const renderWithProviders = (component) => {
  return render(
    <BrowserRouter>
      <ConfigProvider>
        {component}
      </ConfigProvider>
    </BrowserRouter>
  )
}

describe('App Component', () => {
  it('应该正确渲染应用', () => {
    renderWithProviders(<App />)
    expect(document.querySelector('.ant-layout')).toBeInTheDocument()
  })

  it('应该有主布局', () => {
    renderWithProviders(<App />)
    const layout = document.querySelector('.ant-layout')
    expect(layout).toHaveStyle({ minHeight: '100vh' })
  })
})