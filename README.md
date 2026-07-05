# cheap-ai-comic-pipeline

[中文说明](README.zh-CN.md)

A small, hackable pipeline for producing AI motion-comics / short dramas
(text → voiceover → visuals → subtitled video) without paying to
AI-generate every single shot.

## Why this exists

Reporting on the AI motion-comic ("AI漫剧") boom in China puts production
costs anywhere from ~¥350/minute on the cheap end up to ¥3000+/minute for
premium output — against ¥2000-5000/minute for traditional production.
The gap isn't a magic cheaper model. It comes down to **not generating video
for every shot**: teams generate a still image first, get it approved, and
only spend a real image-to-video API call on the handful of shots that
actually need motion. Everything else — establishing shots, reaction beats,
text-card transitions — is a still image with a slow pan/zoom, cut to the
beat of the voiceover. That's basically free.

This pipeline encodes that split directly into the scene schema so it's the
default, not something you have to remember to do.

## How a scene gets made

Each scene in the script picks one of three modes:

| Mode | Field | Cost | Use for |
|---|---|---|---|
| Reuse | `existing_clip` | free | intro/outro or anything you already rendered |
| Static pan | `image` (+ `pan: "in"/"out"`) | free (local ffmpeg) | establishing shots, reaction beats, transitions — most of your scenes |
| AI video | `prompt` (+ `ref_image`) | paid (Seedance API) | the few shots that need real motion |

Voiceover (via [edge-tts](https://github.com/rany2/edge-tts), free) is
generated for every scene regardless of which visual mode it uses.

## Setup

1. `pip install -r requirements.txt`
2. Make sure `ffmpeg`/`ffprobe` are on your `PATH` (or set `FFMPEG_PATH`/`FFPROBE_PATH` in `.env`).
3. Copy `.env.example` to `.env` and fill in `ARK_API_KEY` / `ARK_MODEL_EP` — only needed if you use any `prompt` (paid) scenes. Get these from the [Volcengine Ark console](https://console.volcengine.com/ark).
4. Write a scene script (see `examples/example_script.json` for the schema) and supply your own images — none are bundled with this repo.
5. Run:
   ```
   python pipeline.py examples/example_script.json --name demo
   ```
6. Output lands in `output/demo.mp4`. The console also prints how many scenes actually triggered a paid API call, so you can see your cost-per-video at a glance.

## Scene script schema

```jsonc
{
  "voice": "zh-CN-XiaoyiNeural",   // any edge-tts voice
  "scenes": [
    {
      "id": "intro",
      "narration": "text that gets spoken",
      "caption": "text burned into the subtitle track",
      "image": "path/to/still.png",  // free mode
      "pan": "in",                   // "in" or "out"
      "duration": 5
    },
    {
      "id": "key_shot",
      "narration": "...",
      "caption": "...",
      "prompt": "description of the motion you want",
      "ref_image": "path/to/character_ref.png",
      "duration": 5                  // paid mode
    },
    {
      "id": "outro",
      "narration": "...",
      "caption": "...",
      "existing_clip": "path/to/already_rendered.mp4"  // free, reused as-is
    }
  ]
}
```

## Swapping the video-gen backend

`scripts/gen_clip.py` currently targets a Seedance-compatible endpoint
(Volcengine Ark). It's a single file with three functions
(`create_task` / `poll_task` / `download`) — swap it for another
image-to-video API by keeping the same `generate_clip(prompt, out_path,
ref_image_path, dur)` signature that `pipeline.py` calls. PRs adding
alternative backends are welcome.

## License

MIT — see [LICENSE](LICENSE).
