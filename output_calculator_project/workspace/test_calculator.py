#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
计算器功能测试模块
测试加、减、乘、除各项功能
"""

import unittest
from calculator import add, subtract, multiply, divide

class TestCalculator(unittest.TestCase):
    """计算器功能测试类"""
    
    def test_add(self):
        """测试加法功能"""
        self.assertEqual(add(5, 3), 8)
        self.assertEqual(add(-1, 1), 0)
        self.assertEqual(add(0, 0), 0)
        self.assertEqual(add(1.5, 2.5), 4.0)
        print('✓ 加法测试通过')
    
    def test_subtract(self):
        """测试减法功能"""
        self.assertEqual(subtract(10, 4), 6)
        self.assertEqual(subtract(0, 5), -5)
        self.assertEqual(subtract(-3, -3), 0)
        self.assertEqual(subtract(5.5, 2.5), 3.0)
        print('✓ 减法测试通过')
    
    def test_multiply(self):
        """测试乘法功能"""
        self.assertEqual(multiply(3, 4), 12)
        self.assertEqual(multiply(-2, 3), -6)
        self.assertEqual(multiply(0, 100), 0)
        self.assertEqual(multiply(2.5, 4), 10.0)
        print('✓ 乘法测试通过')
    
    def test_divide(self):
        """测试除法功能"""
        self.assertEqual(divide(10, 2), 5)
        self.assertEqual(divide(-6, 3), -2)
        self.assertEqual(divide(7, 2), 3.5)
        self.assertEqual(divide(5.5, 2.75), 2.0)
        print('✓ 除法测试通过')
    
    def test_divide_by_zero(self):
        """测试除零异常"""
        with self.assertRaises(ValueError) as context:
            divide(10, 0)
        self.assertEqual(str(context.exception), '错误：除数不能为零！')
        print('✓ 除零异常测试通过')
    
    def test_edge_cases(self):
        """测试边界情况"""
        # 大数运算
        self.assertEqual(add(1e10, 1e10), 2e10)
        
        # 小数运算
        result = multiply(0.1, 0.2)
        self.assertAlmostEqual(result, 0.02, places=10)
        
        # 负数除法
        self.assertEqual(divide(-10, -2), 5)
        print('✓ 边界情况测试通过')

if __name__ == '__main__':
    print('\n开始运行计算器测试套件...\n')
    print('='*50)
    unittest.main(verbosity=2)