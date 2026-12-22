#!/usr/bin/env python3
"""Send the approved StockVersity image file to Telegram without regenerating it."""
import json, os, urllib.request
from pathlib import Path

IMAGE = Path(__file__).resolve().parent / "StockVersity_Handwritten_AfterMarket_22Dec2026_original.png"
if not IMAGE.is_file():
    raise SystemExit("Missing reports/StockVersity_Handwritten_AfterMarket_22Dec2026_original.png. Upload the approved JPEG unchanged.")

token = os.environ["TELEGRAM_BOT_TOKEN"]
chat = os.environ["TELEGRAM_CHAT_ID"]
boundary = "----StockVersityOriginalImageUpload"
caption = "📊 StockVersity After-Market Report"
parts = []
for key, value in (("chat_id", chat), ("caption", caption)):
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n".encode()
    )
parts.append(
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{IMAGE.name}\"\r\nContent-Type: image/png\r\n\r\n".encode()
    + IMAGE.read_bytes() + b"\r\n"
)
body = b"".join(parts) + f"--{boundary}--\r\n".encode()
request = urllib.request.Request(
    f"https://api.telegram.org/bot{token}/sendPhoto",
    data=body,
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    method="POST",
)
with urllib.request.urlopen(request, timeout=60) as response:
    result = json.loads(response.read().decode("utf-8"))
if not result.get("ok"):
    raise SystemExit("Telegram did not confirm photo delivery.")
print("Original approved PNG delivered to Telegram as a photo.")
