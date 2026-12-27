# cross-platform-delivery-skill

> **Built for the classic failure mode: "It ran perfectly on my Mac, then completely fell apart on a non-technical Windows user's PC."**
>
> [中文文档 (Chinese README)](./README.zh-CN.md)

An AI coding agent skill (**Claude Code** / **Google Antigravity** / **Codex**) with three preflight gates, a minimal pure-ASCII `.bat` launcher, and a deterministic **ZIP header byte verifier** for shipping zero-setup local apps from macOS/Linux to non-technical Windows & macOS users.

---

## Why This Skill Exists

When delivering local Python tools, internal utilities, or lightweight on-device AI apps to non-technical clients (especially **macOS dev → Windows user**, **offline/restricted networks**, or **chat-app file transfers**), business logic is rarely what breaks. The "last mile" breaks:

- **Corrupted non-ASCII filenames**: macOS built-in `/usr/bin/zip` omits the `0x0800` UTF-8 General Purpose Bit Flag on non-ASCII entries — Windows Explorer fails with *"Invalid Compressed (zipped) Folder"*.
- **Silent black-box crashes in `.bat`**: Putting UTF-8 BOM, raw non-ASCII characters, or complex nested `if (...)` blocks inside `.bat` causes `cmd.exe` to flash and die in 50ms with zero logs.
- **Opposite Notepad encoding trap**: While `.bat` **must NOT** carry a UTF-8 BOM, user-facing `00_READ_ME_FIRST.txt` guides **MUST** carry `UTF-8 BOM + CRLF` so legacy Windows Notepad renders CJK/Unicode text cleanly without line-merging.
- **Antivirus & chat-transfer blocks**: `PyInstaller --onefile` self-extracting binaries are routinely quarantined silently by Windows Defender / 360 Total Security; chat clients rename `.zip` to `.zip.1` or block archives with bare scripts at the root.
- **Cross-architecture & C++ path traps**: Accidentally bundling Apple Silicon (`arm64`) `.venv` wheels into a Windows `amd64` zip, or passing non-ASCII Windows user-profile paths directly into C++ native libraries (`opencv`, `sherpa-onnx`) without `os.chdir()` + relative ASCII paths.

This skill encodes those battle-tested failure modes into **3 mandatory gates + a minimal `.bat` bootstrapper + a zero-dependency Python ZIP header verifier** so your AI coding agent catches every packaging defect *before* you ship.

---

## Core Mechanism

1. **Gate 1 (Architecture Selection)**: Defaults local Python/AI tools to portable **`python-build-standalone` + thin `.bat`/`.command` + offline `./wheels/`** instead of fragile `PyInstaller --onefile` bundles or asking non-technical users to install Python/configure `PATH`.
2. **Gate 2 (Cross-OS Red Lines)**: Enforces architecture isolation (`--platform win_amd64 --only-binary=:all:`), idempotent port-check/self-healing configs, crash-logged `launcher.py` (`logs/startup.log` + `pause` on non-zero exit), pure-ASCII `CRLF` `.bat`, Bash 3.2-safe `.command`, and single pure-ASCII top-level folder wrapping (`AppName_v1.0/`).
3. **Gate 3 (Byte-Level ZIP Header Verification & Clean-Dir Smoke Test)**: Verifies CRC, single pure-ASCII top-level folder, `0x0800` UTF-8 bit flags, path traversal & backslashes, Windows illegal characters, Unix symlinks, `MAX_PATH` headroom (`< 180` chars), macOS junk (`__MACOSX/`, `.DS_Store`), `.bat`/`.cmd` (`ASCII + CRLF + no BOM`), bundled Windows Python integrity (`vcruntime140.dll` required, no `.so`/`.dylib`), and `00_*.txt` user guides (`UTF-8 BOM + CRLF`). Any build not tested on a physical target OS machine must explicitly state *"Not tested on physical target OS"*.

---

## Quick Install

Copy [`SKILL.md`](./SKILL.md), [`scripts/`](./scripts/), and [`templates/`](./templates/) into your preferred AI coding assistant's skills directory:

```bash
# 1. Claude Code (Global)
mkdir -p ~/.claude/skills/cross-platform-delivery
cp -R SKILL.md scripts templates ~/.claude/skills/cross-platform-delivery/

# 2. Google Antigravity (Global)
mkdir -p ~/.gemini/config/skills/cross-platform-delivery
cp -R SKILL.md scripts templates ~/.gemini/config/skills/cross-platform-delivery/

# 3. Workspace-Scoped (Cross-agent standard: Antigravity / Codex / Gemini CLI)
mkdir -p .agents/skills/cross-platform-delivery
cp -R SKILL.md scripts templates .agents/skills/cross-platform-delivery/
```

Once installed, prompts like *"Package this Python tool as a zero-install portable zip for a Windows client"* or *"Write a foolproof `.bat` launcher"* automatically activate the gates.

---

## Standalone CLI ZIP Verifier (CI & Manual Use)

You can run the zero-dependency verifier directly in build scripts or GitHub Actions without an AI agent (Python 3.9+ stdlib only):

```bash
python3 scripts/verify_release_zip.py path/to/release.zip
```

- Exits `0` with `[PASS]` when all 10 byte-level & structural checks pass.
- Exits `1` with an itemized `[FAIL]` diagnostic list if any entry violates a rule.

---

## Scope & Non-Goals

- **Best for**: Solo developers, internal tool builders, and AI engineers developing on macOS/Linux and delivering standalone local apps or Python utilities to non-technical Windows/macOS users.
- **Not designed for**: Cloud-native Kubernetes orchestration, code-signed enterprise MSI/ notarized `.dmg` pipelines, or OTA auto-update frameworks.

---

## Related Engineering Lifecycle Tools

- **Commit Phase → [`agent-commit-gate`](https://github.com/solomonzhao2-cyber/agent-commit-gate)** — Before packaging a release, prevent coding agents from skipping independent reviews or making silent post-review edits via Git `pre-commit` + `SHA-256` staged-blob receipts.
- **Audit Phase → [`llm-audit-reality-check`](https://github.com/solomonzhao2-cyber/llm-audit-reality-check)** — Defensive 3-stage multi-model source-audit harness with air-gapped unit verification and an empirical 12-repo bug-bounty funnel analysis.

## Contributing & License

Hit a weird new Windows encoding quirk, AV false positive, or chat-transfer trap in production? PRs and Issues distilling real-world failures into crisp red lines are welcome.

[MIT](./LICENSE)
