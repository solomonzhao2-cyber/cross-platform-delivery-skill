# cross-platform-delivery-skill

> **专治“在我的 Mac 上跑得好好的，打包发给 Windows 非技术用户就全线翻车”。**  
> [English README](./README.md)

面向 AI 编程助手（**Claude Code** / **Google Antigravity** / **Codex**）的跨平台本地应用傻瓜式交付规范：内置三道前置关卡、纯 ASCII `.bat` 极薄启动器模板，以及零依赖 **ZIP 字节级头校验器**。

## 为什么做这个 Skill？

把本地工具、Python 脚本或轻量 AI 应用交付给非技术用户（尤其是 **macOS 开发 -> Windows 运行**、**国内弱网/离线环境**、**微信/QQ 传包**）时，最消耗精力的往往不是业务代码，而是交付的“最后一公里”：

- Mac 系统自带 `zip` 打出的中文包，Windows 双击直接报 **「压缩文件夹无效」**（缺 `0x0800` UTF-8 标志位）；
- `.bat` 脚本遇到 UTF-8 BOM、裸非 ASCII 中文字符、复杂括号嵌套或未清理宿主 Python 环境变量，黑框闪一下就没了，连报错都抓不到；
- `PyInstaller --onefile` 动辄被 Windows Defender / 360 静默隔离；
- Apple Silicon（ARM64）的 `.venv` 依赖误打进 Windows 包，或用户重装 Python 撞上 `0x80070666`；
- 非技术用户连续双击 5 次启动脚本，直接把端口或麦克风/摄像头锁死。

本 Skill 将这些真实踩坑浓缩成 **3 道强制门禁 + 极薄启动器模板 + 自动化 ZIP 头校验脚本**，让 AI 在写打包脚本和发包前自动排雷。

---

## 核心机制

1. **三道强制关卡（Gates）**：选型前定形态（优先 `python-build-standalone` 便携运行时 + 离线 `wheels/`）→ 编码时守红线 → 发包前跑通头校验与空白目录脱离开发环境实测。
2. **极薄 `.bat` 引导 + 留痕防闪退**：`.bat` 纯英文只找内置 `python.exe` 并移交 `launcher.py`；顶层异常自动写 `logs/startup.log`，出错停住窗口不秒关。
3. **ZIP 自动化头校验**：检查 CRC、唯一纯英文顶层目录包裹、`0x0800` UTF-8 标志位、路径穿越与反斜杠、Windows 非法字符、软链接、`MAX_PATH` 长度、macOS 垃圾文件（`__MACOSX/`、`.DS_Store`）、Windows 便携 Python 包内 `vcruntime140.dll` 及禁 `.so`/`.dylib`，以及 `.bat`/`.cmd`（纯 ASCII + 无 BOM + CRLF）与 `00_*.txt` 用户指引（带 BOM + CRLF）的精确编码。
4. **诚实交付边界**：未在目标系统真机跑过的跨平台包，强制在交付说明中显式标注，杜绝盲目承诺。

---

## 快速安装

任选你使用的 AI 编程工具对应目录，将 `SKILL.md`、`scripts/` 与 `templates/` 一并复制进去即可：

```bash
# 1. Antigravity（全局生效）
mkdir -p ~/.gemini/config/skills/cross-platform-delivery
cp -R SKILL.md scripts templates ~/.gemini/config/skills/cross-platform-delivery/

# 2. Claude Code（全局生效）
mkdir -p ~/.claude/skills/cross-platform-delivery
cp -R SKILL.md scripts templates ~/.claude/skills/cross-platform-delivery/

# 3. 项目级（仅当前仓库生效，通用）
mkdir -p .agents/skills/cross-platform-delivery
cp -R SKILL.md scripts templates .agents/skills/cross-platform-delivery/
```

安装后，在对话中提到 **“打包发给 Windows 用户”、“写一键启动 `.bat`”、“做免安装便携包”** 时，Agent 会自动按规范执行。

---

## 独立校验脚本用法

即使不用 Agent，也可以在打包后直接运行校验脚本（macOS / Linux 环境若无 `python` 别名，可改用 `python3`）：

```bash
python3 scripts/verify_release_zip.py path/to/release.zip
```

全部检查通过会输出 `[PASS]` 并返回退出码 `0`；任意一项不合规会逐条列出违规文件与原因并返回退出码 `1`（可直接接入本地打包脚本或 CI）。

---

## 适用边界（先看清楚再装）

- **最适合**：独立开发者、工具作者、企业内部效率/AI 工具交付者，在 macOS/Linux 上开发并向 Windows/macOS 普通用户交付本地工具或 Python 应用。
- **不适合**：企业级云原生部署（K8s/Docker 编排）、大型商业软件代码签名公证与 OTA 自动热更新分发。

---

## 研发全链路配套工具（Related Tools）

- **日常提交阶段 → [`agent-commit-gate`](https://github.com/solomonzhao2-cyber/agent-commit-gate)**：打包前先守住代码与文档质量，通过 Git `pre-commit` + 暂存区 `SHA-256` 独立审查回执，物理拦截主 Agent 长上下文偷懒跳步或审后暗改。
- **安全审计阶段 → [`llm-audit-reality-check`](https://github.com/solomonzhao2-cyber/llm-audit-reality-check)**：双模型三棒防御性源码审计隔离底座 + 零网络单测验证器（附 12 个成熟赏金仓库 `0` 赏金实测漏斗复盘）。

## Contributing & License

每个真实用户电脑都有意想不到的怪问题。如果你在实际交付中踩过新的跨系统编码、杀毒拦截或运行时奇葩坑，欢迎提 Issue 或 PR，把它浓缩成一条新的红线。

[MIT](./LICENSE)
