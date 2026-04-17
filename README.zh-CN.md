# Stitch UI Bridge

<p align="center">
  <img src="stitch-ui-bridge/assets/icon-large.svg" alt="Stitch UI Bridge icon" width="140" />
</p>

<p align="center">
  让 Codex、Claude Code、Cursor 等客户端把前端设计提示词送进 Stitch，并通过本地桥接快速拿回原始导出代码。
</p>

## 它是什么

`stitch-ui-bridge` 是一个本地浏览器桥接工具，加上一个可移植的 `SKILL.md` 型 agent skill，用来把前端 UI 设计需求转成 Stitch 的真实导出代码。

它并不只给 Codex 用，也适合 OpenClaw、Claude Code、Cursor、Hermes Agent，以及其他支持 skill 式 Markdown 指令的客户端。

它适合这类场景：

- “帮我做一个设置页，然后把导出的代码直接给我。”
- “想在 Codex 里用 Stitch，不想每次手工复制提示词。”
- “先让 Stitch 做风格设计，调用端自己再适配 React / Vue / 其他框架。”
- “浏览器登录状态留在本机，不把私有信息带进开源仓库。”

## 为什么值得装

很多 Stitch 自动化链路的问题都集中在三点：

1. 把 Stitch 当普通静态页面处理，没有识别真实生成阶段。
2. 自动化链路和本地浏览器隐私数据耦合过深。
3. 超时时只能说“还在等”，但不知道到底卡在什么阶段。

`stitch-ui-bridge` 解决的是这些实际问题：

- 本地私有配置和公开仓库严格分离
- 有阶段感知的等待逻辑，而不是盲等
- 直接返回原始导出，调用端自行适配

## 你会得到什么

- 一个可以直接调用的 `stitch-ui` CLI
- 一个告诉不同智能体如何调用这条链路的 skill
- `crafting`、`imagining`、`building-design-system`、`ready-to-export` 等阶段元信息
- 当账号可用时，可显式选择 `Thinking with 3.1 Pro`
- 不把 cookie、token、浏览器 profile 路径带进公开仓库

## 兼容性

- 直接适配较好的工具：Codex、OpenClaw、Claude Code、Cursor、Hermes Agent
- 一般也容易迁移到：支持自定义 skills 或 workflow Markdown 的其他智能体工具
- 最适合的任务：Stitch 驱动的 UI 生成、design-to-code 链路、本地浏览器自动化、原始导出回传

## 核心能力

- 通过 CDP 复用已经登录 Stitch 的 Chrome 会话
- 自动识别页面和 iframe 中的输入框、提交按钮
- 根据 Stitch 当前阶段做更聪明的等待
- DOM 没有直接暴露代码时，自动走项目导出下载
- 用结构化 JSON 返回结果，方便 Codex、Cursor、Claude Code 等继续接力

## 推荐调用链路

1. 调用端先问用户想做什么页面或组件。
2. 在 spec 生成前，先问用户有没有 Gemini membership，是否要走 `Thinking with 3.1 Pro`。
3. 调用 `stitch-ui generate ... --json`。
4. 读取 `artifacts.code` 拿导出代码，读取 `meta.stitch_stage` 看当前阶段。
5. 后续框架适配由调用端自己完成。

## 快速开始

克隆仓库：

### Windows

```powershell
git clone https://github.com/Arthurescc/stitch-ui-bridge `
  "$env:USERPROFILE\\Documents\\GitHub\\stitch-ui-bridge"
```

### macOS / Linux

```bash
git clone https://github.com/Arthurescc/stitch-ui-bridge \
  "${HOME}/Documents/GitHub/stitch-ui-bridge"
```

安装包：

```bash
python -m pip install -e .[dev]
```

安装 skill：

### Windows

```powershell
git clone https://github.com/Arthurescc/stitch-ui-bridge `
  "$env:USERPROFILE\\.codex\\skills\\stitch-ui-bridge"
```

### macOS / Linux

```bash
git clone https://github.com/Arthurescc/stitch-ui-bridge \
  "${HOME}/.codex/skills/stitch-ui-bridge"
```

如果你使用 `CODEX_HOME`，则放到：

```text
$CODEX_HOME/skills/stitch-ui-bridge
```

Claude Code 安装示例：

```bash
git clone https://github.com/Arthurescc/stitch-ui-bridge \
  "${HOME}/.claude/skills/stitch-ui-bridge"
```

然后执行：

```bash
stitch-ui setup --dry-run
stitch-ui doctor --json
stitch-ui generate --prompt "Create a login page" --style "minimal" --constraint "mobile first" --dry-run --json
```

完整本地安装说明见 [install-guide.txt](stitch-ui-bridge/assets/install-guide.txt)。

## 仓库结构

```text
README.md
README.zh-CN.md
LICENSE
pyproject.toml
stitch_ui_bridge/
stitch-ui-bridge/
tests/
```

## 开发与验证

```bash
py -3.13 -m pytest -q
py -3.13 C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\quick_validate.py stitch-ui-bridge
```

公开仓库保持以下边界：

- 不提交 cookie
- 不提交 token
- 不提交本地浏览器 profile
- 不提交带个人信息的本地路径

## 适合谁

- 想把 Stitch 接入 Codex 的用户
- 想让 Claude Code / Cursor 直接驱动 Stitch 的用户
- 想先拿到原始 UI 导出，再做框架适配的前端流程
- 对隐私和本地会话复用有要求的团队

## FAQ

### 这是只给 Codex 用的吗？

不是。CLI 本身是本地工具，skill 也采用可复用的 `SKILL.md` 结构，目标就是让多个智能体客户端都能接上这条链路。

### 需要暴露浏览器 profile 或 cookie 吗？

不需要。这个仓库专门把私有浏览器状态隔离在本地。

## 更多 Skill

查看技能导航页：[codex-skills-hub](https://github.com/Arthurescc/codex-skills-hub)

## License

MIT
