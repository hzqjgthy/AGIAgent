#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TODO应用使用示例
展示如何在代码中使用TodoApp类
"""

from todo_app import TodoApp


def main():
    """演示TODO应用的基本用法"""
    
    print('🚀 TODO应用使用示例\n')
    
    # 创建应用实例（使用自定义数据文件）
    app = TodoApp('example_todos.json')
    
    # 示例1：添加任务
    print('📝 示例1：添加任务')
    print('-'*40)
    app.add_todo('学习Python', '掌握基本语法和数据结构', 'high')
    app.add_todo('完成项目', '开发一个Web应用', 'high')
    app.add_todo('阅读技术文档', '深入学习框架使用', 'medium')
    app.add_todo('代码重构', '优化代码结构', 'low')
    
    # 示例2：查看任务列表
    print('\n📋 示例2：查看所有任务')
    print('-'*40)
    app.list_todos(show_all=True)
    
    # 示例3：完成第一个任务
    print('\n✅ 示例3：完成第一个任务')
    print('-'*40)
    app.complete_todo(1)
    
    # 示例4：搜索任务
    print('\n🔍 示例4：搜索包含"Python"的任务')
    print('-'*40)
    app.search_todos('Python')
    
    # 示例5：查看未完成任务
    print('\n📋 示例5：查看未完成任务')
    print('-'*40)
    app.list_todos(show_all=False)
    
    # 示例6：删除任务
    print('\n🗑️  示例6：删除任务ID为4的任务')
    print('-'*40)
    app.delete_todo(4)
    
    # 示例7：清除所有已完成任务
    print('\n🧹 示例7：清除已完成任务')
    print('-'*40)
    app.clear_completed()
    
    # 最终状态
    print('\n📊 最终任务状态')
    print('-'*40)
    app.list_todos(show_all=True)
    
    print('\n✅ 示例演示完成！')
    print('💾 数据已保存到 example_todos.json')
    print('📝 你可以运行 "python todo_app.py" 来启动交互式界面')


if __name__ == '__main__':
    main()