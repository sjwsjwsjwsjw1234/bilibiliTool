"""
Bilibili 音频下载模块
使用 yt-dlp 从 bilibili 下载音频
"""

import os
import re
import yt_dlp
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn

console = Console()


def sanitize_filename(name: str) -> str:
    """清理文件名，移除非法字符"""
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()


def download_audio(
    url: str,
    output_dir: str = "downloads",
    cookies_file: str = None,
    quality: str = "bestaudio",
) -> dict:
    """
    从 bilibili 下载音频

    Args:
        url: bilibili 视频链接
        output_dir: 输出目录
        cookies_file: cookies 文件路径（用于下载高质量/会员内容）
        quality: 音频质量，默认最佳

    Returns:
        包含下载信息的字典 {'title': ..., 'filepath': ..., 'duration': ...}
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # yt-dlp 配置
    ydl_opts = {
        "format": quality,
        "outtmpl": str(output_path / "%(title)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
        "no_warnings": False,
        "extract_flat": False,
    }

    # 如果有 cookies 文件（用于登录状态，可下载高质量内容）
    if cookies_file and os.path.exists(cookies_file):
        ydl_opts["cookiefile"] = cookies_file
        console.print(f"[green]✓[/green] 使用 cookies 文件: {cookies_file}")

    result = {"title": None, "filepath": None, "duration": None, "error": None}

    try:
        with console.status("[bold blue]正在获取视频信息...", spinner="dots"):
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # 先获取视频信息
                info = ydl.extract_info(url, download=False)
                title = info.get("title", "unknown")
                duration = info.get("duration", 0)
                
                console.print(f"[bold]视频标题:[/bold] {title}")
                console.print(f"[bold]时长:[/bold] {format_duration(duration)}")
                
                result["title"] = title
                result["duration"] = duration

        console.print("[bold blue]开始下载音频...[/bold blue]")
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # 查找下载的文件
        safe_title = sanitize_filename(title)
        mp3_path = output_path / f"{title}.mp3"
        
        # yt-dlp 可能对文件名有细微差异，尝试查找
        if not mp3_path.exists():
            # 查找最新的 mp3 文件
            mp3_files = list(output_path.glob("*.mp3"))
            if mp3_files:
                mp3_path = max(mp3_files, key=os.path.getctime)
        
        if mp3_path.exists():
            result["filepath"] = str(mp3_path)
            file_size = mp3_path.stat().st_size / (1024 * 1024)
            console.print(f"[green]✓ 音频下载完成![/green]")
            console.print(f"  文件路径: {mp3_path}")
            console.print(f"  文件大小: {file_size:.2f} MB")
        else:
            result["error"] = "下载完成但找不到输出文件"
            console.print(f"[yellow]⚠ 警告: 找不到输出文件[/yellow]")

    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        result["error"] = error_msg
        console.print(f"[red]✗ 下载失败: {error_msg}[/red]")
        
        if "login" in error_msg.lower() or "premium" in error_msg.lower():
            console.print("[yellow]提示: 该内容可能需要登录或会员，请提供 cookies 文件[/yellow]")
            console.print("[yellow]导出 cookies 方法: 使用浏览器插件 'Get cookies.txt LOCALLY'[/yellow]")

    except Exception as e:
        result["error"] = str(e)
        console.print(f"[red]✗ 发生错误: {e}[/red]")

    return result


def get_video_info(url: str, cookies_file: str = None) -> dict:
    """
    仅获取视频信息（不下载）

    Args:
        url: bilibili 视频链接
        cookies_file: cookies 文件路径

    Returns:
        视频信息字典
    """
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
    }

    if cookies_file and os.path.exists(cookies_file):
        ydl_opts["cookiefile"] = cookies_file

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title"),
                "duration": info.get("duration"),
                "uploader": info.get("uploader"),
                "view_count": info.get("view_count"),
                "description": info.get("description", "")[:200],
                "formats": [
                    {
                        "format_id": f.get("format_id"),
                        "ext": f.get("ext"),
                        "quality": f.get("quality"),
                        "abr": f.get("abr"),
                    }
                    for f in info.get("formats", [])
                    if f.get("acodec") != "none"
                ][:5],
            }
    except Exception as e:
        console.print(f"[red]获取视频信息失败: {e}[/red]")
        return {}


def format_duration(seconds: int) -> str:
    """将秒数格式化为时分秒"""
    if not seconds:
        return "未知"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


if __name__ == "__main__":
    # 测试
    test_url = "https://www.bilibili.com/video/BV1GJ411x7h7"
    result = download_audio(test_url)
    print(result)
