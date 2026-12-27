---
name: cross-platform-delivery
description: >-
  Package or script local apps/tools for Windows/macOS (esp. macOS-to-Windows,
  non-technical or offline/China users): .bat/.command launchers, portable .zip
  releases, cross-OS encoding/path/runtime/AV issues. Skip blind QA of
  already-built release packages (use grandma-qa) or source-only code reviews.
---

# 跨平台傻瓜式交付与防踩坑规范

## 一、强制关卡（Gates）
1. **选型与动手前（Gate 1）**：按下方选型表定交付形态，严禁默认让非技术用户自行装 Python/Node 或配 `PATH`。
2. **写脚本与打包时（Gate 2）**：遵守全部硬性红线，直接复用配套模板 `templates/start.bat` 与校验脚本 `scripts/verify_release_zip.py`；不确定边界语法时仅查权威源（`astral-sh/python-build-standalone`、`koalaman/shellcheck`、`ss64.com/nt`）。
3. **放行交付前（Gate 3）**：跑通 `scripts/verify_release_zip.py <release.zip>` + 全新空白目录脱离开发环境实测（无硬编码本机路径、不依赖开发机环境变量/缓存）；未在目标系统真机跑过的，必须显式标注「目标平台未真机实测」。

## 二、交付形态选型
| 场景特征 | 首选交付方案 | 淘汰方案及原因 |
|---|---|---|
| 本地 Python 工具 / AI 模型应用 / 需改配置 | **便携 Python (`python-build-standalone`) + 极薄 `.bat`/`.command` + 本地 `wheels/`** | 淘汰 `PyInstaller --onefile`（易被 Defender/360 静默隔离且解压慢） |
| 纯前端页面 / 轻量工具 | **单文件 HTML 或静态托管** | 淘汰本地运行时 |
| 多人共用 / 已有内网服务器 | **内网 Web 服务 / Docker** | 淘汰逐台分发安装包 |
| 简单系统运维 / 无外部依赖 | **原生 PowerShell / Shell 脚本** | 淘汰引入重型运行时 |

## 三、跨系统硬性红线（Red Lines）

### 1. 运行时、架构与离线策略
- **架构隔离**：严禁将开发机（如 Apple Silicon ARM64）`.venv`/`site-packages` 直接打进 Windows 包；跨平台预下 wheel 用 `--platform win_amd64 --python-version <X.Y> --only-binary=:all:`（注意 `pip --platform` 按开发机求值环境标记，可能漏 `colorama` 等条件依赖，复杂依赖改用 GitHub Actions `windows-latest` 或 `uv pip install --python-platform x86_64-pc-windows-msvc`）。Windows 便携 Python 优先选 `astral-sh/python-build-standalone` 的 `x86_64-pc-windows-msvc-install_only` 精简构建（自带 `vcruntime140.dll`，避开数百 MB `full` 包，解压时去重外层 `python/` 目录）。
- **零网兜底**：通用首选「便携 Python + 本地 `wheels/` + 目标机离线 `--no-index --find-links=./wheels`」或 GitHub Actions `windows-latest` 预装；**受限特例**：仅当全部依赖经核实无 `.data/`/`Scripts` 入口与平台安装钩子时，方可用 `uv pip install --target ... --python-platform x86_64-pc-windows-msvc --only-binary :all:` 预装实现零安装秒开（**严禁手写 `zipfile` 裸解压 wheel**）。允许联网时再配国内 HTTPS 镜像（如 `https://pypi.tuna.tsinghua.edu.cn/simple`，不加 `--trusted-host`）。复用本机 Python 时须扫描 `%LOCALAPPDATA%\Programs\Python` 与 `C:\Program Files\Python*` 防 `0x80070666`。
- **幂等自愈与防重复双击**：首次运行缺配置自动从模板生成，用户配置与数据独立存放（`.env`、`data/`）避免升级覆写；服务类程序启动前先探端口，旧实例已运行直接唤起浏览器而非报错闪退。

### 2. 启动脚本规范（薄引导 + 必留日志）
- **Windows `.bat`**：必须为 **纯 ASCII 英文 + `CRLF`（`\r\n`）+ 无 BOM**；面向海外/非中文系统区域时，`.bat` **文件名也须纯 ASCII 短名**（如 `01_START.bat`）。开头清零宿主污染变量（`PYTHONHOME`/`PYTHONPATH` + `PYTHONNOUSERSITE=1`，禁止给 `python` 加 `-I` 以免丢脚本目录），设 `chcp 65001 >nul 2>&1` 与 `PYTHONIOENCODING=utf-8`（`PYTHONUTF8=1` 可选，注意影响未显式声明编码的旧 GBK 读文件脚本），用 `if not "%ERRORLEVEL%"=="0" pause` 捕获负数 NTSTATUS 退出码；**严禁在 `.bat` 内写中文字符或复杂 `if (...)` 嵌套**（缺 `python.exe` 需弹中文提示时可用纯 ASCII PowerShell `[char]0x...` 拼接）。
- **防闪退留痕**：`launcher.py` 须先 `setup_logging` 再在顶层 `try...except` 内延迟导入业务依赖，捕获所有未处理异常（含 DLL/导包错误），同步打到控制台与 `logs/startup.log` 并返回非零退出码交 `.bat` 停住窗口。
- **macOS `.command` / `.sh`**：兼容系统默认 `/bin/bash`（3.2），禁 `set -u` 下展开空数组 `"${ARR[@]}"`；过 `bash -n`（有则 `shellcheck -s bash`）并 `chmod +x`。
- **Python 跨平台代码**：路径用 `pathlib.Path`，子进程参数用列表，`subprocess.run(..., text=True)` 显式加 `encoding="utf-8", errors="replace"`；调 C++ 原生库（`sherpa-onnx`、`opencv` 等）前先 `os.chdir(BASE_DIR)` 并使用**纯 ASCII 相对路径**，兼容中文用户名目录。

### 3. ZIP 打包与开机指引（`00_使用前先看我.txt`）
- **ZIP 打包**：**严禁**用 macOS 系统 `zip` 命令打包含中文文件名的 Windows 包（缺 `0x0800` UTF-8 标志位）；统一用 Python 标准库 `zipfile` 或 `shutil.make_archive`，且顶层必须包裹一层**纯英文短目录**（如 `AppName_v1.0/`）防微信/QQ 拦截。
- **开机指引**：编码必须为 **`CRLF + UTF-8 BOM`**（保证 Windows 记事本不乱码、不粘连），写清 5 项：① 微信改名 `.zip.1` 先改回 `.zip`，**必须先全部解压**（推荐 `D:\` 等纯英文目录），禁在压缩包预览窗内双击；② Windows SmartScreen 点「更多信息 -> 仍要运行」，被 360/Defender 拦截在隔离区恢复并信任目录；③ macOS「隐私与安全性 -> 仍要打开」（或 `xattr -cr .`）；④ 启动成功标志、正确关闭方式及出错发送 `logs/startup.log`；⑤ **若为局域网 Web 服务**：写明仅在 1 台主机双击（防多库分裂）、系统要求（如 Win10/11 64 位）、防火墙首次弹窗**专用与公用网络均勾选允许**（附管理员放行补救脚本）及关闭主机自动睡眠。

## 四、直接复用的配套文件（位于本技能目录）
- **Windows 极薄引导器模板**：`templates/start.bat`（已固化纯 ASCII + CRLF + 无 BOM、`chcp 65001`、4 项 Python 环境隔离与负数退出码暂停，复制即用）。
- **ZIP 打包头确定性校验脚本**（打包后必跑，支持 Python 3.9+；按本技能所在目录绝对路径调用，勿按项目工作区相对路径查找；Claude Code 侧亦可用 `${CLAUDE_SKILL_DIR}/scripts/verify_release_zip.py`）：
  ```bash
  python3 scripts/verify_release_zip.py <path/to/release.zip>
  ```
  全自动核验 CRC、单纯英文顶层目录、`0x0800` UTF-8 标志、路径穿越/反斜杠、Windows 非法字符、符号链接、`MAX_PATH`（`<180`）、macOS 垃圾文件、`.bat`/`.cmd` 编码、Windows Python 包内 `vcruntime140.dll` 及禁 `.so`/`.dylib`、以及 `00_*.txt` UTF-8 BOM + CRLF。
