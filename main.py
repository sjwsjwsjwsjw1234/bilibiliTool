#!/usr/bin/env python3
"""
Bilibili 视频音频提取与语音转文字工具
支持从 bilibili 下载音频并转换为文字
"""

import sys
import argparse
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box

console = Console()

BANNER = """
╔══════════════════════════════════════════╗
║      Bilibili 音频转文字工具              ║
║      Audio → Text  (via Whisper)         ║
╚══════════════════════════════════════════╝
"""


def run_download(args):
    """执行下载命令"""
    from downloader import download_audio, get_video_info

    if args.info_only:
        console.print("[bold blue]获取视频信息...[/bold blue]")
        info = get_video_info(args.url, args.cookies)
        if info:
            console.print(Panel(
                f"[bold]标题:[/bold] {info.get('title', 'N/A')}\n"
                f"[bold]UP主:[/bold] {info.get('uploader', 'N/A')}\n"
                f"[bold]时长:[/bold] {info.get('duration', 0)} 秒\n"
                f"[bold]播放量:[/bold] {info.get('view_count', 'N/A')}\n"
                f"[bold]简介:[/bold] {info.get('description', '')[:100]}...",
                title="视频信息",
                border_style="blue"
            ))
        return

    result = download_audio(
        url=args.url,
        output_dir=args.output,
        cookies_file=args.cookies,
    )

    if result.get("error"):
        console.print(f"[red]下载失败: {result['error']}[/red]")
        sys.exit(1)

    # 如果开启了自动转录
    if args.transcribe and result.get("filepath"):
        console.print("\n[bold blue]自动开始语音识别...[/bold blue]")
        run_transcribe_file(
            audio_path=result["filepath"],
            model=args.model,
            language=args.language,
            output_dir=args.output,
            formats=args.format.split(",") if args.format else ["txt", "srt"],
        )


def run_transcribe(args):
    """执行转录命令"""
    run_transcribe_file(
        audio_path=args.audio,
        model=args.model,
        language=args.language,
        output_dir=args.output,
        formats=args.format.split(",") if args.format else ["txt", "srt"],
    )


def run_transcribe_file(
    audio_path: str,
    model: str = "turbo",
    language: str = "zh",
    output_dir: str = None,
    formats: list = None,
):
    """执行音频转录"""
    from transcriber import transcribe_audio

    if formats is None:
        formats = ["txt", "srt"]

    result = transcribe_audio(
        audio_path=audio_path,
        model_name=model,
        language=language,
        output_dir=output_dir,
        output_formats=formats,
    )

    if result.get("error"):
        console.print(f"[red]转录失败: {result['error']}[/red]")
        sys.exit(1)

    if result.get("output_files"):
        console.print("\n[bold green]✅ 转录完成！输出文件:[/bold green]")
        for fmt, path in result["output_files"].items():
            console.print(f"  [{fmt.upper()}] {path}")


def run_pipeline(args):
    """执行完整流水线：下载 + 转录"""
    from downloader import download_audio
    from transcriber import transcribe_audio

    console.print(Panel(
        f"[bold]URL:[/bold] {args.url}\n"
        f"[bold]模型:[/bold] {args.model}\n"
        f"[bold]语言:[/bold] {args.language}\n"
        f"[bold]输出目录:[/bold] {args.output}\n"
        f"[bold]输出格式:[/bold] {args.format}",
        title="📋 任务配置",
        border_style="blue"
    ))

    # Step 1: 下载音频
    console.rule("[bold blue]Step 1: 下载音频[/bold blue]")
    download_result = download_audio(
        url=args.url,
        output_dir=args.output,
        cookies_file=args.cookies,
    )

    if download_result.get("error") or not download_result.get("filepath"):
        console.print("[red]✗ 下载失败，终止流程[/red]")
        sys.exit(1)

    audio_path = download_result["filepath"]

    # Step 2: 转录
    console.rule("[bold blue]Step 2: 语音转文字[/bold blue]")
    formats = args.format.split(",") if args.format else ["txt", "srt"]
    transcribe_result = transcribe_audio(
        audio_path=audio_path,
        model_name=args.model,
        language=args.language,
        output_dir=args.output,
        output_formats=formats,
    )

    if transcribe_result.get("error"):
        console.print(f"[red]✗ 转录失败: {transcribe_result['error']}[/red]")
        sys.exit(1)

    # 汇总结果
    console.rule("[bold green]✅ 全部完成[/bold green]")
    console.print(Panel(
        f"[bold]视频标题:[/bold] {download_result.get('title', 'N/A')}\n"
        f"[bold]音频文件:[/bold] {audio_path}\n"
        f"[bold]识别文字:[/bold] {len(transcribe_result.get('text', ''))} 字符\n"
        f"[bold]耗时:[/bold] {transcribe_result.get('duration', 0):.1f}s\n\n"
        f"[bold]输出文件:[/bold]\n" +
        "\n".join(f"  [{k.upper()}] {v}" for k, v in transcribe_result.get("output_files", {}).items()),
        title="📊 处理结果",
        border_style="green"
    ))


def run_models(args):
    """显示可用模型列表"""
    from transcriber import list_models
    list_models()


def main():
    console.print(BANNER, style="bold cyan")

    parser = argparse.ArgumentParser(
        description="Bilibili 音频提取与语音转文字工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 完整流程：下载 + 转录（推荐）
  python main.py run https://www.bilibili.com/video/BV1xx411c7mu

  # 仅下载音频
  python main.py download https://www.bilibili.com/video/BV1xx411c7mu

  # 仅转录本地音频
  python main.py transcribe audio.mp3

  # 查看可用模型
  python main.py models

  # 使用高质量模型，输出多种格式
  python main.py run https://www.bilibili.com/video/BV1xx411c7mu -m large -f txt,srt,json,md
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # ---- run 命令（完整流程） ----
    run_parser = subparsers.add_parser("run", help="完整流程：下载音频 + 转为文字（推荐）")
    run_parser.add_argument("url", help="Bilibili 视频链接")
    run_parser.add_argument("-o", "--output", default="output", help="输出目录（默认: output）")
    run_parser.add_argument("-m", "--model", default="turbo",
                            choices=["tiny", "base", "small", "medium", "large", "turbo"],
                            help="Whisper 模型（默认: turbo）")
    run_parser.add_argument("-l", "--language", default="zh", help="语言代码（默认: zh 中文）")
    run_parser.add_argument("-f", "--format", default="txt,srt",
                            help="输出格式，逗号分隔（默认: txt,srt）可选: txt,srt,json,md")
    run_parser.add_argument("-c", "--cookies", help="cookies 文件路径（用于下载高质量/会员内容）")
    run_parser.set_defaults(func=run_pipeline)

    # ---- download 命令 ----
    dl_parser = subparsers.add_parser("download", help="仅下载 bilibili 音频")
    dl_parser.add_argument("url", help="Bilibili 视频链接")
    dl_parser.add_argument("-o", "--output", default="downloads", help="输出目录（默认: downloads）")
    dl_parser.add_argument("-c", "--cookies", help="cookies 文件路径")
    dl_parser.add_argument("-i", "--info-only", action="store_true", help="仅显示视频信息，不下载")
    dl_parser.add_argument("-t", "--transcribe", action="store_true", help="下载后自动转录")
    dl_parser.add_argument("-m", "--model", default="turbo",
                            choices=["tiny", "base", "small", "medium", "large", "turbo"],
                            help="（配合 -t 使用）Whisper 模型")
    dl_parser.add_argument("-l", "--language", default="zh", help="（配合 -t 使用）语言代码")
    dl_parser.add_argument("-f", "--format", default="txt,srt", help="（配合 -t 使用）输出格式")
    dl_parser.set_defaults(func=run_download)

    # ---- transcribe 命令 ----
    tr_parser = subparsers.add_parser("transcribe", help="将本地音频文件转为文字")
    tr_parser.add_argument("audio", help="音频文件路径（支持 mp3/mp4/wav/m4a 等）")
    tr_parser.add_argument("-o", "--output", default=None, help="输出目录（默认: 与音频文件同目录）")
    tr_parser.add_argument("-m", "--model", default="turbo",
                            choices=["tiny", "base", "small", "medium", "large", "turbo"],
                            help="Whisper 模型（默认: turbo）")
    tr_parser.add_argument("-l", "--language", default="zh", help="语言代码（默认: zh 中文）")
    tr_parser.add_argument("-f", "--format", default="txt,srt",
                            help="输出格式（默认: txt,srt）可选: txt,srt,json,md")
    tr_parser.set_defaults(func=run_transcribe)

    # ---- models 命令 ----
    models_parser = subparsers.add_parser("models", help="查看可用的 Whisper 模型列表")
    models_parser.set_defaults(func=run_models)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        console.print("\n[yellow]提示: 运行 'python main.py run <bilibili_url>' 开始使用[/yellow]")
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
