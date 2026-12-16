# Callmartine API Specification

## 基础信息

- **服务名称**: Callmartine
- **版本**: M6.4 API接口
- **接口基路径**: `http://<host>:<port>/`
- **认证**: 无 (CORS已开放)
- **内容格式**: JSON

## 端点列表

### 1. 健康检查

- **端点**: `GET /health`
- **描述**: 检查API服务是否运行正常
- **返回**:
  ```json
  {
    "status": "ok",
    "service": "callmartine",
    "description": "Google AI Mode 风格搜索问答系统"
  }
  ```

### 1b. 服务状态

- **端点**: `GET /api/status`
- **描述**: 查看服务就绪状态与版本
- **返回**:
  ```json
  {
    "service": "callmartine",
    "ready": true,
    "version": "M6.4 API接口"
  }
  ```

### 2. 搜索接口

- **端点**: `POST /api/search`
- **请求体**:
  ```json
  {
    "query": "搜索问题",
    "deep": false  // 可选, 是否启用Deep模式
  }
  ```
- **成功响应**:
  ```json
  {
    "success": true,
    "answer": "一句话结论",
    "sources": [
      {"id": 1, "title": "来源标题1"},
      {"id": 2, "title": "来源标题2"}
    ],
    "deep": false,
    "query": "搜索问题"
  }
  ```
- **失败响应**:
  ```json
  {
    "success": false,
    "error": "错误信息",
    "answer": ""
  }
  ```

### 3. Deep模式接口

- **端点**: `POST /api/deep`
- **请求体**:
  ```json
  {
    "query": "带有 【deep】 的问题"
  }
  ```
- **成功响应**:
  ```json
  {
    "success": true,
    "answer": "详细答案",
    "sources": [{"id": 1, "title": "来源1"}, {"id": 2, "title": "来源2"}],
    "deep": true,
    "query": "带有 【deep】 的问题",
    "subqueries": [
      {"id": 1, "query": "子查询1"},
      {"id": 2, "query": "子查询2"}
    ],
    "query_split": true
  }
  ```
- **说明**: 自动将查询拆分为4-8个子查询, 并行搜索并聚类

### 4. 站点特定查询接口

- **端点**: `POST /api/spider`
- **请求体**:
  ```json
  {
    "query": "在 Spider 抓取的百度百科里，什么是 可持续发展？"
  }
  ```
- **成功响应**:
  ```json
  {
    "success": true,
    "answer": "百度百科内容摘要",
    "sources": [{"id": 1, "title": "百度百科-可持续发展"}],
    "from_spider": true,
    "target_site": "百度百科",
    "target_question": "可持续发展",
    "query": "在 Spider 抓取的百度百科里，什么是 可持续发展？"
  }
  ```
- **格式说明**: 查询格式为 `在 Spider 抓取的{X}里，什么是 Y?`

## 使用示例

### curl搜索
```bash
curl -X POST http://localhost:8080/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Servo 0.9 新特性"}'
```

### curl Deep模式
```bash
curl -X POST http://localhost:8080/api/deep \
  -H "Content-Type: application/json" \
  -d '{"query": "Servo 0.9 有哪些新特性【deep】"}'
```

### curl 站点特定
```bash
curl -X POST http://localhost:8080/api/spider \
  -H "Content-Type: application/json" \
  -d '{"query": "在 Spider 抓取的百度百科里，什么是 可持续发展？"}'
```

## 错误处理

所有端点遵循统一错误格式:
```json
{
  "success": false,
  "error": "错误描述",
  "answer": ""
}
```

HTTP状态码:
- `200`: 成功
- `400`: 参数错误 (如缺少query、JSON 无效)
- `500`: 服务器内部错误

## 部署说明

### 本地运行
```bash
# 使用Python内置http.server (无需外部依赖)
python3 api_server.py --port 8080 --host 0.0.0.0
```

说明: 服务基于标准库 `http.server`, 不是 ASGI 应用, 不能直接用 uvicorn/gunicorn 启动。

### 生产环境建议
当前实现每个请求都会启动一次 `opencode run` 子进程, 延迟较高。生产使用时建议:
- 在 `_call_opencode` 中复用常驻的 OpenCode server, 而不是每次冷启动
- 前面加一层反向代理 (nginx/caddy) 处理 TLS 与限流
- 如需异步框架, 可按现有端点语义重写为 FastAPI/Flask, 但请保持与本文档一致的请求/响应格式

## 版本历史

- **M6.4-beta**: 初始API设计, 核心端点实现
- **M6.4**: 正式发布, 包含search/deep/spider三个核心端点
