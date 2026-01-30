#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV数据分析工具 - 读取CSV文件并生成分析和可视化图表
使用可用的包（pandas等）提供文本分析、ASCII图表和HTML图表输出
"""

import argparse
import sys
import os
import pandas as pd
import numpy as np
from pathlib import Path
from io import StringIO


class CSVAnalyzer:
    """CSV数据分析器类"""
    
    def __init__(self, csv_file, output_dir='output_charts'):
        """
        初始化分析器
        
        Args:
            csv_file: CSV文件路径
            output_dir: 输出目录
        """
        self.csv_file = csv_file
        self.output_dir = output_dir
        self.df = None
        self.create_output_dir()
        
    def create_output_dir(self):
        """创建输出目录"""
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        
    def load_data(self):
        """加载CSV数据"""
        try:
            self.df = pd.read_csv(self.csv_file)
            print(f'✓ 成功加载数据文件: {self.csv_file}')
            print(f'  数据维度: {self.df.shape[0]} 行 × {self.df.shape[1]} 列')
            print(f'  列名: {list(self.df.columns)}')
            return True
        except Exception as e:
            print(f'✗ 加载数据失败: {e}')
            return False
    
    def get_data_summary(self):
        """获取数据摘要信息"""
        if self.df is None:
            return None
        
        summary = {
            'shape': self.df.shape,
            'columns': list(self.df.columns),
            'dtypes': self.df.dtypes.to_dict(),
            'numeric_cols': self.df.select_dtypes(include=['number']).columns.tolist(),
            'categorical_cols': self.df.select_dtypes(include=['object', 'category']).columns.tolist(),
            'missing_values': self.df.isnull().sum().to_dict(),
            'statistics': self.df.describe()
        }
        return summary
    
    def create_ascii_bar_chart(self, data, labels, title='柱状图', width=60, height=20):
        """
        创建ASCII柱状图
        
        Args:
            data: 数值数据
            labels: 标签
            title: 图表标题
            width: 图表宽度
            height: 图表高度
            
        Returns:
            ASCII图表字符串
        """
        if not data:
            return '无数据'
        
        max_val = max(data) if max(data) > 0 else 1
        min_val = min(data)
        
        output = []
        output.append('=' * width)
        output.append(f'  {title}')
        output.append('=' * width)
        
        # 找出合适的缩放比例
        bar_width = int((width - 15) / len(data))
        bar_width = max(bar_width, 3)
        
        for i, (label, value) in enumerate(zip(labels, data)):
            bar_length = int((value / max_val) * (width - 15))
            bar = '█' * bar_length
            label_short = str(label)[:8]
            output.append(f'{label_short:>8} │ {bar} {value:.2f}')
        
        output.append('=' * width)
        output.append(f'最大值: {max_val:.2f} | 最小值: {min_val:.2f} | 平均值: {np.mean(data):.2f}')
        output.append('=' * width)
        
        return '\n'.join(output)
    
    def create_ascii_line_chart(self, x_data, y_data, title='折线图', width=70, height=15):
        """
        创建ASCII折线图
        
        Args:
            x_data: X轴数据
            y_data: Y轴数据
            title: 图表标题
            width: 图表宽度
            height: 图表高度
            
        Returns:
            ASCII图表字符串
        """
        if len(y_data) == 0:
            return '无数据'
        
        output = []
        output.append('=' * width)
        output.append(f'  {title}')
        output.append('=' * width)
        
        min_y = min(y_data)
        max_y = max(y_data)
        range_y = max_y - min_y if max_y != min_y else 1
        
        # 创建绘图网格
        grid = [[' ' for _ in range(len(y_data))] for _ in range(height)]
        
        # 绘制数据点
        for i, y in enumerate(y_data):
            normalized_y = (y - min_y) / range_y
            row = int((height - 1) * (1 - normalized_y))
            row = max(0, min(row, height - 1))
            grid[row][i] = '●'
        
        # 添加连接线
        for i in range(1, len(y_data)):
            prev_y = y_data[i - 1]
            curr_y = y_data[i]
            prev_row = int((height - 1) * (1 - (prev_y - min_y) / range_y))
            curr_row = int((height - 1) * (1 - (curr_y - min_y) / range_y))
            prev_row = max(0, min(prev_row, height - 1))
            curr_row = max(0, min(curr_row, height - 1))
            
            step = 1 if curr_row >= prev_row else -1
            for row in range(prev_row, curr_row + step, step):
                if 0 <= row < height and grid[row][i] == ' ':
                    grid[row][i] = '│' if row != curr_row else '●'
        
        # 输出图表
        y_axis_step = range_y / (height - 1) if height > 1 else 0
        for row in range(height):
            y_value = max_y - (row * y_axis_step)
            line = f'{y_value:>8.2f} │'
            for col in range(len(y_data)):
                line += grid[row][col]
            output.append(line)
        
        # X轴标签
        output.append(f'{"":>10}┌{"─" * len(y_data)}')
        x_labels = ' '.join([str(x)[:3] for x in x_data[::max(1, len(x_data)//10)]])
        output.append(f'{"":>12} {x_labels}')
        output.append('=' * width)
        
        return '\n'.join(output)
    
    def create_ascii_scatter_plot(self, x_data, y_data, title='散点图', width=50, height=20):
        """
        创建ASCII散点图
        
        Args:
            x_data: X轴数据
            y_data: Y轴数据
            title: 图表标题
            width: 图表宽度
            height: 图表高度
            
        Returns:
            ASCII图表字符串
        """
        if len(x_data) == 0 or len(y_data) == 0:
            return '无数据'
        
        min_x, max_x = min(x_data), max(x_data)
        min_y, max_y = min(y_data), max(y_data)
        range_x = max_x - min_x if max_x != min_x else 1
        range_y = max_y - min_y if max_y != min_y else 1
        
        output = []
        output.append('=' * width)
        output.append(f'  {title}')
        output.append('=' * width)
        
        # 创建网格
        grid = [['.' for _ in range(width - 12)] for _ in range(height - 5)]
        
        # 绘制散点
        for x, y in zip(x_data, y_data):
            col = int((x - min_x) / range_x * (width - 13))
            row = int((1 - (y - min_y) / range_y) * (height - 6))
            col = max(0, min(col, width - 13))
            row = max(0, min(row, height - 6))
            grid[row][col] = '@'
        
        # 输出网格
        for row in grid:
            output.append(''.join(row))
        
        output.append('=' * width)
        output.append(f'X范围: [{min_x:.2f}, {max_x:.2f}] | Y范围: [{min_y:.2f}, {max_y:.2f}]')
        output.append('=' * width)
        
        return '\n'.join(output)
    
    def create_html_chart(self, title, save_name):
        """
        创建HTML格式的图表文件
        
        Args:
            title: 图表标题
            save_name: 保存文件名
        """
        if self.df is None:
            return False
        
        summary = self.get_data_summary()
        numeric_cols = summary['numeric_cols']
        
        html_content = []
        html_content.append('<!DOCTYPE html>')
        html_content.append('<html lang="zh-CN">')
        html_content.append('<head>')
        html_content.append('    <meta charset="UTF-8">')
        html_content.append('    <meta name="viewport" content="width=device-width, initial-scale=1.0">')
        html_content.append(f'    <title>{title}</title>')
        html_content.append('    <style>')
        html_content.append('        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }')
        html_content.append('        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }')
        html_content.append('        h1 { color: #333; border-bottom: 3px solid #4CAF50; padding-bottom: 10px; }')
        html_content.append('        h2 { color: #555; margin-top: 30px; }')
        html_content.append('        .chart { margin: 20px 0; }')
        html_content.append('        .bar-chart { display: flex; align-items: flex-end; height: 300px; gap: 5px; padding: 20px; background: #f9f9f9; border-radius: 5px; }')
        html_content.append('        .bar { flex: 1; background: linear-gradient(to top, #4CAF50, #8BC34A); transition: all 0.3s; border-radius: 3px 3px 0 0; position: relative; }')
        html_content.append('        .bar:hover { background: linear-gradient(to top, #45a049, #7cb342); }')
        html_content.append('        .bar span { position: absolute; bottom: -25px; left: 50%; transform: translateX(-50%); font-size: 11px; color: #666; white-space: nowrap; }')
        html_content.append('        .bar .value { position: absolute; top: -25px; left: 50%; transform: translateX(-50%); font-weight: bold; color: #333; }')
        html_content.append('        table { width: 100%; border-collapse: collapse; margin: 20px 0; }')
        html_content.append('        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }')
        html_content.append('        th { background-color: #4CAF50; color: white; }')
        html_content.append('        tr:hover { background-color: #f5f5f5; }')
        html_content.append('        .stat-card { display: inline-block; margin: 10px; padding: 15px; background: #e8f5e9; border-radius: 5px; min-width: 150px; }')
        html_content.append('        .stat-card h3 { margin: 0 0 10px 0; color: #2e7d32; font-size: 14px; }')
        html_content.append('        .stat-card p { margin: 0; font-size: 24px; font-weight: bold; color: #1b5e20; }')
        html_content.append('        .data-table { max-height: 400px; overflow-y: auto; }')
        html_content.append('    </style>')
        html_content.append('</head>')
        html_content.append('<body>')
        html_content.append(f'    <div class="container">')
        html_content.append(f'        <h1>📊 {title}</h1>')
        
        # 统计卡片
        html_content.append('        <h2>📈 数据概览</h2>')
        html_content.append('        <div>')
        html_content.append(f'            <div class="stat-card"><h3>总行数</h3><p>{self.df.shape[0]}</p></div>')
        html_content.append(f'            <div class="stat-card"><h3>总列数</h3><p>{self.df.shape[1]}</p></div>')
        html_content.append(f'            <div class="stat-card"><h3>数值列</h3><p>{len(numeric_cols)}</p></div>')
        html_content.append(f'            <div class="stat-card"><h3>类别列</h3><p>{len(summary["categorical_cols"])}</p></div>')
        html_content.append('        </div>')
        
        # 数值列柱状图
        if len(numeric_cols) >= 1:
            col = numeric_cols[0]
            html_content.append(f'        <h2>📊 {col} - 柱状图</h2>')
            html_content.append('        <div class="chart">')
            html_content.append('            <div class="bar-chart">')
            
            data = self.df[col].head(15).tolist()
            labels = [str(i) for i in range(len(data))]
            max_val = max(data) if data else 1
            
            for i, val in enumerate(data):
                height_pct = (val / max_val) * 100
                html_content.append(f'                <div class="bar" style="height: {height_pct}%;">')
                html_content.append(f'                    <span class="value">{val:.1f}</span>')
                html_content.append(f'                    <span>{labels[i]}</span>')
                html_content.append(f'                </div>')
            
            html_content.append('            </div>')
            html_content.append('        </div>')
        
        # 如果有第二数值列，创建折线图的HTML表示
        if len(numeric_cols) >= 2:
            col1, col2 = numeric_cols[0], numeric_cols[1]
            html_content.append(f'        <h2>📈 {col2} vs {col1} - 数据分布</h2>')
            html_content.append('        <div class="chart">')
            html_content.append('            <div class="bar-chart">')
            
            data = self.df[col2].head(15).tolist()
            labels = self.df[col1].head(15).tolist()
            max_val = max(data) if data else 1
            
            for i, val in enumerate(data):
                height_pct = (val / max_val) * 100
                label = str(labels[i])[:8]
                html_content.append(f'                <div class="bar" style="height: {height_pct}%; background: linear-gradient(to top, #2196F3, #64B5F6);">')
                html_content.append(f'                    <span class="value">{val:.1f}</span>')
                html_content.append(f'                    <span>{label}</span>')
                html_content.append(f'                </div>')
            
            html_content.append('            </div>')
            html_content.append('        </div>')
        
        # 数据表格
        html_content.append('        <h2>📋 数据预览</h2>')
        html_content.append('        <div class="data-table">')
        html_content.append('            <table>')
        html_content.append('                <thead><tr>')
        for col in self.df.columns:
            html_content.append(f'                    <th>{col}</th>')
        html_content.append('                </tr></thead>')
        html_content.append('                <tbody>')
        for _, row in self.df.head(20).iterrows():
            html_content.append('                <tr>')
            for val in row:
                html_content.append(f'                    <td>{val}</td>')
            html_content.append('                </tr>')
        html_content.append('                </tbody>')
        html_content.append('            </table>')
        html_content.append('        </div>')
        
        html_content.append('    </div>')
        html_content.append('</body>')
        html_content.append('</html>')
        
        # 保存HTML文件
        save_path = os.path.join(self.output_dir, save_name)
        with open(save_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(html_content))
        
        print(f'✓ HTML图表已保存: {save_path}')
        return True
    
    def generate_all_charts(self):
        """生成所有类型的图表"""
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        summary = self.get_data_summary()
        numeric_cols = summary['numeric_cols']
        categorical_cols = summary['categorical_cols']
        
        print('\n开始生成图表...')
        print(f'数值列: {numeric_cols}')
        print(f'类别列: {categorical_cols}')
        
        charts_text = []
        charts_text.append('\n' + '=' * 70)
        charts_text.append('ASCII 图表输出')
        charts_text.append('=' * 70 + '\n')
        
        # 生成柱状图
        if len(numeric_cols) >= 1:
            col = numeric_cols[0]
            data = self.df[col].head(12).tolist()
            labels = self.df.index[:12].tolist()
            chart = self.create_ascii_bar_chart(data, labels, title=f'{col} - 柱状图')
            charts_text.append(chart)
            charts_text.append('\n')
        
        # 生成折线图
        if len(numeric_cols) >= 1:
            col = numeric_cols[0]
            x_data = list(range(len(self.df[col])))
            y_data = self.df[col].tolist()
            chart = self.create_ascii_line_chart(x_data, y_data, title=f'{col} - 折线图')
            charts_text.append(chart)
            charts_text.append('\n')
        
        # 生成散点图
        if len(numeric_cols) >= 2:
            x_data = self.df[numeric_cols[0]].tolist()
            y_data = self.df[numeric_cols[1]].tolist()
            chart = self.create_ascii_scatter_plot(x_data, y_data, title=f'{numeric_cols[1]} vs {numeric_cols[0]} - 散点图')
            charts_text.append(chart)
            charts_text.append('\n')
        
        # 生成HTML图表
        self.create_html_chart('数据分析报告', 'charts.html')
        
        # 保存ASCII图表
        ascii_file = os.path.join(self.output_dir, 'ascii_charts.txt')
        with open(ascii_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(charts_text))
        print(f'✓ ASCII图表已保存: {ascii_file}')
        
        print(f'\n✓ 所有图表已保存到目录: {self.output_dir}/')
        return True
    
    def generate_report(self):
        """生成数据分析报告"""
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        summary = self.get_data_summary()
        
        report = []
        report.append('=' * 70)
        report.append('CSV 数据分析报告'.center(70))
        report.append('=' * 70)
        report.append(f'\n📁 文件名: {self.csv_file}')
        report.append(f'📊 数据维度: {summary["shape"][0]} 行 × {summary["shape"][1]} 列')
        report.append(f'\n📋 列信息:')
        
        for col in summary['columns']:
            dtype = summary['dtypes'][col]
            missing = summary['missing_values'][col]
            unique = self.df[col].nunique()
            report.append(f'  ├── {col}: {dtype} (唯一值: {unique}, 缺失值: {missing})')
        
        report.append(f'\n🔢 数值列: {summary["numeric_cols"]}')
        report.append(f'📝 类别列: {summary["categorical_cols"]}')
        
        report.append('\n' + '=' * 70)
        report.append('📈 描述性统计'.center(70))
        report.append('=' * 70)
        report.append('\n' + str(summary['statistics']))
        
        # 相关性矩阵
        if len(summary['numeric_cols']) >= 2:
            report.append('\n' + '=' * 70)
            report.append('🔗 相关性矩阵'.center(70))
            report.append('=' * 70)
            corr_matrix = self.df[summary['numeric_cols']].corr()
            report.append('\n' + str(corr_matrix))
        
        report_text = '\n'.join(report)
        print(report_text)
        
        # 保存报告
        report_file = os.path.join(self.output_dir, 'analysis_report.txt')
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print(f'\n✓ 分析报告已保存: {report_file}')
        return True


def main():
    """主函数 - 命令行接口"""
    parser = argparse.ArgumentParser(
        description='CSV数据分析工具 - 生成可视化图表（ASCII + HTML）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  # 基本使用 - 自动生成所有图表
  python csv_analyzer.py data.csv
  
  # 指定输出目录
  python csv_analyzer.py data.csv -o my_charts
  
  # 仅生成文本报告，不生成图表
  python csv_analyzer.py data.csv --report-only
        '''
    )
    
    parser.add_argument('csv_file', help='CSV文件路径')
    parser.add_argument('-o', '--output', default='output_charts', help='输出目录 (默认: output_charts)')
    parser.add_argument('--report-only', action='store_true', help='仅生成文本报告，不生成图表')
    
    args = parser.parse_args()
    
    # 检查文件是否存在
    if not os.path.exists(args.csv_file):
        print(f'✗ 错误: 文件不存在 - {args.csv_file}')
        sys.exit(1)
    
    # 创建分析器
    analyzer = CSVAnalyzer(args.csv_file, args.output)
    
    # 加载数据
    if not analyzer.load_data():
        sys.exit(1)
    
    # 生成报告
    analyzer.generate_report()
    
    # 生成图表
    if not args.report_only:
        analyzer.generate_all_charts()
    
    print('\n✓ 分析完成!')
    print(f'📁 输出目录: {args.output}/')
    print('  - analysis_report.txt : 数据分析报告')
    print('  - ascii_charts.txt    : ASCII格式图表')
    print('  - charts.html         : 交互式HTML图表 (用浏览器打开查看)')


if __name__ == '__main__':
    main()