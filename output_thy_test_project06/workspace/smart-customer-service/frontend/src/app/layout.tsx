import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: '智能客服系统 - Smart Customer Service',
  description: '基于RAG和GraphRAG技术的智能问答平台',
  keywords: ['智能客服', 'RAG', 'GraphRAG', 'AI问答', '知识图谱'],
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="zh-CN">
      <body className={inter.className}>
        {children}
      </body>
    </html>
  )
}