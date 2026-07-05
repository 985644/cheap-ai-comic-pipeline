import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import ASSETS_DIR, FFMPEG, FFPROBE


def get_duration(path: str) -> float:
    out = subprocess.check_output(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "json", path]
    )
    return float(json.loads(out)["format"]["duration"])


def has_audio_stream(path: str) -> bool:
    out = subprocess.check_output(
        [FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path]
    )
    return bool(out.strip())


def normalize_resolution(video_path: str, out_path: str, width: int = 720, height: int = 1280):
    """Different sources may have different resolutions; scale+pad to a common
    size before concatenating, otherwise concat can glitch or break subtitles."""
    subprocess.run(
        [
            FFMPEG, "-y", "-i", video_path,
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1",
            "-c:v", "libx264", "-c:a", "copy",
            out_path,
        ],
        check=True,
    )


def mux_narration(video_path: str, narration_path: str, out_path: str):
    """Mix the narration track onto the clip; if the clip already has its own
    audio, duck it to 20% under the narration, otherwise use narration alone."""
    if has_audio_stream(video_path):
        subprocess.run(
            [
                FFMPEG, "-y",
                "-i", video_path,
                "-i", narration_path,
                "-filter_complex",
                "[0:a]volume=0.2[a0];[1:a]volume=1.0[a1];[a0][a1]amix=inputs=2:duration=first[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-shortest",
                out_path,
            ],
            check=True,
        )
    else:
        subprocess.run(
            [
                FFMPEG, "-y",
                "-i", video_path,
                "-i", narration_path,
                "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-shortest",
                out_path,
            ],
            check=True,
        )


def concat_clips(clip_paths: list[str], out_path: str):
    list_file = os.path.join(ASSETS_DIR, "_concat_list.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for p in clip_paths:
            f.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run(
        [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", out_path],
        check=True,
    )
    os.remove(list_file)


def burn_subtitle(video_path: str, srt_path: str, out_path: str):
    srt_escaped = srt_path.replace("\\", "/").replace(":", r"\:")
    subprocess.run(
        [
            FFMPEG, "-y", "-i", video_path,
            "-vf", f"subtitles='{srt_escaped}':force_style='FontName=Microsoft YaHei,FontSize=16,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=2,Alignment=2,MarginV=60'",
            "-c:a", "copy",
            out_path,
        ],
        check=True,
    )


if __name__ == "__main__":
    # usage: assemble.py clip1.mp4 clip2.mp4 ... out.mp4
    *clips, out = sys.argv[1:]
    concat_clips(clips, out)
    print(f"merged: {out}")
