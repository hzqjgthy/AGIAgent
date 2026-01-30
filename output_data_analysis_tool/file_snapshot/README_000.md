# CSV 数据分析工具

一个功能强大的 Python 脚本，用于分析 CSV 文件并自动生成各种类型的可视化图表。

## 功能特性

- 📊 **多种图表类型**: 支持折线图、柱状图、散点图、饼图、直方图、箱线图
- 🚀 **自动分析**: 自动检测数值列和类别列，智能生成合适的图表
- 📈 **数据统计**: 提供详细的数据摘要和描述性统计
- 🎨 **高质量图表**: 生成 300 DPI 的高分辨率图表
- 🌐 **中文支持**: 完美支持中文标签和标题
- 💻 **命令行接口**: 灵活的命令行参数，易于集成到工作流中

## 依赖要求

- Python 3.6+
- pandas
- matplotlib

## 安装

```bash
pip install pandas matplotlib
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

### 生成特定类型图表

#### 折线图
```bash
python csv_analyzer.py data.csv --chart-type line --x-col date --y-col sales
```

#### 柱状图
```bash
python csv_analyzer.py data.csv --chart-type bar --x-col category --y-col value
```

#### 散点图
```bash
python csv_analyzer.py data.csv --chart-type scatter --x-col height --y-col weight
```

#### 直方图
```bash
python csv_analyzer.py data.csv --chart-type histogram --col age
```

#### 饼图
```bash
python csv_analyzer.py data.csv --chart-type pie --col gender
```

#### 箱线图
```bash
python csv_analyzer.py data.csv --chart-type box --col col1,col2,col3
```

### 不生成文本报告

```bash
python csv_analyzer.py data.csv --no-report
```

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `csv_file` | CSV 文件路径（必需） | - |
| `-o, --output` | 输出目录 | `output_charts` |
| `--chart-type` | 图表类型 (all/line/bar/scatter/histogram/pie/box) | `all` |
| `--x-col` | X 轴列名 | - |
| `--y-col` | Y 轴列名 | - |
| `--col` | 列名（用于直方图、饼图或箱线图） | - |
| `--no-report` | 不生成文本报告 | False |

## 输出文件

脚本会在输出目录中生成以下文件：

- **图表文件** (.png): 各种类型的可视化图表
- **analysis_report.txt**: 数据分析报告，包含统计信息

## 示例 CSV 文件

项目包含一个示例 CSV 文件 `sample_data.csv`，您可以用它来测试脚本：

```bash
python csv_analyzer.py sample_data.csv
```

## 代码结构

```
csv_analyzer.py
├── CSVAnalyzer          # 主分析器类
│   ├── load_data()      # 加载 CSV 数据
│   ├── get_data_summary() # 获取数据摘要
│   ├── plot_line_chart()    # 绘制折线图
│   ├── plot_bar_chart()     # 绘制柱状图
│   ├── plot_scatter()       # 绘制散点图
│   ├── plot_histogram()     # 绘制直方图
│   ├── plot_pie_chart()     # 绘制饼图
│   ├── plot_box_plot()      # 绘制箱线图
│   ├── generate_all_charts() # 自动生成所有图表
│   └── generate_report()    # 生成分析报告
└── main()               # 命令行入口
```

## 注意事项

- 确保 CSV 文件使用 UTF-8 编码
- 对于中文字符，脚本会自动配置字体支持
- 如果数据列过多，自动生成时会限制图表数量

## 许可证

MIT License

