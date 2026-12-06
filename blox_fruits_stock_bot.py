"""
Bot Discord Thông Báo Stock Blox Fruits Tự Động 24/7 (Bản V5 - Pro Visual)
==========================================================================
Tính năng V5:
- Chống báo ảo 100%: Dùng mỏ neo (Rocket/Spin + Giá Beli) và tách khối chuẩn theo cấu trúc từng web.
- 5 nguồn dự phòng: FruityBlox, BloxFruitsValues, BloxFruitsCalc, Gamersberg, Blox Fruits Wiki API.
- Hình ảnh thật của từng trái: Tự động lấy icon PNG chuẩn và ghép thành bảng ảnh (stock_card.png)
  đính kèm trực tiếp vào Embed Discord + hiển thị thumbnail trái hiếm nhất.
- Không bao giờ spam lỗi: Nếu tất cả nguồn đều bảo trì, bot tự dừng thay vì gửi dữ liệu rác.
"""

import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

import requests
from PIL import Image, ImageDraw, ImageFont

# ==============================================================================
# CƠ SỞ DỮ LIỆU TRÁI ÁC QUỶ (Cập nhật giá & tên mới: Blade, Eagle, Creation, Yeti, Gas, Tiger...)
# Định dạng: "Tên": ("Độ hiếm", "Giá Beli", giá_số, "Mã màu viền Hex", "Tag hiển thị")
# ==============================================================================
FRUITS_DB = {
    "Rocket":   ("Common",    "5,000",      5000,      "#9CA3AF", "⚪ Common"),
    "Spin":     ("Common",    "7,500",      7500,      "#9CA3AF", "⚪ Common"),
    "Blade":    ("Common",    "30,000",     30000,     "#9CA3AF", "⚪ Common"),
    "Spring":   ("Common",    "60,000",     60000,     "#9CA3AF", "⚪ Common"),
    "Bomb":     ("Common",    "80,000",     80000,     "#9CA3AF", "⚪ Common"),
    "Smoke":    ("Common",    "100,000",    100000,    "#9CA3AF", "⚪ Common"),
    "Spike":    ("Common",    "180,000",    180000,    "#9CA3AF", "⚪ Common"),

    "Flame":    ("Uncommon",  "250,000",    250000,    "#4ADE80", "🟢 Uncommon"),
    "Ice":      ("Uncommon",  "350,000",    350000,    "#4ADE80", "🟢 Uncommon"),
    "Sand":     ("Uncommon",  "420,000",    420000,    "#4ADE80", "🟢 Uncommon"),
    "Dark":     ("Uncommon",  "500,000",    500000,    "#4ADE80", "🟢 Uncommon"),
    "Eagle":    ("Uncommon",  "550,000",    550000,    "#4ADE80", "🟢 Uncommon"),
    "Diamond":  ("Uncommon",  "600,000",    600000,    "#4ADE80", "🟢 Uncommon"),

    "Light":    ("Rare",      "650,000",    650000,    "#38BDF8", "🔵 Rare"),
    "Rubber":   ("Rare",      "750,000",    750000,    "#38BDF8", "🔵 Rare"),
    "Ghost":    ("Rare",      "940,000",    940000,    "#38BDF8", "🔵 Rare"),
    "Magma":    ("Rare",      "960,000",    960000,    "#38BDF8", "🔵 Rare"),

    "Quake":    ("Legendary", "1,000,000",  1000000,   "#C084FC", "🟣 Legendary"),
    "Buddha":   ("Legendary", "1,200,000",  1200000,   "#F59E0B", "🔥 **[HOT - Cày cấp]**"),
    "Love":     ("Legendary", "1,300,000",  1300000,   "#C084FC", "🟣 Legendary"),
    "Creation": ("Legendary", "1,400,000",  1400000,   "#C084FC", "🟣 Legendary"),
    "Spider":   ("Legendary", "1,500,000",  1500000,   "#C084FC", "🟣 Legendary"),
    "Sound":    ("Legendary", "1,700,000",  1700000,   "#C084FC", "🟣 Legendary"),
    "Phoenix":  ("Legendary", "1,800,000",  1800000,   "#C084FC", "🟣 Legendary"),
    "Portal":   ("Legendary", "1,900,000",  1900000,   "#F59E0B", "🔥 **[HOT - Dịch chuyển/PvP]**"),
    "Rumble":   ("Legendary", "2,100,000",  2100000,   "#C084FC", "🟣 Legendary"),
    "Pain":     ("Legendary", "2,300,000",  2300000,   "#C084FC", "🟣 Legendary"),
    "Blizzard": ("Legendary", "2,400,000",  2400000,   "#C084FC", "🟣 Legendary"),

    "Gravity":  ("Mythical",  "2,500,000",  2500000,   "#F43F5E", "🔴 Mythical"),
    "Mammoth":  ("Mythical",  "2,700,000",  2700000,   "#F43F5E", "🔴 **[Mythical]**"),
    "T-Rex":    ("Mythical",  "2,700,000",  2700000,   "#F43F5E", "🔴 **[Mythical]**"),
    "Dough":    ("Mythical",  "2,800,000",  2800000,   "#FB7185", "🔥 **[HOT Mythical]**"),
    "Shadow":   ("Mythical",  "2,900,000",  2900000,   "#F43F5E", "🔴 **[Mythical]**"),
    "Venom":    ("Mythical",  "3,000,000",  3000000,   "#F43F5E", "🔴 **[Mythical]**"),
    "Control":  ("Mythical",  "3,200,000",  3200000,   "#F43F5E", "🔴 **[Mythical]**"),
    "Gas":      ("Mythical",  "3,200,000",  3200000,   "#FB7185", "🔥 **[HOT Mythical]**"),
    "Spirit":   ("Mythical",  "3,400,000",  3400000,   "#F43F5E", "🔴 **[Mythical]**"),
    "Leopard":  ("Mythical",  "5,000,000",  5000000,   "#EF4444", "🔥 **[SIÊU HIẾM - Mythical]**"),
    "Tiger":    ("Mythical",  "5,000,000",  5000000,   "#EF4444", "🔥 **[SIÊU HIẾM - Mythical]**"),
    "Yeti":     ("Mythical",  "5,000,000",  5000000,   "#EF4444", "🔥 **[SIÊU HIẾM - Mythical]**"),
    "Kitsune":  ("Mythical",  "8,000,000",  8000000,   "#EC4899", "💎 **[CỰC HIẾM - Mythical]**"),
    "Dragon":   ("Mythical",  "15,000,000", 15000000,  "#EAB308", "🐉 **[CỰC HIẾM - Mythical]**"),
}

# Ánh xạ tên cũ/biến thể về tên chuẩn
ALIASES = {
    "chop": "Blade",
    "falcon": "Eagle",
    "barrier": "Creation",
    "revive": "Ghost",
    "door": "Portal",
    "string": "Spider",
    "paw": "Pain",
    "soul": "Spirit",
    "kilo": "Rocket",
    "trex": "T-Rex",
    "t rex": "T-Rex",
    "dragon (east)": "Dragon",
    "dragon (west)": "Dragon",
    "east dragon": "Dragon",
    "west dragon": "Dragon",
}

RARE_ALERT_FRUITS = {
    "Buddha", "Portal", "Dough", "T-Rex", "Mammoth",
    "Gas", "Leopard", "Tiger", "Yeti", "Kitsune", "Dragon",
}

# Ẩn Rocket & Spin khỏi danh sách chữ (True = ẩn cho gọn, False = hiện đầy đủ cả Rocket/Spin)
HIDE_DEFAULT_COMMONS_IN_TEXT = False

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": UA,
    "Accept-Language": "en-US,en;q=0.9",
})


def normalize_fruit_name(raw_name: str) -> str | None:
    """Chuẩn hóa tên trái ác quỷ, trả về None nếu không thuộc danh sách."""
    cleaned = re.sub(r"\b(?:fruit|blox\s*fruit)\b", "", raw_name, flags=re.IGNORECASE).strip()
    low = cleaned.lower()
    if low in ALIASES:
        return ALIASES[low]
    for official in FRUITS_DB:
        if low == official.lower():
            return official
    return None


def fetch_url(url: str, timeout: int = 20) -> str:
    """Tải trang web qua requests, tự fallback sang curl nếu lỗi SSL/HTTP2."""
    try:
        r = SESSION.get(url, timeout=timeout)
        if r.status_code == 200 and r.text and "Just a moment..." not in r.text:
            return r.text
    except Exception:
        pass
    try:
        res = subprocess.run(
            ["curl", "-sL", "--max-time", str(timeout), "-A", UA, url],
            capture_output=True, text=True, check=False,
        )
        if res.stdout and "Just a moment..." not in res.stdout:
            return res.stdout
    except Exception:
        pass
    return ""


def fetch_via_headless_chrome(url: str) -> str:
    """Dùng Google Chrome có sẵn trên máy ảo GitHub Actions để render JS khi cần."""
    chrome_bin = (
        shutil.which("google-chrome")
        or shutil.which("chromium-browser")
        or shutil.which("chromium")
    )
    if not chrome_bin:
        return ""
    cmd = [
        chrome_bin, "--headless=new", "--no-sandbox", "--disable-gpu",
        "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled",
        f"--user-agent={UA}", "--virtual-time-budget=6000", "--dump-dom", url,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        return res.stdout or ""
    except Exception:
        return ""


def extract_verified_fruits_from_block(block: str) -> tuple[list[str], dict[str, str]]:
    """
    Chỉ trích xuất trái ác quỷ từ một khối ĐÃ XÁC MINH có mỏ neo (Rocket + giá/Spin).
    Trả về: (danh_sach_trai, {ten_trai: url_anh_cao_duoc})
    """
    if not block:
        return [], {}

    # Mỏ neo bắt buộc: mọi đợt stock thật (Normal & Mirage) trên các web tracker đều có Rocket
    # kèm giá 5,000 / 5000 / 5.0K hoặc đi ngay sau là Spin.
    has_anchor = bool(
        re.search(r"\bRocket\b.{0,120}(?:5[,\.]?000|5\.0K|Spin)", block, flags=re.IGNORECASE | re.DOTALL)
    )
    if not has_anchor:
        return [], {}

    # Bắt đầu quét từ chính chữ Rocket để cắt bỏ hoàn toàn đoạn văn giới thiệu phía trên
    anchor_m = re.search(r"\bRocket\b", block, flags=re.IGNORECASE)
    trimmed = block[anchor_m.start():] if anchor_m else block

    all_names = list(FRUITS_DB.keys()) + list(ALIASES.keys())
    all_names.sort(key=len, reverse=True)
    name_regex = r"\b(" + "|".join(re.escape(k) for k in all_names) + r")\b"

    found: list[str] = []
    images: dict[str, str] = {}

    # Tìm tất cả URL ảnh markdown/HTML trong khối để ghép với tên trái gần nhất
    img_matches = list(re.finditer(
        r"(?:!\[[^\]]*\]\((https?://[^\s)]+)\)|<img[^>]+src=[\"'](https?://[^\"']+)[\"'])",
        trimmed, flags=re.IGNORECASE
    ))

    for m in re.finditer(name_regex, trimmed, flags=re.IGNORECASE):
        canonical = normalize_fruit_name(m.group(1))
        if not canonical:
            continue

        # Xác nhận ngữ cảnh chặt: trong vòng 140 ký tự xung quanh tên trái PHẢI có
        # giá tiền (ví dụ 650,000 / 650K / 1.2M) hoặc phân loại (Natural/Elemental/Beast/In stock/Beli)
        ctx_start = max(0, m.start() - 60)
        ctx_end = min(len(trimmed), m.end() + 140)
        ctx = trimmed[ctx_start:ctx_end]

        looks_like_item = bool(re.search(
            r"(?:\d{1,2},\d{3}|\b\d{4,8}\b|\b\d+(?:\.\d+)?[KM]\b|Natural|Elemental|Beast|In\s*stock|Beli|Robux|Common|Uncommon|Rare|Legendary|Mythical)",
            ctx, flags=re.IGNORECASE
        ))
        if not looks_like_item:
            continue

        if canonical not in found:
            found.append(canonical)
            # Tìm ảnh gần nhất ngay trước hoặc sau tên trái (trong phạm vi 250 ký tự)
            for im in img_matches:
                dist = abs(im.start() - m.start())
                if dist < 250:
                    img_url = im.group(1) or im.group(2)
                    if img_url and not any(bad in img_url.lower() for bad in ("logo", "banner", "avatar", "discord", "robux", "beli")):
                        images[canonical] = img_url
                        break

    # Một stock thật luôn có từ 3 đến 12 trái (tính cả Rocket & Spin)
    if len(found) < 3 or len(found) > 12:
        return [], {}

    return found, images


def parse_two_section_markdown(text: str) -> tuple[list[str], list[str], dict[str, str]]:
    """Tách chính xác 2 khối Normal và Mirage từ Markdown (Jina Reader) hoặc HTML đã làm sạch."""
    normal_list: list[str] = []
    mirage_list: list[str] = []
    img_map: dict[str, str] = {}

    # Cắt các khối nằm giữa tiêu đề Normal và Mirage / Next reset / Previous
    # Quét tất cả các vị trí xuất hiện chữ Normal/Mirage cho tới khi khớp đúng khối có mỏ neo Rocket
    for m in re.finditer(r"(?:^|\n|#|\*)\s*Normal(?:\s+Stock|\s+Dealer)?\b", text, flags=re.IGNORECASE):
        seg = text[m.end():m.end() + 4500]
        stop = re.search(
            r"(?:Next\s+re(?:set|stock)|Resets\s+every|Mirage(?:\s+Stock|\s+Dealer)?\s*\n|Previous\s+Blox)",
            seg, flags=re.IGNORECASE
        )
        if stop and stop.start() > 40:
            seg = seg[:stop.start()]
        fruits, imgs = extract_verified_fruits_from_block(seg)
        if fruits:
            normal_list = fruits
            img_map.update(imgs)
            break

    for m in re.finditer(r"(?:^|\n|#|\*)\s*(?:Mirage|Advanced)(?:\s+Stock|\s+Dealer)?\b", text, flags=re.IGNORECASE):
        seg = text[m.end():m.end() + 5500]
        stop = re.search(
            r"(?:Next\s+re(?:set|stock)|Resets\s+every|Previous\s+Blox|About\s+Blox|Blox\s+Fruits\s+stock\s+reset)",
            seg, flags=re.IGNORECASE
        )
        if stop and stop.start() > 40:
            seg = seg[:stop.start()]
        fruits, imgs = extract_verified_fruits_from_block(seg)
        if fruits:
            mirage_list = fruits
            img_map.update(imgs)
            break

    return normal_list, mirage_list, img_map


def fetch_wiki_mediawiki_stock() -> tuple[list[str], dict[str, str]]:
    """Nguồn dự phòng siêu ổn định: Gọi thẳng MediaWiki JSON API của Blox Fruits Wiki (Template:CurrentStock)."""
    api_url = (
        "https://blox-fruits.fandom.com/api.php"
        "?action=parse&page=Template:CurrentStock&prop=text|links&format=json"
    )
    raw = fetch_url(api_url, timeout=15)
    if not raw:
        return [], {}
    try:
        data = json.loads(raw)
        links = data.get("parse", {}).get("links", [])
        html = data.get("parse", {}).get("text", {}).get("*", "")
    except Exception:
        return [], {}

    found: list[str] = []
    # Ưu tiên danh sách link chính thức trong Template:CurrentStock
    for item in links:
        title = item.get("*", "")
        canonical = normalize_fruit_name(title)
        if canonical and canonical not in found:
            found.append(canonical)

    if len(found) < 2 and html:
        cleaned = re.sub(r"<[^>]+>", " ", html)
        for official in FRUITS_DB:
            if re.search(rf"\b{re.escape(official)}\b", cleaned, flags=re.IGNORECASE):
                if official not in found:
                    found.append(official)

    # Wiki thường lược bỏ Rocket & Spin theo quy ước trang
    if 2 <= len(found) <= 10:
        for base in ("Spin", "Rocket"):
            if base not in found:
                found.insert(0, base)
        return found, {}
    return [], {}


def get_blox_fruits_stock() -> dict:
    """Quét dữ liệu chuẩn qua 5 nguồn tin cậy + tự động retry 1 lần nếu vừa qua mốc reset."""
    targets = [
        ("FruityBlox",       "https://r.jina.ai/https://fruityblox.com/stock",               "https://fruityblox.com/stock"),
        ("BloxFruitsValues", "https://r.jina.ai/https://bloxfruitsvalues.com/stock",         "https://bloxfruitsvalues.com/stock"),
        ("BloxFruitsCalc",   "https://r.jina.ai/https://bloxfruitscalc.com/stock",           "https://bloxfruitscalc.com/stock"),
        ("Gamersberg",       "https://r.jina.ai/https://www.gamersberg.com/blox-fruits/stock", "https://www.gamersberg.com/blox-fruits/stock"),
    ]

    normal_stock: list[str] = []
    mirage_stock: list[str] = []
    scraped_images: dict[str, str] = {}
    sources: list[str] = []

    # Lớp 1: Jina Cloud Reader (nhanh ~1-2s, vượt Cloudflare)
    for name, jina_url, _ in targets:
        md = fetch_url(jina_url, timeout=22)
        if not md or len(md) < 300:
            continue
        norm, mir, imgs = parse_two_section_markdown(md)
        scraped_images.update(imgs)
        if norm and not normal_stock:
            normal_stock = norm
            sources.append(name)
        if mir and not mirage_stock:
            mirage_stock = mir
            if name not in sources:
                sources.append(name)
        if normal_stock and mirage_stock:
            break

    # Lớp 2: Headless Chrome trực tiếp nếu thiếu Normal hoặc Mirage
    if not normal_stock or not mirage_stock:
        for name, _, direct_url in targets[:3]:
            dom = fetch_via_headless_chrome(direct_url)
            if not dom or "Just a moment..." in dom:
                continue
            # Giữ xuống dòng giữa các thẻ block để regex nhận diện chuẩn
            text = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", dom, flags=re.I | re.S)
            text = re.sub(r"</?(?:div|li|p|h[1-6]|tr|section|article)[^>]*>", "\n", text, flags=re.I)
            text = re.sub(r"<(?!img\b)[^>]+>", " ", text, flags=re.I)
            norm, mir, imgs = parse_two_section_markdown(text)
            scraped_images.update(imgs)
            if norm and not normal_stock:
                normal_stock = norm
                if name not in sources:
                    sources.append(name)
            if mir and not mirage_stock:
                mirage_stock = mir
                if name not in sources:
                    sources.append(name)
            if normal_stock and mirage_stock:
                break

    # Lớp 3: Blox Fruits Wiki MediaWiki API (chỉ lấy Normal Stock nếu các lớp trên đều lỗi)
    if not normal_stock:
        wiki_norm, _ = fetch_wiki_mediawiki_stock()
        if wiki_norm:
            normal_stock = wiki_norm
            sources.append("Blox Fruits Wiki API")

    return {
        "normal": normal_stock,
        "mirage": mirage_stock,
        "images": scraped_images,
        "source": " + ".join(sources) if sources else "Không có nguồn khả dụng",
    }


# ==============================================================================
# TẢI ICON THẬT CỦA TRÁI & VẼ ẢNH BẢNG STOCK (PILLOW)
# ==============================================================================
def fetch_wiki_fruit_icons(fruits: list[str]) -> dict[str, str]:
    """Gọi 1 lần duy nhất tới MediaWiki API để lấy URL icon PNG chính thức cho toàn bộ trái."""
    if not fruits:
        return {}
    icon_urls: dict[str, str] = {}
    # Thử lấy pageimages theo tên trang trái trên Blox Fruits Wiki
    titles = "|".join(fruits)
    url = (
        "https://blox-fruits.fandom.com/api.php"
        f"?action=query&titles={requests.utils.quote(titles)}"
        "&prop=pageimages&pithumbsize=256&redirects=1&format=json"
    )
    try:
        r = SESSION.get(url, timeout=15)
        data = r.json()
        pages = data.get("query", {}).get("pages", {})
        # Map ngược redirects nếu có
        redirects = {
            item["to"]: item["from"]
            for item in data.get("query", {}).get("redirects", [])
        }
        for page in pages.values():
            title = page.get("title", "")
            thumb = page.get("thumbnail", {}).get("source")
            if not thumb:
                continue
            orig_name = redirects.get(title, title)
            canonical = normalize_fruit_name(orig_name) or normalize_fruit_name(title)
            if canonical:
                icon_urls[canonical] = thumb
    except Exception:
        pass

    # Fallback cho những trái chưa có pageimage: tìm File:<Fruit>_Fruit.png / File:<Fruit>Fruit.png
    missing = [f for f in fruits if f not in icon_urls]
    if missing:
        file_titles = []
        for f in missing:
            file_titles.append(f"File:{f}_Fruit.png")
            file_titles.append(f"File:{f}Fruit.png")
            file_titles.append(f"File:{f}_Icon.png")
        url2 = (
            "https://blox-fruits.fandom.com/api.php"
            f"?action=query&titles={requests.utils.quote('|'.join(file_titles))}"
            "&prop=imageinfo&iiprop=url&format=json"
        )
        try:
            r2 = SESSION.get(url2, timeout=15)
            pages2 = r2.json().get("query", {}).get("pages", {})
            for page in pages2.values():
                info = page.get("imageinfo")
                if not info:
                    continue
                img_url = info[0].get("url")
                fname = page.get("title", "").replace("File:", "").replace("_", " ")
                for f in missing:
                    if fname.lower().startswith(f.lower()):
                        icon_urls[f] = img_url
                        break
        except Exception:
            pass

    return icon_urls


def download_icon_image(url: str) -> Image.Image | None:
    """Tải ảnh icon từ URL và chuyển về đối tượng PIL RGBA."""
    if not url:
        return None
    try:
        r = SESSION.get(url, timeout=12)
        if r.status_code == 200 and r.content:
            return Image.open(io.BytesIO(r.content)).convert("RGBA")
    except Exception:
        pass
    return None


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Tìm font có sẵn trên GitHub Actions (Ubuntu) hoặc Windows/macOS."""
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))


def generate_stock_card(normal_list: list[str], mirage_list: list[str], icon_urls: dict[str, str], now_vn: str) -> bytes:
    """Vẽ ảnh bảng Stock sắc nét chứa hình ảnh thật của tất cả các trái."""
    cols = 4
    card_w, card_h = 200, 215
    gap = 18
    pad_x = 32
    header_h = 84
    section_title_h = 46

    sections = []
    if normal_list:
        sections.append(("NORMAL STOCK  (Reset moi 4 gio)", "#38BDF8", normal_list))
    if mirage_list:
        sections.append(("MIRAGE STOCK  (Reset moi 2 gio)", "#C084FC", mirage_list))

    total_w = pad_x * 2 + cols * card_w + (cols - 1) * gap
    total_h = header_h + 24
    for _, _, items in sections:
        rows = max(1, math.ceil(len(items) / cols))
        total_h += section_title_h + rows * card_h + (rows - 1) * gap + 28
    total_h += 20

    img = Image.new("RGBA", (total_w, total_h), (18, 21, 32, 255))
    draw = ImageDraw.Draw(img)

    f_title = load_font(28, bold=True)
    f_sub = load_font(15, bold=False)
    f_sec = load_font(20, bold=True)
    f_name = load_font(19, bold=True)
    f_price = load_font(15, bold=True)
    f_badge = load_font(12, bold=True)

    # Thanh tiêu đề trên cùng
    draw.rectangle([(0, 0), (total_w, header_h)], fill=(26, 31, 48, 255))
    draw.rectangle([(0, header_h - 3), (total_w, header_h)], fill=(56, 189, 248, 255))
    draw.text((pad_x, 16), "BLOX FRUITS STOCK LIVE", fill=(255, 255, 255), font=f_title)
    draw.text((pad_x, 52), f"Cap nhat: {now_vn} (Gio Viet Nam)", fill=(156, 163, 175), font=f_sub)

    # Tải sẵn toàn bộ icon ảnh trái (cache theo tên để không tải trùng)
    pil_icons: dict[str, Image.Image | None] = {}
    for fruit in set(normal_list + mirage_list):
        pil_icons[fruit] = download_icon_image(icon_urls.get(fruit, ""))

    cur_y = header_h + 22
    for sec_title, sec_hex, items in sections:
        sec_rgb = hex_to_rgb(sec_hex)
        draw.rounded_rectangle([(pad_x, cur_y + 4), (pad_x + 6, cur_y + 28)], radius=3, fill=sec_rgb)
        draw.text((pad_x + 18, cur_y + 4), sec_title, fill=(243, 244, 246), font=f_sec)
        cur_y += section_title_h

        for idx, fruit in enumerate(items):
            r = idx // cols
            c = idx % cols
            x0 = pad_x + c * (card_w + gap)
            y0 = cur_y + r * (card_h + gap)
            x1 = x0 + card_w
            y1 = y0 + card_h

            rarity, price_str, _, color_hex, _ = FRUITS_DB.get(
                fruit, ("Common", "?", 0, "#9CA3AF", "🍏")
            )
            accent = hex_to_rgb(color_hex)

            # Khung thẻ bo góc + viền màu độ hiếm
            draw.rounded_rectangle(
                [(x0, y0), (x1, y1)],
                radius=16,
                fill=(29, 34, 52, 255),
                outline=accent,
                width=2,
            )

            # Nhãn độ hiếm phía trên thẻ
            badge_w = 104
            bx0 = x0 + (card_w - badge_w) // 2
            draw.rounded_rectangle(
                [(bx0, y0 + 10), (bx0 + badge_w, y0 + 30)],
                radius=8,
                fill=(*accent, 50),
                outline=accent,
                width=1,
            )
            bbox_b = draw.textbbox((0, 0), rarity.upper(), font=f_badge)
            bw = bbox_b[2] - bbox_b[0]
            draw.text((x0 + (card_w - bw) // 2, y0 + 13), rarity.upper(), fill=accent, font=f_badge)

            # Vẽ hình ảnh trái ác quỷ (104x104 căn giữa)
            icon_img = pil_icons.get(fruit)
            icon_size = 104
            ix = x0 + (card_w - icon_size) // 2
            iy = y0 + 38
            if icon_img:
                resized = icon_img.copy()
                resized.thumbnail((icon_size, icon_size), Image.Resampling.LANCZOS)
                px = ix + (icon_size - resized.width) // 2
                py = iy + (icon_size - resized.height) // 2
                img.paste(resized, (px, py), resized)
            else:
                # Fallback vòng tròn màu nếu Wiki/CDN ảnh không phản hồi
                draw.ellipse([(ix + 12, iy + 12), (ix + 92, iy + 92)], fill=(*accent, 80), outline=accent, width=3)
                ch = fruit[0].upper()
                bb = draw.textbbox((0, 0), ch, font=f_title)
                draw.text((x0 + (card_w - (bb[2] - bb[0])) // 2, iy + 34), ch, fill=(255, 255, 255), font=f_title)

            # Tên trái
            bb_n = draw.textbbox((0, 0), fruit, font=f_name)
            nw = bb_n[2] - bb_n[0]
            draw.text((x0 + (card_w - nw) // 2, y0 + 150), fruit, fill=(255, 255, 255), font=f_name)

            # Giá Beli
            p_txt = f"${price_str}"
            bb_p = draw.textbbox((0, 0), p_txt, font=f_price)
            pw = bb_p[2] - bb_p[0]
            draw.text((x0 + (card_w - pw) // 2, y0 + 178), p_txt, fill=(74, 222, 128), font=f_price)

        rows = max(1, math.ceil(len(items) / cols))
        cur_y += rows * card_h + (rows - 1) * gap + 28

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()


# ==============================================================================
# GỬI THÔNG BÁO + ẢNH SANG DISCORD WEBHOOK
# ==============================================================================
def format_stock_lines(fruits: list[str]) -> str:
    if not fruits:
        return "⏳ _Chưa lấy được dữ liệu đợt này_"
    lines = []
    for f in fruits:
        if HIDE_DEFAULT_COMMONS_IN_TEXT and f in ("Rocket", "Spin"):
            continue
        _, price, _, _, tag = FRUITS_DB.get(f, ("Common", "?", 0, "#9CA3AF", "🍏"))
        lines.append(f"• **{f}** — `{price} Beli` {tag}")
    return "\n".join(lines) if lines else "• _Chỉ có Rocket & Spin_"


def send_discord_webhook(webhook_url: str, stock_data: dict) -> None:
    vn_tz = timezone(timedelta(hours=7))
    now_dt = datetime.now(vn_tz)
    now_vn = now_dt.strftime("%H:%M - %d/%m/%Y")

    normal_list = stock_data.get("normal", [])
    mirage_list = stock_data.get("mirage", [])

    if not normal_list and not mirage_list:
        print("❌ Không lấy được dữ liệu hợp lệ từ bất kỳ nguồn nào -> Hủy gửi để tránh báo sai.")
        sys.exit(1)

    all_fruits = list(dict.fromkeys(normal_list + mirage_list))

    # Gộp ảnh cào được + ảnh chính thức từ Blox Fruits Wiki API
    icon_urls = fetch_wiki_fruit_icons(all_fruits)
    for k, v in stock_data.get("images", {}).items():
        if k not in icon_urls:
            icon_urls[k] = v

    # Tạo ảnh bảng Stock chứa đầy đủ hình ảnh từng trái
    card_png = generate_stock_card(normal_list, mirage_list, icon_urls, now_vn)

    # Tìm trái hiếm/đắt nhất để làm Thumbnail góc phải + Cảnh báo @everyone
    rarest_fruit = max(all_fruits, key=lambda f: FRUITS_DB.get(f, ("", "", 0, "", ""))[2])
    rare_found = [f for f in all_fruits if f in RARE_ALERT_FRUITS]

    content_ping = ""
    if rare_found:
        content_ping = f"🚨 **CẢNH BÁO TRÁI HIẾM TRONG STOCK:** **{', '.join(rare_found)}**! @everyone"

    # Tính mốc thời gian reset kế tiếp (Discord Dynamic Timestamp <t:UNIX:R>)
    utc_now = datetime.now(timezone.utc)
    next_normal_h = ((utc_now.hour // 4) + 1) * 4
    next_normal_dt = utc_now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=next_normal_h - utc_now.hour)
    next_mirage_h = ((utc_now.hour // 2) + 1) * 2
    next_mirage_dt = utc_now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=next_mirage_h - utc_now.hour)

    fields = [
        {
            "name": f"🏪 Normal Stock (Reset <t:{int(next_normal_dt.timestamp())}:R>)",
            "value": format_stock_lines(normal_list),
            "inline": True,
        },
        {
            "name": f"🏝️ Mirage Stock (Reset <t:{int(next_mirage_dt.timestamp())}:R>)",
            "value": format_stock_lines(mirage_list),
            "inline": True,
        },
    ]

    embed = {
        "title": "🏴‍☠️ Cập Nhật Kho Trái Ác Quỷ (Blox Fruits Stock V5)",
        "url": "https://fruityblox.com/stock",
        "description": (
            "• **Normal Dealer:** `03h, 07h, 11h, 15h, 19h, 23h` (Giờ VN)\n"
            "• **Mirage Dealer:** Reset mỗi 2 giờ (`01h, 03h, 05h, ...` Giờ VN)"
        ),
        "color": 0xFF4500 if rare_found else 0x00BFFF,
        "fields": fields,
        "image": {"url": "attachment://stock_card.png"},
        "footer": {
            "text": f"Cập nhật: {now_vn} (VN) • Nguồn: {stock_data.get('source')}"
        },
    }

    if rarest_fruit in icon_urls:
        embed["thumbnail"] = {"url": icon_urls[rarest_fruit]}

    payload = {
        "username": "Blox Fruits Stock 24/7",
        "content": content_ping,
        "embeds": [embed],
    }

    resp = requests.post(
        webhook_url,
        data={"payload_json": json.dumps(payload)},
        files={"file": ("stock_card.png", card_png, "image/png")},
        timeout=25,
    )
    print(f"Discord HTTP {resp.status_code}: {resp.text[:200]}")
    if resp.status_code >= 400:
        sys.exit(1)


def main():
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook_url:
        print("❌ LỖI: Chưa cấu hình DISCORD_WEBHOOK_URL trong GitHub Secrets.")
        sys.exit(1)

    stock_data = get_blox_fruits_stock()
    # Nếu vừa sát giờ reset mà chưa lấy đủ cả 2 bảng, chờ 15s thử lại 1 lần
    if not stock_data["normal"] or not stock_data["mirage"]:
        print("⏳ Chưa đủ dữ liệu Normal + Mirage, chờ 15 giây thử lại...")
        time.sleep(15)
        retry_data = get_blox_fruits_stock()
        if retry_data["normal"]:
            stock_data["normal"] = retry_data["normal"]
        if retry_data["mirage"]:
            stock_data["mirage"] = retry_data["mirage"]
        stock_data["images"].update(retry_data.get("images", {}))
        if retry_data["source"] != "Không có nguồn khả dụng":
            stock_data["source"] = retry_data["source"]

    print("✅ Dữ liệu V5 quét được:", json.dumps(
        {k: v for k, v in stock_data.items() if k != "images"}, ensure_ascii=False
    ))
    send_discord_webhook(webhook_url, stock_data)


if __name__ == "__main__":
    main()
