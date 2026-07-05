"""Script in (JSON) -> voiceover + visuals -> concatenated, subtitled video out.

Each scene picks one of three cost tiers (see README for the full explanation):

  1. "existing_clip": reuse a file you already have — free.
  2. "image" (+ optional "pan": "in"/"out"): still image with a local
     Ken-Burns zoom/pan via ffmpeg — free, no API call.
  3. "prompt" (+ optional "ref_image"): real AI-generated video via the
     Seedance-compatible image-to-video API — costs money, use it sparingly
     for the shots that actually need motion.

See assets/scene_script.example.json for the schema.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import ASSETS_DIR, OUTPUT_DIR
from scripts.assemble import burn_subtitle, concat_clips, get_duration, mux_narration, normalize_resolution
from scripts.gen_clip import generate_clip
from scripts.gen_static_pan import generate_static_pan
from scripts.tts import synth
import asyncio


def seconds_to_srt_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int((t - int(t)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(scenes, durations, out_path):
    lines = []
    t = 0.0
    for i, (scene, dur) in enumerate(zip(scenes, durations), 1):
        start, end = t, t + dur
        lines.append(str(i))
        lines.append(f"{seconds_to_srt_time(start)} --> {seconds_to_srt_time(end)}")
        lines.append(scene.get("caption", scene["narration"]))
        lines.append("")
        t = end
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def run(script_path: str, project_name: str):
    with open(script_path, encoding="utf-8") as f:
        data = json.load(f)

    voice = data.get("voice", "zh-CN-XiaoyiNeural")
    scenes = data["scenes"]

    work_dir = os.path.join(ASSETS_DIR, project_name)
    os.makedirs(work_dir, exist_ok=True)

    final_clips = []
    durations = []
    paid_calls = 0
    for scene in scenes:
        sid = scene["id"]
        print(f"=== scene {sid} ===")

        narration_path = os.path.join(work_dir, f"{sid}_narration.mp3")
        asyncio.run(synth(scene["narration"], narration_path, voice))

        raw_clip_path = os.path.join(work_dir, f"{sid}_raw.mp4")
        if scene.get("existing_clip"):
            raw_clip_path = scene["existing_clip"]
        elif os.path.exists(raw_clip_path) and os.path.getsize(raw_clip_path) > 0:
            print(f"{sid} already generated, reusing: {raw_clip_path}")
        elif scene.get("image"):
            generate_static_pan(
                scene["image"], raw_clip_path,
                dur=scene.get("duration", 5),
                direction=scene.get("pan", "in"),
            )
        else:
            generate_clip(
                scene["prompt"], raw_clip_path,
                ref_image_path=scene.get("ref_image"),
                dur=scene.get("duration", 5),
            )
            paid_calls += 1

        norm_path = os.path.join(work_dir, f"{sid}_norm.mp4")
        normalize_resolution(raw_clip_path, norm_path)

        muxed_path = os.path.join(work_dir, f"{sid}_muxed.mp4")
        mux_narration(norm_path, narration_path, muxed_path)

        final_clips.append(muxed_path)
        durations.append(get_duration(muxed_path))

    concat_path = os.path.join(work_dir, "_concat.mp4")
    concat_clips(final_clips, concat_path)

    srt_path = os.path.join(work_dir, "captions.srt")
    build_srt(scenes, durations, srt_path)

    out_path = os.path.join(OUTPUT_DIR, f"{project_name}.mp4")
    burn_subtitle(concat_path, srt_path, out_path)

    print(f"\ndone: {out_path}")
    print(f"paid generation API calls: {paid_calls} / {len(scenes)} scenes")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("script", help="path to the scene script JSON")
    parser.add_argument("--name", required=True, help="project name, used for the output filename and working folder")
    args = parser.parse_args()
    run(args.script, args.name)
