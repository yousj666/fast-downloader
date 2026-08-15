# -*- coding: utf-8 -*-
"""下载引擎：yt-dlp 解析 + aria2 多线程加速 + 代理分流"""

import json
import os
import re
import subprocess
import config


class VideoDownloader:
    """视频下载核心引擎"""

    RESOLUTION_TIERS = [
        (4320, "8K"),
        (2160, "4K"),
        (1440, "2K"),
        (1080, "1080p"),
        (720, "720p"),
        (480, "480p"),
        (360, "360p"),
    ]

    FPS_TIERS = [240, 120, 60, 50, 30, 25, 24]

    # aria2 多线程加速参数（速度核心）
    ARIA2_ARGS = ("aria2c:-x 16 -s 16 -k 1M "
                  "--max-connection-per-server=16 --min-split-size=1M "
                  "--file-allocation=none --max-tries=5 --retry-wait=2 "
                  "--console-log-level=warn")

    def __init__(self, proxy=None):
        self.proxy = proxy or config.DEFAULT_PROXY
        self.download_dir = config.DOWNLOAD_DIR.replace("\\", "/")
        os.makedirs(config.DOWNLOAD_DIR, exist_ok=True)

        ffmpeg_dir = os.path.dirname(os.path.abspath(config.FFMPEG))
        self._env = os.environ.copy()
        if ffmpeg_dir:
            self._env["PATH"] = ffmpeg_dir + os.pathsep + self._env.get("PATH", "")

    # ── 解析 ────────────────────────────────────────────────
    def fetch_video_info(self, url):
        """解析视频链接，返回标题、时长、格式列表、分辨率选项"""
        use_proxy = config.needs_proxy(url)
        cmd = [config.YTDLP, "--dump-json", "--no-playlist"]
        if use_proxy:
            cmd += ["--proxy", self.proxy]
        cmd.append(url)

        try:
            raw = self._run_json(cmd)
        except subprocess.TimeoutExpired:
            raise Exception("解析超时，请检查网络或链接是否可访问")
        except Exception as e:
            raise Exception("解析失败: %s" % e)

        title = raw.get("title", "未知标题")
        duration = raw.get("duration", 0)
        thumbnail = raw.get("thumbnail", "")
        uploader = raw.get("uploader", "")

        formats = self._parse_formats(raw.get("formats", []))
        max_native = max((f["height"] for f in formats), default=0)
        max_native_fps = max((int(f["fps"]) for f in formats if f["fps"] > 0), default=0)

        return {
            "title": title,
            "duration": duration,
            "duration_str": self._format_duration(duration),
            "thumbnail": thumbnail,
            "uploader": uploader,
            "raw_formats": formats,
            "max_native_height": max_native,
            "max_native_fps": max_native_fps,
            "resolution_options": self._build_resolution_options(formats, max_native, max_native_fps),
            "needs_proxy": use_proxy,
        }

    # ── 下载 ────────────────────────────────────────────────
    def download(self, url, format_selector, progress_callback=None, status_callback=None):
        """下载视频，aria2 加速；国外站自动走代理"""
        use_proxy = config.needs_proxy(url)
        cmd = [
            config.YTDLP,
            "-f", format_selector,
            "--concurrent-fragments", "16",
            "--ffmpeg-location", config.FFMPEG,
            "--merge-output-format", "mp4",
            "--newline",
            "--no-playlist",
            "--no-part",
            "--socket-timeout", "30",
        ]
        if use_proxy:
            # 国外站走 socks5 代理：aria2 不支持 socks5，改用 yt-dlp 内置下载器 + 分段加速
            cmd += ["--proxy", self.proxy]
        else:
            # 国内站直连：用 aria2 多线程加速
            cmd += ["--external-downloader", config.ARIA2C,
                    "--external-downloader-args", self.ARIA2_ARGS]
        cmd += ["-o", "%s/%%(title)s.%%(ext)s" % self.download_dir, url]

        if status_callback:
            status_callback("正在启动下载…" + ("（走代理）" if use_proxy else "（直连）"))

        process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
            env=self._env, bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )

        last_pct = -1.0
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            pct = self._parse_progress(line)
            if pct is not None:
                if progress_callback and abs(pct - last_pct) >= 0.5:
                    progress_callback(pct, line)
                    last_pct = pct
            elif status_callback:
                if "[Merger]" in line:
                    status_callback("正在合并音视频流…")
                elif "[ExtractAudio]" in line:
                    status_callback("正在提取音频…")
                elif "has already been downloaded" in line.lower():
                    status_callback("文件已存在，跳过下载")
                elif "[download]" not in line:
                    status_callback(line[:120])

        process.wait()
        if process.returncode != 0:
            raise Exception("下载失败，返回码: %s" % process.returncode)

        if status_callback:
            status_callback("下载完成！")
        if progress_callback:
            progress_callback(100.0, "完成")
        return True

    # ── 内部 ────────────────────────────────────────────────
    def _run_json(self, cmd, timeout=120):
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            timeout=timeout, env=self._env,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        if result.returncode != 0:
            err = (result.stderr or "").strip() or (result.stdout or "").strip()
            raise Exception(err[:500] if err else "未知错误")
        return json.loads(result.stdout)

    def _parse_formats(self, raw_formats):
        parsed = []
        seen = set()
        for f in raw_formats:
            fid = f.get("format_id", "")
            if f.get("vcodec", "none") == "none":
                continue  # 纯音频跳过
            if fid in seen:
                continue
            seen.add(fid)
            height = f.get("height") or 0
            fps = f.get("fps") or 0
            parsed.append({
                "format_id": fid,
                "width": f.get("width") or 0,
                "height": height,
                "fps": round(fps, 1),
                "ext": f.get("ext", ""),
                "filesize": f.get("filesize") or f.get("filesize_approx") or 0,
                "filesize_mb": round((f.get("filesize") or f.get("filesize_approx") or 0) / 1048576, 1),
                "tbr": round(f.get("tbr") or 0, 1),
                "vcodec": f.get("vcodec", ""),
                "has_audio": f.get("acodec", "none") != "none",
            })
        parsed.sort(key=lambda x: (x["height"], x["fps"], x["tbr"]), reverse=True)
        return parsed

    def _build_resolution_options(self, formats, max_native, max_native_fps):
        """构建分辨率选项：原生 + AI 增强（8K / 240帧）"""
        options = []
        native_combos = {(f["height"], int(f["fps"])) for f in formats if f["height"] > 0 and f["fps"] > 0}

        # 原生选项
        for height, label in self.RESOLUTION_TIERS:
            fps_set = sorted({int(f["fps"]) for f in formats
                              if f["height"] == height and f["fps"] > 0}, reverse=True)
            if height <= max_native and fps_set:
                for fps in fps_set:
                    options.append({
                        "height": height, "label": label, "fps": fps,
                        "is_ai": False,
                        "selector": self._build_selector(height, fps),
                        "display": "%s %sfps（原生）" % (label, fps),
                    })

        # AI 增强：8K（原生无 8K 时超分）
        if max_native < 4320:
            options.append({
                "height": 4320, "label": "8K", "fps": max(max_native_fps, 30),
                "is_ai": True, "ai_type": "upscale",
                "selector": self._build_selector(max_native or 1080, max_native_fps or 30),
                "display": "🔥 8K %sfps（AI超分）" % max(max_native_fps, 30),
            })

        # AI 增强：240帧（原生无 240fps 时插帧）
        if max_native_fps < 240:
            options.append({
                "height": max_native or 1080, "label": self._label_for(max_native), "fps": 240,
                "is_ai": True, "ai_type": "interpolate",
                "selector": self._build_selector(max_native or 1080, max_native_fps or 60),
                "display": "🔥 %s 240fps（AI插帧）" % self._label_for(max_native),
            })

        # 去重排序
        seen = set()
        unique = []
        for opt in options:
            key = (opt["height"], opt["fps"], opt["is_ai"])
            if key not in seen:
                seen.add(key)
                unique.append(opt)
        unique.sort(key=lambda x: (x["height"], x["fps"], not x["is_ai"]), reverse=True)
        return unique

    def _label_for(self, height):
        for h, label in self.RESOLUTION_TIERS:
            if height >= h:
                return label
        return "%sp" % height

    def _build_selector(self, height, fps):
        # 避免 av01（av1）高码率格式（无 cookie 常 403），优先 avc1/vp9
        fps_part = "[fps<=%d]" % fps if fps > 0 else ""
        return ("bestvideo[height<=%d]%s[vcodec!=av01]+bestaudio/"
                "best[height<=%d]/best") % (height, fps_part, height)

    def _parse_progress(self, line):
        m = re.search(r"\[download\]\s+(\d+\.?\d*)%", line)
        if m:
            return float(m.group(1))
        return None

    def _format_duration(self, seconds):
        if not seconds or seconds <= 0:
            return "未知"
        h, r = divmod(int(seconds), 3600)
        m, s = divmod(r, 60)
        if h > 0:
            return "%d:%02d:%02d" % (h, m, s)
        return "%d:%02d" % (m, s)
