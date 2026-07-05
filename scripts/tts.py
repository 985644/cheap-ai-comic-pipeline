import asyncio
import sys

import edge_tts


async def synth(text: str, out_path: str, voice: str = "zh-CN-XiaoyiNeural", rate: str = "-5%"):
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(out_path)


if __name__ == "__main__":
    text = sys.argv[1]
    out_path = sys.argv[2]
    voice = sys.argv[3] if len(sys.argv) > 3 else "zh-CN-XiaoyiNeural"
    asyncio.run(synth(text, out_path, voice))
    print(f"saved: {out_path}")
