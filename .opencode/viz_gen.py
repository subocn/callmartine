#!/usr/bin/env python3
"""
Callmartine 多模态可视化模块

提供关键词/概念的文本可视化功能:
- 字符词云: 使用字符密度表示权重
- 概念标记: 在文本中标记重要概念
- 简易关系图: 基于连接的文本表示
"""

import os
import random
import re

# ============================================================
# 1. 关键词词云生成
# ============================================================

def generate_text_cloud(keywords_with_weights, width=40, height=10):
    """
    生成基于字符密度的文本词云
    
    参数:
        keywords_with_weights: 关键词权重列表, 格式 [(keyword, weight), ...]
        width: 词云宽度(字符数)
        height: 词云高度(行数)
    
    返回: 词云字符串
    """
    if not keywords_with_weights:
        return "无关键词数据"
    
    # 按权重排序
    sorted_kw = sorted(keywords_with_weights, key=lambda x: x[1], reverse=True)
    
    # 计算权重范围
    max_weight = max(w for _, w in sorted_kw)
    min_weight = min(w for _, w in sorted_kw)
    
    # 生成网格
    grid = [[" " for _ in range(width)] for _ in range(height)]
    
    for idx, (keyword, weight) in enumerate(sorted_kw):
        # 确定字符大小
        if max_weight == min_weight:
            char_size = 2
        else:
            char_size = 2 + int((weight - min_weight) / (max_weight - min_weight + 0.001) * 3)
        
        # 简单放置: 每个关键词占据网格中的一个位置
        x = idx % width
        y = idx // width
        
        # 确保不越界
        x = min(x, width - char_size)
        y = min(y, height - 1)
        
        # 放置关键词的首字母
        for i in range(char_size):
            for j in range(char_size):
                if 0 <= y + j < height and 0 <= x + i < width:
                    grid[y + j][x + i] = keyword[0] if keyword else "#"
    
    # 构建输出
    cloud = ""
    for row in grid:
        cloud += "".join(row) + "\n"
    
    # 添加 legend
    cloud += "\n---\n权重表示: 高中低\n"
    for keyword, weight in sorted_kw[:5]:
        size_marker = "高" if weight >= max_weight * 0.8 else "中" if weight >= max_weight * 0.5 else "低"
        cloud += f"  {keyword}: {size_marker}\n"
    
    return cloud


# ============================================================
# 2. 概念标记
# ============================================================

def mark_concepts_in_text(text, concepts):
    """
    在文本中标记重要概念
    
    参数:
        text: 原始文本
        concepts: 概念关键词列表
    
    返回: 标记后的文本
    """
    if not concepts or not text:
        return text
    
    result = text
    # 按长度排序, 先替换长词 (避免子串匹配问题)
    sorted_concepts = sorted(concepts, key=len, reverse=True)
    
    for concept in sorted_concepts:
        if concept and concept in result:
            # 使用 ** 加粗标记 (兼容 Markdown)
            result = result.replace(concept, f"**{concept}**")
    
    return result


# ============================================================
# 3. 概念关系简图
# ============================================================

def generate_concept_relationship(keywords, relationships=None):
    """
    生成简易概念关系图
    
    参数:
        keywords: 关键词列表
        relationships: 关系元组列表, 格式 [(keyword1, keyword2, "关系描述"), ...]
    
    返回: 关系图文本
    """
    if not keywords:
        return "无关键词数据"
    
    # 限制关键词数量 (过多会导致图形混乱)
    keywords = keywords[:10]
    
    # 生成节点位置 (简化版: 行号决定)
    node_positions = {}
    for i, kw in enumerate(keywords):
        node_positions[kw] = f"({i * 3 + 1}, {i + 1})"
    
    # 生成关系线
    lines = []
    if relationships:
        for kw1, kw2, rel in relationships[:5]:  # 最多5条关系
            if kw1 in node_positions and kw2 in node_positions:
                lines.append(f"  {node_positions[kw1]} --{rel}-- {node_positions[kw2]}")
    
    # 生成输出
    output = "概念关系简图\n"
    output += "=" * 20 + "\n"
    output += "\n".join(keywords) + "\n\n"
    if relationships:
        output += "关系连接:\n"
        output += "\n".join(lines) + "\n"
    else:
        output += "(无已知关系, 仅列出关键词)\n"
    
    # 添加节点位置信息
    output += "\n节点位置:\n"
    for kw, pos in node_positions.items():
        output += f"  {kw}: {pos}\n"
    
    return output


# ============================================================
# 4. 使用示例
# ============================================================

def demo():
    """演示可视化功能"""
    print("=" * 60)
    print("M7.2 多模态可视化演示")
    print("=" * 60)
    
    # 1. 关键词词云
    print("\n1. 关键词词云:")
    kw_weights = [
        ("可持续发展", 0.95),
        ("碳中和", 0.87),
        ("ESG", 0.82),
        ("绿色金融", 0.71),
        ("气候变化", 0.65),
        ("再生能源", 0.55),
    ]
    cloud = generate_text_cloud(kw_weights, width=30, height=8)
    print(cloud[:250])  # 仅显示前250字符
    
    # 2. 概念标记
    print("\n2. 概念标记:")
    text = "可持续发展是指既满足当代人需求又不损害后代人需求的能力的发展方式。"
    concepts = ["可持续发展", "碳中和", "ESG"]
    marked = mark_concepts_in_text(text, concepts)
    print(marked)
    
    # 3. 概念关系图
    print("\n3. 概念关系简图:")
    relationships = [
        ("可持续发展", "碳中和", "包含关联"),
        ("ESG", "可持续发展", "测绘关联"),
        ("绿色金融", "碳中和", "促进关联"),
    ]
    rel_diag = generate_concept_relationship(["可持续发展", "碳中和", "ESG", "绿色金融"], relationships)
    print(rel_diag)
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    demo()
