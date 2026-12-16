# M7.4 智能体集成规范

### 1. 集成目标

让 Callmartine 系统可被其他 AI 代理系统调用和集成，提供:

- **搜索集成**: 通过 API 调用 Callmartine 的检索能力
- **结果获取**: 获取结构化的搜索结果
- **多模态输出**: 获取 Markdown 表格、编号引用等格式
- **离线模式**: 在离线环境下的关键词匹配能力

### 2. API 端点 (兼容 M6.4 设计)

| 端点 | 方法 | 参数 | 返回 | 说明 |
| --- | --- | --- | --- | --- |
| `/health` | GET | 无 | `{status, service, description}` | 健康检查 |
| `/api/status` | GET | 无 | `{service, ready, version}` | 服务就绪状态 |
| `/api/search` | POST | `query` (string), `deep` (optional bool) | `{success, answer, sources, deep, query}` | 普通搜索 |
| `/api/deep` | POST | `query` (string) | 同上 + `subqueries`, `query_split` | Deep 模式 (含查询拆分) |
| `/api/spider` | POST | `query` (string, format: "在 Spider 抓取的{X}里，什么是 Y?") | 同上 + `from_spider`, `target_site`, `target_question` | 站点特定查询 |

### 3. 请求/响应格式

#### 请求示例 (JSON)

```json
{
  "query": "可持续发展的定义",
  "deep": true
}
```

`deep` 仅 `/api/search` 支持; `/api/deep` 与 `/api/spider` 默认走 Deep 流程。其他字段 (如 `mode`、`preferences`) 当前版本会被忽略。

#### 响应示例 (JSON)

当前实现实际返回的字段 (`sources` 为从答案中解析出的来源):

```json
{
  "success": true,
  "answer": "结论先行的答案文本, 含 [1] 编号引用 ...",
  "sources": [
    {"id": 1, "title": "可持续发展 - 百度百科"}
  ],
  "deep": true,
  "query": "可持续发展的定义",
  "subqueries": [
    {"id": 1, "query": "可持续发展 定义"},
    {"id": 2, "query": "可持续发展 来源"}
  ],
  "query_split": true
}
```

以下字段为规划中的扩展 (当前版本未返回, 客户端应做可选处理): `citations`(结构化引用映射)、`confidence`(置信度评分)、`offline`(离线标记)、`style`、`suggestions`(追问建议)。

### 4. 认证机制 (可选)

目前设计为无认证 (CORS 开放), 便于系统集成:

- **匿名访问**: 无需 API Key, 直接通过 URL 调用
- **CORS 支持**: 所有端点支持跨域请求
- **速率限制**: 建议在生产环境中自行添加速率限制

如需认证, 可在客户端添加:

```http
Authorization: Bearer <api_key>
```

### 5. 客户端集成示例 (Python)

#### 基本搜索集成

```python
import requests
import json

def callmartine_search(query, mode="normal"):
    """调用 Callmartine 搜索接口"""
    url = "http://localhost:8080/api/search"
    payload = {
        "query": query,
        "mode": mode
    }
    
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                return data
            else:
                return {"error": data.get("error", "未知错误")}
        else:
            return {"error": f"HTTP {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}

# 使用示例
if __name__ == "__main__":
    result = callmartine_search("可持续发展 ESG")
    if result.get("success"):
        print(f"标题: {result['results'][0]['title']}")
        print(f"来源: {result['results'][0]['source']}")
        print(f"内容: {result['results'][0]['content'][:200]}...")
        print(f"引用: {result['citations']}")
        print(f"建议: {result['suggestions']}")
    else:
        print(f"错误: {result.get('error')}")
```

#### 批量处理示例

```python
def batch_search_queries(queries, mode="normal"):
    """批量搜索查询"""
    results = []
    for query in queries:
        result = callmartine_search(query, mode)
        if result.get("success"):
            results.append({
                "query": query,
                "title": result["results"][0]["title"] if result["results"] else None,
                "confidence": result["confidence"],
                "citations": result["citations"]
            })
        else:
            results.append({
                "query": query,
                "error": result.get("error")
            })
    return results

# 使用示例
if __name__ == "__main__":
    queries = [
        "可持续发展定义",
        "ESG投资策略", 
        "碳中和实施路径"
    ]
    batch_results = batch_search_queries(queries)
    for r in batch_results:
        print(f"查询: {r['query']}")
        if "error" not in r:
            print(f"  结果: {r['title']} (置信度: {r['confidence']}%)")
        else:
            print(f"  错误: {r['error']}")
        print()
```

### 6. 响应格式说明

#### 结果字段

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `title` | string | 结果标题 |
| `source` | string | 数据来源 |
| `url` | string | 原文链接 |
| `content` | string | 内容摘要 |
| `timestamp` | string | 获取时间戳 |
| `confidence` | number (0-100) | 置信度评分 |

#### 引用格式

- 使用 `[n]` 编号引用格式
- citations 字段提供编号列表
- 支持 Google AI Mode 风格的结论先行、分点展开

#### 样式标记

- `**概念**`: 概念加粗标记
- `[1]`, `[2]`: 来源编号引用
- 结论先行、分点展开的文本结构

### 7. 多模态输出集成

通过 `output_format` 参数控制输出格式:

```json
{
  "output_format": "markdown",  // 默认, Markdown 格式
  "output_format": "citation",  // 仅包含引用
  "output_format": "table",     // Markdown 表格格式
  "output_format": "plain"      // 纯文本格式
}
```

### 8. 离线模式支持

客户端可以通过检查 `offline` 字段判断:

```json
{
  "offline": true,
  "results": [...],
  "confidence": 75,
  "note": "数据来源于缓存, 可能已过期"
}
```

### 9. 错误处理

| 错误码 | 说明 | 处理建议 |
| --- | --- | --- |
| `200` | 成功 | 正常处理响应 |
| `400` | 参数错误 | 检查 query 参数格式 |
| `429` | 速率限制 | 稍后重试, 遵守速率限制 |
| `500` | 服务器错误 | 稍后重试, 查看日志 |
| `503` | 服务不可用 | 检查服务状态, 稍后重试 |

### 10. 兼容性声明

- **最低兼容版本**: Python 3.8+
- **依赖库**: `requests` (用于 HTTP 客户端)
- **支持的模式**: normal, deep, spider
- **输出格式**: markdown, plain, citation, table
- **部署方式**: 本地 HTTP 服务或 Docker 容器

### 11. 部署说明

#### 部署说明

当前 API 服务是标准库 `http.server` 实现, 无第三方依赖:

```bash
# 直接运行 (默认 0.0.0.0:8080)
python3 api_server.py

# 指定端口
python3 api_server.py --port 8080 --host 0.0.0.0
```

注意: `api_server.py` 不是 ASGI 应用, 不能用 `uvicorn api_server:app` 启动。如需容器化, 基于 `python:3.12-slim` 并 `CMD ["python", "api_server.py", "--port", "8080"]` 即可。

### 12. 示例: 完整集成流程

```python
#!/usr/bin/env python3
"""完整的 Callmartine 集成示例"""

import requests

def integrated_search(query, mode="deep", output="markdown"):
    """
    完整集成的搜索函数
    
    参数:
        query: 搜索查询
        mode: 搜索模式 (normal/deep/spider)
        output: 输出格式 (markdown/plain/table/citation)
    
    返回:
        包含搜索结果的字典
    """
    # 1. 调用搜索 API
    url = "http://localhost:8080/api/{}".format(mode)
    payload = {
        "query": query,
        "output_format": output
    }
    
    response = requests.post(url, json=payload)
    
    if response.status_code != 200:
        return {"error": f"HTTP {response.status_code}"}
    
    data = response.json()
    
    if not data.get("success"):
        return {"error": data.get("error", "搜索失败")}
    
    # 2. 格式化输出
    formatted = {
        "query": query,
        "mode": mode,
        "confidence": data["confidence"],
        "offline": data.get("offline", False),
    }
    
    # 3. 添加结论先行摘要
    if data["results"]:
        first_result = data["results"][0]
        formatted["title"] = first_result["title"]
        formatted["source"] = first_result["source"]
        formatted["content"] = first_result["content"]
        formatted["url"] = first_result["url"]
        
        # 4. 添加引用
        formatted["citations"] = data.get("citations", [])
        
        # 5. 添加追问方向
        formatted["suggestions"] = data.get("suggestions", [])
    
    return formatted

# 使用示例
if __name__ == "__main__":
    result = integrated_search("可持续发展 ESG 深度分析", mode="deep")
    if "error" not in result:
        print("=" * 60)
        print(f"查询: {result['query']}")
        print(f"模式: {result['mode']}")
        print(f"置信度: {result['confidence']}%")
        print(f"离线: {result['offline']}")
        print("=" * 60)
        print(f"标题: {result['title']}")
        print(f"来源: {result['source']}")
        print(f"URL: {result['url']}")
        print()
        print("内容摘要:")
        print(result['content'])
        print()
        print("编号引用:")
        for citation in result['citations']:
            print(f"  {citation}")
        print()
        print("追问方向:")
        for suggestion in result['suggestions']:
            print(f"  - {suggestion}")
        print("=" * 60)
    else:
        print(f"错误: {result['error']}")
