# Paseo 插件开发指南

基于本机 Paseo 0.21.3 的真实实现(`@getpaseo/plugin` 类型定义与官方 CLI)整理,不是推测。

## 什么是 Paseo 插件

受信任的、非沙箱的扩展:服务端代码在 daemon 进程运行,客户端代码在 Paseo 应用内运行(React)。插件可以往界面加按钮、胶囊、面板、命令,也可以注册 RPC、订阅、设置、通知等。

## 目录结构

用官方模板生成一个可类型检查的插件:

```bash
paseo plugin init ./my-plugin
```

生成的结构:

```
my-plugin/
├── paseo-plugin.json      # 清单: id, name, icon, media, requirements
├── package.json           # files 列表 + @getpaseo/plugin 等 devDependencies
├── OVERVIEW.md            # 插件市场里展示的说明 (必需)
├── tsconfig.json
├── shared/                # 客户端与服务端共用的 RPC 契约 (defineRpc + zod)
├── server/                # 服务端逻辑
├── index.server.ts        # 服务端入口: contribute(server)
└── index.client.tsx       # 客户端入口: contribute(client)
```

入口按约定文件名发现:`index.server.ts(x)` 与 `index.client.tsx`。运行时直接加载 TS 源码,无需构建步骤。

## 服务端 API (`PluginServerContext`)

- `handle(rpcContract, handler)` - 注册 RPC 处理器;`handler(input, { paseo })`
- `registerSettings({ id, scope, version, schema, migrate? })` - 注册设置,返回 `{ read, subscribe }`;`scope` 为 `"host"`(daemon 侧)或 `"device"`
- `registerProvider / registerUsageSource / registerWorktreeManager / registerTunnelProvider`
- `notifications`

## 客户端 API (`PluginClientContext`)

界面扩展点(节选):

- `addComposerPill(contribution)` / `addComposerPillItem(contribution)` - 输入框上方的胶囊按钮(类似 Auto-accept)
- `addHeaderButton(contribution)` - 头部按钮
- `addComposerItem(contribution)` / `addChatFooterItem(contribution)`
- `addSidebarItem / addSidebarView / addScreen / addWorkspacePanel / addAgentPanel`
- `addAction(contribution)` + `addKeybinding({ action, combo })` - 命令与快捷键,用户可在 Settings → Shortcuts 改键
- `addCommandCenterItem / addSlashCommand / addTheme / addAttachmentSource`
- `onNotificationOpen(handler)`

React 侧 hooks:`useRpc`、`useSubscription`、`useSettings`、`useActionHandler`、`useActionScope`、`useComposer(s)`、`useAgent / useWorkspace / ...`、`useWorkspaceLayout`。UI 组件从 `@getpaseo/plugin/client/ui` 引入,如 `ComposerPill`、`SidebarRow`。

## 客户端-服务端通信

```ts
// shared/toggle.ts
import { defineRpc } from "@getpaseo/plugin";
import { z } from "zod";

export const toggleRpc = defineRpc({
  name: "callmartine.toggle",
  input: z.object({}),
  output: z.object({ enabled: z.boolean() }),
});
```

服务端:`server.handle(toggleRpc, async (input, ctx) => ({ enabled: true }))`
客户端:`const toggle = useRpc(toggleRpc); await toggle({})`

需要推送/实时更新时用 `defineSubscription` + `useSubscription`。

## 安装与管理

```bash
paseo plugin install ./my-plugin     # 目录、git 仓库或 npm 包
paseo daemon config set pluginsEnabled true   # 全局开关 (未开启时一切插件都不加载)
paseo plugin enable my-plugin
paseo plugin ls                     # 查看状态
paseo plugin logs my-plugin         # 查看运行日志
paseo plugin reload my-plugin       # 修改代码后重载
paseo plugin disable my-plugin
```

注意:

- `pluginsEnabled` 是 daemon 级别的全局开关,存于 `~/.paseo/config.json`,可用 `paseo daemon config get/set` 管理
- 修改 `config.json` 后可用 `paseo reload` 热加载;部分字段(如插件条目)需要 `paseo restart`
- 插件代码以完整信任运行,安装前要确认来源

## 本仓库的实例

`plugins/callmartine-toggle/` 在多个界面位置显示 Callmartine 开关: 桌面端输入框控制行 (`addComposerItem` + `Toggle`), 手机端输入框正上方 (`addComposerPillItem` + `ComposerPill`, 带文字状态), 以及侧边栏入口和独立设置页 (`addSidebarHeaderItem` + `addScreen`)。状态通过 RPC 读写与命令行工具共享的 `.opencode/cfg/user_prefs.json`。
