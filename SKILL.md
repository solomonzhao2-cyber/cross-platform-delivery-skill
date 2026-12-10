---
name: cross-platform-delivery
description: Use when packaging, scripting, or delivering a local app or tool to another user's Windows or macOS machine (especially macOS-to-Windows for non-technical users or domestic/offline China networks), writing .bat or .command launchers, building portable .zip releases, or debugging cross-OS encoding, path, runtime, or security-interception issues.
---

# 跨平台傻瓜式交付与防踩坑规范

## 一、强制关卡（Gates）
1. **选型与动手前（Gate 1）**：按下方选型表定交付形态，严禁默认让非技术用户自行装 Python/Node 或配 `PATH`。
2. **写脚本与打包时（Gate 2）**：遵守全部硬性红线，直接复用下方 `.bat` 与 ZIP 校验模板；不确定边界语法时仅查权威源（`astral-sh/python-build-standalone`、`koalaman/shellcheck`、`ss64.com/nt`）。
3. **放行交付前（Gate 3）**：跑通下方 ZIP 打包头校验 + 全新空白目录脱离开发环境实测（确认无硬编码本机路径、不依赖开发机环境变量/缓存）；未在目标系统真机跑过的，必须显式标注「目标平台未真机实测」。

---

## 二、交付形态选型
| 场景特征 | 首选交付方案 | 淘汰方案及原因 |
|---|---|---|
| 本地 Python 工具 / AI 模型应用 / 需改配置 | **便携 Python (`python-build-standalone`) + 极薄 `.bat`/`.command` + 本地 `wheels/`** | 淘汰 `PyInstaller --onefile`（易被 Defender/360 静默隔离且解压慢） |
| 纯前端页面 / 轻量工具 | **单文件 HTML 或静态托管** | 淘汰本地运行时 |
| 多人共用 / 已有内网服务器 | **内网 Web 服务 / Docker** | 淘汰逐台分发安装包 |
| 简单系统运维 / 无外部依赖 | **原生 PowerShell / Shell 脚本** | 淘汰引入重型运行时 |

---

## 三、跨系统硬性红线（Red Lines）

### 1. 运行时、架构与离线策略
- **架构隔离**：严禁把开发机（如 Apple Silicon ARM64）的 `.venv`/`site-packages` 直接打进 Windows 包；跨平台预下载 wheel 使用 `--platform win_amd64 --python-version <X.Y> --only-binary=:all:`（遇纯 Python 源码包单独处理或改用 GitHub Actions `windows-latest` 构建）。
- **零网兜底**：模型权重与依赖随包内置，离线安装走 `--no-index --find-links=./wheels`；允许联网时再配国内 HTTPS 镜像（如 `https://pypi.tuna.tsinghua.edu.cn/simple`，不加 `--trusted-host`）。若需复用本机 Python，须扫描 `%LOCALAPPDATA%\Programs\Python` 与 `C:\Program Files\Python*`，防旧版安装包触发 `0x80070666`。
- **幂等自愈与防重复双击**：
  - 首次运行若缺少配置文件，自动从默认模板生成；用户配置与本地数据独立存放（如 `.env`、`data/`），避免后续覆盖升级冲掉用户数据。
  - 服务类程序启动前检测目标端口；若旧实例已在运行，直接提示并唤起浏览器，而非报错闪退。

### 2. 启动脚本规范（薄引导 + 必留日志）
- **Windows `.bat`**：必须为 **纯 ASCII 英文 + `CRLF`（`\r\n`）+ 无 BOM**。只做定位 `python.exe` 并执行 `launcher.py`，**严禁在 `.bat` 内写中文字符或复杂 `if (...)` 嵌套**。
- **防闪退留痕**：`launcher.py` 顶层必须捕获未处理异常，同时打印到控制台并写入 `logs/startup.log`，返回非零退出码交由 `.bat` 的 `pause` 停住窗口，杜绝“黑框一闪而过”。
- **macOS `.command` / `.sh`**：兼容系统默认 `/bin/bash`（3.2），禁止 `set -u` 下展开可能为空的数组 `"${ARR[@]}"`；跑 `bash -n`（有 `shellcheck` 则跑 `shellcheck -s bash`）并 `chmod +x`。
- **Python 跨平台代码**：
  - 路径统一用 `pathlib.Path`，子进程参数用列表传参防空格截断；`subprocess.run(..., text=True)` 显式加 `encoding="utf-8", errors="replace"`；
  - 调用 C++ 原生库（如 `sherpa-onnx`、`opencv`）读文件前，先 `os.chdir(BASE_DIR)` 并使用**纯 ASCII 相对路径**，兼容中文用户名目录。

### 3. ZIP 打包与微信传输规范
- **严禁**用 macOS 系统 `zip` 命令打包含中文文件名的 Windows 包（缺 `0x0800` UTF-8 标志位，Windows 报「压缩文件夹无效」）。
- 顶层必须包裹一层**纯英文短目录**（如 `AppName_v1.0/`），避免微信/QQ 拦截根目录裸露脚本。

### 4. 非技术用户开机指引（`00_使用前先看我.txt`）
编码必须为 **`CRLF + UTF-8 BOM`**（保证 Windows 记事本打开不乱码、不粘连），写清 4 件事：
1. 若微信自动改名为 `.zip.1`，先改回 `.zip`；**必须先全部解压缩**（推荐 `D:\` 等纯英文目录），严禁在压缩包预览窗内双击；
2. **Windows 拦截**：SmartScreen 蓝框点「更多信息 -> 仍要运行」；若无反应被 360/Defender 拦截，在隔离区恢复并信任目录；
3. **macOS 拦截**：「系统设置 -> 隐私与安全性 -> 仍要打开」（或终端执行 `xattr -cr .`）；
4. 启动成功标志（如自动打开浏览器）、正确关闭方式，以及出错时把 `logs/startup.log` 发给技术支持。

---

## 四、直接复用的 2 个最小模板

### 模板 1：Windows 极薄 `.bat` 引导器（存为 ASCII + CRLF + 无 BOM）
```bat
@echo off
cd /d "%~dp0"
set "PY=%~dp0runtime\python\python.exe"
if exist "%PY%" goto :run
echo [ERROR] Bundled runtime\python\python.exe not found.
echo Please extract the full zip archive first.
pause
exit /b 1
:run
"%PY%" launcher.py
if errorlevel 1 pause
```

### 模板 2：ZIP 打包头校验脚本（打包后必跑）
```python
import zipfile

with zipfile.ZipFile("release.zip", "r") as zf:
    assert zf.testzip() is None, "CRC failed"
    infos = zf.infolist()
    assert infos, "Empty zip archive"
    assert all(not i.filename.startswith(("/", "\\")) and "\\" not in i.filename and ".." not in i.filename.split("/") for i in infos), "Unsafe path or backslash found"
    assert not [i.filename for i in infos if i.filename.split("/")[0] == "__MACOSX" or i.filename == ".DS_Store" or i.filename.endswith("/.DS_Store")], "macOS junk (__MACOSX/.DS_Store) found"
    roots = {i.filename.split("/")[0] for i in infos}
    assert all("/" in i.filename for i in infos) and len(roots) == 1 and next(iter(roots)) not in ("", ".") and next(iter(roots)).isascii(), f"Must wrap in single ASCII top-level dir, got: {roots}"
    assert not [i.filename for i in infos if not i.filename.isascii() and not (i.flag_bits & 0x0800)], "Missing 0x0800 UTF-8 flag"
    assert not [i.filename for i in infos if any(c in '<>:"|?*' for c in i.filename)], "Illegal Windows char"
    assert not [i.filename for i in infos if (i.external_attr >> 16) & 0o170000 == 0o120000], "Symlink found"
    assert max(len(i.filename) for i in infos) < 180, "Path too long for Windows MAX_PATH"
    for i in infos:
        if i.filename.endswith(".bat"):
            raw = zf.read(i.filename)
            assert not raw.startswith(b"\xef\xbb\xbf") and raw.isascii() and b"\n" not in raw.replace(b"\r\n", b""), f"Bad .bat format: {i.filename}"
        elif i.filename.endswith("00_使用前先看我.txt"):
            raw = zf.read(i.filename)
            assert raw.startswith(b"\xef\xbb\xbf") and b"\n" not in raw.replace(b"\r\n", b""), f"Bad guide .txt format: {i.filename}"
```
