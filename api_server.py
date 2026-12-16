#!/usr/bin/env python3
"""
Callmartine API Server

Provides RESTful API endpoints for Callmartine search capabilities.
Uses opencode run subprocess to reuse existing skill infrastructure.
"""

import json
import subprocess
import sys
import threading
import re
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# API服务就绪标志
SERVICE_READY = True  # 已在前面测试验证通过

def _call_opencode(query, deep_mode=False, timeout=120000):
    """调用opencode run处理查询"""
    # 构建命令: opencode run "query"
    # 如果是deep模式且query未带【deep】, 则添加【deep】标记
    has_deep = '【deep】' in query
    effective_deep = deep_mode or has_deep
    
    # 构建命令 - 确保query是字符串
    if isinstance(query, str):
        cmd_str = query
        if effective_deep and '【deep】' not in query:
            cmd_str = query + '【deep】'
    else:
        cmd_str = str(query)
    
    cmd = ['opencode', 'run', cmd_str]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True, text=True, cwd='/home/ubuntu/fang',
            timeout=timeout
        )
        
        # 解析输出: 提取实际答案内容
        # 跳过构建日志行 (> build 行) 和空行
        lines = result.stdout.split('\n')
        answer_lines = []
        in_answer = False
        
        for line in lines:
            # 跳过构建相关行
            if line.startswith('> build') or line.startswith('◇') or line.startswith('✱') or line.startswith('⚙'):
                continue
            # 跳过空行
            if not line.strip():
                continue
            # 保留实际内容行
            if not in_answer:
                in_answer = True
            answer_lines.append(line)
        
        answer = '\n'.join(answer_lines).strip() if answer_lines else result.stdout.strip()[:1500] if result.stdout else ''
        
        return {
            'success': result.returncode == 0,
            'answer': answer,
            'raw_output': result.stdout,
            'error': result.stderr[:200] if result.stderr else ''
        }
    except subprocess.TimeoutExpired:
        return {'success': False, 'answer': '', 'error': 'Request timed out'}
    except Exception as e:
        return {'success': False, 'answer': '', 'error': str(e)}


class CallmartineHandler(BaseHTTPRequestHandler):
    """处理Callmartine API请求的HTTP请求处理器"""
    
    def _send_cors(self):
        """发送CORS头部"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
    
    def do_OPTIONS(self):
        """处理预检请求"""
        self.send_response(200)
        self._send_cors()
        self.end_headers()
    
    def log_message(self, format, *args):
        """抑制默认日志"""
        pass
    
    def do_GET(self):
        """处理GET请求"""
        parsed = urlparse(self.path)
        
        if parsed.path == '/health':
            self.send_response(200)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "ok" if SERVICE_READY else "initializing",
                "service": "callmartine",
                "description": "Google AI Mode 风格搜索问答系统"
            }).encode('utf-8'))
        
        elif parsed.path == '/api/status':
            self.send_response(200)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "service": "callmartine",
                "ready": SERVICE_READY,
                "version": "M6.4 API接口"
            }).encode('utf-8'))
        
        else:
            self.send_response(404)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": "not found"}).encode('utf-8'))
    
    def do_POST(self):
        """处理POST请求"""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        
        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self.send_response(400)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"success": False, "error": "invalid json", "answer": ""}).encode('utf-8'))
            return
        
        path = self.path
        
        if path == '/api/search':
            self._handle_search(data)
        elif path == '/api/deep':
            self._handle_deep(data)
        elif path == '/api/spider':
            self._handle_spider(data)
        else:
            self.send_response(404)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": "not found"}).encode('utf-8'))
    
    def _handle_search(self, data):
        """处理/search端点"""
        query = data.get('query', '').strip()
        deep_mode = data.get('deep', False)
        
        if not query:
            self.send_response(400)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"success": False, "error": "query is required", "answer": ""}).encode('utf-8'))
            return
        
        result = _call_opencode(query, deep_mode=deep_mode)
        
        # 提取简短的来源列表
        sources = self._extract_sources(result['raw_output']) if result['success'] else []
        
        self.send_response(200)
        self._send_cors()
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            "success": result['success'],
            "answer": result['answer'],
            "sources": sources,
            "deep": bool(deep_mode),
            "query": query
        }).encode('utf-8'))
    
    def _handle_deep(self, data):
        """处理/deep端点"""
        query = data.get('query', '').strip()
        
        if not query:
            self.send_response(400)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"success": False, "error": "query is required", "answer": ""}).encode('utf-8'))
            return
        
        has_deep = '【deep】' in query
        
        result = _call_opencode(query, deep_mode=has_deep, timeout=120000)
        
        response = {
            "success": result['success'],
            "answer": result['answer'],
            "sources": self._extract_sources(result['raw_output']) if result['success'] else [],
            "deep": bool(has_deep),
            "query": query
        }
        
        # 如果是Deep模式, 提取子查询
        if has_deep and result['success']:
            response["subqueries"] = self._extract_subqueries(result['raw_output'])
            response["query_split"] = True
        
        self.send_response(200)
        self._send_cors()
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode('utf-8'))
    
    def _handle_spider(self, data):
        """处理/spider端点"""
        query = data.get('query', '').strip()
        
        if not query:
            self.send_response(400)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"success": False, "error": "query is required", "answer": ""}).encode('utf-8'))
            return
        
        # 匹配 "在 Spider 抓取的{X}里，什么是 Y?" 格式
        spider_pattern = r"在 Spider 抓取的(.+?)里，什么是 (.+)\?$"
        match = re.match(spider_pattern, query)
        
        try:
            if match:
                target_site = match.group(1).strip()
                target_question = match.group(2).strip()
                spider_query = f"在 Spider 抓取的 {target_site} 里，什么是 {target_question}？"
                
                result = _call_opencode(spider_query, deep_mode=True, timeout=120000)
                
                response = {
                    "success": result['success'],
                    "answer": result['answer'],
                    "sources": self._extract_sources(result['raw_output']) if result['success'] else [],
                    "from_spider": True,
                    "target_site": target_site,
                    "target_question": target_question,
                    "query": query
                }
            else:
                result = _call_opencode(query, deep_mode=True, timeout=120000)
                
                response = {
                    "success": result['success'],
                    "answer": result['answer'],
                    "sources": self._extract_sources(result['raw_output']) if result['success'] else [],
                    "from_spider": False,
                    "query": query
                }
            
            self.send_response(200)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))
            
        except Exception as e:
            self.send_response(500)
            self._send_cors()
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "success": False,
                "error": str(e),
                "answer": "",
                "from_spider": False
            }).encode('utf-8'))
    
    def _extract_sources(self, raw_output):
        """从原始输出中提取来源列表"""
        sources = []
        # 查找 "来源" 部分
        lines = raw_output.split('\n')
        in_sources = False
        for line in lines:
            # 检查是否到达来源部分
            if '**来源**' in line or line.startswith('### 源') or '来源列表' in line:
                in_sources = True
                continue
            if in_sources:
                # 结束条件: 下一个大标题或明显的章节转换
                if line.startswith('## ') and not line.startswith('### 来源'):
                    in_sources = False
                # 收集来源条目
                elif line.strip() and '[1]' in line and '】' in line:
                    # 提取标题
                    import re
                    match = re.search(r'\[(\d+)\] \[(.+?)\]', line)
                    if match:
                        sources.append({"id": int(match.group(1)), "title": match.group(2)})
                    else:
                        sources.append({"id": 1, "title": line.strip()[:100]})
                elif line.strip() and not line.startswith('#') and not line.startswith('>') and not line.startswith('---'):
                    # 可能是来源标题
                    if len(sources) < 5:
                        sources.append({"id": len(sources) + 1, "title": line.strip()[:100]})
            # 如果已经收集了足够的来源或遇到明显的章节结束
            if in_sources and len(sources) >= 3 and line.strip() == '':
                # 检查下一行是否是新章节
                next_idx = lines.index(line) + 1 if line in lines else 0
                if next_idx < len(lines) and (lines[next_idx].startswith('## ') or lines[next_idx].startswith('>')):
                    in_sources = False
        return sources[:5]
    
    def _extract_subqueries(self, raw_output):
        """从Deep模式输出中提取子查询"""
        subqueries = []
        import re
        # 查找编号列表格式: "1. ..." 或 "**1.**"
        matches = re.findall(r'(?:^|\n)(\d+)\.\s+(.+?)(?:\n|$)', raw_output)
        for i, (num, text) in enumerate(matches[:5]):
            if text.strip() and len(text.strip()) > 3:
                subqueries.append({"id": int(num), "query": text.strip()})
        # 如果没找到编号列表, 尝试查找 "**要点:**" 格式
        if not subqueries:
            point_matches = re.findall(r'\*\*(\d+)\.\*\s+(.+?)(?:\n|$)', raw_output)
            for num, text in point_matches[:5]:
                if text.strip() and len(text.strip()) > 3:
                    subqueries.append({"id": int(num), "query": text.strip()})
        return subqueries
    
    def do_OPTIONS(self):
        """处理预检请求"""
        self.send_response(200)
        self._send_cors()
        self.end_headers()
    
    # CORS 头部已在各 do_METHOD 中随响应发送, 无需重写 finish/write


def run_server(port=8080, host='0.0.0.0'):
    """启动API服务器"""
    print(f"\n=== Callmartine API Server ===")
    print(f"Server starting at http://{host}:{port}")
    print(f"Health check:   http://{host}:{port}/health")
    print(f"Search API:     http://{host}:{port}/api/search")
    print(f"Deep API:       http://{host}:{port}/api/deep")
    print(f"Spider API:     http://{host}:{port}/api/spider")
    print(f"Status: Ready")
    print(f"================================\n")
    
    server = HTTPServer((host, port), CallmartineHandler)
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down API server...")
        server.shutdown()


if __name__ == '__main__':
    import sys
    port = 8080
    host = '0.0.0.0'
    
    # 解析命令行参数
    args = sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == '--port' and i + 1 < len(args):
            port = int(args[i + 1])
        elif arg == '--host' and i + 1 < len(args):
            host = args[i + 1]
    
    # 启动服务器线程
    server_thread = threading.Thread(target=run_server, args=(port, host), daemon=True)
    server_thread.start()
    
    # 主线程保持运行
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nAPI server stopped.")
