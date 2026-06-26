"""
音频转文字模块
使用 OpenAI Whisper 进行语音识别
"""

import os
import json
import time
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

console = Console()

# Whisper 支持的模型（从小到大）
WHISPER_MODELS = {
    "tiny": "最快，精度较低（~1GB 显存）",
    "base": "快速，基础精度（~1GB 显存）",
    "small": "平衡速度和精度（~2GB 显存）",
    "medium": "较高精度（~5GB 显存）",
    "large": "最高精度，速度最慢（~10GB 显存）",
    "turbo": "large 的优化版，推荐使用（~6GB 显存）",
}


def transcribe_audio(
    audio_path: str,
    model_name: str = "turbo",
    language: str = "zh",
    output_dir: str = None,
    output_formats: list = None,
) -> dict:
    """
    将音频文件转为文字

    Args:
        audio_path: 音频文件路径
        model_name: Whisper 模型名称（tiny/base/small/medium/large/turbo）
        language: 语言代码，中文为 'zh'，自动检测为 None
        output_dir: 输出目录（默认与音频文件同目录）
        output_formats: 输出格式列表 ['txt', 'srt', 'json']

    Returns:
        包含转录结果的字典
    """
    try:
        import whisper
    except ImportError:
        console.print("[red]✗ 未安装 whisper，请运行: pip install openai-whisper[/red]")
        return {"error": "whisper 未安装"}

    if output_formats is None:
        output_formats = ["txt", "srt"]

    audio_path = Path(audio_path)
    if not audio_path.exists():
        console.print(f"[red]✗ 音频文件不存在: {audio_path}[/red]")
        return {"error": f"文件不存在: {audio_path}"}

    if output_dir is None:
        output_dir = audio_path.parent
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

    result = {
        "audio_file": str(audio_path),
        "model": model_name,
        "language": language,
        "text": None,
        "segments": None,
        "output_files": {},
        "duration": None,
        "error": None,
    }

    console.print(f"\n[bold blue]🎙 开始语音识别[/bold blue]")
    console.print(f"  音频文件: {audio_path.name}")
    console.print(f"  使用模型: [bold]{model_name}[/bold] - {WHISPER_MODELS.get(model_name, '')}")
    console.print(f"  识别语言: {'中文' if language == 'zh' else language or '自动检测'}")

    try:
        # 加载模型
        with console.status(f"[bold blue]正在加载 {model_name} 模型（首次使用会自动下载）...", spinner="dots"):
            model = whisper.load_model(model_name)
        console.print(f"[green]✓[/green] 模型加载完成")

        # 执行转录
        start_time = time.time()
        
        transcribe_options = {
            "verbose": False,
            "task": "transcribe",
        }
        if language:
            transcribe_options["language"] = language

        with console.status("[bold blue]正在识别语音，请稍候...", spinner="dots"):
            transcription = model.transcribe(str(audio_path), **transcribe_options)

        elapsed = time.time() - start_time
        text = transcription["text"].strip()
        segments = transcription["segments"]
        detected_language = transcription.get("language", language)

        result["text"] = text
        result["segments"] = segments
        result["duration"] = elapsed
        result["detected_language"] = detected_language

        console.print(f"[green]✓ 识别完成！[/green] 耗时: {elapsed:.1f}s")
        console.print(f"  检测语言: {detected_language}")
        console.print(f"  文字长度: {len(text)} 字符")

        # 保存输出文件
        stem = audio_path.stem
        saved_files = _save_outputs(
            stem, text, segments, output_dir, output_formats
        )
        result["output_files"] = saved_files

        # 显示预览
        console.print("\n[bold]📄 转录文本预览:[/bold]")
        preview = text[:500] + ("..." if len(text) > 500 else "")
        console.print(f"[dim]{preview}[/dim]")

    except Exception as e:
        result["error"] = str(e)
        console.print(f"[red]✗ 识别失败: {e}[/red]")

    return result


def _save_outputs(
    stem: str, text: str, segments: list, output_dir: Path, formats: list
) -> dict:
    """保存转录结果到文件"""
    saved = {}

    for fmt in formats:
        try:
            if fmt == "txt":
                filepath = output_dir / f"{stem}.txt"
                filepath.write_text(text, encoding="utf-8")
                saved["txt"] = str(filepath)
                console.print(f"  [green]✓[/green] 纯文本: {filepath}")

            elif fmt == "srt":
                filepath = output_dir / f"{stem}.srt"
                srt_content = _segments_to_srt(segments)
                filepath.write_text(srt_content, encoding="utf-8")
                saved["srt"] = str(filepath)
                console.print(f"  [green]✓[/green] 字幕文件: {filepath}")

            elif fmt == "json":
                filepath = output_dir / f"{stem}.json"
                json_data = {
                    "text": text,
                    "segments": [
                        {
                            "id": s["id"],
                            "start": round(s["start"], 2),
                            "end": round(s["end"], 2),
                            "text": s["text"].strip(),
                        }
                        for s in segments
                    ],
                }
                filepath.write_text(
                    json.dumps(json_data, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                saved["json"] = str(filepath)
                console.print(f"  [green]✓[/green] JSON 格式: {filepath}")

            elif fmt == "md":
                filepath = output_dir / f"{stem}.md"
                md_content = _segments_to_markdown(stem, text, segments)
                filepath.write_text(md_content, encoding="utf-8")
                saved["md"] = str(filepath)
                console.print(f"  [green]✓[/green] Markdown: {filepath}")

        except Exception as e:
            console.print(f"  [yellow]⚠ 保存 {fmt} 格式失败: {e}[/yellow]")

    return saved


def _segments_to_srt(segments: list) -> str:
    """将 segments 转换为 SRT 字幕格式"""
    lines = []
    for i, seg in enumerate(segments, 1):
        start = _seconds_to_srt_time(seg["start"])
        end = _seconds_to_srt_time(seg["end"])
        text = seg["text"].strip()
        lines.append(f"{i}\n{start} --> {end}\n{text}\n")
    return "\n".join(lines)


def _seconds_to_srt_time(seconds: float) -> str:
    """将秒数转换为 SRT 时间格式 HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _segments_to_markdown(stem: str, full_text: str, segments: list) -> str:
    """将转录结果转换为 Markdown 格式"""
    lines = [f"# {stem}", "", "## 全文", "", full_text, "", "## 逐段文本", ""]
    for seg in segments:
        start = _format_time(seg["start"])
        end = _format_time(seg["end"])
        text = seg["text"].strip()
        lines.append(f"**[{start} - {end}]** {text}")
        lines.append("")
    return "\n".join(lines)


def _format_time(seconds: float) -> str:
    """格式化时间显示"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"


def list_models():
    """显示所有可用模型信息"""
    table = Table(title="Whisper 可用模型", show_header=True, header_style="bold blue")
    table.add_column("模型名称", style="bold cyan")
    table.add_column("说明")
    table.add_column("推荐场景")

    recommendations = {
        "tiny": "快速测试",
        "base": "实时处理",
        "small": "日常使用",
        "medium": "高质量转录",
        "large": "专业场景",
        "turbo": "⭐ 推荐，性价比最高",
    }

    for model, desc in WHISPER_MODELS.items():
        rec = recommendations.get(model, "")
        table.add_row(model, desc, rec)

    console.print(table)


if __name__ == "__main__":
    # 测试
    list_models()
