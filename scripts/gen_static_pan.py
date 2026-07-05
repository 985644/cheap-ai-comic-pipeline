"""Free path: turn a single static image into a video clip with a Ken-Burns
style pan/zoom, entirely locally via ffmpeg — no generation API call at all.

This is the actual cost lever of the pipeline: industry write-ups on cheap
AI motion-comics consistently point out that only a minority of shots need
real AI-generated motion (gen_clip.py); everything else — establishing
shots, reaction beats, text-card transitions — can be a still image that
slowly zooms/pans, which costs nothing and looks fine when cut fast.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import FFMPEG


def generate_static_pan(
    image_path: str,
    out_path: str,
    dur: float = 5,
    direction: str = "in",
    width: int = 720,
    height: int = 1280,
    fps: int = 25,
) -> str:
    if direction not in ("in", "out"):
        raise ValueError("direction must be 'in' or 'out'")

    frames = max(1, int(dur * fps))
    if direction == "in":
        zoom_expr = "min(zoom+0.0015,1.3)"
    else:
        zoom_expr = "if(eq(on,1),1.3,max(zoom-0.0015,1.0))"

    # Upscale before zoompan first: zoompan operates on the decoded frame size,
    # and small source images zoom/pan jitter noticeably without this.
    vf = (
        "scale=8000:-1,"
        f"zoompan=z='{zoom_expr}':d={frames}:s={width}x{height}:fps={fps},"
        "format=yuv420p"
    )

    subprocess.run(
        [
            FFMPEG, "-y",
            "-loop", "1", "-i", image_path,
            "-vf", vf,
            "-t", str(dur),
            "-r", str(fps),
            out_path,
        ],
        check=True,
    )
    return out_path


if __name__ == "__main__":
    image_arg = sys.argv[1]
    out_arg = sys.argv[2]
    dur_arg = float(sys.argv[3]) if len(sys.argv) > 3 else 5
    direction_arg = sys.argv[4] if len(sys.argv) > 4 else "in"
    generate_static_pan(image_arg, out_arg, dur_arg, direction_arg)
    print(f"saved: {out_arg}")
