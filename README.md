# 全平台视频下载器 / Universal Video Downloader

一个支持 1000+ 站点（YouTube、抖音、B站、TikTok 等）的视频下载器，带 **aria2 多线程加速**、**代理自动分流**、**自选画质**，以及 **8K / 240帧 AI 增强**。

A video downloader for 1000+ sites (YouTube, TikTok, Bilibili, etc.) with **aria2 multi-thread acceleration**, **automatic proxy routing**, **quality selection**, and **8K / 240fps AI enhancement**.

[中文](#中文) · [English](#english)

---

## 中文

### ✨ 功能特性

- 🌍 **全平台**：YouTube / 抖音 / B站 / TikTok 等 1000+ 站点
- ⚡ **aria2 加速**：16 线程分段下载，比普通下载快 3~10 倍
- 🛡️ **代理自动分流**：国外站点（YouTube 等）自动走本机代理，国内站点（B站、抖音）自动直连
- 🎞️ **自选画质**：360p ~ 8K，自动列出可用格式，选最高画质
- 🔥 **AI 增强**：源没有 8K 时用 Real-ESRGAN 超分到 8K；源没有 240帧时用 RIFE 插帧到 240fps
- 🖥️ **中英文双语**：`DiskCleaner 风格`的现代界面
- 🧩 **配套浏览器扩展**（`extension/` 目录）：Chrome/Edge 都能装，点图标自动解析当前页面的视频，直接下载到系统下载文件夹；m3u8 流媒体一键复制链接丢给桌面版下载

### 🧩 浏览器扩展（Chrome / Edge）

1. 打开 `extension` 文件夹（或下载扩展 zip 解压）
2. Chrome/Edge 地址栏输入 `chrome://extensions` 回车
3. 右上角打开**「开发者模式」**
4. 点**「加载已解压的扩展程序」** → 选择 `extension` 文件夹
5. 打开任意视频页面 → 点工具栏的扩展图标 → 自动解析 → 点「下载」

> 直接下载的 mp4/webm 会存到系统默认下载文件夹；m3u8 流媒体请点「复制」，粘贴到桌面版下载器处理。点条目上的 💻 按钮可把链接直接发给**桌面版程序**（需先打开桌面版），由桌面版下载到它自己的下载目录。

### 📦 使用方法

**方式一：直接下载（推荐）**

下载 Release 中的 exe，并确保 `tools` 目录与 exe 同级（包含 yt-dlp、ffmpeg、aria2 等工具）。

**方式二：从源码运行**

需要 Python 3.8+（自带 tkinter）：

```bash
python main.py       # 中文
python main_en.py    # English
```

### 🧰 工具依赖（tools 目录）

| 工具 | 用途 | 来源 |
|------|------|------|
| yt-dlp.exe | 视频解析 | https://github.com/yt-dlp/yt-dlp/releases |
| ffmpeg.exe / ffprobe.exe | 合并 / 转码 / 拆帧 | https://github.com/BtbN/FFmpeg-Builds/releases |
| aria2c.exe | 多线程加速下载 | https://github.com/aria2/aria2/releases |
| realesrgan-ncnn-vulkan.exe | 8K AI 超分 | https://github.com/xinntao/Real-ESRGAN/releases |
| rife-ncnn-vulkan.exe + models | 240帧 AI 插帧 | https://github.com/nihui/rife-ncnn-vulkan/releases |

### ⚙️ 代理配置

默认代理 `socks5://127.0.0.1:10808`（v2rayN 默认）。如需修改，编辑 `config.py` 的 `DEFAULT_PROXY`。

### 📁 下载文件保存位置

下载的视频默认保存到系统的 **「下载」文件夹**（`C:\Users\<用户名>\Downloads`），启动时自动创建，无需手动建目录。

- 下载完成后会弹窗显示完整路径，也可点击界面右下角 **「打开下载文件夹」** 按钮直接定位。
- 若系统「下载」文件夹不可用（如被锁定），会自动回退到程序目录下的 `downloads` 子目录。

### 🛡️ 说明

- AI 增强（8K / 240帧）需要 **独立显卡（Vulkan）**，且极慢（1 分钟视频约需几十分钟）
- 部分站点高清格式需要登录 cookie，可参考 yt-dlp 的 cookie 配置

---

## English

### ✨ Features

- 🌍 **Universal**: YouTube / TikTok / Bilibili and 1000+ sites
- ⚡ **aria2 acceleration**: 16-thread segmented download, 3~10x faster
- 🛡️ **Auto proxy routing**: foreign sites (YouTube, etc.) go through local proxy; domestic sites go direct
- 🎞️ **Quality selection**: 360p ~ 8K, pick the highest available
- 🔥 **AI enhancement**: upscale to 8K with Real-ESRGAN when not native; interpolate to 240fps with RIFE
- 🖥️ **Bilingual UI**: Chinese & English
- 🧩 **Browser extension** (`extension/`): load in Chrome/Edge, click the icon to scan the current page for videos and download directly to your Downloads folder; copy m3u8 links for the desktop app

### 📦 Usage

**Option 1: download (recommended)**

Download the exe from Releases, keeping the `tools` folder next to it.

**Option 2: run from source**

Requires Python 3.8+ (with tkinter):

```bash
python main.py       # Chinese
python main_en.py    # English
```

### 🧰 Tool dependencies (`tools/`)

| Tool | Purpose | Source |
|------|---------|--------|
| yt-dlp.exe | Parsing | https://github.com/yt-dlp/yt-dlp/releases |
| ffmpeg.exe / ffprobe.exe | Merge / transcode / split frames | https://github.com/BtbN/FFmpeg-Builds/releases |
| aria2c.exe | Multi-thread download | https://github.com/aria2/aria2/releases |
| realesrgan-ncnn-vulkan.exe | 8K AI upscale | https://github.com/xinntao/Real-ESRGAN/releases |
| rife-ncnn-vulkan.exe + models | 240fps AI interpolation | https://github.com/nihui/rife-ncnn-vulkan/releases |

### ⚙️ Proxy

Default proxy `socks5://127.0.0.1:10808` (v2rayN default). Edit `config.py` to change.

### 📁 Where downloads go

Videos are saved to your system **Downloads** folder (`C:\Users\<username>\Downloads`), created automatically — no manual folder setup needed.

- A dialog shows the full path when finished; you can also click **"Open Folder"** (bottom-right) to jump there.
- If the system Downloads folder is unavailable, it falls back to a `downloads` subfolder next to the app.

### 🛡️ Notes

- AI enhancement (8K / 240fps) requires a Vulkan-capable GPU and is very slow
- Some sites require login cookies for HD formats

### 📄 License

MIT License
