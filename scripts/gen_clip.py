"""Paid path: image-to-video via a Seedance-compatible endpoint (Volcengine Ark).

Only call this for the handful of "key" shots that actually need real motion —
that's the whole cost-saving idea behind this pipeline. See README for details.
"""
import base64
import os
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import ARK_API_KEY, ARK_BASE_URL, ARK_MODEL_EP


def _image_payload_v2(ref_image_path: str, role: str = "reference_image") -> dict:
    # Seedance 2.x: official examples pass a publicly reachable URL for the
    # reference image; a local file is sent as a base64 data URI instead. If
    # the endpoint rejects that, upload the image somewhere public first and
    # pass that URL.
    with open(ref_image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    ext = os.path.splitext(ref_image_path)[1].lstrip(".").lower() or "png"
    return {
        "type": "image_url",
        "image_url": {"url": f"data:image/{ext};base64,{b64}"},
        "role": role,
    }


def _image_payload_v1(ref_image_path: str) -> dict:
    # Seedance 1.0 series: image_url has no role field.
    with open(ref_image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    ext = os.path.splitext(ref_image_path)[1].lstrip(".").lower() or "png"
    return {
        "type": "image_url",
        "image_url": {"url": f"data:image/{ext};base64,{b64}"},
    }


def create_task(
    prompt: str,
    ref_image_path: str | None = None,
    ratio: str = "9:16",
    dur: int = 5,
    generate_audio: bool = False,
    watermark: bool = False,
) -> str:
    if not ARK_API_KEY or not ARK_MODEL_EP:
        raise RuntimeError("ARK_API_KEY / ARK_MODEL_EP not set — fill them in .env first (see .env.example)")

    is_v1 = ARK_MODEL_EP.startswith("doubao-seedance-1-")

    if is_v1:
        # Seedance 1.0 series: parameters are inlined in the text prompt.
        text = f"{prompt} --resolution 1080p --duration {dur} --camerafixed false --watermark {str(watermark).lower()}"
        content = [{"type": "text", "text": text}]
        if ref_image_path:
            content.append(_image_payload_v1(ref_image_path))
        body = {"model": ARK_MODEL_EP, "content": content}
    else:
        # Seedance 2.x series: parameters are top-level JSON fields.
        content = [{"type": "text", "text": prompt}]
        if ref_image_path:
            content.append(_image_payload_v2(ref_image_path))
        body = {
            "model": ARK_MODEL_EP,
            "content": content,
            "ratio": ratio,
            "duration": dur,
            "generate_audio": generate_audio,
            "watermark": watermark,
        }

    resp = requests.post(
        f"{ARK_BASE_URL}/contents/generations/tasks",
        headers={"Authorization": f"Bearer {ARK_API_KEY}", "Content-Type": "application/json"},
        json=body,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def poll_task(task_id: str, interval: int = 5, timeout: int = 600) -> str:
    deadline = time.time() + timeout
    url = f"{ARK_BASE_URL}/contents/generations/tasks/{task_id}"
    headers = {"Authorization": f"Bearer {ARK_API_KEY}"}
    while time.time() < deadline:
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status")
        if status == "succeeded":
            return data["content"]["video_url"]
        if status == "failed":
            raise RuntimeError(f"generation task failed: {data}")
        time.sleep(interval)
    raise TimeoutError(f"task {task_id} did not finish within {timeout}s")


def download(video_url: str, out_path: str):
    resp = requests.get(video_url, timeout=120)
    resp.raise_for_status()
    with open(out_path, "wb") as f:
        f.write(resp.content)


def generate_clip(prompt: str, out_path: str, ref_image_path: str | None = None, ratio: str = "9:16", dur: int = 5) -> str:
    task_id = create_task(prompt, ref_image_path, ratio, dur)
    print(f"task submitted: {task_id}, waiting for generation...")
    video_url = poll_task(task_id)
    download(video_url, out_path)
    print(f"saved: {out_path}")
    return out_path


if __name__ == "__main__":
    prompt_arg = sys.argv[1]
    out_arg = sys.argv[2]
    ref_arg = sys.argv[3] if len(sys.argv) > 3 else None
    generate_clip(prompt_arg, out_arg, ref_arg)
