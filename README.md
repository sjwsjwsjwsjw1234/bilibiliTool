# Bilibili 音频转文字工具

从 Bilibili 视频中提取音频，并使用 OpenAI Whisper 转换为文字。

## 功能特性

- 🎵 **音频下载** — 使用 `yt-dlp` 从 Bilibili 下载音频（MP3 格式）
- 🎙 **语音识别** — 使用 OpenAI Whisper 本地运行，无需 API Key
- 📄 **多种输出格式** — 支持 TXT、SRT 字幕、JSON、Markdown
- 🔒 **支持登录内容** — 可通过 cookies 文件下载会员/登录内容
- 🌏 **多语言支持** — 支持中文、英文等多种语言识别

## 环境要求

- Python 3.10+
- ffmpeg（必须安装，用于音频处理）

## 安装

### 1. 安装 ffmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
# 从 https://ffmpeg.org/download.html 下载
```

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

> **注意**: `openai-whisper` 首次运行时会根据所选模型自动下载模型文件（`turbo` 模型约 1.5GB）

## 快速开始

### 完整流程（推荐）：下载 + 转录

```bash
python main.py run https://www.bilibili.com/video/BV1xx411c7mu
```

### 仅下载音频

```bash
python main.py download https://www.bilibili.com/video/BV1xx411c7mu
```

### 仅转录本地音频文件

```bash
python main.py transcribe audio.mp3
```

## 详细用法

### `run` — 完整流程（推荐）

```bash
python main.py run <URL> [选项]

选项:
  -o, --output DIR      输出目录（默认: output）
  -m, --model MODEL     Whisper 模型（默认: turbo）
  -l, --language LANG   语言代码（默认: zh 中文）
  -f, --format FORMATS  输出格式，逗号分隔（默认: txt,srt）
  -c, --cookies FILE    cookies 文件路径
```

示例：

```bash
# 使用默认设置
python main.py run https://www.bilibili.com/video/BV1xx411c7mu

# 指定输出目录和模型
python main.py run https://www.bilibili.com/video/BV1xx411c7mu -o my_output -m large

# 输出多种格式
python main.py run https://www.bilibili.com/video/BV1xx411c7mu -f txt,srt,json,md

# 使用 cookies（下载会员内容）
python main.py run https://www.bilibili.com/video/BV1xx411c7mu -c cookies.txt
```

### `download` — 仅下载音频

```bash
python main.py download <URL> [选项]

选项:
  -o, --output DIR    输出目录（默认: downloads）
  -c, --cookies FILE  cookies 文件路径
  -i, --info-only     仅查看视频信息，不下载
  -t, --transcribe    下载后自动转录
```

### `transcribe` — 转录本地音频

```bash
python main.py transcribe <音频文件> [选项]

选项:
  -o, --output DIR      输出目录（默认: 与音频同目录）
  -m, --model MODEL     Whisper 模型
  -l, --language LANG   语言代码
  -f, --format FORMATS  输出格式
```

### `models` — 查看可用模型

```bash
python main.py models
```

## Whisper 模型说明

| 模型 | 说明 | 推荐场景 |
|------|------|---------|
| tiny | 最快，精度较低（~1GB 显存）| 快速测试 |
| base | 快速，基础精度 | 实时处理 |
| small | 平衡速度和精度（~2GB 显存）| 日常使用 |
| medium | 较高精度（~5GB 显存）| 高质量转录 |
| large | 最高精度（~10GB 显存）| 专业场景 |
| **turbo** | **large 的优化版（~6GB 显存）** | **⭐ 推荐** |

> 没有 GPU 也可以使用，在 CPU 上运行速度较慢，建议使用 `small` 或 `base` 模型

## 输出格式

- **txt** — 纯文本，完整转录内容
- **srt** — 标准字幕文件，带时间轴，可直接用于视频
- **json** — JSON 格式，包含每段文字的时间戳
- **md** — Markdown 格式，包含全文和逐段对照

## 如何获取 Cookies（访问会员内容）

1. 安装浏览器插件 [Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
2. 登录 Bilibili
3. 访问目标视频页面，点击插件导出 `cookies.txt`
4. 使用 `-c cookies.txt` 参数

## 项目结构

```
bili/
├── main.py          # 主程序入口（CLI）
├── downloader.py    # 音频下载模块
├── transcriber.py   # 语音转文字模块
├── requirements.txt # Python 依赖
├── README.md        # 本文档
├── output/          # 默认输出目录（自动创建）
└── downloads/       # 默认下载目录（自动创建）
```

## 常见问题

**Q: 下载失败，提示需要登录？**  
A: 部分内容需要 Bilibili 账号，使用 `-c cookies.txt` 参数提供 cookies。

**Q: 模型下载在哪里？**  
A: Whisper 模型默认下载到 `~/.cache/whisper/`，首次使用会自动下载。

**Q: CPU 运行太慢？**  
A: 使用较小的模型如 `tiny` 或 `base`，命令加上 `-m tiny`。

**Q: 识别中文效果不好？**  
A: 确保使用 `-l zh` 参数，或尝试更大的模型如 `medium` 或 `large`。

**Q: 提示找不到 ffmpeg？**  
A: 安装 ffmpeg 并确保其在系统 PATH 中，macOS 使用 `brew install ffmpeg`。
