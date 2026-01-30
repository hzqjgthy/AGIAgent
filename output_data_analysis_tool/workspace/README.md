# CSV 数据分析工具

一个功能强大的 Python 脚本，用于分析 CSV 文件并自动生成各种类型的可视化图表。

## 功能特性

- 📊 **多种图表类型**: 支持折线图、柱状图、散点图的 ASCII 字符图表
- 🌐 **HTML 交互图表**: 生成可在浏览器中查看的精美 HTML 图表
- 🚀 **自动分析**: 自动检测数值列和类别列，智能生成合适的图表
- 📈 **数据统计**: 提供详细的数据摘要、描述性统计和相关性分析
- 💻 **命令行接口**: 灵活的命令行参数，易于集成到工作流中
- 📝 **文本报告**: 生成完整的分析报告文件

## 依赖要求

- Python 3.6+
- pandas
- numpy

## 安装

```bash
pip install pandas numpy
```

## 使用方法

### 基本用法 - 自动生成所有图表

```bash
python csv_analyzer.py data.csv
```

这将在 `output_charts` 目录中生成所有合适的图表。

### 指定输出目录

```bash
python csv_analyzer.py data.csv -o my_charts
```

### 仅生成文本报告

```bash
python csv_analyzer.py data.csv --report-only
```

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `csv_file` | CSV 文件路径（必需） | - |
| `-o, --output` | 输出目录 | `output_charts` |
| `--report-only` | 仅生成文本报告，不生成图表 | False |

## 输出文件

脚本会在输出目录中生成以下文件：

- **analysis_report.txt**: 详细的数据分析报告，包含统计信息和相关性矩阵
- **ascii_charts.txt**: ASCII 字符格式的图表（柱状图、折线图、散点图）
- **charts.html**: 交互式 HTML 图表，用浏览器打开查看

## 示例 CSV 文件

项目包含一个示例 CSV 文件 `sample_data.csv`，您可以用它来测试脚本：

```bash
python csv_analyzer.py sample_data.csv
```

查看生成的图表：
```bash
# 在浏览器中打开 HTML 图表
open output_charts/charts.html  # macOS
# 或
start output_charts/charts.html  # Windows
```

## 代码结构

```
csv_analyzer.py
├── CSVAnalyzer              # 主分析器类
│   ├── load_data()          # 加载 CSV 数据
│   ├── get_data_summary()   # 获取数据摘要
│   ├── create_ascii_bar_chart()    # 创建 ASCII 柱状图
│   ├── create_ascii_line_chart()   # 创建 ASCII 折线图
│   ├── create_ascii_scatter_plot() # 创建 ASCII 散点图
│   ├── create_html_chart()   # 创建 HTML 交互图表
│   ├── generate_all_charts() # 自动生成所有图表
│   └── generate_report()     # 生成分析报告
└── main()                   # 命令行入口
```

## 图表类型说明

### ASCII 字符图表

- **柱状图**: 使用 Unicode 字符绘制的垂直柱状图
- **折线图**: 显示数据趋势的 ASCII 折线图
- **散点图**: 两个变量关系的散点分布图

### HTML 交互图表

- **响应式设计**: 适配各种屏幕尺寸
- **交互效果**: 鼠标悬停显示详细信息
- **数据表格**: 完整的数据预览表格
- **统计卡片**: 数据概览统计

## 注意事项

- 确保 CSV 文件使用 UTF-8 编码
- 支持中文列名和标签
- 如果数据列过多，自动生成时会限制图表数量
- ASCII 图表适合在终端中查看，HTML 图表更适合详细分析

## 示例输出

### 数据分析报告
```
======================================================================
CSV 数据分析报告
======================================================================

📊 数据维度: 12 行 × 5 列
🔢 数值列: ['销售额', '利润', '新客户数', '客户满意度']
📝 类别列: ['月份']

描述性统计:
              销售额           利润         新客户数      客户满意度
count     12.000000    12.000000    12.000000   12.000000
mean  108333.333333  18333.333333   68.166667    9.041667
...
```

## 技术特点

- ✅ 无需安装 matplotlib（使用 pandas 和 numpy）
- ✅ 跨平台兼容（Windows、macOS、Linux）
- ✅ 完全本地运行，无需网络连接
- ✅ 高效处理大型 CSV 文件
- ✅ 生成多种格式的输出

## 许可证

MIT License

