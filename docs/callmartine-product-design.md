# Callmartine 产品设计

把已经做好的 `/callmartine` skill 从"一个命令"变成"一个产品"的整体设计。

## 1. 产品定义

**一句话**:开源的、可自托管的 AI 搜索答案引擎 - 用 Google AI Mode 的方式呈现答案(结论先行、分点、带来源、给追问方向),底层跑轻量开源抓取栈(Obscura / Lightpanda / Spider / Servo),不背 Chrome 的包袱。

- **目标用户**
  - 开发者:在 OpenCode / 其他 agent 里要"有来源的快速答案"
  - 团队:想自托管搜索助手、数据不出内网
  - Agent 构建者:需要一个可复用的检索层(MCP / API)
- **核心价值**:有引用、够快、可自托管、agent 原生。
- **非目标**:不做通用聊天,不先自建全网索引(先复用现有搜索 API + 实时抓取)。

## 2. 产品形态(三条腿)

| 形态 | 入口 | 阶段 |
| --- | --- | --- |
| A. Skill / 命令 | `/callmartine`(OpenCode) | M0,已实现 |
| B. 独立客户端 | Web 搜索框 / TUI | M2 |
| C. API | HTTP API (`api_server.py`) | M2–M3,已实现 |

三者共用同一套检索与综合逻辑,只是入口不同。

## 3. 用户体验

主流程:

1. 用户提问(或粘贴 URL 要求"基于这个页面回答")
2. 检索阶段:界面显示"正在查看 3 个来源…"(透明,不假装秒回)
3. 流式输出:结论段先出,来源链接就地插入
4. 答案下方:来源卡片列表 + 2–3 个追问 chip
5. 用户点追问 → 沿用上文继续检索

关键交互:

- **引用可点**:hover 显示来源标题与域名,点击打开原页
- **来源侧栏**:本次回答用到的所有页面,可判断可信度
- **两种模式**:Quick(1 次检索)/ Deep(多轮检索、更多来源)
- **新鲜度标签**:来源的发布时间(能解析时)

## 4. 系统架构

```
Client (Web / TUI / API / MCP)
        │
        ▼
Orchestrator (OpenCode server, per-workspace)
        ├── Query planner       改写问题、决定是否需要检索
        ├── Search tool         内置 websearch 或 obscura web_search
        ├── Fetch & render      Obscura(首选)→ Lightpanda(备选)
        ├── Crawl               Spider(站点批量抓取 / 发现链接)
        ├── Extract & rank      Markdown 提取、去模板、按相关度排序
        ├── Synthesis (LLM)     生成 AI Mode 风格的答案
        └── Citation checker    只允许引用实际抓到的页面
```

组件职责:

| 组件 | 职责 | 用什么 |
| --- | --- | --- |
| 客户端 | 对话框、流式渲染、来源展示 | TUI / Web |
| Orchestrator | 会话、权限、工具调度 | OpenCode server |
| 搜索 | 把问题变成候选 URL | 内置 websearch / Obscura `web_search`(Keenable) |
| 抓取渲染 | 打开页面、执行 JS、转 Markdown | Obscura;高并发时 Lightpanda |
| 批量爬取 | 站点级发现、sitemap、批量页面 | Spider |
| 综合 | 组织答案、控制语气与格式 | 任一 LLM(经 OpenCode 模型层) |
| 引用校验 | 防止编造来源 | 检索结果白名单 |

## 5. 检索栈选型

| 工具 | 角色 | 什么时候用 | 备注 |
| --- | --- | --- | --- |
| Obscura | 主抓取引擎 + MCP | 默认路径 | Apache-2.0;自带 Markdown 提取 |
| Lightpanda | 备选渲染引擎 | 并发量大、内存紧张时 | Zig,CDP 兼容 |
| Spider | 站点爬虫 | 需要"把这个站点读一遍" | MIT,可开 Chrome 渲染 |
| Servo | 长期选项 | 要自建浏览器运行时 | 现阶段不接入,只跟踪 |

原则:**一个默认路径 + 明确降级**。默认 Obscura;它不可用时回退内置 `websearch` + `webfetch`,产品体验不变、依据变少要明说。

## 6. 数据与状态

- **页面缓存**:按 URL + 查询哈希缓存 Markdown,默认 TTL 30 天、最多 200 条(Object.keys 超限后按访问次数 LRU 淘汰),减少重复抓取
- **来源仓库**:每次回答对应的来源集合(标题、URL、抓取时间、哈希)
- **会话记录**:问题、来源、答案、引用映射(用于回放和评估)
- **不建全量索引**:M0–M2 只做实时检索;需要时再接 Spider 做站点级索引

## 7. 部署

单机最小部署:

```sh
# 服务器(项目所在机器)
obscura 可执行文件
# opencode.jsonc
{
  "mcp": {
    "servers": {
      "obscura": {
        "type": "local",
        "command": ["obscura", "mcp"],
        "environment": { "OBSCURA_WEB_SEARCH": "keenable" }
      }
    }
  }
}
```

- **服务端**放项目、skill、Obscura;客户端(远程 TUI / Web)只负责界面 - 已在本机验证过这种远程结构。
- 多租户时:每个 workspace 一个 orchestrator,共享一个 Obscura 池(或按租户隔离)。
- 所有抓取统一遵守 robots.txt,并带上产品 UA。

## 8. MVP 与里程碑

| 阶段 | 内容 | 验收 |
| --- | --- | --- |
| M0(已完成) | `/callmartine` skill + 命令 + 检索栈参考文档 | `/callmartine` 能按 AI Mode 格式回答 |
| M1 | 安装 Obscura、接入 MCP、评估集 | 10 个问题的引用准确率 ≥ 90% |
| M2 | 独立 Web/TUI 客户端 + API | 流式答案、来源侧栏、追问 |
| M3 | 多租户、配额、可观测性、缓存 | p50 延迟 < 5s,成本/问可计量 |
| M4 | Deep 模式、Spider 站点索引、Lightpanda 高并发 | 站点级研究可用 |

## 9. 指标

- 延迟:p50 / p95(检索 + 首字 + 完成)
- 质量:引用准确率(引用页面真支持该结论)、答案采纳率
- 参与度:追问率、来源点击率
- 成本:每问抓取页数、token 消耗

## 10. 风险与合规

| 风险 | 对策 |
| --- | --- |
| 抓取被限流 / 封禁 | 遵守 robots.txt、限速、代理池(Obscura 支持)、缓存 |
| 搜索 API 依赖 | 抽象 Search 接口,可换 Keenable / 其他 |
| 引用幻觉 | 只允许引用抓取白名单里的 URL,答案生成后校验 |
| 内容时效 | 显示抓取时间与来源日期 |
| 隐私 | 自托管默认不上传;日志脱敏 |

## 11. 商业化(可选)

- **Open core**:自托管免费;托管云(搜索 API + 浏览器池)按量收费
- **企业版**:策略管控(permissions / policies)、审计、SSO
- 差异化在"可自托管 + agent 原生 + 开放检索栈",不在模型本身

## 12. 现有资产

- `.opencode/skills/callmartine/SKILL.md` - 呈现层
- `.opencode/commands/callmartine.md` - 入口
- `.opencode/skills/callmartine/references/search-stack.md` - 检索栈说明
