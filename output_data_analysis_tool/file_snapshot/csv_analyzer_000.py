#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSV数据分析工具 - 读取CSV文件并生成可视化图表
支持多种图表类型：折线图、柱状图、散点图、饼图、直方图等
"""

import argparse
import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
from pathlib import Path

# 设置中文显示支持
matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'STHeiti']
matplotlib.rcParams['axes.unicode_minus'] = False


class CSVAnalyzer:
    """CSV数据分析器类"""
    
    def __init__(self, csv_file, output_dir='output_charts'):
        """
        初始化分析器
        
        Args:
            csv_file: CSV文件路径
            output_dir: 图表输出目录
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
    
    def plot_line_chart(self, x_col, y_col, title=None, save_name='line_chart.png'):
        """
        绘制折线图
        
        Args:
            x_col: X轴列名
            y_col: Y轴列名
            title: 图表标题
            save_name: 保存文件名
        """
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        plt.figure(figsize=(12, 6))
        plt.plot(self.df[x_col], self.df[y_col], marker='o', linewidth=2, markersize=6)
        plt.xlabel(x_col, fontsize=12)
        plt.ylabel(y_col, fontsize=12)
        plt.title(title or f'{y_col} vs {x_col} - 折线图', fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, save_name)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f'✓ 折线图已保存: {save_path}')
        return True
    
    def plot_bar_chart(self, x_col, y_col, title=None, save_name='bar_chart.png'):
        """
        绘制柱状图
        
        Args:
            x_col: X轴列名
            y_col: Y轴列名
            title: 图表标题
            save_name: 保存文件名
        """
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        plt.figure(figsize=(12, 6))
        colors = plt.cm.viridis(range(len(self.df)))
        bars = plt.bar(self.df[x_col], self.df[y_col], color=colors)
        plt.xlabel(x_col, fontsize=12)
        plt.ylabel(y_col, fontsize=12)
        plt.title(title or f'{y_col} by {x_col} - 柱状图', fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3, axis='y')
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, save_name)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f'✓ 柱状图已保存: {save_path}')
        return True
    
    def plot_scatter(self, x_col, y_col, title=None, save_name='scatter.png'):
        """
        绘制散点图
        
        Args:
            x_col: X轴列名
            y_col: Y轴列名
            title: 图表标题
            save_name: 保存文件名
        """
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        plt.figure(figsize=(10, 8))
        plt.scatter(self.df[x_col], self.df[y_col], alpha=0.6, s=100, c=self.df.index, cmap='viridis')
        plt.xlabel(x_col, fontsize=12)
        plt.ylabel(y_col, fontsize=12)
        plt.title(title or f'{y_col} vs {x_col} - 散点图', fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3)
        plt.colorbar(label='索引')
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, save_name)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f'✓ 散点图已保存: {save_path}')
        return True
    
    def plot_histogram(self, col, bins=20, title=None, save_name='histogram.png'):
        """
        绘制直方图
        
        Args:
            col: 列名
            bins: 箱数
            title: 图表标题
            save_name: 保存文件名
        """
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        plt.figure(figsize=(10, 6))
        plt.hist(self.df[col].dropna(), bins=bins, edgecolor='black', alpha=0.7, color='skyblue')
        plt.xlabel(col, fontsize=12)
        plt.ylabel('频数', fontsize=12)
        plt.title(title or f'{col} 分布 - 直方图', fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, save_name)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f'✓ 直方图已保存: {save_path}')
        return True
    
    def plot_pie_chart(self, col, title=None, save_name='pie_chart.png'):
        """
        绘制饼图
        
        Args:
            col: 列名
            title: 图表标题
            save_name: 保存文件名
        """
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        value_counts = self.df[col].value_counts()
        
        plt.figure(figsize=(10, 8))
        colors = plt.cm.Set3(range(len(value_counts)))
        plt.pie(value_counts, labels=value_counts.index, autopct='%1.1f%%', 
                startangle=90, colors=colors, shadow=True)
        plt.title(title or f'{col} 分布 - 饼图', fontsize=14, fontweight='bold')
        plt.axis('equal')
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, save_name)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f'✓ 饼图已保存: {save_path}')
        return True
    
    def plot_box_plot(self, cols, title=None, save_name='box_plot.png'):
        """
        绘制箱线图
        
        Args:
            cols: 列名列表
            title: 图表标题
            save_name: 保存文件名
        """
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        plt.figure(figsize=(12, 6))
        data_to_plot = [self.df[col].dropna() for col in cols]
        bp = plt.boxplot(data_to_plot, labels=cols, patch_artist=True)
        
        for patch in bp['boxes']:
            patch.set_facecolor('lightblue')
            patch.set_alpha(0.7)
        
        plt.title(title or '数据分布 - 箱线图', fontsize=14, fontweight='bold')
        plt.ylabel('数值', fontsize=12)
        plt.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        
        save_path = os.path.join(self.output_dir, save_name)
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f'✓ 箱线图已保存: {save_path}')
        return True
    
    def generate_all_charts(self):
        """自动生成所有类型的图表"""
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        summary = self.get_data_summary()
        numeric_cols = summary['numeric_cols']
        categorical_cols = summary['categorical_cols']
        
        print('\n开始生成图表...')
        print(f'数值列: {numeric_cols}')
        print(f'类别列: {categorical_cols}')
        
        # 绘制直方图（数值列）
        for col in numeric_cols[:3]:  # 限制最多3个
            self.plot_histogram(col, title=f'{col} 分布直方图', save_name=f'hist_{col}.png')
        
        # 绘制饼图（类别列）
        for col in categorical_cols[:2]:  # 限制最多2个
            if self.df[col].nunique() <= 10:  # 最多10个类别
                self.plot_pie_chart(col, title=f'{col} 分布饼图', save_name=f'pie_{col}.png')
        
        # 绘制箱线图（数值列）
        if len(numeric_cols) >= 2:
            self.plot_box_plot(numeric_cols[:5], title='数值列箱线图', save_name='box_plot.png')
        
        # 绘制折线图（前两列，如果都是数值型）
        if len(numeric_cols) >= 2:
            x_col = numeric_cols[0]
            y_col = numeric_cols[1]
            self.plot_line_chart(x_col, y_col, title=f'{y_col} 随 {x_col} 变化折线图', save_name='line_chart.png')
        
        # 绘制散点图（数值列）
        if len(numeric_cols) >= 2:
            self.plot_scatter(numeric_cols[0], numeric_cols[1], 
                            title=f'{numeric_cols[1]} vs {numeric_cols[0]} 散点图', 
                            save_name='scatter.png')
        
        print(f'\n✓ 所有图表已保存到目录: {self.output_dir}/')
        return True
    
    def generate_report(self):
        """生成数据分析报告"""
        if self.df is None:
            print('✗ 请先加载数据')
            return False
        
        summary = self.get_data_summary()
        
        report = []
        report.append('=' * 60)
        report.append('CSV 数据分析报告')
        report.append('=' * 60)
        report.append(f'\n文件名: {self.csv_file}')
        report.append(f'数据维度: {summary["shape"][0]} 行 × {summary["shape"][1]} 列')
        report.append(f'\n列信息:')
        
        for col in summary['columns']:
            dtype = summary['dtypes'][col]
            missing = summary['missing_values'][col]
            report.append(f'  - {col}: {dtype} (缺失值: {missing})')
        
        report.append(f'\n数值列: {summary["numeric_cols"]}')
        report.append(f'类别列: {summary["categorical_cols"]}')
        
        report.append('\n' + '=' * 60)
        report.append('描述性统计')
        report.append('=' * 60)
        report.append('\n' + str(summary['statistics']))
        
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
        description='CSV数据分析工具 - 自动生成可视化图表',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  # 基本使用 - 自动生成所有图表
  python csv_analyzer.py data.csv
  
  # 指定输出目录
  python csv_analyzer.py data.csv -o my_charts
  
  # 生成特定类型图表
  python csv_analyzer.py data.csv --chart-type bar --x-col category --y-col value
  
  # 生成折线图
  python csv_analyzer.py data.csv --chart-type line --x-col date --y-col sales
        '''
    )
    
    parser.add_argument('csv_file', help='CSV文件路径')
    parser.add_argument('-o', '--output', default='output_charts', help='输出目录 (默认: output_charts)')
    parser.add_argument('--chart-type', choices=['all', 'line', 'bar', 'scatter', 'histogram', 'pie', 'box'], 
                        default='all', help='图表类型 (默认: all)')
    parser.add_argument('--x-col', help='X轴列名')
    parser.add_argument('--y-col', help='Y轴列名')
    parser.add_argument('--col', help='列名 (用于直方图或饼图)')
    parser.add_argument('--no-report', action='store_true', help='不生成文本报告')
    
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
    if not args.no_report:
        analyzer.generate_report()
    
    # 生成图表
    if args.chart_type == 'all':
        analyzer.generate_all_charts()
    elif args.chart_type == 'line':
        if not args.x_col or not args.y_col:
            print('✗ 折线图需要指定 --x-col 和 --y-col')
            sys.exit(1)
        analyzer.plot_line_chart(args.x_col, args.y_col)
    elif args.chart_type == 'bar':
        if not args.x_col or not args.y_col:
            print('✗ 柱状图需要指定 --x-col 和 --y-col')
            sys.exit(1)
        analyzer.plot_bar_chart(args.x_col, args.y_col)
    elif args.chart_type == 'scatter':
        if not args.x_col or not args.y_col:
            print('✗ 散点图需要指定 --x-col 和 --y-col')
            sys.exit(1)
        analyzer.plot_scatter(args.x_col, args.y_col)
    elif args.chart_type == 'histogram':
        if not args.col:
            print('✗ 直方图需要指定 --col')
            sys.exit(1)
        analyzer.plot_histogram(args.col)
    elif args.chart_type == 'pie':
        if not args.col:
            print('✗ 饼图需要指定 --col')
            sys.exit(1)
        analyzer.plot_pie_chart(args.col)
    elif args.chart_type == 'box':
        if not args.col:
            print('✗ 箱线图需要指定 --col (可用逗号分隔多个列)')
            sys.exit(1)
        cols = args.col.split(',')
        analyzer.plot_box_plot(cols)
    
    print('\n✓ 分析完成!')


if __name__ == '__main__':
    main()