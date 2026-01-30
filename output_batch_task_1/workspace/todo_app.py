#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Python TODO列表应用程序
一个功能完善的命令行TODO管理工具
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional


class TodoApp:
    """TODO应用主类"""
    
    def __init__(self, data_file: str = 'todos.json'):
        """
        初始化TODO应用
        
        Args:
            data_file: 数据存储文件路径
        """
        self.data_file = data_file
        self.todos: List[Dict] = []
        self.load_todos()
    
    def load_todos(self) -> None:
        """从文件加载TODO数据"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.todos = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                self.todos = []
        else:
            self.todos = []
    
    def save_todos(self) -> None:
        """保存TODO数据到文件"""
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.todos, f, ensure_ascii=False, indent=2)
    
    def add_todo(self, title: str, description: str = '', priority: str = 'medium') -> bool:
        """
        添加新的TODO项
        
        Args:
            title: 任务标题
            description: 任务描述（可选）
            priority: 优先级（low, medium, high）
        
        Returns:
            bool: 是否成功添加
        """
        if not title.strip():
            print('❌ 错误：任务标题不能为空！')
            return False
        
        todo = {
            'id': len(self.todos) + 1,
            'title': title.strip(),
            'description': description.strip(),
            'priority': priority.lower(),
            'completed': False,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'completed_at': None
        }
        
        self.todos.append(todo)
        self.save_todos()
        print(f'✅ 成功添加任务：{title}')
        return True
    
    def complete_todo(self, todo_id: int) -> bool:
        """
        标记任务为完成
        
        Args:
            todo_id: 任务ID
        
        Returns:
            bool: 是否成功标记
        """
        for todo in self.todos:
            if todo['id'] == todo_id and not todo['completed']:
                todo['completed'] = True
                todo['completed_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                self.save_todos()
                print(f'✅ 任务已完成：{todo["title"]}')
                return True
        
        print(f'❌ 未找到ID为 {todo_id} 的未完成任务！')
        return False
    
    def delete_todo(self, todo_id: int) -> bool:
        """
       删除任务
        
        Args:
            todo_id: 任务ID
        
        Returns:
            bool: 是否成功删除
        """
        for i, todo in enumerate(self.todos):
            if todo['id'] == todo_id:
                deleted_title = todo['title']
                self.todos.pop(i)
                self.save_todos()
                print(f'🗑️  已删除任务：{deleted_title}')
                return True
        
        print(f'❌ 未找到ID为 {todo_id} 的任务！')
        return False
    
    def list_todos(self, show_all: bool = True) -> None:
        """
        列出所有任务
        
        Args:
            show_all: 是否显示所有任务（包括已完成）
        """
        if not self.todos:
            print('📝 暂无任务')
            return
        
        print('\n' + '='*60)
        print('📋 TODO列表')
        print('='*60)
        
        active_todos = [t for t in self.todos if not t['completed']]
        completed_todos = [t for t in self.todos if t['completed']]
        
        if active_todos:
            print('\n🔴 未完成任务：')
            print('-'*60)
            for todo in active_todos:
                priority_icon = self._get_priority_icon(todo['priority'])
                print(f"  [{todo['id']}] {priority_icon} {todo['title']}")
                if todo['description']:
                    print(f"      描述：{todo['description']}")
                print(f"      创建时间：{todo['created_at']}")
                print()
        
        if show_all and completed_todos:
            print('\n✅ 已完成任务：')
            print('-'*60)
            for todo in completed_todos:
                print(f"  [{todo['id']}] {todo['title']}")
                print(f"      完成时间：{todo['completed_at']}")
                print()
        
        print('='*60)
        print(f'总计：{len(self.todos)} 个任务 | '
              f'待完成：{len(active_todos)} 个 | '
              f'已完成：{len(completed_todos)} 个\n')
    
    def search_todos(self, keyword: str) -> None:
        """
        搜索任务
        
        Args:
            keyword: 搜索关键词
        """
        results = [t for t in self.todos if keyword.lower() in t['title'].lower()]
        
        if not results:
            print(f'🔍 未找到包含 "{keyword}" 的任务')
            return
        
        print(f'\n🔍 搜索结果（{len(results)} 个）：')
        print('-'*60)
        for todo in results:
            status = '✅' if todo['completed'] else '🔴'
            print(f"  {status} [{todo['id']}] {todo['title']}")
        print()
    
    def clear_completed(self) -> int:
        """
        清除所有已完成的任务
        
        Returns:
            int: 清除的任务数量
        """
        completed_count = len([t for t in self.todos if t['completed']])
        if completed_count == 0:
            print('📝 没有已完成的任务需要清除')
            return 0
        
        self.todos = [t for t in self.todos if not t['completed']]
        self.save_todos()
        print(f'🗑️  已清除 {completed_count} 个已完成任务')
        return completed_count
    
    def _get_priority_icon(self, priority: str) -> str:
        """获取优先级图标"""
        icons = {
            'high': '🔴 高优先级',
            'medium': '🟡 中优先级',
            'low': '🟢 低优先级'
        }
        return icons.get(priority, '🟡 中优先级')


def print_menu() -> None:
    """打印菜单"""
    print('\n' + '='*50)
    print('📋 Python TODO 应用')
    print('='*50)
    print('1. 添加新任务')
    print('2. 查看所有任务')
    print('3. 查看未完成任务')
    print('4. 标记任务为完成')
    print('5. 删除任务')
    print('6. 搜索任务')
    print('7. 清除已完成任务')
    print('8. 退出')
    print('='*50)


def get_user_choice() -> int:
    """获取用户选择"""
    try:
        choice = input('\n请输入选项 (1-8): ').strip()
        return int(choice)
    except (ValueError, KeyboardInterrupt):
        return 8


def main():
    """主函数"""
    app = TodoApp()
    
    while True:
        print_menu()
        choice = get_user_choice()
        
        if choice == 1:
            # 添加新任务
            print('\n--- 添加新任务 ---')
            title = input('任务标题: ').strip()
            description = input('任务描述（可选）: ').strip()
            print('优先级: 1-高 2-中 3-低')
            priority_choice = input('选择优先级（默认为2-中）: ').strip()
            
            priority_map = {'1': 'high', '2': 'medium', '3': 'low'}
            priority = priority_map.get(priority_choice, 'medium')
            
            app.add_todo(title, description, priority)
        
        elif choice == 2:
            # 查看所有任务
            app.list_todos(show_all=True)
        
        elif choice == 3:
            # 查看未完成任务
            app.list_todos(show_all=False)
        
        elif choice == 4:
            # 标记任务为完成
            app.list_todos(show_all=False)
            todo_id = input('\n输入要完成的任务ID: ').strip()
            try:
                app.complete_todo(int(todo_id))
            except ValueError:
                print('❌ 错误：请输入有效的数字ID！')
        
        elif choice == 5:
            # 删除任务
            app.list_todos(show_all=True)
            todo_id = input('\n输入要删除的任务ID: ').strip()
            try:
                app.delete_todo(int(todo_id))
            except ValueError:
                print('❌ 错误：请输入有效的数字ID！')
        
        elif choice == 6:
            # 搜索任务
            keyword = input('\n输入搜索关键词: ').strip()
            app.search_todos(keyword)
        
        elif choice == 7:
            # 清除已完成任务
            confirm = input('\n确定要清除所有已完成的任务吗？(y/n): ').strip().lower()
            if confirm == 'y':
                app.clear_completed()
        
        elif choice == 8:
            # 退出
            print('\n👋 感谢使用TODO应用，再见！')
            break
        
        else:
            print('\n❌ 无效的选项，请重新选择！')


if __name__ == '__main__':
    main()