# 搜索与抓取技术栈

四个开源项目的角色不同:**Obscura** 和 **Lightpanda** 是无头浏览器引擎(能执行 JS、渲染页面),**Spider** 是并发爬虫(发现链接、批量抓取),**Servo** 是可嵌入的浏览器引擎(自建浏览器/应用时用)。

| 项目 | 语言 / 许可 | 定位 | 在 callmartine 里的角色 |
| --- | --- | --- | --- |
| [Obscura](https://www.obscura.sh/) | Rust / Apache-2.0 | 为 AI agent 设计的无头浏览器引擎,兼容 CDP,内置 Markdown 提取和 MCP | 首选:搜索 + 渲染 + Markdown 一步到位 |
| [Lightpanda](https://lightpanda.io/) | Zig | 无头浏览器引擎,兼容 CDP,无图形渲染,极省内存 | 备选渲染引擎,配合 Puppeteer/Playwright 或 MCP |
| [Spider](https://github.com/spider-rs/spider) | Rust / MIT | 并发 Web 爬虫与抓取器,HTTP 优先,可选 Chrome 渲染 | 批量发现链接、整站抓取 |
| [Servo](https://github.com/servo/servo) | Rust / MPL-2.0 | 可嵌入的并行浏览器引擎原型 | 自建浏览器或嵌入引擎时参考,不是现成抓取工具 |

**本机现状(已验证)**:

| 工具 | 位置 | 状态 |
| --- | --- | --- |
| Obscura 0.2.9 | `~/.local/bin/obscura`(+ `obscura-worker`) | CLI 冒烟通过;MCP 已配置在 `opencode.json`,工具为 `obscura_*` |
| Lightpanda 1.0.9 | `~/.local/bin/lightpanda` | 通过 `fetch --dump markdown` 测试 |
| Servo 0.9.0 | `~/tools/servo/servo/servoshell` | `--version` 正常;图形界面需要显示环境 |
| Spider npm | `tools/spider-rs/` | 爬取 example.com 成功;无 CLI(本机无 cargo) |

使用注意:

- `~/.local/bin` 不在 PATH,命令要用完整路径。
- 本环境的 DNS 走代理,域名解析到 198.18.x.x,Obscura 默认当内网拦截,必须加 `--allow-private-network`(MCP 配置里已加)。
- Spider npm 进程爬完后不会自动退出,脚本末尾要加 `process.exit(0)`。

## Obscura

- 源码:<https://github.com/h4ckf0r0day/obscura> · 文档:<https://docs.obscura.sh/>
- 特点:毫秒级启动、会话零状态隔离、10 倍低于 Chrome 的内存、兼容 CDP(Puppeteer/Playwright 可直连)。

常用命令:

```sh
# 把页面转成 Markdown
obscura fetch "https://example.com" --dump markdown

# 只取链接(可用来解析搜索结果页)
obscura fetch "https://html.duckduckgo.com/html/?q=opencode+skills" --dump links

# 需要等页面渲染时
obscura fetch "https://example.com" --dump markdown --wait 2 --timeout 20

# 多个 URL 并行执行 JS / 抓取
obscura scrape "https://a.com" "https://b.com" --eval "document.title" --concurrency 4
```

MCP 服务器:

```sh
opencode mcp add obscura --env OBSCURA_WEB_SEARCH=keenable -- /home/ubuntu/.local/bin/obscura mcp --allow-private-network
```

(本机 `~/.local/bin` 不在 PATH,所以用完整路径;`--allow-private-network` 是本环境的 DNS 代理网段所需。)

```jsonc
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

- `OBSCURA_WEB_SEARCH=keenable` 会额外提供 `web_search` 工具:先搜索,再用 `browser_navigate` + `browser_markdown` 读页面。
- MCP 工具在 OpenCode 里显示为 `obscura_<tool>`,如 `obscura_browser_navigate`。

## Lightpanda

- 官网:<https://lightpanda.io/> · 源码:<https://github.com/lightpanda-io/browser> · 文档:<https://lightpanda.io/docs>
- 特点:从零开始写的无头浏览器引擎,执行 JavaScript 但不做图形渲染;官方基准下比 Chrome 快约 9 倍、内存低约 16 倍;兼容 CDP。

安装(官方一行命令):

```sh
curl -fsSL https://pkg.lightpanda.io/install.sh | bash
```

在本 skill 里的用法:

- CLI:`lightpanda fetch <url>` 抓取页面,`lightpanda serve` 启动 CDP 端点供 Playwright/Puppeteer 连接(具体选项见官方 CLI 文档)。
- MCP:`lightpanda mcp` 启动 MCP 服务器(工具列表见官方 MCP 文档)。
- Node 项目也可以用 `@lightpanda/browser` 包在脚本里启动 CDP 服务。

## Spider

- 源码:<https://github.com/spider-rs/spider> · 文档:<https://docs.rs/spider> · 云服务:<https://spider.cloud>
- 特点:并发爬虫,边抓边流式返回页面;默认纯 HTTP,开启 `chrome` / `smart` feature 后对需要 JS 的页面用 headless Chrome 渲染;支持深度、并发、robots.txt、代理、定时与缓存抓取。

安装:

```sh
cargo install spider_cli     # 命令行工具
cargo install spider_mcp     # 本地 MCP 服务器
cargo add spider             # Rust 库
```

本机的 npm 版本(`tools/spider-rs/`,无需 cargo):

```sh
npm i @spider-rs/spider-rs
npm i @spider-rs/spider-rs-linux-x64-gnu   # 平台原生模块要单独装
```

```js
import { Website, pageTitle } from '@spider-rs/spider-rs'

const website = new Website('https://example.com').withBudget({ '*': 5 }).build()
await website.crawl((_err, page) => console.log(page.statusCode, page.url))
process.exit(0)   // 原生线程池不会自动退出
```

MCP 有两种接法:

```jsonc
{
  "mcp": {
    "servers": {
      // 本地(需要先 cargo install spider_mcp)
      "spider": { "type": "local", "command": ["spider_mcp"] },
      // 或 Spider Cloud 的托管 MCP(首次调用走 OAuth 登录)
      "spider-cloud": { "type": "remote", "url": "https://mcp.spider.cloud/mcp" }
    }
  }
}
```

适合的场景:给定一个站点后批量抓取并筛选相关页面,而不是只打开一两个 URL。

## Servo

- 官网:<https://servo.org/> · 源码:<https://github.com/servo/servo> · 手册:<https://book.servo.org>
- 特点:用 Rust 写的并行浏览器引擎原型,目标是给应用提供轻量、高性能的 Web 技术嵌入方案;提供 Rust 库、C API(FFI)和 Python 绑定,自带 `servoshell` 示例浏览器。

构建示例:

```sh
./mach bootstrap
./mach build
```

本机已有官方预编译版本:`~/tools/servo/servo/servoshell`(v0.9.0,来自 GitHub release,`--version` 验证通过);运行图形界面需要显示环境。

它不是抓取工具:除非你要自己造浏览器或把 Web 引擎嵌进应用,否则不需要它。

## 推荐流程

1. **搜索发现**:OpenCode 内置 `websearch`,或 Obscura MCP 的 `web_search`,或直接用 Spider 爬一个已知站点。
2. **渲染抓取**:对候选 URL 用 Obscura `--dump markdown`,或用 Lightpanda 的 CDP/MCP 打开需要 JS 的页面。
3. **综合回答**:按 `SKILL.md` 的格式给出带来源的结论、分点和追问方向。
