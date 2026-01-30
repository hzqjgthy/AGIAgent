#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单Python计算器
支持加、减、乘、除四种基本运算
"""

def add(x, y):
    """
    加法运算
    参数:
        x: 第一个数字
        y: 第二个数字
    返回:
        两个数字的和
    """
    return x + y

def subtract(x, y):
    """
    减法运算
    参数:
        x: 被减数
        y: 减数
    返回:
        两个数字的差
    """
    return x - y

def multiply(x, y):
    """
    乘法运算
    参数:
        x: 第一个数字
        y: 第二个数字
    返回:
        两个数字的积
    """
    return x * y

def divide(x, y):
    """
    除法运算
    参数:
        x: 被除数
        y: 除数
    返回:
        两个数字的商
    异常:
        ValueError: 当除数为0时抛出
    """
    if y == 0:
        raise ValueError('错误：除数不能为零！')
    return x / y

def get_number(prompt):
    """
    获取用户输入的数字
    参数:
        prompt: 提示信息
    返回:
        用户输入的浮点数
    """
    while True:
        try:
            value = float(input(prompt))
            return value
        except ValueError:
            print('请输入有效的数字！')

def display_menu():
    """
    显示操作菜单
    """
    print('\n' + '='*50)
    print(' ' * 15 + '简单Python计算器')
    print('='*50)
    print('请选择操作：')
    print('1. 加法 (+)')
    print('2. 减法 (-)')
    print('3. 乘法 (*)')
    print('4. 除法 (/)')
    print('0. 退出')
    print('='*50)

def main():
    """
    主函数：计算器的交互界面
    """
    print('欢迎使用Python计算器！')
    
    while True:
        display_menu()
        
        # 获取用户选择的操作
        choice = input('\n请输入操作编号 (0-4): ').strip()
        
        # 检查是否要退出
        if choice == '0':
            print('\n感谢使用，再见！')
            break
        
        # 验证输入是否有效
        if choice not in ['1', '2', '3', '4']:
            print('\n无效的选择，请重新输入！')
            continue
        
        # 获取两个数字
        num1 = get_number('\n请输入第一个数字: ')
        num2 = get_number('请输入第二个数字: ')
        
        # 执行相应的运算
        try:
            if choice == '1':
                result = add(num1, num2)
                operator = '+'
            elif choice == '2':
                result = subtract(num1, num2)
                operator = '-'
            elif choice == '3':
                result = multiply(num1, num2)
                operator = '*'
            elif choice == '4':
                result = divide(num1, num2)
                operator = '/'
            
            # 显示结果
            print(f'\n结果: {num1} {operator} {num2} = {result}')
            
            # 如果结果是整数，显示为整数格式
            if result == int(result):
                print(f'     = {int(result)}')
                
        except ValueError as e:
            print(f'\n{e}')
        except Exception as e:
            print(f'\n发生错误: {e}')
        
        # 询问是否继续
        print('\n' + '-'*50)
        continue_calc = input('按回车键继续计算，或输入 q 退出: ').strip().lower()
        if continue_calc == 'q':
            print('\n感谢使用，再见！')
            break

if __name__ == '__main__':
    main()