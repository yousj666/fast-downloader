# -*- coding: utf-8 -*-
"""全局配置：工具路径、下载目录、代理分流规则"""

import os
import sys
from urllib.parse import urlparse


def app_dir():
    """程序所在目录（兼容打包后的 exe 与源码运行）"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def user_download_dir():
    """默认下载目录：优先系统「下载」文件夹（普通用户最熟悉），
    失败则回退到程序目录下的 downloads 子目录。"""
    candidates = []
    # Windows 已知文件夹：Downloads
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        try:
            buf = ctypes.create_unicode_buffer(260)
            # FOLDERID_Downloads = {374DE290-123F-4565-9164-39C4925E467B}
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0004, None, 0, buf) == 0:
                candidates.append(buf.value)
        except Exception:  # noqa: BLE001
            pass
    # 通用回退：~ / Downloads
    candidates.append(os.path.join(os.path.expanduser("~"), "Downloads"))
    # 最终回退：程序目录 / downloads
    candidates.append(os.path.join(app_dir(), "downloads"))

    for d in candidates:
        if d:
            try:
                os.makedirs(d, exist_ok=True)
                return d
            except OSError:  # noqa: BLE001
                continue
    return candidates[-1]


BASE_DIR = app_dir()
TOOLS_DIR = os.path.join(BASE_DIR, "tools")
DOWNLOAD_DIR = user_download_dir()

YTDLP = os.path.join(TOOLS_DIR, "yt-dlp.exe")
ARIA2C = os.path.join(TOOLS_DIR, "aria2c.exe")
FFMPEG = os.path.join(TOOLS_DIR, "ffmpeg.exe")
FFPROBE = os.path.join(TOOLS_DIR, "ffprobe.exe")
REALESRGAN = os.path.join(TOOLS_DIR, "realesrgan-ncnn-vulkan.exe")
RIFE = os.path.join(TOOLS_DIR, "rife-ncnn-vulkan.exe")

# 默认本机代理地址（v2rayN / clash 的本地端口，可配置；当前用 socks5 10808）
DEFAULT_PROXY = "socks5://127.0.0.1:10808"

# 需要走代理的国外域名（命中任一即走代理，其余国内站点直连）
FOREIGN_DOMAINS = [
    "youtube.com", "youtu.be", "googlevideo.com",
    "tiktok.com", "tiktokcdn.com",
    "twitter.com", "x.com", "twimg.com",
    "instagram.com", "cdninstagram.com",
    "facebook.com", "fbcdn.net",
    "twitch.tv", "vimeo.com", "dailymotion.com",
    "reddit.com", "redd.it", "pinterest.com", "tumblr.com",
    "streamable.com", "imgur.com", "gfycat.com",
    "nicovideo.jp", "nhk.or.jp",
]


def needs_proxy(url):
    """判断 URL 是否需要走代理（国外域名）"""
    try:
        domain = (urlparse(url).netloc or "").lower()
    except Exception:  # noqa: BLE001
        return False
    if not domain:
        return False
    return any(d in domain for d in FOREIGN_DOMAINS)
