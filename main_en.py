# -*- coding: utf-8 -*-
"""Universal Video Downloader (English GUI)"""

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


# 引擎状态消息的简译
_TR = {
    "正在启动下载": "Starting download",
    "正在合并音视频流": "Merging streams",
    "正在提取音频": "Extracting audio",
    "文件已存在，跳过下载": "File exists, skipping",
    "下载完成": "Download complete",
    "拆帧中": "Splitting frames",
    "AI 超分": "AI upscaling",
    "AI 插帧": "AI interpolating",
    "合成增强视频": "Merging enhanced video",
    "合成": "Merging",
    "失败": "failed",
    "超分": "upscale",
    "插帧": "interpolation",
    "走代理": "proxy",
    "直连": "direct",
}


def tr(msg):
    for k, v in _TR.items():
        if k in msg:
            msg = msg.replace(k, v)
    return msg


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Universal Video Downloader")
        self.root.geometry("980x680")
        self.root.minsize(860, 600)

        self.dl = VideoDownloader()
        self.info = None
        self.options = []
        self.msg_queue = queue.Queue()
        self.busy = False

        self._setup_style()
        self._build_ui()
        self.root.after(100, self._poll_queue)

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

    def _build_ui(self):
        pad = 12

        header = ttk.Frame(self.root, style="Header.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="Universal Video Downloader", style="HeaderTitle.TLabel").pack(anchor="w", padx=20, pady=(16, 2))
        ttk.Label(header, text="YouTube · TikTok · Bilibili · 1000+ sites | aria2 acceleration · 8K/240fps AI enhance",
                  style="HeaderSub.TLabel").pack(anchor="w", padx=20, pady=(0, 16))

        url_card = ttk.Frame(self.root, style="Card.TFrame")
        url_card.pack(fill="x", padx=pad, pady=(pad, 6))
        ttk.Label(url_card, text="Video URL", style="Card.TLabel").pack(anchor="w", padx=14, pady=(12, 4))
        self.url_var = tk.StringVar()
        entry_row = ttk.Frame(url_card, style="Card.TFrame")
        entry_row.pack(fill="x", padx=14, pady=(0, 12))
        self.url_entry = ttk.Entry(entry_row, textvariable=self.url_var)
        self.url_entry.pack(side="left", fill="x", expand=True)
        self.parse_btn = ttk.Button(entry_row, text="Parse", style="Accent.TButton", command=self.start_parse)
        self.parse_btn.pack(side="left", padx=(8, 0))
        self.url_entry.bind("<Return>", lambda e: self.start_parse())

        info_card = ttk.Frame(self.root, style="Card.TFrame")
        info_card.pack(fill="both", expand=True, padx=pad, pady=6)
        self.info_label = ttk.Label(info_card, text="Paste a link and click Parse", style="Card.TLabel",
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

        bottom = ttk.Frame(self.root)
        bottom.pack(fill="x", padx=pad, pady=(6, pad))
        self.proxy_label = ttk.Label(bottom, text="Proxy: %s (auto for foreign sites)" % config.DEFAULT_PROXY)
        self.proxy_label.pack(side="left")
        self.open_btn = ttk.Button(bottom, text="Open Folder", command=self.open_download_dir)
        self.open_btn.pack(side="right", padx=(0, 8))
        self.dl_btn = ttk.Button(bottom, text="Download Selected", style="Accent.TButton", command=self.start_download)
        self.dl_btn.pack(side="right")
        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=pad)

        logf = ttk.LabelFrame(self.root, text="Log")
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
        """Open the download folder in the file manager"""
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
            messagebox.showerror("Open Failed", "Cannot open download folder: %s" % e)

    def start_parse(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showinfo("Notice", "Please paste a video link first")
            return
        if self.busy:
            return
        self.busy = True
        self.parse_btn.config(state="disabled")
        self._log("Parsing: %s" % url)
        threading.Thread(target=self._parse_worker, args=(url,), daemon=True).start()

    def _parse_worker(self, url):
        try:
            info = self.dl.fetch_video_info(url)
            self.msg_queue.put(("parse_done", info))
        except Exception as e:  # noqa: BLE001
            self.msg_queue.put(("parse_error", str(e)))

    def start_download(self):
        if self.busy:
            return
        sel = self.format_list.curselection()
        if not sel:
            messagebox.showinfo("Notice", "Please select a quality/fps first")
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
            self.msg_queue.put(("log", "Downloading: %s" % info["title"]))
            self.dl.download(url, opt["selector"],
                             progress_callback=lambda p, m: self.msg_queue.put(("progress", p)),
                             status_callback=lambda m: self.msg_queue.put(("log", tr(m))))
            if opt.get("is_ai"):
                self.msg_queue.put(("log", "Download done, starting AI enhance... (very slow, depends on GPU)"))
                if opt.get("ai_type") == "upscale":
                    r = enhance.upscale_video(self._last_downloaded(), opt["height"],
                                              progress_callback=lambda p: self.msg_queue.put(("progress", p)),
                                              status_callback=lambda m: self.msg_queue.put(("log", tr(m))))
                else:
                    r = enhance.interpolate_video(self._last_downloaded(), opt["fps"],
                                                  progress_callback=lambda p: self.msg_queue.put(("progress", p)),
                                                  status_callback=lambda m: self.msg_queue.put(("log", tr(m))))
                if r["success"]:
                    self.msg_queue.put(("log", "AI enhance done: %s" % r["output"]))
                else:
                    self.msg_queue.put(("log", "AI enhance failed: %s" % r["error"]))
            self.msg_queue.put(("done",))
        except Exception as e:  # noqa: BLE001
            self.msg_queue.put(("error", str(e)))

    def _last_downloaded(self):
        files = [os.path.join(config.DOWNLOAD_DIR, f) for f in os.listdir(config.DOWNLOAD_DIR)
                 if f.endswith((".mp4", ".mkv", ".webm", ".mov"))]
        if not files:
            raise Exception("No downloaded video found")
        return max(files, key=os.path.getmtime)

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
                    self._log("Parse failed: %s" % msg[1])
                    messagebox.showerror("Parse failed", msg[1][:300])
                elif kind == "progress":
                    self.progress.config(value=msg[1])
                elif kind == "log":
                    self._log(msg[1])
                elif kind == "done":
                    self.busy = False
                    self.dl_btn.config(state="normal")
                    self.progress.config(value=100)
                    self._log("All done! Files saved in: %s" % config.DOWNLOAD_DIR)
                    messagebox.showinfo("Download Complete", "Video saved to:\n%s\n\nClick \"Open Folder\" below to view it." % config.DOWNLOAD_DIR)
                elif kind == "error":
                    self.busy = False
                    self.dl_btn.config(state="normal")
                    self._log("Error: %s" % msg[1])
                    messagebox.showerror("Error", msg[1][:300])
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _show_info(self, info):
        proxy_note = "(proxy)" if info["needs_proxy"] else "(direct)"
        self.info_label.config(text=info["title"])
        self.meta_label.config(text="Duration %s | Uploader %s | Max native %s %sfps %s"
                               % (info["duration_str"], info["uploader"] or "unknown",
                                  info["max_native_height"] or "?", info["max_native_fps"] or "?", proxy_note))
        self.options = info["resolution_options"]
        self.format_list.delete(0, "end")
        for opt in self.options:
            self.format_list.insert("end", "  " + opt["display"])
        self._log("Parsed, %d formats available" % len(self.options))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
