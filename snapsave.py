#!/usr/bin/env python3
"""
SnapSave - Facebook Video Downloader
Reverse engineered from snapsave.app
"""

import re
import os
import sys
import time
import argparse
import requests
from dataclasses import dataclass
from typing import Optional, Callable
from datetime import datetime

__version__ = "1.0.0"

# Colors
class C:
    R = "\033[91m"; G = "\033[92m"; Y = "\033[93m"; B = "\033[94m"
    M = "\033[95m"; C = "\033[96m"; W = "\033[97m"; D = "\033[90m"
    X = "\033[0m"; BOLD = "\033[1m"; DIM = "\033[2m"


def styled_input(prompt: str, color: str = C.C) -> str:
    """Styled input with colored prompt"""
    return input(f"  {C.D}[{color}*{C.D}]{C.X} {prompt}: ").strip()


def log(msg: str, symbol: str = "*", color: str = C.C):
    print(f"  {C.D}[{color}{symbol}{C.D}]{C.X} {msg}")


def log_success(msg: str): log(msg, "✓", C.G)
def log_error(msg: str): log(msg, "✗", C.R)
def log_warn(msg: str): log(msg, "!", C.Y)
def log_info(msg: str): log(msg, "→", C.B)
def log_wait(msg: str): log(msg, "◌", C.M)


BANNER = f"""
{C.D}┌──────────────────────────────────────────────────────────────┐{C.X}
{C.D}│{C.X}  {C.C}╔═╗{C.W}┌┐┌┌─┐┌─┐{C.C}╔═╗{C.W}┌─┐┬  ┬┌─┐  {C.D}│ {C.Y}Facebook Video Downloader{C.D}  │{C.X}
{C.D}│{C.X}  {C.C}╚═╗{C.W}│││├─┤├─┘{C.C}╚═╗{C.W}├─┤└┐┌┘├┤   {C.D}│ {C.D}v{__version__:<24}{C.D}│{C.X}
{C.D}│{C.X}  {C.C}╚═╝{C.W}┘└┘┴ ┴┴  {C.C}╚═╝{C.W}┴ ┴ └┘ └─┘  {C.D}│ {C.D}Supports: 720p, 1080p{C.D}      │{C.X}
{C.D}└──────────────────────────────────────────────────────────────┘{C.X}
"""


@dataclass
class VideoQuality:
    quality: str
    url: str
    needs_render: bool = False
    render_token: Optional[str] = None


@dataclass  
class VideoInfo:
    video_id: str
    thumbnail: Optional[str]
    title: str
    qualities: list[VideoQuality]


class SnapSave:
    BASE_URL = "https://snapsave.app"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Origin": "https://snapsave.app",
        "Referer": "https://snapsave.app/id",
        "Content-Type": "application/x-www-form-urlencoded",
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def _decode_response(self, encoded: str) -> str:
        match = re.search(
            r'eval\(function\(h,u,n,t,e,r\).*?\("([^"]+)",(\d+),"([^"]+)",(\d+),(\d+),(\d+)\)',
            encoded, re.DOTALL
        )
        if not match:
            return ""

        h, u, n, t, e, r = match.groups()
        u, t, e, r = int(u), int(t), int(e), int(r)
        charset = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+/"

        def base_convert(d: str, from_base: int) -> int:
            chars = charset[:from_base]
            decimal = 0
            for i, char in enumerate(reversed(d)):
                if char in chars:
                    decimal += chars.index(char) * (from_base ** i)
            return decimal

        result = ""
        i = 0
        while i < len(h):
            s = ""
            while i < len(h) and h[i] != n[e]:
                s += h[i]
                i += 1
            i += 1
            for j, char in enumerate(n):
                s = s.replace(char, str(j))
            result += chr(base_convert(s, e) - t)
        return result

    def _extract_video_info(self, html: str) -> VideoInfo:
        html = html.replace('\\"', '"').replace("\\'", "'")
        
        thumb_match = re.search(r'<img src="([^"]+)"', html)
        thumbnail = thumb_match.group(1) if thumb_match else None

        title_match = re.search(r'<span class="video-des">([^<]*)</span>', html)
        title = title_match.group(1).strip() if title_match else "Facebook Video"
        
        vid_match = re.search(r'filename["\']?[=:]["\']?[^"\']*?(\d{10,})', html)
        video_id = vid_match.group(1) if vid_match else datetime.now().strftime("%Y%m%d%H%M%S")

        qualities = []

        direct_links = re.findall(
            r'<td class="video-quality">([^<]+)</td><td>[^<]+</td><td><a href="([^"]+)"',
            html
        )
        for quality, url in direct_links:
            qualities.append(VideoQuality(quality=quality.strip(), url=url, needs_render=False))

        render_links = re.findall(
            r'<td class="video-quality">([^<]+)</td><td>Iya</td><td><button onclick="get_progressApi\(\'([^\']+)\'\)',
            html
        )
        for quality, render_path in render_links:
            qualities.append(VideoQuality(quality=quality.strip(), url="", needs_render=True, render_token=render_path))

        return VideoInfo(video_id=video_id, thumbnail=thumbnail, title=title if title else "Facebook Video", qualities=qualities)

    def get_video(self, fb_url: str) -> VideoInfo:
        resp = self.session.post(f"{self.BASE_URL}/action.php?lang=id", data={"url": fb_url})
        resp.raise_for_status()
        decoded = self._decode_response(resp.text)
        if not decoded:
            raise ValueError("Failed to decode response")
        return self._extract_video_info(decoded)

    def render_video(self, render_path: str, callback: Optional[Callable[[int], None]] = None) -> str:
        resp = self.session.get(f"{self.BASE_URL}{render_path}")
        resp.raise_for_status()
        data = resp.json()
        if "task_id" not in data:
            raise ValueError("Failed to get render task ID")

        task_id = data["task_id"]
        while True:
            resp = self.session.get(f"{self.BASE_URL}/task.php?token={task_id}")
            status = resp.json()
            if status.get("status") == -1:
                raise ValueError("Render failed")
            progress = status.get("progress", 0)
            if callback:
                callback(progress)
            if progress >= 100:
                return status.get("download_url", "")
            time.sleep(2)

    def download(self, url: str, output_path: str, callback: Optional[Callable[[int, int], None]] = None) -> None:
        resp = self.session.get(url, stream=True)
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))
        downloaded = 0
        with open(output_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)
                if callback:
                    callback(downloaded, total)


def progress_bar(current: int, total: int, width: int = 30) -> str:
    if total == 0:
        return f"[{'─' * width}] ?%"
    percent = current * 100 // total
    filled = width * current // total
    bar = f"{C.G}{'━' * filled}{C.D}{'─' * (width - filled)}{C.X}"
    size_mb = current / (1024 * 1024)
    total_mb = total / (1024 * 1024)
    return f"[{bar}] {C.W}{percent:3d}%{C.X} {C.D}({size_mb:.1f}/{total_mb:.1f} MB){C.X}"


def render_progress_bar(progress: int, width: int = 30) -> str:
    filled = width * progress // 100
    bar = f"{C.M}{'━' * filled}{C.D}{'─' * (width - filled)}{C.X}"
    return f"[{bar}] {C.W}{progress:3d}%{C.X}"


def sanitize_filename(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', '_', name)[:50]


def generate_filename(info: VideoInfo, quality: str) -> str:
    q_tag = re.sub(r'[^a-zA-Z0-9]', '', quality)
    return f"fb_{info.video_id}_{q_tag}.mp4"


def download_single(snap: SnapSave, fb_url: str, output_dir: str) -> bool:
    """Download a single video. Returns True on success."""
    try:
        log_wait(f"Fetching: {C.D}{fb_url[:50]}...{C.X}")
        info = snap.get_video(fb_url)
        log_success(f"Found: {C.W}{info.video_id}{C.X}")

        print(f"\n  {C.D}┌─ {C.W}Available Qualities{C.D} ─────────────────────────┐{C.X}")
        for i, q in enumerate(info.qualities):
            tag = f"{C.M}render{C.X}" if q.needs_render else f"{C.G}direct{C.X}"
            print(f"  {C.D}│{C.X}   {C.C}[{i}]{C.X} {q.quality:<12} {C.D}({tag}{C.D}){C.X}")
        print(f"  {C.D}└───────────────────────────────────────────────┘{C.X}\n")
        
        choice = styled_input(f"Select quality {C.D}[0-{len(info.qualities)-1}]{C.X}", C.Y) or "0"
        selected = info.qualities[int(choice)]

        # Get download URL
        if selected.needs_render:
            log_wait(f"Rendering {C.Y}{selected.quality}{C.X}...")
            print()
            def render_cb(p):
                print(f"\r  {C.D}[{C.M}◐{C.D}]{C.X} {render_progress_bar(p)}", end="", flush=True)
            url = snap.render_video(selected.render_token, callback=render_cb)
            print()
            log_success("Render complete")
        else:
            url = selected.url

        # Filename
        filename = generate_filename(info, selected.quality)
        filepath = os.path.join(output_dir, filename)

        # Download
        log_wait(f"Downloading: {C.W}{filename}{C.X}")
        print()
        
        def dl_cb(downloaded: int, total: int):
            print(f"\r  {C.D}[{C.G}↓{C.D}]{C.X} {progress_bar(downloaded, total)}", end="", flush=True)

        snap.download(url, filepath, callback=dl_cb)
        file_size = os.path.getsize(filepath) / (1024 * 1024)
        print()
        log_success(f"Saved: {C.W}{filename}{C.X} {C.D}({file_size:.1f} MB){C.X}")
        return True

    except Exception as e:
        log_error(f"Failed: {e}")
        return False


def batch_download(snap: SnapSave, file_path: str, output_dir: str):
    """Download multiple videos from a file containing URLs."""
    if not os.path.exists(file_path):
        log_error(f"File not found: {file_path}")
        return

    with open(file_path, 'r') as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    if not urls:
        log_warn("No URLs found in file")
        return

    print(f"\n  {C.D}┌─ {C.W}Batch Download{C.D} ──────────────────────────────┐{C.X}")
    print(f"  {C.D}│{C.X}   Found {C.C}{len(urls)}{C.X} URLs to download")
    print(f"  {C.D}│{C.X}   Output: {C.Y}{output_dir}{C.X}")
    print(f"  {C.D}└───────────────────────────────────────────────┘{C.X}\n")

    success = 0
    failed = 0

    for i, url in enumerate(urls, 1):
        print(f"  {C.D}{'─' * 50}{C.X}")
        log_info(f"Processing {C.C}[{i}/{len(urls)}]{C.X}")
        
        if download_single(snap, url, output_dir):
            success += 1
        else:
            failed += 1
        
        if i < len(urls):
            time.sleep(1)

    print(f"\n  {C.D}{'─' * 50}{C.X}")
    print(f"  {C.D}[{C.W}={C.D}]{C.X} Batch complete: {C.G}{success} success{C.X}, {C.R}{failed} failed{C.X}\n")


def interactive_mode(snap: SnapSave, output_dir: str):
    """Interactive single download mode."""
    print()
    fb_url = styled_input(f"Enter Facebook video URL", C.C)
    
    if not fb_url:
        log_error("No URL provided")
        return

    print()
    download_single(snap, fb_url, output_dir)


def main():
    parser = argparse.ArgumentParser(
        description="SnapSave - Facebook Video Downloader",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("url", nargs="?", help="Facebook video URL")
    parser.add_argument("-b", "--batch", metavar="FILE", help="Batch download from file containing URLs")
    parser.add_argument("-o", "--output", metavar="DIR", default=".", help="Output directory (default: current)")
    parser.add_argument("-v", "--version", action="version", version=f"SnapSave v{__version__}")
    
    args = parser.parse_args()

    print(BANNER)

    # Create output directory
    if args.output != "." and not os.path.exists(args.output):
        os.makedirs(args.output)
        log_info(f"Created output directory: {C.Y}{args.output}{C.X}")

    snap = SnapSave()

    try:
        if args.batch:
            batch_download(snap, args.batch, args.output)
        elif args.url:
            print()
            download_single(snap, args.url, args.output)
            print()
        else:
            interactive_mode(snap, args.output)
            print()
    except KeyboardInterrupt:
        print(f"\n\n  {C.D}[{C.Y}!{C.D}]{C.X} Cancelled by user\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
