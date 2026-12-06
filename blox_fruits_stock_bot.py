"""
Blox Fruits Stock Bot - Bản Tối Giản (Phong cách Vulcan)
- 2 khung sạch gọn: Current Normal Stock & Current Mirage Stock (tự ẩn Rocket & Spin)
- Tự động gắn ảnh thật của từng trái ác quỷ ngay trong khung
- Chống lỗi báo ảo bằng mỏ neo dữ liệu + 4 nguồn dự phòng
"""

import io
import json
import math
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

import requests
from PIL import Image, ImageDraw, ImageFont

# Bảng giá Beli chuẩn
FRUITS_PRICE = {
    "Rocket": "5,000",      "Spin": "7,500",        "Blade": "30,000",
    "Spring": "60,000",     "Bomb": "80,000",       "Smoke": "100,000",
    "Spike": "180,000",     "Flame": "250,000",     "Ice": "350,000",
    "Sand": "420,000",      "Dark": "500,000",      "Eagle": "550,000",
    "Diamond": "600,000",   "Light": "650,000",     "Rubber": "750,000",
    "Ghost": "940,000",     "Magma": "960,000",     "Quake": "1,000,000",
    "Buddha": "1,200,000",  "Love": "1,300,000",    "Creation": "1,400,000",
    "Spider": "1,500,000",  "Sound": "1,700,000",   "Phoenix": "1,800,000",
    "Portal": "1,900,000",  "Rumble": "2,100,000",  "Pain": "2,300,000",
    "Blizzard": "2,400,000","Gravity": "2,500,000", "Mammoth": "2,700,000",
    "T-Rex": "2,700,000",   "Dough": "2,800,000",   "Shadow": "2,900,000",
    "Venom": "3,000,000",   "Control": "3,200,000", "Gas": "3,200,000",
    "Spirit": "3,400,000",  "Leopard": "5,000,000", "Tiger": "5,000,000",
    "Yeti": "5,000,000",    "Kitsune": "8,000,000", "Dragon": "15,000,000",
}

ALIASES = {
    "chop": "Blade", "falcon": "Eagle", "barrier": "Creation",
    "revive": "Ghost", "door": "Portal", "string": "Spider",
    "paw": "Pain", "soul": "Spirit", "trex": "T-Rex", "t rex": "T-Rex",
}

# (Tùy chọn) Nếu bạn có Custom Emoji trên server Discord, dán vào đây. Ví dụ: "Spring": "<:Spring:123456789>"
CUSTOM_EMOJIS = {}

# Đổi thành True nếu muốn mỗi đợt đều ping @everyone
PING_EVERYONE = False
RARE_PING_FRUITS = {"Buddha", "Portal", "Dough", "T-Rex", "Gas", "Leopard", "Tiger", "Yeti", "Kitsune", "Dragon"}

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA})


def normalize_name(raw: str) -> str | None:
    cleaned = re.sub(r"\b(?:fruit|blox\s*fruit)\b", "", raw, flags=re.I).strip().lower()
    if cleaned in ALIASES:
        return ALIASES[cleaned]
    for name in FRUITS_PRICE:
        if cleaned == name.lower():
            return name
    return None


def fetch_text(url: str, timeout: int = 20) -> str:
    try:
        r = SESSION.get(url, timeout=timeout)
        if r.status_code == 200 and r.text and "Just a moment..." not in r.text:
            return r.text
    except Exception:
        pass
    try:
        res = subprocess.run(["curl", "-sL", "--max-time", str(timeout), "-A", UA, url],
                             capture_output=True, text=True, check=False)
        if res.stdout and "Just a moment..." not in res.stdout:
            return res.stdout
    except Exception:
        pass
    return ""


def extract_block_fruits(block: str) -> list[str]:
    """Chỉ nhận khối stock thật có mỏ neo Rocket + giá/Spin để chống báo ảo."""
    if not block or not re.search(r"\bRocket\b.{0,120}(?:5[,\.]?000|5\.0K|Spin)", block, re.I | re.S):
        return []

    start = re.search(r"\bRocket\b", block, re.I)
    trimmed = block[start.start():] if start else block

    names = sorted(list(FRUITS_PRICE.keys()) + list(ALIASES.keys()), key=len, reverse=True)
    regex = r"\b(" + "|".join(re.escape(n) for n in names) + r")\b"

    found = []
    for m in re.finditer(regex, trimmed, re.I):
        fruit = normalize_name(m.group(1))
        if not fruit or fruit in found:
            continue
        ctx = trimmed[max(0, m.start() - 50):min(len(trimmed), m.end() + 140)]
        if re.search(r"(?:\d{1,2},\d{3}|\b\d{4,8}\b|\b\d+(?:\.\d+)?[KM]\b|Natural|Elemental|Beast|Beli|Common|Uncommon|Rare|Legendary|Mythical)", ctx, re.I):
            found.append(fruit)

    return found if 3 <= len(found) <= 12 else []


def parse_stock_markdown(md: str) -> tuple[list[str], list[str]]:
    normal, mirage = [], []

    for m in re.finditer(r"(?:^|\n|#|\*)\s*Normal(?:\s+Stock|\s+Dealer)?\b", md, re.I):
        seg = md[m.end():m.end() + 4500]
        stop = re.search(r"(?:Next\s+re(?:set|stock)|Resets\s+every|Mirage(?:\s+Stock|\s+Dealer)?\s*\n|Previous)", seg, re.I)
        if stop and stop.start() > 40:
            seg = seg[:stop.start()]
        fruits = extract_block_fruits(seg)
        if fruits:
            normal = fruits
            break

    for m in re.finditer(r"(?:^|\n|#|\*)\s*(?:Mirage|Advanced)(?:\s+Stock|\s+Dealer)?\b", md, re.I):
        seg = md[m.end():m.end() + 5500]
        stop = re.search(r"(?:Next\s+re(?:set|stock)|Resets\s+every|Previous|About\s+Blox)", seg, re.I)
        if stop and stop.start() > 40:
            seg = seg[:stop.start()]
        fruits = extract_block_fruits(seg)
        if fruits:
            mirage = fruits
            break

    return normal, mirage


def get_stock() -> tuple[list[str], list[str]]:
    urls = [
        "https://r.jina.ai/https://fruityblox.com/stock",
        "https://r.jina.ai/https://bloxfruitsvalues.com/stock",
        "https://r.jina.ai/https://bloxfruitscalc.com/stock",
        "https://r.jina.ai/https://www.gamersberg.com/blox-fruits/stock",
    ]
    normal, mirage = [], []
    for url in urls:
        md = fetch_text(url)
        if len(md) < 300:
            continue
        n, m = parse_stock_markdown(md)
        if n and not normal:
            normal = n
        if m and not mirage:
            mirage = m
        if normal and mirage:
            break

    # Nguồn dự phòng cuối từ Blox Fruits Wiki API nếu Normal vẫn trống
    if not normal:
        raw = fetch_text("https://blox-fruits.fandom.com/api.php?action=parse&page=Template:CurrentStock&prop=links&format=json", 15)
        if raw:
            try:
                links = json.loads(raw).get("parse", {}).get("links", [])
                wiki_fruits = []
                for item in links:
                    f = normalize_name(item.get("*", ""))
                    if f and f not in wiki_fruits:
                        wiki_fruits.append(f)
                if 2 <= len(wiki_fruits) <= 10:
                    normal = wiki_fruits
            except Exception:
                pass

    return normal, mirage


def fetch_fruit_icons(fruits: list[str]) -> dict[str, Image.Image]:
    """Lấy icon PNG thật của từng trái từ Blox Fruits Wiki."""
    if not fruits:
        return {}
    urls = {}
    try:
        q = requests.utils.quote("|".join(fruits))
        r = SESSION.get(
            f"https://blox-fruits.fandom.com/api.php?action=query&titles={q}&prop=pageimages&pithumbsize=128&redirects=1&format=json",
            timeout=15,
        ).json()
        redirects = {x["to"]: x["from"] for x in r.get("query", {}).get("redirects", [])}
        for page in r.get("query", {}).get("pages", {}).values():
            thumb = page.get("thumbnail", {}).get("source")
            if thumb:
                orig = redirects.get(page.get("title", ""), page.get("title", ""))
                name = normalize_name(orig) or normalize_name(page.get("title", ""))
                if name:
                    urls[name] = thumb
    except Exception:
        pass

    icons = {}
    for fruit, url in urls.items():
        try:
            resp = SESSION.get(url, timeout=10)
            if resp.status_code == 200:
                icons[fruit] = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        except Exception:
            pass
    return icons


def make_icon_strip(fruits: list[str], icons: dict[str, Image.Image]) -> bytes | None:
    """Vẽ dải ảnh icon trái gọn gàng trùng màu nền tối của khung Discord."""
    if not fruits:
        return None

    bg = (43, 45, 49, 255)       # Màu nền tối chuẩn Discord Embed (#2B2D31)
    tile_bg = (30, 31, 34, 255)  # Màu ô nhỏ bên trong (#1E1F22)
    cols = min(len(fruits), 5)
    rows = math.ceil(len(fruits) / cols)
    cell_w, cell_h, gap, pad = 94, 96, 10, 8

    w = pad * 2 + cols * cell_w + (cols - 1) * gap
    h = pad * 2 + rows * cell_h + (rows - 1) * gap
    canvas = Image.new("RGBA", (w, h), bg)
    draw = ImageDraw.Draw(canvas)

    font = ImageFont.load_default()
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        if os.path.exists(path):
            font = ImageFont.truetype(path, 13)
            break

    for idx, fruit in enumerate(fruits):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + gap)
        y0 = pad + r * (cell_h + gap)
        draw.rounded_rectangle([(x0, y0), (x0 + cell_w, y0 + cell_h)], radius=10, fill=tile_bg)

        icon = icons.get(fruit)
        if icon:
            im = icon.copy()
            im.thumbnail((60, 60), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + 8 + (60 - im.height) // 2), im)

        bb = draw.textbbox((0, 0), fruit, font=font)
        tw = bb[2] - bb[0]
        draw.text((x0 + (cell_w - tw) // 2, y0 + 73), fruit, fill=(242, 243, 245), font=font)

    buf = io.BytesIO()
    canvas.convert("RGB").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def format_lines(fruits: list[str]) -> str:
    if not fruits:
        return "_Đang cập nhật..._"
    lines = []
    for f in fruits:
        icon = CUSTOM_EMOJIS.get(f, "🍏")
        price = FRUITS_PRICE.get(f, "?")
        lines.append(f"{icon} **{f}** • 💲 `{price}`")
    return "\n".join(lines)


def send_discord(webhook_url: str, normal_raw: list[str], mirage_raw: list[str]) -> None:
    # Ẩn Rocket & Spin giống bảng mẫu Vulcan
    normal = [f for f in normal_raw if f not in ("Rocket", "Spin")] or normal_raw
    mirage = [f for f in mirage_raw if f not in ("Rocket", "Spin")] or mirage_raw

    if not normal and not mirage:
        print("❌ Không lấy được dữ liệu hợp lệ -> Hủy gửi.")
        sys.exit(1)

    utc_now = datetime.now(timezone.utc)
    base = utc_now.replace(minute=0, second=0, microsecond=0)
    next_normal_ts = int((base + timedelta(hours=4 - (utc_now.hour % 4))).timestamp())
    next_mirage_ts = int((base + timedelta(hours=2 - (utc_now.hour % 2))).timestamp())

    all_fruits = list(dict.fromkeys(normal + mirage))
    icons = fetch_fruit_icons(all_fruits)
    normal_png = make_icon_strip(normal, icons)
    mirage_png = make_icon_strip(mirage, icons)

    rare_hit = [f for f in all_fruits if f in RARE_PING_FRUITS]
    ping_text = "@everyone" if (PING_EVERYONE or rare_hit) else ""

    embed_normal = {
        "title": "Current Normal Stock",
        "color": 0x2B2D31,
        "description": (
            f"{format_lines(normal)}\n\n"
            f"🕒 Normal Stock Change in - <t:{next_normal_ts}:R>"
        ),
    }

    embed_mirage = {
        "title": "Current Mirage Stock",
        "color": 0x2B2D31,
        "description": (
            f"{format_lines(mirage)}\n\n"
            f"🕒 Mirage Stock Change in - <t:{next_mirage_ts}:R>\n\n"
            f"🌋 **[Stock Website](https://fruityblox.com/stock)**"
        ),
    }

    files = {}
    idx = 0
    if normal_png:
        files[f"files[{idx}]"] = ("normal.png", normal_png, "image/png")
        embed_normal["image"] = {"url": "attachment://normal.png"}
        idx += 1
    if mirage_png:
        files[f"files[{idx}]"] = ("mirage.png", mirage_png, "image/png")
        embed_mirage["image"] = {"url": "attachment://mirage.png"}

    payload = {
        "username": "Blox Fruits • Live Stock Bot",
        "content": f"🚨 **Trái hiếm:** {', '.join(rare_hit)} {ping_text}".strip() if rare_hit else ping_text,
        "embeds": [embed_normal, embed_mirage],
    }

    if files:
        r = requests.post(webhook_url, data={"payload_json": json.dumps(payload)}, files=files, timeout=25)
    else:
        r = requests.post(webhook_url, json=payload, timeout=25)

    print(f"Discord HTTP {r.status_code}: {r.text[:200]}")
    if r.status_code >= 400:
        sys.exit(1)


def main():
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook_url:
        print("❌ Chưa cấu hình DISCORD_WEBHOOK_URL.")
        sys.exit(1)

    normal, mirage = get_stock()
    if not normal or not mirage:
        time.sleep(15)
        n2, m2 = get_stock()
        normal = normal or n2
        mirage = mirage or m2

    print("Normal:", normal, "| Mirage:", mirage)
    send_discord(webhook_url, normal, mirage)


if __name__ == "__main__":
    main()
