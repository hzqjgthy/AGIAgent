#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TODO应用测试脚本
测试所有核心功能
"""

import os
import json
from todo_app import TodoApp


def test_todo_app():
    """测试TODO应用的所有功能"""
    
    # 使用测试数据文件
    test_file = 'test_todos.json'
    
    # 清理可能存在的测试文件
    if os.path.exists(test_file):
        os.remove(test_file)
    
    print('='*60)
    print('🧪 开始测试TODO应用')
    print('='*60)
    
    # 创建应用实例
    app = TodoApp(test_file)
    
    # 测试1：添加任务
    print('\n📝 测试1：添加任务')
    print('-'*60)
    app.add_todo('完成Python项目', '创建一个TODO应用', 'high')
    app.add_todo('学习新技能', '学习机器学习基础', 'medium')
    app.add_todo('锻炼身体', '每天跑步30分钟', 'low')
    app.add_todo('阅读书籍', '每周读完一本书', '')
    
    # 测试2：查看所有任务
    print('\n📋 测试2：查看所有任务')
    print('-'*60)
    app.list_todos(show_all=True)
    
    # 测试3：查看未完成任务
    print('\n📋 测试3：查看未完成任务')
    print('-'*60)
    app.list_todos(show_all=False)
    
    # 测试4：完成任务
    print('\n✅ 测试4：标记任务为完成')
    print('-'*60)
    app.complete_todo(1)
    app.complete_todo(2)
    
    # 测试5：再次查看任务
    print('\n📋 测试5：查看完成后的任务列表')
    print('-'*60)
    app.list_todos(show_all=True)
    
    # 测试6：搜索任务
    print('\n🔍 测试6：搜索任务')
    print('-'*60)
    app.search_todos('Python')
    app.search_todos('学习')
    
    # 测试7：删除任务
    print('\n🗑️  测试7：删除任务')
    print('-'*60)
    app.delete_todo(3)
    app.list_todos(show_all=True)
    
    # 测试8：清除已完成任务
    print('\n🧹 测试8：清除已完成任务')
    print('-'*60)
    app.clear_completed()
    app.list_todos(show_all=True)
    
    # 测试9：数据持久化验证
    print('\n💾 测试9：验证数据持久化')
    print('-'*60)
    if os.path.exists(test_file):
        with open(test_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            print(f'✅ 数据文件已保存，包含 {len(data)} 个任务')
            print(f'任务详情：')
            for todo in data:
                status = '已完成' if todo['completed'] else '未完成'
                print(f"  - [{todo['id']}] {todo['title']} ({status})")
    
    # 测试10：边界情况测试
    print('\n⚠️  测试10：边界情况测试')
    print('-'*60)
    print('测试空标题：')
    app.add_todo('', '这个任务应该失败', 'medium')
    
    print('\n测试不存在的任务ID：')
    app.complete_todo(999)
    app.delete_todo(999)
    
    # 清理测试文件
    print('\n🧹 清理测试文件...')
    if os.path.exists(test_file):
        os.remove(test_file)
        print('✅ 测试文件已删除')
    
    print('\n' + '='*60)
    print('✅ 所有测试完成！')
    print('='*60)


if __name__ == '__main__':
    test_todo_app()