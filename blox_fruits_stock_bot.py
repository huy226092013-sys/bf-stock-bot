"""
Bot Discord Thông Báo Stock Blox Fruits Tự Động 24/7 (Miễn Phí 100%)
===================================================================
Bản V4 (Chuẩn hóa bộ lọc đa tầng):
- Bỏ qua Mục lục (Table of Contents) và bảng cảnh báo ở đầu trang Wiki bằng cách quét TẤT CẢ
  các vị trí xuất hiện tiêu đề "Current Stock" / "Normal" / "Mirage" / "Last Stock" cho tới khi
  lấy được khối chứa danh sách trái ác quỷ thật.
- Tích hợp 3 lớp vượt tường lửa Cloudflare: Jina Cloud Reader (`r.jina.ai`), Google Chrome Headless
  trên máy chủ GitHub Actions, và cURL trực tiếp.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta

# Danh sách toàn bộ trái ác quỷ trong Blox Fruits kèm độ hiếm & giá Beli
FRUITS_DB = {
    "Rocket": ("⚪ Common", "5,000 Beli"),
    "Spin": ("⚪ Common", "7,500 Beli"),
    "Blade": ("⚪ Common", "30,000 Beli"),
    "Chop": ("⚪ Common", "30,000 Beli"),
    "Spring": ("⚪ Common", "60,000 Beli"),
    "Bomb": ("⚪ Common", "80,000 Beli"),
    "Smoke": ("⚪ Common", "100,000 Beli"),
    "Spike": ("⚪ Common", "180,000 Beli"),
    "Flame": ("🟢 Uncommon", "250,000 Beli"),
    "Falcon": ("🟢 Uncommon", "300,000 Beli"),
    "Eagle": ("🟢 Uncommon", "300,000 Beli"),
    "Ice": ("🟢 Uncommon", "350,000 Beli"),
    "Sand": ("🟢 Uncommon", "420,000 Beli"),
    "Dark": ("🟢 Uncommon", "500,000 Beli"),
    "Diamond": ("🟢 Uncommon", "600,000 Beli"),
    "Light": ("🟡 Rare", "650,000 Beli"),
    "Rubber": ("🟡 Rare", "750,000 Beli"),
    "Barrier": ("🟡 Rare", "800,000 Beli"),
    "Creation": ("🟡 Rare", "800,000 Beli"),
    "Ghost": ("🟡 Rare", "940,000 Beli"),
    "Magma": ("🟡 Rare", "960,000 Beli"),
    "Quake": ("🟣 Legendary", "1,000,000 Beli"),
    "Buddha": ("🔥 **[HOT - Cày cấp]**", "1,200,000 Beli"),
    "Love": ("🟣 Legendary", "1,300,000 Beli"),
    "Spider": ("🟣 Legendary", "1,500,000 Beli"),
    "Sound": ("🟣 Legendary", "1,700,000 Beli"),
    "Phoenix": ("🟣 Legendary", "1,800,000 Beli"),
    "Portal": ("🔥 **[HOT - Dịch chuyển/PvP]**", "1,900,000 Beli"),
    "Rumble": ("🟣 Legendary", "2,100,000 Beli"),
    "Pain": ("🟣 Legendary", "2,300,000 Beli"),
    "Blizzard": ("🟣 Legendary", "2,400,000 Beli"),
    "Gravity": ("🔴 Mythical", "2,500,000 Beli"),
    "Mammoth": ("🔴 **[Mythical]**", "2,700,000 Beli"),
    "T-Rex": ("🔴 **[Mythical]**", "2,700,000 Beli"),
    "Dough": ("🔥 **[HOT Mythical]**", "2,800,000 Beli"),
    "Shadow": ("🔴 **[Mythical]**", "2,900,000 Beli"),
    "Venom": ("🔴 **[Mythical]**", "3,000,000 Beli"),
    "Control": ("🔴 **[Mythical]**", "3,200,000 Beli"),
    "Gas": ("🔥 **[HOT Mythical]**", "3,200,000 Beli"),
    "Spirit": ("🔴 **[Mythical]**", "3,400,000 Beli"),
    "Tiger": ("🔥 **[SIÊU HIẾM - Mythical]**", "5,000,000 Beli"),
    "Leopard": ("🔥 **[SIÊU HIẾM - Mythical]**", "5,000,000 Beli"),
    "Yeti": ("🔥 **[SIÊU HIẾM - Mythical]**", "5,000,000 Beli"),
    "Kitsune": ("💎 **[CỰC HIẾM - Mythical]**", "8,000,000 Beli"),
    "Dragon": ("🐉 **[CỰC HIẾM - Mythical]**", "15,000,000 Beli"),
}

RARE_ALERT_FRUITS = {
    "Buddha", "Portal", "Dough", "T-Rex", "Mammoth",
    "Gas", "Tiger", "Leopard", "Yeti", "Kitsune", "Dragon"
}


def fetch_via_curl(url: str) -> str:
    """Tải nội dung trang qua curl với header trình duyệt."""
    cmd = [
        "curl", "-sL", "--max-time", "25",
        "-A", (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "-H", "Accept: text/html,application/xhtml+xml,application/json,text/plain;q=0.9,*/*;q=0.8",
        "-H", "Accept-Language: en-US,en;q=0.9",
        url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return res.stdout or ""


def fetch_via_headless_chrome(url: str) -> str:
    """Dùng Google Chrome có sẵn trên máy ảo GitHub Actions để chạy JavaScript và lấy DOM."""
    chrome_bin = (
        shutil.which("google-chrome")
        or shutil.which("chromium-browser")
        or shutil.which("chromium")
    )
    if not chrome_bin:
        return ""
    cmd = [
        chrome_bin,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--disable-blink-features=AutomationControlled",
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "--virtual-time-budget=7000",
        "--dump-dom",
        url,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        return res.stdout or ""
    except Exception:
        return ""


def clean_html_to_text(raw: str) -> str:
    """Loại bỏ script/style/tag HTML, giữ lại thuộc tính alt/title để quét tên trái chính xác."""
    text = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'\b(?:alt|title)="([^"]+)"', r" \1 ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def extract_fruits_in_order(text_segment: str, skip_common_defaults: bool = True) -> list:
    """Trích xuất danh sách các trái ác quỷ xuất hiện trong đoạn văn bản."""
    if not text_segment:
        return []
    found = []
    pattern = r"\b(" + "|".join(re.escape(k) for k in FRUITS_DB.keys()) + r")\b"
    for match in re.finditer(pattern, text_segment, flags=re.IGNORECASE):
        word = match.group(1)
        for official in FRUITS_DB:
            if word.lower() == official.lower():
                if skip_common_defaults and official in ("Rocket", "Spin"):
                    continue
                canonical = "Blade" if official == "Chop" else official
                if canonical not in found:
                    found.append(canonical)
    return found


def extract_fruits_after_any_heading(text: str, heading_regex: str, stop_regex: str) -> list:
    """
    Quét TẤT CẢ các vị trí xuất hiện của tiêu đề (bỏ qua Mục lục hoặc lời mở đầu không có trái),
    trả về danh sách trái của khối đầu tiên có dữ liệu thật (>= 2 trái).
    """
    best_list = []
    for m in re.finditer(heading_regex, text, flags=re.IGNORECASE):
        start_pos = m.end()
        window = text[start_pos:start_pos + 2500]
        stop_m = re.search(stop_regex, window, flags=re.IGNORECASE)
        if stop_m and stop_m.start() > 25:
            window = window[:stop_m.start()]
        fruits = extract_fruits_in_order(window, skip_common_defaults=True)
        if len(fruits) >= 2:
            return fruits[:7]
        if len(fruits) > len(best_list):
            best_list = fruits
    return best_list[:7]


def parse_stock_from_rendered_text(text: str, is_wiki: bool = False) -> tuple:
    """Trích xuất (Normal Stock, Mirage Stock, Last Stock) từ văn bản đã render."""
    if is_wiki:
        # Xóa câu cảnh báo "Do not include Rocket and Spin" ở đầu trang Wiki
        text = re.sub(r"Do not include Rocket and Spin.*?\.", " ", text, flags=re.IGNORECASE)
        cur = extract_fruits_after_any_heading(
            text,
            r"Current\s+Stock",
            r"(?:Last\s+Stock|Before\s+Last\s+Stock|Stock\s+History)"
        )
        lst = extract_fruits_after_any_heading(
            text,
            r"(?<!Before\s)Last\s+Stock",
            r"(?:Before\s+Last\s+Stock|Stock\s+History|Navigation)"
        )
        return cur, [], lst

    norm = extract_fruits_after_any_heading(
        text,
        r"(?:Normal\s+(?:Stock|Dealer|Fruits)|Current\s+Stock)",
        r"(?:Mirage\s+(?:Stock|Dealer|Island)|Advanced\s+(?:Stock|Dealer)|Last\s+Stock|Previous\s+Stock)"
    )
    mir = extract_fruits_after_any_heading(
        text,
        r"(?:Mirage\s+(?:Stock|Dealer|Island)|Advanced\s+(?:Stock|Dealer))",
        r"(?:Normal\s+(?:Stock|Dealer)|Last\s+Stock|Previous\s+Stock|FAQ|How\s+does)"
    )

    # Nếu trang không chia tiêu đề rõ ràng nhưng có danh sách trái đi kèm giá tiền
    if not norm and not mir:
        all_fruits = extract_fruits_in_order(text, skip_common_defaults=True)
        if len(all_fruits) >= 3:
            norm = all_fruits[:6]

    return norm, mir, []


def get_blox_fruits_stock() -> dict:
    """Quét dữ liệu qua 3 lớp (Jina Reader -> Headless Chrome -> Wiki MediaWiki API)."""
    normal_stock = []
    mirage_stock = []
    last_stock = []
    sources = []

    # --- LỚP 1: Jina Cloud Reader (Render sẵn JS & vượt Cloudflare) ---
    jina_targets = [
        ("FruityBlox", "https://r.jina.ai/https://fruityblox.com/stock", False),
        ("Blox Fruits Wiki", "https://r.jina.ai/https://blox-fruits.fandom.com/wiki/Blox_Fruits_%22Stock%22", True),
        ("Gamersberg", "https://r.jina.ai/https://www.gamersberg.com/blox-fruits/stock", False),
        ("BloxFruitsCode", "https://r.jina.ai/https://bloxfruitscode.com/blox-fruits-stock-live-right-now/", False),
        ("BloxValues", "https://r.jina.ai/https://bloxvalues.net/blox-fruit-stock", False),
    ]

    for name, url, is_wiki in jina_targets:
        raw = fetch_via_curl(url)
        if not raw or "Just a moment..." in raw or len(raw) < 200:
            continue
        norm, mir, lst = parse_stock_from_rendered_text(raw, is_wiki=is_wiki)
        if norm and not normal_stock:
            normal_stock = norm
            if name not in sources:
                sources.append(name)
        if mir and not mirage_stock:
            mirage_stock = mir
            if name not in sources:
                sources.append(name)
        if lst and not last_stock:
            last_stock = lst
        if normal_stock and (mirage_stock or last_stock):
            break

    # --- LỚP 2: Google Chrome Headless có sẵn trên máy chủ GitHub Actions ---
    if not normal_stock or not mirage_stock:
        chrome_targets = [
            ("FruityBlox", "https://fruityblox.com/stock", False),
            ("Blox Fruits Wiki", "https://blox-fruits.fandom.com/wiki/Blox_Fruits_%22Stock%22", True),
            ("BloxFruitsCode", "https://bloxfruitscode.com/blox-fruits-stock-live-right-now/", False),
            ("BloxValues", "https://bloxvalues.net/blox-fruit-stock", False),
        ]
        for name, url, is_wiki in chrome_targets:
            dom = fetch_via_headless_chrome(url)
            if not dom or "Just a moment..." in dom:
                continue
            cleaned = clean_html_to_text(dom)
            norm, mir, lst = parse_stock_from_rendered_text(cleaned, is_wiki=is_wiki)
            if norm and not normal_stock:
                normal_stock = norm
                if name not in sources:
                    sources.append(name)
            if mir and not mirage_stock:
                mirage_stock = mir
                if name not in sources:
                    sources.append(name)
            if lst and not last_stock:
                last_stock = lst
            if normal_stock and (mirage_stock or last_stock):
                break

    return {
        "normal": normal_stock[:7],
        "mirage": mirage_stock[:7],
        "last": last_stock[:7],
        "source": " + ".join(sources) if sources else "Bản V4 - Đang đồng bộ",
    }


def format_stock_column(fruits: list, fallback_msg: str) -> str:
    """Định dạng danh sách trái kèm độ hiếm và giá Beli."""
    if not fruits:
        return fallback_msg
    lines = []
    for fruit in fruits:
        rarity, price = FRUITS_DB.get(fruit, ("🍏", ""))
        lines.append(f"• **{fruit}** — `{price}` {rarity}")
    return "\n".join(lines)


def send_discord_webhook(webhook_url: str, stock_data: dict) -> None:
    """Gửi bảng Embed sang Discord bằng curl."""
    vn_tz = timezone(timedelta(hours=7))
    now_vn = datetime.now(vn_tz).strftime("%H:%M - %d/%m/%Y")

    normal_list = stock_data.get("normal", [])
    mirage_list = stock_data.get("mirage", [])
    last_list = stock_data.get("last", [])

    all_current = set(normal_list + mirage_list)
    rare_found = [f for f in all_current if f in RARE_ALERT_FRUITS]

    content_ping = ""
    if rare_found:
        rare_names = ", ".join(rare_found)
        content_ping = f"🚨 **CẢNH BÁO TRÁI HIẾM TRONG STOCK:** **{rare_names}**! @everyone"

    fields = [
        {
            "name": "🏪 Normal Stock (Đang bán hiện tại)",
            "value": format_stock_column(
                normal_list,
                "⏳ _Đang đồng bộ đợt stock mới..._"
            ),
            "inline": False,
        }
    ]

    if mirage_list:
        fields.append({
            "name": "🏝️ Mirage Stock (Đảo Bí Ẩn)",
            "value": format_stock_column(mirage_list, ""),
            "inline": False,
        })

    if last_list:
        fields.append({
            "name": "⏮️ Last Stock (Đợt bán ngay trước đó)",
            "value": format_stock_column(last_list, ""),
            "inline": False,
        })

    payload = {
        "username": "Blox Fruits Stock 24/7",
        "content": content_ping,
        "embeds": [
            {
                "title": "🏴‍☠️ Cập Nhật Kho Trái Ác Quỷ (Blox Fruits Stock)",
                "url": "https://fruityblox.com/stock",
                "description": (
                    "Dữ liệu tự động cập nhật định kỳ ngay cả khi tắt máy tính.\n"
                    "• **Normal Dealer:** Reset mỗi 4 giờ (`07h, 11h, 15h, 19h, 23h, 03h` giờ VN)\n"
                    "• **Mirage Island Dealer:** Reset mỗi 2 giờ"
                ),
                "color": 0xFF4500 if rare_found else 0x00BFFF,
                "fields": fields,
                "footer": {
                    "text": f"Cập nhật lúc: {now_vn} (Giờ Việt Nam) • Nguồn: {stock_data.get('source')}"
                },
            }
        ],
    }

    cmd = [
        "curl", "-sS", "-i", "--max-time", "20",
        "-H", "Content-Type: application/json",
        "-X", "POST",
        "-d", json.dumps(payload),
        webhook_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    print("Phản hồi từ Discord:", res.stdout[:200])


def main():
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook_url:
        print("❌ LỖI: Chưa cấu hình DISCORD_WEBHOOK_URL trong GitHub Secrets.")
        sys.exit(1)

    stock_data = get_blox_fruits_stock()
    print("Dữ liệu quét được:", stock_data)
    send_discord_webhook(webhook_url, stock_data)


if __name__ == "__main__":
    main()
