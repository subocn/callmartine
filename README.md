# Callmartine

开源的、可自托管的 AI 搜索答案引擎 - 用 Google AI Mode 的方式呈现答案：结论先行、分点展开、带来源引用、结尾给追问方向。底层跑轻量开源抓取栈（Obscura / Lightpanda / Spider / Servo），不背 Chrome 的包袱。

## 功能概览

- **入口**：`/callmartine` 命令（技能由 `.opencode/skills/callmartine` 提供）
- **带引用回答**：每个结论都有 `[n]` 编号引用与来源列表
- **Deep 模式**：问题拆分为多个子查询并行检索，再聚类合并
- **站点索引**：基于 `@spider-rs/spider-rs` 的定向抓取
- **低置信度退让**：检索不到时不编造，改为给出相关链接与解释
- **多模态输出**：Markdown 表格、字符词云、概念关系简图、ASCII 图像
- **文档与数据导出**：Word (.docx) / Excel (.xlsx) / PowerPoint (.pptx) / PDF / CSV / JSON
- **源头缓存**：TTL 30 天、LRU 200 条，显著提升重复查询速度
- **用户偏好持久化**：语言、主题、配额、输出格式、常驻开关
- **离线模式**：缓存索引 + 关键词相似度匹配
- **REST API**：`/health`、`/api/status`、`/api/search`、`/api/deep`、`/api/spider` 端点

## 目录结构

```
.
├── opencode.json                  # MCP 配置 (obscura / callmartine / spider)
├── api_server.py                  # RESTful API 服务
├── API_SPEC.md                    # API 接口规范
├── docs/                          # 产品设计、评估集、集成规范
├── plugins/callmartine-toggle/    # Paseo 插件: 对话框 Callmartine 开关
├── tools/spider-rs/               # Spider 站点抓取试验
└── .opencode/
    ├── commands/callmartine.md    # /callmartine 命令
    ├── skills/callmartine/        # Skill 定义与检索栈参考
    ├── callmartine_toggle.py      # 常驻开关 CLI
    ├── user_prefs.py              # 用户偏好模块
    ├── cache.py                   # 源头缓存
    ├── doc_gen.py                 # 文档生成
    ├── viz_gen.py                 # 可视化
    ├── export_gen.py              # 数据导出
    └── img_gen.py                 # 图像处理
```

## 快速开始

1. 在 `opencode.json` 中确认 MCP server 配置（`obscura`）。
2. 使用命令入口：

   ```
   /callmartine 你的问题
   ```
3. （可选）启动 API 服务：

   ```bash
   python3 api_server.py --port 8080
   ```

## Callmartine 常驻开关

开关状态持久化在 `.opencode/cfg/user_prefs.json` 的 `preferences.callmartine_mode`,Paseo 插件在输入框上方显示胶囊按钮,命令行脚本管理同一份状态。插件会自动在 Paseo 已知的 workspace 中找到这份文件,也可以在插件设置里用 `prefsPath` 覆盖(支持 `~/...`):

```bash
python3 .opencode/callmartine_toggle.py            # 翻转开关 (开/关)
python3 .opencode/callmartine_toggle.py --on       # 强制开启
python3 .opencode/callmartine_toggle.py --off      # 强制关闭
python3 .opencode/callmartine_toggle.py --dialog   # 打印完整按钮栏文本
```

Paseo 插件位于 `plugins/callmartine-toggle/`，在输入框控制行（桌面端，与模型、模式、auto-accept 同级）、输入框正上方（手机端，带文字状态）、侧边栏和独立设置页显示 Callmartine 开关。安装：

```bash
paseo plugin install ./plugins/callmartine-toggle
paseo daemon config set pluginsEnabled true   # 若插件全局开关未开启
paseo plugin enable callmartine-toggle
```

安装后刷新 Paseo 客户端即可看到胶囊按钮。开发指南见 [docs/paseo-plugin-development.md](docs/paseo-plugin-development.md)。

## 文档

- [产品设计](docs/callmartine-product-design.md)
- [评估集](docs/eval-cases.md)
- [智能体集成规范](docs/m74-integration.md)
- [API 规范](API_SPEC.md)
- [检索栈](.opencode/skills/callmartine/references/search-stack.md)

## 运行时数据

以下内容不入库（见 `.gitignore`）：`.opencode/cfg/`、`.opencode/cache/`、`exports/*`、`__pycache__/`、`node_modules/`。

## 许可

MIT 协议，见 [LICENSE](LICENSE)。
