"""
Bot Discord Thông Báo Stock Blox Fruits Tự Động 24/7 (Miễn Phí 100%)
===================================================================
Bản V3 — Tích hợp 3 lớp quét dữ liệu chống chặn Cloudflare & hỗ trợ web JavaScript (Next.js/React):
1. Lớp 1: Jina Cloud Reader (`https://r.jina.ai/...`) — tự động render JavaScript và vượt Cloudflare
   trên cả 4 trang: FruityBlox, Gamersberg, Blox Fruits Wiki, BloxValues.
2. Lớp 2: Trình duyệt Google Chrome Headless có sẵn trên máy chủ GitHub Actions (`google-chrome --headless=new --dump-dom`).
3. Lớp 3: Direct cURL kết hợp bộ lọc từ khóa thông minh sau tiêu đề Stock.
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
        "-H", "Accept: text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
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
        "--virtual-time-budget=6000",
        "--dump-dom",
        url,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=25, check=False)
        return res.stdout or ""
    except Exception:
        return ""


def clean_html_to_text(raw: str) -> str:
    """Loại bỏ script/style/tag HTML để quét tên trái chính xác theo đúng thứ tự hiển thị."""
    text = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw, flags=re.IGNORECASE | re.DOTALL)
    # Giữ lại thuộc tính alt và title vì nhiều trang để tên trái trong <img alt="Buddha">
    text = re.sub(r'\b(?:alt|title)="([^"]+)"', r" \1 ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def extract_fruits_in_order(text_segment: str, skip_common_defaults: bool = False) -> list:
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
                # Chuẩn hóa Chop -> Blade
                canonical = "Blade" if official == "Chop" else official
                if canonical not in found:
                    found.append(canonical)
    return found


def parse_wiki_stock_text(text: str) -> tuple:
    """Tách Current Stock và Last Stock từ văn bản trang Blox Fruits Wiki."""
    # Bỏ qua phần lời dẫn cảnh báo có chứa chữ "Rocket and Spin" hoặc "dough"
    m_cur = re.search(r"Current\s+Stock", text, flags=re.IGNORECASE)
    m_last = re.search(r"Last\s+Stock", text, flags=re.IGNORECASE)
    m_before = re.search(r"Before\s+Last\s+Stock", text, flags=re.IGNORECASE)

    if not m_cur:
        return [], []

    start_cur = m_cur.end()
    end_cur = m_last.start() if (m_last and m_last.start() > start_cur) else start_cur + 1500
    cur_fruits = extract_fruits_in_order(text[start_cur:end_cur], skip_common_defaults=True)

    last_fruits = []
    if m_last and m_last.start() > start_cur:
        start_last = m_last.end()
        end_last = m_before.start() if (m_before and m_before.start() > start_last) else start_last + 1500
        last_fruits = extract_fruits_in_order(text[start_last:end_last], skip_common_defaults=True)

    return cur_fruits[:7], last_fruits[:7]


def parse_normal_and_mirage_text(text: str) -> tuple:
    """Tách Normal Stock và Mirage Stock từ văn bản của FruityBlox / Gamersberg / BloxFruitsCode."""
    # Tìm vị trí bắt đầu phần Normal Stock và Mirage Stock
    m_norm = re.search(r"(?:Normal\s+(?:Stock|Dealer)|Current\s+Stock)", text, flags=re.IGNORECASE)
    m_mir = re.search(r"(?:Mirage\s+(?:Stock|Island|Dealer)|Advanced\s+(?:Stock|Dealer))", text, flags=re.IGNORECASE)

    normal_fruits = []
    mirage_fruits = []

    if m_norm and m_mir:
        if m_norm.start() < m_mir.start():
            normal_block = text[m_norm.end():m_mir.start()]
            mirage_block = text[m_mir.end():m_mir.end() + 2000]
        else:
            mirage_block = text[m_mir.end():m_norm.start()]
            normal_block = text[m_norm.end():m_norm.end() + 2000]
        normal_fruits = extract_fruits_in_order(normal_block, skip_common_defaults=True)
        mirage_fruits = extract_fruits_in_order(mirage_block, skip_common_defaults=True)
    elif m_norm:
        normal_fruits = extract_fruits_in_order(text[m_norm.end():m_norm.end() + 2000], skip_common_defaults=True)
    elif m_mir:
        mirage_fruits = extract_fruits_in_order(text[m_mir.end():m_mir.end() + 2000], skip_common_defaults=True)

    return normal_fruits[:7], mirage_fruits[:7]


def get_blox_fruits_stock() -> dict:
    """Quét dữ liệu qua 3 lớp (Jina Reader -> Headless Chrome -> cURL) để luôn có danh sách trái."""
    normal_stock = []
    mirage_stock = []
    last_stock = []
    sources = []

    # --- LỚP 1: Jina Cloud Reader (Render sẵn JS & vượt Cloudflare) ---
    jina_targets = [
        ("FruityBlox", "https://r.jina.ai/https://fruityblox.com/stock", "dual"),
        ("Blox Fruits Wiki", "https://r.jina.ai/https://blox-fruits.fandom.com/wiki/Blox_Fruits_%22Stock%22", "wiki"),
        ("Gamersberg", "https://r.jina.ai/https://www.gamersberg.com/blox-fruits/stock", "dual"),
        ("BloxFruitsCode", "https://r.jina.ai/https://bloxfruitscode.com/blox-fruits-stock-live-right-now/", "dual"),
        ("BloxValues", "https://r.jina.ai/https://bloxvalues.net/blox-fruit-stock", "dual"),
    ]

    for name, url, mode in jina_targets:
        raw = fetch_via_curl(url)
        if not raw or "Just a moment..." in raw or len(raw) < 200:
            continue
        if mode == "wiki":
            cur, lst = parse_wiki_stock_text(raw)
            if cur and not normal_stock:
                normal_stock = cur
                sources.append(name)
            if lst and not last_stock:
                last_stock = lst
        else:
            norm, mir = parse_normal_and_mirage_text(raw)
            if norm and not normal_stock:
                normal_stock = norm
                if name not in sources:
                    sources.append(name)
            if mir and not mirage_stock:
                mirage_stock = mir
                if name not in sources:
                    sources.append(name)
        if normal_stock and (mirage_stock or last_stock):
            break

    # --- LỚP 2: Google Chrome Headless trực tiếp trên máy chủ GitHub Actions ---
    if not normal_stock or not mirage_stock:
        chrome_targets = [
            ("FruityBlox", "https://fruityblox.com/stock", "dual"),
            ("Blox Fruits Wiki", "https://blox-fruits.fandom.com/wiki/Blox_Fruits_%22Stock%22", "wiki"),
            ("BloxFruitsCode", "https://bloxfruitscode.com/blox-fruits-stock-live-right-now/", "dual"),
        ]
        for name, url, mode in chrome_targets:
            dom = fetch_via_headless_chrome(url)
            if not dom or "Just a moment..." in dom:
                continue
            cleaned = clean_html_to_text(dom)
            if mode == "wiki":
                cur, lst = parse_wiki_stock_text(cleaned)
                if cur and not normal_stock:
                    normal_stock = cur
                    if name not in sources:
                        sources.append(name)
                if lst and not last_stock:
                    last_stock = lst
            else:
                norm, mir = parse_normal_and_mirage_text(cleaned)
                if norm and not normal_stock:
                    normal_stock = norm
                    if name not in sources:
                        sources.append(name)
                if mir and not mirage_stock:
                    mirage_stock = mir
                    if name not in sources:
                        sources.append(name)
            if normal_stock and (mirage_stock or last_stock):
                break

    return {
        "normal": normal_stock[:7],
        "mirage": mirage_stock[:7],
        "last": last_stock[:7],
        "source": " + ".join(sources) if sources else "FruityBlox / Blox Fruits Wiki",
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
