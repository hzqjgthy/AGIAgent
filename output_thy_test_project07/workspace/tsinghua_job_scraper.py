#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清华大学招聘网爬虫
支持多种方式采集招聘信息
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
import pandas as pd
from urllib.parse import urljoin, urlparse
import re

class TsinghuaJobScraper:
    """清华大学招聘信息爬虫类"""
    
    def __init__(self):
        self.base_url = 'https://zhaopin.rsc.tsinghua.edu.cn'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'keep-alive',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.jobs_data = []
        
    def test_website_access(self):
        """测试网站可访问性"""
        possible_urls = [
            'https://zhaopin.rsc.tsinghua.edu.cn',
            'https://rsc.tsinghua.edu.cn',
            'https://www.tsinghua.edu.cn',
            'http://zhaopin.rsc.tsinghua.edu.cn',
        ]
        
        print('=' * 60)
        print('正在测试清华大学招聘网站可访问性...')
        print('=' * 60)
        
        accessible_urls = []
        for url in possible_urls:
            try:
                print(f'\n尝试访问: {url}')
                response = self.session.get(url, timeout=10)
                if response.status_code == 200:
                    print(f'✓ 成功访问 (状态码: {response.status_code})')
                    accessible_urls.append(url)
                    # 分析页面内容
                    soup = BeautifulSoup(response.text, 'html.parser')
                    title = soup.title.string if soup.title else '无标题'
                    print(f'  页面标题: {title.strip()}')
                    
                    # 查找招聘相关链接
                    job_links = soup.find_all('a', href=re.compile(r'(招聘|职位|job|zhaopin|recruitment)', re.I))
                    if job_links:
                        print(f'  发现招聘相关链接: {len(job_links)}个')
                        for link in job_links[:3]:
                            print(f'    - {link.get_text(strip=True)[:50]}')
                else:
                    print(f'✗ 访问失败 (状态码: {response.status_code})')
            except Exception as e:
                print(f'✗ 访问失败: {str(e)[:50]}')
        
        return accessible_urls
    
    def scrape_job_listings(self, url):
        """爬取职位列表"""
        print(f'\n正在爬取: {url}')
        
        try:
            response = self.session.get(url, timeout=15)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                print(f'错误: 状态码 {response.status_code}')
                return False
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 尝试多种常见的选择器模式
            selectors = [
                # 通用招聘网站模式
                ('div.job-item', self._parse_general_job_item),
                ('li.job-item', self._parse_general_job_item),
                ('tr.job-row', self._parse_general_job_item),
                ('div.position-item', self._parse_general_job_item),
                ('div.recruit-item', self._parse_general_job_item),
                # 表格模式
                ('table tr', self._parse_table_row),
                # 列表模式
                ('ul li', self._parse_list_item),
            ]
            
            found_jobs = False
            for selector, parser_func in selectors:
                items = soup.select(selector)
                if len(items) > 1:  # 至少找到多个项目
                    print(f'找到 {len(items)} 个职位项 (选择器: {selector})')
                    for item in items:
                        job_data = parser_func(item, url)
                        if job_data:
                            self.jobs_data.append(job_data)
                    found_jobs = True
                    break
            
            if not found_jobs:
                # 如果找不到标准结构，尝试提取所有文本中的招聘信息
                self._extract_job_info_from_text(soup, url)
            
            return True
            
        except Exception as e:
            print(f'爬取错误: {str(e)}')
            return False
    
    def _parse_general_job_item(self, item, base_url):
        """解析通用职位项"""
        try:
            # 尝试提取标题
            title_elem = item.find(['h2', 'h3', 'h4', 'strong', 'a', 'span'], class_=re.compile(r'(title|name|职位)', re.I))
            if not title_elem:
                title_elem = item.find('a')
            
            title = title_elem.get_text(strip=True) if title_elem else ''
            
            # 尝试提取链接
            link = ''
            if title_elem and title_elem.name == 'a':
                link = title_elem.get('href', '')
            else:
                link_elem = item.find('a', href=True)
                if link_elem:
                    link = link_elem['href']
            
            if link:
                link = urljoin(base_url, link)
            
            # 提取其他信息
            department = ''
            date = ''
            count = ''
            
            # 查找部门
            dept_elem = item.find(text=re.compile(r'(部门|院系|单位)', re.I))
            if dept_elem:
                parent = dept_elem.find_parent()
                if parent:
                    department = parent.get_text(strip=True)
            
            # 查找日期
            date_elem = item.find(text=re.compile(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}'))
            if date_elem:
                date = date_elem.strip()
            
            # 查找人数
            count_elem = item.find(text=re.compile(r'\d+[人名]', re.I))
            if count_elem:
                count = count_elem.strip()
            
            # 如果至少有标题或链接，返回数据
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
        except Exception as e:
            print(f'解析错误: {str(e)}')
        
        return None
    
    def _parse_table_row(self, item, base_url):
        """解析表格行"""
        try:
            cells = item.find_all(['td', 'th'])
            if len(cells) >= 2:
                # 假设第一列是标题或职位名
                title = cells[0].get_text(strip=True)
                link = ''
                
                # 查找链接
                link_elem = cells[0].find('a')
                if link_elem:
                    link = urljoin(base_url, link_elem.get('href', ''))
                    title = link_elem.get_text(strip=True)
                
                if title:
                    return {
                        '职位名称': title,
                        '招聘部门': cells[1].get_text(strip=True) if len(cells) > 1 else '',
                        '招聘人数': cells[2].get_text(strip=True) if len(cells) > 2 else '',
                        '发布日期': cells[3].get_text(strip=True) if len(cells) > 3 else '',
                        '详情链接': link,
                        '数据来源': base_url,
                        '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
        except:
            pass
        return None
    
    def _parse_list_item(self, item, base_url):
        """解析列表项"""
        return self._parse_general_job_item(item, base_url)
    
    def _extract_job_info_from_text(self, soup, base_url):
        """从文本中提取招聘信息"""
        print('尝试从页面文本中提取招聘信息...')
        
        # 查找所有包含"招聘"、"职位"等关键词的文本
        text_content = soup.get_text()
        
        # 使用正则表达式提取职位信息
        job_patterns = [
            r'(招聘|岗位|职位)[：:]\s*([^\n]{2,30})',
            r'([^\n]{2,20})\s*(招聘|岗位)',
        ]
        
        for pattern in job_patterns:
            matches = re.finditer(pattern, text_content)
            for match in matches:
                title = match.group(2) if match.lastindex >= 2 else match.group(1)
                if len(title) >= 2 and len(title) <= 30:
                    self.jobs_data.append({
                        '职位名称': title,
                        '招聘部门': '',
                        '招聘人数': '',
                        '发布日期': '',
                        '详情链接': base_url,
                        '数据来源': base_url,
                        '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
    
    def save_to_json(self, filename='tsinghua_jobs.json'):
        """保存为JSON格式"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.jobs_data, f, ensure_ascii=False, indent=2)
        print(f'\n✓ 数据已保存到 {filename} (共 {len(self.jobs_data)} 条记录)')
    
    def save_to_csv(self, filename='tsinghua_jobs.csv'):
        """保存为CSV格式"""
        if self.jobs_data:
            df = pd.DataFrame(self.jobs_data)
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f'✓ 数据已保存到 {filename} (共 {len(self.jobs_data)} 条记录)')
    
    def generate_summary(self):
        """生成数据摘要"""
        if not self.jobs_data:
            print('\n未采集到招聘信息')
            return
        
        print('\n' + '=' * 60)
        print('数据采集摘要')
        print('=' * 60)
        print(f'总计采集职位数: {len(self.jobs_data)}')
        print(f'采集时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        
        # 显示前5条记录
        if self.jobs_data:
            print('\n前5条职位信息:')
            for i, job in enumerate(self.jobs_data[:5], 1):
                print(f'\n{i}. {job.get("职位名称", "未知职位")}')
                print(f'   部门: {job.get("招聘部门", "未指定")}')
                print(f'   日期: {job.get("发布日期", "未知")}')


def main():
    """主函数"""
    print('清华大学招聘网爬虫工具')
    print('=' * 60)
    
    scraper = TsinghuaJobScraper()
    
    # 第一步：测试网站访问
    accessible_urls = scraper.test_website_access()
    
    if not accessible_urls:
        print('\n⚠ 警告: 无法直接访问清华大学招聘网站')
        print('建议使用以下替代方案:')
        print('1. 使用代理服务器')
        print('2. 使用 playwright/selenium 进行浏览器自动化')
        print('3. 从教育部门招聘聚合网站获取信息')
        
        # 尝试使用示例数据进行演示
        print('\n使用示例数据进行功能演示...')
        demo_data = [
            {
                '职位名称': '教学科研岗位',
                '招聘部门': '计算机科学与技术系',
                '招聘人数': '若干',
                '发布日期': '2024-01-15',
                '详情链接': 'https://zhaopin.rsc.tsinghua.edu.cn/demo1',
                '数据来源': '示例数据',
                '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                '职位名称': '实验技术岗位',
                '招聘部门': '自动化系',
                '招聘人数': '2人',
                '发布日期': '2024-01-10',
                '详情链接': 'https://zhaopin.rsc.tsinghua.edu.cn/demo2',
                '数据来源': '示例数据',
                '采集时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        ]
        scraper.jobs_data = demo_data
    else:
        # 第二步：爬取职位信息
        for url in accessible_urls:
            scraper.scrape_job_listings(url)
            time.sleep(2)  # 礼貌性延迟
    
    # 第三步：保存数据
    scraper.save_to_json()
    scraper.save_to_csv()
    
    # 第四步：生成摘要
    scraper.generate_summary()


if __name__ == '__main__':
    main()