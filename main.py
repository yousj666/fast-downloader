# -*- coding: utf-8 -*-
"""全平台视频下载器（中文版 GUI）"""

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox

import config
from downloader import VideoDownloader
import enhance


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("全平台视频下载器")
        self.root.geometry("980x680")
        self.root.minsize(860, 600)

        self.dl = VideoDownloader()
        self.info = None           # 当前解析结果
        self.options = []          # 分辨率选项列表
        self.msg_queue = queue.Queue()
        self.busy = False

        self._setup_style()
        self._build_ui()
        self.root.after(100, self._poll_queue)
        self._start_http_server()

    # ── 样式 ──────────────────────────────────────────────
    def _setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.C_PRIMARY = "#2E7CF6"
        self.C_PRIMARY_DARK = "#1B5FC4"
        self.C_BG = "#F0F2F5"
        self.C_CARD = "#FFFFFF"
        self.C_DANGER = "#E5484D"
        self.C_TEXT = "#1F2329"
        self.C_MUTED = "#8A9099"
        self.root.configure(bg=self.C_BG)

        fb = ("Microsoft YaHei UI", 9)
        fbold = ("Microsoft YaHei UI", 9, "bold")
        style.configure("TFrame", background=self.C_BG)
        style.configure("Card.TFrame", background=self.C_CARD)
        style.configure("Header.TFrame", background=self.C_PRIMARY)
        style.configure("TLabel", background=self.C_BG, foreground=self.C_TEXT, font=fb)
        style.configure("HeaderTitle.TLabel", background=self.C_PRIMARY, foreground="#FFFFFF",
                        font=("Microsoft YaHei UI", 17, "bold"))
        style.configure("HeaderSub.TLabel", background=self.C_PRIMARY, foreground="#D6E4FF",
                        font=("Microsoft YaHei UI", 9))
        style.configure("Card.TLabel", background=self.C_CARD, foreground=self.C_TEXT, font=fb)
        style.configure("CardTitle.TLabel", background=self.C_CARD, foreground=self.C_TEXT,
                        font=("Microsoft YaHei UI", 10, "bold"))
        style.configure("Muted.TLabel", background=self.C_CARD, foreground=self.C_MUTED,
                        font=("Microsoft YaHei UI", 8))
        style.configure("TButton", font=fb, padding=(12, 7), background="#FFFFFF", borderwidth=0)
        style.map("TButton", background=[("active", "#E7EDF5")])
        style.configure("Accent.TButton", background=self.C_PRIMARY, foreground="#FFFFFF",
                        font=fbold, padding=(18, 8), borderwidth=0)
        style.map("Accent.TButton",
                  background=[("active", self.C_PRIMARY_DARK), ("disabled", "#B9CBE8")],
                  foreground=[("disabled", "#FFFFFF")])
        style.configure("TEntry", fieldbackground=self.C_CARD, foreground=self.C_TEXT, font=fb)
        style.configure("TProgressbar", troughcolor="#E3E8EF", background=self.C_PRIMARY,
                        thickness=10, borderwidth=0)

    # ── UI ────────────────────────────────────────────────
    def _build_ui(self):
        pad = 12

        header = ttk.Frame(self.root, style="Header.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="全平台视频下载器", style="HeaderTitle.TLabel").pack(anchor="w", padx=20, pady=(16, 2))
        ttk.Label(header, text="YouTube · 抖音 · B站 · 1000+ 站点 ｜ aria2 加速 · 8K/240帧 AI 增强",
                  style="HeaderSub.TLabel").pack(anchor="w", padx=20, pady=(0, 16))

        # URL 输入
        url_card = ttk.Frame(self.root, style="Card.TFrame")
        url_card.pack(fill="x", padx=pad, pady=(pad, 6))
        ttk.Label(url_card, text="视频链接", style="Card.TLabel").pack(anchor="w", padx=14, pady=(12, 4))
        self.url_var = tk.StringVar()
        entry_row = ttk.Frame(url_card, style="Card.TFrame")
        entry_row.pack(fill="x", padx=14, pady=(0, 12))
        self.url_entry = ttk.Entry(entry_row, textvariable=self.url_var)
        self.url_entry.pack(side="left", fill="x", expand=True)
        self.parse_btn = ttk.Button(entry_row, text="解析", style="Accent.TButton", command=self.start_parse)
        self.parse_btn.pack(side="left", padx=(8, 0))
        self.url_entry.bind("<Return>", lambda e: self.start_parse())

        # 信息 + 格式
        info_card = ttk.Frame(self.root, style="Card.TFrame")
        info_card.pack(fill="both", expand=True, padx=pad, pady=6)
        self.info_label = ttk.Label(info_card, text="粘贴链接后点击「解析」", style="Card.TLabel",
                                    font=("Microsoft YaHei UI", 10, "bold"))
        self.info_label.pack(anchor="w", padx=14, pady=(12, 4))
        self.meta_label = ttk.Label(info_card, text="", style="Muted.TLabel")
        self.meta_label.pack(anchor="w", padx=14)

        list_row = ttk.Frame(info_card, style="Card.TFrame")
        list_row.pack(fill="both", expand=True, padx=14, pady=(8, 6))
        self.format_list = tk.Listbox(list_row, selectmode="single", activestyle="dotbox",
                                      font=("Microsoft YaHei UI", 10), relief="flat",
                                      bg="#FAFBFC", fg=self.C_TEXT, highlightthickness=0)
        fsb = ttk.Scrollbar(list_row, orient="vertical", command=self.format_list.yview)
        self.format_list.configure(yscrollcommand=fsb.set)
        self.format_list.pack(side="left", fill="both", expand=True)
        fsb.pack(side="right", fill="y")

        # 底部操作
        bottom = ttk.Frame(self.root)
        bottom.pack(fill="x", padx=pad, pady=(6, pad))
        self.proxy_label = ttk.Label(bottom, text="代理：%s（国外自动走代理）" % config.DEFAULT_PROXY)
        self.proxy_label.pack(side="left")
        self.open_btn = ttk.Button(bottom, text="打开下载文件夹", command=self.open_download_dir)
        self.open_btn.pack(side="right", padx=(0, 8))
        self.dl_btn = ttk.Button(bottom, text="下载选中格式", style="Accent.TButton", command=self.start_download)
        self.dl_btn.pack(side="right")
        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=pad)

        logf = ttk.LabelFrame(self.root, text="日志")
        logf.pack(fill="x", padx=pad, pady=(6, 0))
        self.log = tk.Text(logf, height=6, state="disabled", wrap="word", relief="flat",
                           bg="#FAFBFC", fg=self.C_TEXT, font=("Microsoft YaHei UI", 9))
        lsb = ttk.Scrollbar(logf, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=lsb.set)
        self.log.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        lsb.pack(side="right", fill="y")

    def _log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def open_download_dir(self):
        """在资源管理器中打开下载目录"""
        try:
            d = config.DOWNLOAD_DIR
            os.makedirs(d, exist_ok=True)
            if os.name == "nt":
                os.startfile(d)  # noqa: S606
            elif sys.platform == "darwin":
                subprocess.Popen(["open", d])
            else:
                subprocess.Popen(["xdg-open", d])
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("打开失败", "无法打开下载目录：%s" % e)

    # ── 解析 ──────────────────────────────────────────────
    def start_parse(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showinfo("提示", "请先粘贴视频链接")
            return
        if self.busy:
            return
        self.busy = True
        self.parse_btn.config(state="disabled")
        self._log("正在解析：%s" % url)
        threading.Thread(target=self._parse_worker, args=(url,), daemon=True).start()

    def _parse_worker(self, url):
        try:
            info = self.dl.fetch_video_info(url)
            self.msg_queue.put(("parse_done", info))
        except Exception as e:  # noqa: BLE001
            self.msg_queue.put(("parse_error", str(e)))

    # ── 下载 ──────────────────────────────────────────────
    def start_download(self):
        if self.busy:
            return
        sel = self.format_list.curselection()
        if not sel:
            messagebox.showinfo("提示", "请先在列表中选择一个画质/帧率")
            return
        if not self.info:
            return
        opt = self.options[sel[0]]
        self.busy = True
        self.dl_btn.config(state="disabled")
        self.progress.config(value=0)
        threading.Thread(target=self._download_worker, args=(self.info, opt), daemon=True).start()

    def _download_worker(self, info, opt):
        url = self.url_var.get().strip()
        try:
            self.msg_queue.put(("log", "开始下载：%s" % info["title"]))
            self.dl.download(url, opt["selector"],
                             progress_callback=lambda p, m: self.msg_queue.put(("progress", p)),
                             status_callback=lambda m: self.msg_queue.put(("log", m)))
            if opt.get("is_ai"):
                # 下载完原生最高后，进行 AI 增强
                self.msg_queue.put(("log", "下载完成，开始 AI 增强…（极慢，取决于显卡）"))
                if opt.get("ai_type") == "upscale":
                    r = enhance.upscale_video(self._last_downloaded(), opt["height"],
                                              progress_callback=lambda p: self.msg_queue.put(("progress", p)),
                                              status_callback=lambda m: self.msg_queue.put(("log", m)))
                else:
                    r = enhance.interpolate_video(self._last_downloaded(), opt["fps"],
                                                  progress_callback=lambda p: self.msg_queue.put(("progress", p)),
                                                  status_callback=lambda m: self.msg_queue.put(("log", m)))
                if r["success"]:
                    self.msg_queue.put(("log", "AI 增强完成：%s" % r["output"]))
                else:
                    self.msg_queue.put(("log", "AI 增强失败：%s" % r["error"]))
            self.msg_queue.put(("done",))
        except Exception as e:  # noqa: BLE001
            self.msg_queue.put(("error", str(e)))

    def _last_downloaded(self):
        """返回下载目录里最近修改的视频文件"""
        files = [os.path.join(config.DOWNLOAD_DIR, f) for f in os.listdir(config.DOWNLOAD_DIR)
                 if f.endswith((".mp4", ".mkv", ".webm", ".mov"))]
        if not files:
            raise Exception("未找到下载完成的视频文件")
        return max(files, key=os.path.getmtime)

    # ── 队列 ──────────────────────────────────────────────
    def _poll_queue(self):
        try:
            while True:
                msg = self.msg_queue.get_nowait()
                kind = msg[0]
                if kind == "parse_done":
                    self.busy = False
                    self.parse_btn.config(state="normal")
                    self.info = msg[1]
                    self._show_info(self.info)
                elif kind == "parse_error":
                    self.busy = False
                    self.parse_btn.config(state="normal")
                    self._log("解析失败：%s" % msg[1])
                    messagebox.showerror("解析失败", msg[1][:300])
                elif kind == "progress":
                    self.progress.config(value=msg[1])
                elif kind == "log":
                    self._log(msg[1])
                elif kind == "done":
                    self.busy = False
                    self.dl_btn.config(state="normal")
                    self.progress.config(value=100)
                    self._log("全部完成！文件保存在：%s" % config.DOWNLOAD_DIR)
                    messagebox.showinfo("下载完成", "视频已保存到：\n%s\n\n可点击下方「打开下载文件夹」查看。" % config.DOWNLOAD_DIR)
                elif kind == "error":
                    self.busy = False
                    self.dl_btn.config(state="normal")
                    self._log("出错：%s" % msg[1])
                    messagebox.showerror("下载出错", msg[1][:300])
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    # ── 本地接收接口（浏览器扩展「发送到桌面版」用）────
    def _start_http_server(self):
        import json as _json
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        class Handler(BaseHTTPRequestHandler):
            app = None

            def do_POST(self):
                try:
                    length = int(self.headers.get("Content-Length", 0))
                    body = self.rfile.read(length)
                    data = _json.loads(body.decode("utf-8"))
                    url = (data.get("url") or "").strip()
                    if not url:
                        self._reply(400, "no url")
                        return
                    threading.Thread(target=self.app._receive_remote_url,
                                     args=(url,), daemon=True).start()
                    self._reply(200, "ok")
                except Exception as e:  # noqa: BLE001
                    self._reply(400, str(e))

            def _reply(self, code, text):
                data = _json.dumps({"ok": code == 200, "message": text}).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):  # noqa: A002 静默访问日志
                pass

        Handler.app = self
        try:
            server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
        except OSError:
            pass  # 端口被占用（已开过一个实例）则跳过

    def _receive_remote_url(self, url):
        """扩展发来的 URL：自动解析并下载最高画质到下载目录"""
        self.msg_queue.put(("log", "收到扩展请求，开始下载：%s" % url))
        try:
            info = self.dl.fetch_video_info(url)
            if not info.get("resolution_options"):
                self.msg_queue.put(("log", "扩展下载：未能解析出可用格式"))
                return
            opt = info["resolution_options"][-1]  # 默认最高画质
            self.msg_queue.put(("log", "扩展下载：%s（%s）" % (info["title"], opt["display"])))
            self.dl.download(url, opt["selector"],
                             progress_callback=lambda p, m: self.msg_queue.put(("progress", p)),
                             status_callback=lambda m: self.msg_queue.put(("log", m)))
            self.msg_queue.put(("log", "扩展下载完成，文件保存在：%s" % config.DOWNLOAD_DIR))
        except Exception as e:  # noqa: BLE001
            self.msg_queue.put(("log", "扩展下载失败：%s" % e))

    def _show_info(self, info):
        proxy_note = "（走代理）" if info["needs_proxy"] else "（直连）"
        self.info_label.config(text=info["title"])
        self.meta_label.config(text="时长 %s ｜ 上传者 %s ｜ 原生最高 %s %sfps %s"
                               % (info["duration_str"], info["uploader"] or "未知",
                                  info["max_native_height"] or "?", info["max_native_fps"] or "?", proxy_note))
        self.options = info["resolution_options"]
        self.format_list.delete(0, "end")
        for opt in self.options:
            self.format_list.insert("end", "  " + opt["display"])
        self._log("解析完成，共 %d 个格式可选" % len(self.options))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
