import base64
import json
import os
import urllib.request
def analyze_image(image_bytes: bytes, prompt: str) -> str | None:
    model = os.environ.get("FRIDAY_VISION_MODEL", "llava:7b")
    if not model:
        return None

    data = image_bytes

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "images": [base64.b64encode(data).decode("utf-8")],
    }

    try:
        request = urllib.request.Request(
            "http://localhost:11434/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
    except Exception:
        return None

    try:
        parsed = json.loads(body)
    except Exception:
        return None

    reply = str(parsed.get("response", "")).strip()
    return reply or None
