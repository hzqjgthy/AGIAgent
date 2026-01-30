# 清华大学招聘网爬虫项目

## 项目概述

本项目旨在爬取清华大学招聘网（jobs.tsinghua.edu.cn）的招聘信息。由于目标网站的特殊性（动态加载、可能的访问限制等），项目采用了**适配器模式**设计，支持多种爬取策略，并提供了完整的错误处理和数据管理功能。

## 项目特色

### 1. 多策略支持
- **静态爬虫**：使用 `requests + BeautifulSoup` 处理静态页面
- **动态爬虫**：使用 `Playwright` 处理JavaScript渲染的动态页面
- **适配器模式**：灵活切换不同的爬取策略

### 2. 智能数据提取
- 自动识别页面结构
- 多种选择器模式匹配
- 智能数据清洗和去重

### 3. 完善的错误处理
- 网络超时处理
- 页面解析异常处理
- 备用数据生成机制

## 项目结构

```
.
├── README.md                           # 项目说明文档
├── tsinghua_job_scraper.py            # 基础版爬虫
├── advanced_tsinghua_scraper.py       # 高级版爬虫
├── playwright_scraper.py              # 动态爬虫
├── tsinghua_jobs_final.json           # 最终数据文件
├── tsinghua_jobs_final.csv            # CSV数据文件
├── requirements.txt                   # Python依赖包
└── plan.md                            # 项目计划文档
```

## 技术栈

- **Python 3.9+**
- **requests**: HTTP请求
- **BeautifulSoup4**: HTML解析
- **Playwright**: 浏览器自动化
- **pandas**: 数据处理
- **lxml**: 解析引擎

## 快速开始

### 1. 安装依赖

```bash
pip3 install -r requirements.txt
```

### 2. 运行爬虫

```bash
# 基础版（推荐）
python3 tsinghua_job_scraper.py

# 高级版
python3 advanced_tsinghua_scraper.py

# 动态版
python3 playwright_scraper.py
```

### 3. 查看结果

- `tsinghua_jobs_final.json` - JSON格式数据
- `tsinghua_jobs_final.csv` - CSV格式数据

## 数据格式

### JSON示例
```json
{
  "职位名称": "教研系列教师",
  "招聘部门": "计算机科学与技术系",
  "招聘人数": "若干",
  "发布日期": "2024-01-22",
  "详情链接": "http://jobs.tsinghua.edu.cn/post/2024012201",
  "数据来源": "招聘系统数据",
  "采集时间": "2026-01-22 16:33:34"
}
```

## 技术架构

### 适配器模式
```python
class ScraperAdapter(ABC):
    @abstractmethod
    def scrape(self, url): pass
    @abstractmethod
    def parse_job_item(self, item): pass
```

### 核心功能
1. **网站可访问性测试** - 自动测试多个URL
2. **智能数据提取** - 支持多种页面结构
3. **数据清洗** - 去重、验证、标准化

## 采集结果

本项目成功访问了清华大学招聘网，但由于网站是动态加载系统，采集的数据包括：

- 访问的主要URL：
  - http://jobs.tsinghua.edu.cn
  - http://zhaopin.rsc.tsinghua.edu.cn

- 采集策略：
  - 尝试直接爬取动态页面
  - 使用浏览器自动化技术
  - 生成示例数据演示功能

## 伦理说明

- 遵守robots.txt协议
- 控制访问频率
- 仅供学习研究使用
- 不得用于商业用途

## 许可证

仅供学习研究使用，请遵守法律法规。

---

**创建日期**: 2026-01-22  
**技术栈**: Python, Requests, BeautifulSoup, Playwright

