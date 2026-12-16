#!/usr/bin/env python3
"""
Callmartine 数据导出模块

提供将检索结果导出为 CSV 和 JSON 格式的功能,
便于用户在 Excel 中查看, 或在程序中处理数据.

使用示例:
    from export_gen import export_csv, export_json
    export_csv(results, "results.csv")
    export_json(results, "results.json")
"""

import csv
import json
import os
import time
from datetime import datetime


# ============================================================
# 1. CSV 导出
# ============================================================

def export_csv(results, filename, headers=None):
    """
    将检索结果导出为 CSV 文件
    
    参数:
        results: 结果列表, 每项为字典, 包含以下键:
            - 'title': 标题
            - 'source': 来源
            - 'url': URL
            - 'content': 内容摘要
            - 'timestamp': 时间戳
        filename: 输出文件名 (如 'results.csv')
        headers: 自定义表头, 格式为 ['标题', '来源', ...]
                 如果为 None, 使用默认字段名
    
    返回: 导出的文件路径
    """
    if not results:
        print("⚠️  无数据可导出")
        return None
    
    # 默认字段名
    default_headers = ['标题', '来源', 'URL', '内容摘要', '获取时间']
    
    # 使用自定义 headers 或默认
    export_headers = headers if headers else default_headers
    
    # 确保字段与结果匹配
    # 提取每条结果的字段值
    rows = []
    for result in results:
        row = []
        for header in export_headers:
            # 映射默认字段名
            field = header.lower().strip()
            if field == '标题' or field == 'title':
                row.append(result.get('title', ''))
            elif field == '来源' or field == 'source':
                row.append(result.get('source', ''))
            elif field == 'url' or field == 'url':
                row.append(result.get('url', ''))
            elif field == '内容摘要' or field == 'content':
                row.append(result.get('content', ''))
            elif field == '获取时间' or field == 'timestamp':
                row.append(result.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            else:
                row.append('')
        rows.append(row)
    
    # 写入 CSV 文件
    # 确保目录存在
    os.makedirs(os.path.dirname(filename) or '.', exist_ok=True)
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(export_headers)  # 写入表头
            writer.writerows(rows)  # 写入数据
        print(f"✅  CSV文件已导出: {filename}")
        return filename
    except Exception as e:
        print(f"❌  CSV导出失败: {e}")
        return None


# ============================================================
# 2. JSON 导出
# ============================================================

def export_json(results, filename, indent=2):
    """
    将检索结果导出为 JSON 文件
    
    参数:
        results: 结果列表
        filename: 输出文件名 (如 'results.json')
        indent: JSON 缩进层数, 默认为 2
    
    返回: 导出的文件路径
    """
    if not results:
        print("⚠️  无数据可导出")
        return None
    
    # 添加导出元数据
    export_data = {
        'export_info': {
            'export_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_results': len(results),
            'source': 'callmartine'
        },
        'results': results
    }
    
    # 确保目录存在
    os.makedirs(os.path.dirname(filename) or '.', exist_ok=True)
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=indent)
        print(f"✅  JSON文件已导出: {filename}")
        return filename
    except Exception as e:
        print(f"❌  JSON导出失败: {e}")
        return None


# ============================================================
# 3. 智能导出 (一键生成)
# ============================================================

def smart_export(results, export_format='csv', filename=None):
    """
    一键智能导出
    
    参数:
        results: 结果列表
        export_format: 导出格式, 'csv' 或 'json'
        filename: 自定义文件名 (如果为 None, 自动生成)
    
    返回: 导出的文件路径
    """
    if not filename:
        # 自动生成文件名: callmartine_YYYYMMDD_格式
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'callmartine_export_{timestamp}.{export_format}'
    
    if export_format.lower() == 'csv':
        return export_csv(results, filename)
    elif export_format.lower() == 'json':
        return export_json(results, filename)
    else:
        print(f"❌  不支持的格式: {export_format}")
        print("   支持的格式: csv, json")
        return None


# ============================================================
# 4. 使用示例
# ============================================================

def demo():
    """演示导出功能"""
    print("=" * 60)
    print("M7.3 数据导出演示")
    print("=" * 60)
    
    # 模拟检索结果
    results = [
        {
            'title': '可持续发展的定义',
            'source': '百度百科',
            'url': 'https://example.com/sustainable-development',
            'content': '可持续发展是指既满足当代人需求又不损害后代人需求的能力的发展方式。',
            'timestamp': '2024-01-15 10:30:00'
        },
        {
            'title': 'ESG投资策略',
            'source': 'Financial Times',
            'url': 'https://ft.com/esg-strategies',
            'content': 'ESG因素在现代投资组合中的应用日益广泛。',
            'timestamp': '2024-01-15 11:00:00'
        }
    ]
    
    # 1. CSV 导出
    print("\n1. CSV 导出:")
    csv_file = smart_export(results, 'csv')
    if csv_file:
        print(f"   文件路径: {csv_file}")
    
    # 2. JSON 导出
    print("\n2. JSON 导出:")
    json_file = smart_export(results, 'json')
    if json_file:
        print(f"   文件路径: {json_file}")
    
    # 3. 自动导出 (一键生成)
    print("\n3. 自动导出 (一键生成):")
    auto_file = smart_export(results, 'csv')  # 默认CSV
    if auto_file:
        print(f"   自动生成文件: {auto_file}")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    demo()
