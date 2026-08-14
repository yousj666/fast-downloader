# -*- coding: utf-8 -*-
"""AI 增强引擎：8K 超分（Real-ESRGAN）+ 240帧插帧（RIFE）"""

import os
import re
import shutil
import subprocess
import config


def _run(cmd, timeout=None):
    return subprocess.run(
        cmd, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
        timeout=timeout,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )


def _get_fps(video_path):
    try:
        r = _run([config.FFPROBE, "-v", "error", "-select_streams", "v:0",
                  "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", video_path], 30)
        m = re.search(r"(\d+)/(\d+)", r.stdout.strip())
        if m:
            return float(m.group(1)) / float(m.group(2))
    except Exception:  # noqa: BLE001
        pass
    return 30.0


def _get_height(video_path):
    try:
        r = _run([config.FFPROBE, "-v", "error", "-select_streams", "v:0",
                  "-show_entries", "stream=height", "-of", "csv=p=0", video_path], 30)
        h = r.stdout.strip()
        return int(h) if h.isdigit() else 0
    except Exception:  # noqa: BLE001
        return 0


def _split_frames(video_path, frames_dir):
    """FFmpeg 拆帧，返回帧率"""
    fps = _get_fps(video_path)
    r = _run([config.FFMPEG, "-i", video_path, "-vf", "fps=%s" % fps,
              os.path.join(frames_dir, "frame_%08d.png"), "-y"], 3600)
    if r.returncode != 0:
        raise Exception("拆帧失败")
    return fps


def _merge_frames(frames_dir, output_path, fps):
    """FFmpeg 合成视频（无音频）"""
    r = _run([config.FFMPEG, "-framerate", str(fps),
              "-i", os.path.join(frames_dir, "frame_%08d.png"),
              "-c:v", "libx264", "-crf", "18", "-preset", "medium",
              "-pix_fmt", "yuv420p", "-y", output_path], 7200)
    if r.returncode != 0:
        raise Exception("合成失败")


def _mux_audio(video_no_audio, audio_src, output_path):
    """把原视频的音频合并回增强后的视频"""
    r = _run([config.FFMPEG, "-i", video_no_audio, "-i", audio_src,
              "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "copy", "-c:a", "aac",
              "-b:a", "192k", "-shortest", "-y", output_path], 7200)
    if r.returncode != 0:
        # 若无音频流，直接改名
        shutil.copyfile(video_no_audio, output_path)
    return output_path


# ── 8K 超分（Real-ESRGAN）────────────────────────────────
def upscale_video(input_video, target_height=4320, progress_callback=None, status_callback=None):
    """把视频超分到目标高度（8K=4320）"""
    if not os.path.isfile(config.REALESRGAN):
        return {"success": False, "error": "Real-ESRGAN 未找到"}

    src_h = _get_height(input_video) or 1080
    scale = 4 if target_height >= src_h * 3 else 2

    base = os.path.splitext(os.path.basename(input_video))[0]
    work = os.path.join(config.DOWNLOAD_DIR, "_ai_" + base)
    frames = os.path.join(work, "frames")
    out_frames = os.path.join(work, "up")
    os.makedirs(frames, exist_ok=True)
    os.makedirs(out_frames, exist_ok=True)

    try:
        if status_callback:
            status_callback("拆帧中…")
        fps = _split_frames(input_video, frames)
        flist = sorted(f for f in os.listdir(frames) if f.endswith(".png"))
        total = len(flist)

        if status_callback:
            status_callback("AI 超分 %dx 中… 共 %d 帧（速度取决于显卡）" % (scale, total))

        for i, fname in enumerate(flist):
            r = _run([config.REALESRGAN, "-i", os.path.join(frames, fname),
                      "-o", os.path.join(out_frames, fname),
                      "-n", "realesrgan-x4plus", "-s", str(scale), "-f", "png"], 300)
            if r.returncode != 0:
                return {"success": False, "error": "超分失败于第 %d 帧" % (i + 1)}
            if progress_callback:
                progress_callback((i + 1) / total * 100)
            if status_callback and (i + 1) % 5 == 0:
                status_callback("AI 超分中… %d/%d 帧 (%.0f%%)" % (i + 1, total, (i + 1) / total * 100))

        tmp = os.path.join(work, "up_no_audio.mp4")
        if status_callback:
            status_callback("合成增强视频…")
        _merge_frames(out_frames, tmp, fps)
        out = os.path.join(config.DOWNLOAD_DIR, "%s_%s.mp4" % (base, "8K" if target_height >= 4320 else "AI"))
        _mux_audio(tmp, input_video, out)
        return {"success": True, "output": out, "frames": total, "scale": scale}
    except Exception as e:  # noqa: BLE001
        return {"success": False, "error": str(e)}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ── 240帧插帧（RIFE）─────────────────────────────────────
def interpolate_video(input_video, target_fps=240, progress_callback=None, status_callback=None):
    """把视频插帧到目标帧率（240fps）"""
    if not os.path.isfile(config.RIFE):
        return {"success": False, "error": "RIFE 未找到，请将 rife-ncnn-vulkan 放入 tools/"}

    src_fps = _get_fps(input_video)
    # 需要 2x 插帧的次数：60→240 需 2 次，30→240 需 3 次
    import math
    times = max(1, math.ceil(math.log2(target_fps / src_fps)))

    base = os.path.splitext(os.path.basename(input_video))[0]
    work = os.path.join(config.DOWNLOAD_DIR, "_ai_" + base)
    os.makedirs(work, exist_ok=True)
    cur_frames = os.path.join(work, "frames0")
    os.makedirs(cur_frames, exist_ok=True)

    try:
        if status_callback:
            status_callback("拆帧中…")
        _split_frames(input_video, cur_frames)

        cur = cur_frames
        for t in range(times):
            nxt = os.path.join(work, "frames%d" % (t + 1))
            os.makedirs(nxt, exist_ok=True)
            if status_callback:
                status_callback("AI 插帧 2x 中… 第 %d/%d 轮（速度取决于显卡）" % (t + 1, times))
            rife_model = os.path.join(config.TOOLS_DIR, "rife-v4")
            r = _run([config.RIFE, "-i", cur, "-o", nxt, "-m", rife_model], 7200)
            if r.returncode != 0:
                return {"success": False, "error": "插帧失败于第 %d 轮" % (t + 1)}
            if progress_callback:
                progress_callback((t + 1) / times * 100)
            cur = nxt

        final_fps = src_fps * (2 ** times)
        tmp = os.path.join(work, "ip_no_audio.mp4")
        if status_callback:
            status_callback("合成 %sfps 视频…" % int(final_fps))
        _merge_frames(cur, tmp, final_fps)
        out = os.path.join(config.DOWNLOAD_DIR, "%s_%sfps.mp4" % (base, int(final_fps)))
        _mux_audio(tmp, input_video, out)
        return {"success": True, "output": out, "target_fps": int(final_fps), "times": times}
    except Exception as e:  # noqa: BLE001
        return {"success": False, "error": str(e)}
    finally:
        shutil.rmtree(work, ignore_errors=True)
