# cheap-ai-comic-pipeline

[English](README.md)

一个小而好改的工作流：文本 → 配音 → 画面 → 带字幕的成片，用来做AI漫剧/AI短剧，但不是每个镜头都花钱调用AI生成视频。

## 为什么做这个

行业报道里，AI漫剧的制作成本从低配的约350元/分钟到精品的3000+元/分钟不等，对比传统制作的2000-5000元/分钟。这个差距不是靠什么"更便宜的模型"，核心是**不给每个镜头都生成视频**：先出图、人工确认没问题，只有真正需要"动起来"的少数关键镜头才花钱调用图生视频API。其余镜头——过场、反应镜头、文字卡——都是静态图配合缓慢的平移缩放（Ken Burns效果），跟着配音节奏剪，这部分基本不花钱。

这个工具把这个"分层"思路直接写进了场景脚本的结构里，让它成为默认做法，而不是靠自己每次都记得省着点用。

## 场景怎么生成的

脚本里每个场景选三种模式之一：

| 模式 | 字段 | 成本 | 用在哪 |
|---|---|---|---|
| 复用 | `existing_clip` | 免费 | 开头结尾或者其他已经渲染好的素材 |
| 静态平移缩放 | `image`（+ `pan: "in"/"out"`） | 免费（本地ffmpeg） | 过场、反应镜头——大部分场景都该用这个 |
| AI生成视频 | `prompt`（+ `ref_image`） | 付费（Seedance API） | 真正需要动作的少数关键镜头 |

配音（用免费的 [edge-tts](https://github.com/rany2/edge-tts)）每个场景都会生成，跟画面用哪种模式无关。

## 安装

1. `pip install -r requirements.txt`
2. 确保 `ffmpeg`/`ffprobe` 在系统 `PATH` 里（或者在 `.env` 里设 `FFMPEG_PATH`/`FFPROBE_PATH` 指向便携版）。
3. 把 `.env.example` 复制成 `.env`，填好 `ARK_API_KEY` / `ARK_MODEL_EP`——只有用到 `prompt`（付费）场景才需要，去[火山方舟控制台](https://console.volcengine.com/ark)申请。
4. 按 `examples/example_script.json` 的格式写自己的场景脚本，图片自己准备——仓库里不带任何图片素材。
5. 运行：
   ```
   python pipeline.py examples/example_script.json --name demo
   ```
6. 成片在 `output/demo.mp4`。控制台还会打印这一集里有多少个场景实际触发了付费API调用，方便你一眼看出这条视频花了多少钱。

## 场景脚本格式

```jsonc
{
  "voice": "zh-CN-XiaoyiNeural",   // 任意 edge-tts 音色
  "scenes": [
    {
      "id": "intro",
      "narration": "配音文本",
      "caption": "字幕文本",
      "image": "path/to/still.png",  // 免费模式
      "pan": "in",                   // "in" 或 "out"
      "duration": 5
    },
    {
      "id": "key_shot",
      "narration": "...",
      "caption": "...",
      "prompt": "描述想要的动作",
      "ref_image": "path/to/character_ref.png",
      "duration": 5                  // 付费模式
    },
    {
      "id": "outro",
      "narration": "...",
      "caption": "...",
      "existing_clip": "path/to/already_rendered.mp4"  // 免费，原样复用
    }
  ]
}
```

## 换图生视频后端

`scripts/gen_clip.py` 目前对接的是Seedance兼容接口（火山方舟）。这是单独一个文件，三个函数（`create_task`/`poll_task`/`download`），换成别的图生视频API时，只要保持 `pipeline.py` 调用的 `generate_clip(prompt, out_path, ref_image_path, dur)` 这个签名不变就行。欢迎提PR加其他后端。

## License

MIT，见 [LICENSE](LICENSE)。
