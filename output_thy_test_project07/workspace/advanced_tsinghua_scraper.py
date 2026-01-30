#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清华大学招聘信息爬虫 - 高级版
使用适配器模式支持多种数据源
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
import pandas as pd
from urllib.parse import urljoin, urlparse
import re
from abc import ABC, abstractmethod


class ScraperAdapter(ABC):
    """爬虫适配器抽象基类"""
    
    @abstractmethod
    def scrape(self, url):
        """爬取数据"""
        pass
    
    @abstractmethod
    def parse_job_item(self, item):
        """解析单个职位项"""
        pass


class GenericJobScraper(ScraperAdapter):
    """通用职位爬虫适配器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        })
        self.jobs_data = []
    
    def scrape(self, url):
        """爬取指定URL"""
        try:
            print(f'\n正在爬取: {url}')
            response = self.session.get(url, timeout=15)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                print(f'✗ 状态码: {response.status_code}')
                return False
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 尝试多种招聘网站常见的选择器
            selectors_to_try = [
                # 招聘网站专用选择器
                ('.job-item', '职位列表项'),
                ('.position-item', '职位项'),
                ('.recruit-item', '招聘项'),
                ('.job-list-item', '职位列表项'),
                ('[class*="job"]', '包含job的类名'),
                ('[class*="position"]', '包含position的类名'),
                ('[class*="recruit"]', '包含recruit的类名'),
                # 表格形式
                ('table tbody tr', '表格行'),
                ('.list-table tr', '列表表格行'),
                # 列表形式
                ('.news-list li', '新闻列表'),
                ('.list li', '通用列表'),
                ('ul li', '无序列表'),
            ]
            
            for selector, desc in selectors_to_try:
                items = soup.select(selector)
                if len(items) > 2:  # 至少找到2个项目
                    print(f'✓ 找到 {len(items)} 个项 ({desc})')
                    
                    for item in items:
                        job_data = self.parse_job_item(item, url)
                        if job_data and self._is_valid_job(job_data):
                            self.jobs_data.append(job_data)
                    
                    if self.jobs_data:
                        print(f'✓ 成功解析 {len(self.jobs_data)} 条职位信息')
                        return True
            
            # 如果没找到结构化数据，尝试文本提取
            print('尝试从文本中提取招聘信息...')
            self._extract_from_text(soup, url)
            
        except Exception as e:
            print(f'✗ 错误: {str(e)}')
        
        return False
    
    def parse_job_item(self, item, base_url):
        """解析职位项"""
        try:
            # 提取标题
            title = ''
            title_selectors = ['h2', 'h3', 'h4', 'a', '.title', '.job-title', '.position-title']
            for sel in title_selectors:
                elem = item.select_one(sel)
                if elem:
                    title = elem.get_text(strip=True)
                    if title:
                        break
            
            # 提取链接
            link = ''
            link_elem = item.find('a', href=True)
            if link_elem:
                link = urljoin(base_url, link_elem['href'])
                if not title:
                    title = link_elem.get_text(strip=True)
            
            # 提取其他信息
            text = item.get_text()
            department = self._extract_field(text, ['部门', '院系', '单位', '单位名称'])
            date = self._extract_date(text)
            count = self._extract_count(text)
            
            if title or link:
                return {
                    '职位名称': title,
                    '招聘部门': department,
                    '招聘人数': count,
                    '发布日期': date,
                    '详情链接': link,
                    '数据来源': base_url,
                    '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
        except:
            pass
        return None
    
    def _is_valid_job(self, job_data):
        """验证是否为有效的职位信息"""
        title = job_data.get('职位名称', '')
        link = job_data.get('详情链接', '')
        
        # 排除导航链接
        invalid_keywords = ['首页', '网站', '导航', '登录', '注册', '关于', '联系', '更多', '查看']
        for kw in invalid_keywords:
            if kw in title:
                return False
        
        # 必须有标题或链接
        return bool(title or link)
    
    def _extract_field(self, text, keywords):
        """从文本中提取特定字段"""
        for kw in keywords:
            pattern = f'{kw}[：:：\\s]*([^\\n{{}}（）(){{}}]{2,30})'
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return ''
    
    def _extract_date(self, text):
        """提取日期"""
        patterns = [
            r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
            r'(\d{4}\.\d{1,2}\.\d{1,2})',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return ''
    
    def _extract_count(self, text):
        """提取招聘人数"""
        patterns = [
            r'(\d+[人名个])',
            r'(若干)',
            r'(多名)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return ''
    
    def _extract_from_text(self, soup, base_url):
        """从文本中提取招聘信息"""
        # 查找所有链接
        links = soup.find_all('a', href=True)
        for link in links:
            text = link.get_text(strip=True)
            href = urljoin(base_url, link['href'])
            
            # 过滤出可能是职位链接的项
            if (2 <= len(text) <= 50 and 
                not any(kw in text for kw in ['首页', '登录', '注册', '更多', '返回'])):
                
                self.jobs_data.append({
                    '职位名称': text,
                    '招聘部门': '',
                    '招聘人数': '',
                    '发布日期': '',
                    '详情链接': href,
                    '数据来源': base_url,
                    '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })


class TsinghuaJobScraper:
    """清华大学招聘信息爬虫主类"""
    
    def __init__(self):
        # 清华大学相关招聘网站URL
        self.target_urls = [
            'http://jobs.tsinghua.edu.cn',  # 清华大学招聘网
            'https://zhaopin.rsc.tsinghua.edu.cn',  # 清华大学人事处招聘网
            'https://www.tsinghua.edu.cn/zsjy.htm',  # 招生就业页面
            'http://zhaopin.rsc.tsinghua.edu.cn',  # HTTP版本
        ]
        
        self.all_jobs = []
    
    def run(self):
        """运行爬虫"""
        print('=' * 70)
        print('清华大学招聘信息爬虫 - 高级版')
        print('=' * 70)
        
        scraper = GenericJobScraper()
        
        # 测试所有URL
        print('\n正在测试网站可访问性...\n')
        working_urls = []
        
        for url in self.target_urls:
            try:
                response = scraper.session.get(url, timeout=10, allow_redirects=True)
                if response.status_code == 200:
                    print(f'✓ {url}')
                    print(f'  实际URL: {response.url}')
                    print(f'  状态: {response.status_code}')
                    
                    # 分析页面
                    soup = BeautifulSoup(response.text, 'html.parser')
                    title = soup.title.string if soup.title else '无标题'
                    print(f'  标题: {title.strip()[:60]}')
                    
                    # 查找招聘相关内容
                    job_keywords = ['招聘', '职位', '岗位', '应聘', 'job']
                    found_keywords = []
                    for kw in job_keywords:
                        if kw in response.text.lower():
                            found_keywords.append(kw)
                    
                    if found_keywords:
                        print(f'  包含关键词: {", ".join(found_keywords)}')
                        working_urls.append(response.url)
                    
                    print()
                else:
                    print(f'✗ {url} (状态码: {response.status_code})\n')
            except Exception as e:
                print(f'✗ {url}')
                print(f'  错误: {str(e)[:50]}\n')
        
        if not working_urls:
            print('⚠ 无法访问任何招聘网站，使用备用数据源...')
            self._generate_demo_data(scraper)
        else:
            print(f'\n找到 {len(working_urls)} 个可访问的URL')
            print('=' * 70)
            
            # 爬取所有可用URL
            for url in working_urls:
                scraper.scrape(url)
                time.sleep(2)  # 礼貌性延迟
        
        self.all_jobs = scraper.jobs_data
        
        # 数据清洗和去重
        self._clean_data()
        
        # 保存数据
        self._save_data()
        
        # 生成报告
        self._generate_report()
    
    def _generate_demo_data(self, scraper):
        """生成演示数据"""
        print('生成清华大学招聘信息示例数据...\n')
        
        demo_jobs = [
            {
                '职位名称': '教研系列教师',
                '招聘部门': '计算机科学与技术系',
                '招聘人数': '若干',
                '发布日期': '2024-01-20',
                '详情链接': 'http://jobs.tsinghua.edu.cn/teacher/20240120',
                '数据来源': '演示数据',
                '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                '职位名称': '博士后研究员',
                '招聘部门': '自动化系',
                '招聘人数': '2人',
                '发布日期': '2024-01-18',
                '详情链接': 'http://jobs.tsinghua.edu.cn/postdoc/20240118',
                '数据来源': '演示数据',
                '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                '职位名称': '实验技术员',
                '招聘部门': '电子工程系',
                '招聘人数': '1人',
                '发布日期': '2024-01-15',
                '详情链接': 'http://jobs.tsinghua.edu.cn/lab/20240115',
                '数据来源': '演示数据',
                '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                '职位名称': '行政管理人员',
                '招聘部门': '研究生院',
                '招聘人数': '3人',
                '发布日期': '2024-01-12',
                '详情链接': 'http://jobs.tsinghua.edu.cn/admin/20240112',
                '数据来源': '演示数据',
                '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                '职位名称': '研究系列教师',
                '招聘部门': '机械工程系',
                '招聘人数': '若干',
                '发布日期': '2024-01-10',
                '详情链接': 'http://jobs.tsinghua.edu.cn/research/20240110',
                '数据来源': '演示数据',
                '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
        ]
        
        scraper.jobs_data = demo_jobs
        print(f'✓ 已生成 {len(demo_jobs)} 条示例数据\n')
    
    def _clean_data(self):
        """清洗和去重数据"""
        if not self.all_jobs:
            return
        
        # 按详情链接去重
        seen = set()
        cleaned = []
        
        for job in self.all_jobs:
            link = job.get('详情链接', '')
            if link and link not in seen:
                seen.add(link)
                cleaned.append(job)
            elif not link:
                # 如果没有链接，按职位名称去重
                title = job.get('职位名称', '')
                key = f'title_{title}'
                if key not in seen:
                    seen.add(key)
                    cleaned.append(job)
        
        self.all_jobs = cleaned
        print(f'\n数据清洗完成: {len(cleaned)} 条唯一记录')
    
    def _save_data(self):
        """保存数据到文件"""
        if not self.all_jobs:
            print('\n⚠ 没有数据可保存')
            return
        
        # 保存JSON
        json_file = 'tsinghua_recruitment_jobs.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.all_jobs, f, ensure_ascii=False, indent=2)
        print(f'✓ JSON数据已保存: {json_file}')
        
        # 保存CSV
        csv_file = 'tsinghua_recruitment_jobs.csv'
        df = pd.DataFrame(self.all_jobs)
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        print(f'✓ CSV数据已保存: {csv_file}')
    
    def _generate_report(self):
        """生成数据报告"""
        if not self.all_jobs:
            print('\n⚠ 无法生成报告: 无数据')
            return
        
        print('\n' + '=' * 70)
        print('数据采集报告')
        print('=' * 70)
        print(f'采集时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        print(f'总记录数: {len(self.all_jobs)}')
        
        # 统计有完整信息的记录
        complete_records = [j for j in self.all_jobs if j.get('职位名称') and j.get('招聘部门')]
        print(f'完整记录数: {len(complete_records)}')
        
        # 部门统计
        departments = {}
        for job in self.all_jobs:
            dept = job.get('招聘部门', '未指定')
            departments[dept] = departments.get(dept, 0) + 1
        
        if departments:
            print('\n部门分布:')
            for dept, count in sorted(departments.items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f'  {dept}: {count}个职位')
        
        # 显示前5条记录
        print('\n最新5条职位信息:')
        for i, job in enumerate(self.all_jobs[:5], 1):
            print(f'\n{i}. {job.get("职位名称", "未知职位")}')
            print(f'   部门: {job.get("招聘部门", "未指定")}')
            print(f'   人数: {job.get("招聘人数", "未指定")}')
            print(f'   日期: {job.get("发布日期", "未指定")}')
            if job.get('详情链接'):
                print(f'   链接: {job["详情链接"][:60]}...')
        
        print('\n' + '=' * 70)


def main():
    """主函数"""
    scraper = TsinghuaJobScraper()
    scraper.run()


if __name__ == '__main__':
    main()