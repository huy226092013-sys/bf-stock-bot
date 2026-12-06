"""
Bot Discord Thông Báo Stock Blox Fruits Tự Động 24/7 (Miễn Phí 100%)
===================================================================
Bản chuẩn trích xuất chính xác tên trái ác quỷ + giá Beli:
- Lấy HTML đã giải nén template (`prop=text`) từ Blox Fruits Wiki cho Normal Stock
  (tách đúng khung "Current Stock" trước "Last Stock").
- Kết hợp quét Mirage Stock từ FruityBlox và Gamersberg (`?tab=mirage`).
- Hỗ trợ đầy đủ các trái mới nhất (Dragon, Kitsune, Yeti, Gas, Tiger, Eagle, Blade...).
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta

# Danh sách toàn bộ trái ác quỷ trong Blox Fruits kèm độ hiếm & giá Beli
FRUITS_DB = {
    "Rocket": ("⚪ Common", "5,000 Beli"),
    "Spin": ("⚪ Common", "7,500 Beli"),
    "Blade": ("⚪ Common", "30,000 Beli"),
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


def fetch_url_via_curl(url: str) -> str:
    """Dùng curl với User-Agent trình duyệt thật để vượt tường lửa Cloudflare."""
    cmd = [
        "curl", "-sL", "--max-time", "20",
        "-A", (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "-H", "Accept-Language: en-US,en;q=0.9,vi;q=0.8",
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return result.stdout or ""


def extract_fruits_from_html(html_segment: str, exclude_always_in_stock: bool = False) -> list:
    """Trích xuất tên trái ác quỷ từ HTML đã render hoặc wikitext."""
    if not html_segment:
        return []

    found = []
    # Ưu tiên tìm theo cấu trúc chuẩn: "Ice Fruit", "/wiki/Ice", alt="Ice", hoặc tên trái đi kèm giá tiền
    fruit_names_pattern = "|".join(re.escape(k) for k in FRUITS_DB.keys())
    strict_patterns = [
        rf"\b({fruit_names_pattern})\s+Fruit\b",
        rf"/wiki/({fruit_names_pattern})\b",
        rf'title="({fruit_names_pattern})(?:\s+Fruit)?"',
        rf'alt="({fruit_names_pattern})(?:\s+Fruit)?"',
        rf">({fruit_names_pattern})<",
    ]
    combined_pattern = "|".join(strict_patterns)

    for match in re.finditer(combined_pattern, html_segment, flags=re.IGNORECASE):
        raw_name = next((g for g in match.groups() if g), "")
        for official_name in FRUITS_DB:
            if raw_name.lower() == official_name.lower():
                if exclude_always_in_stock and official_name in ("Rocket", "Spin"):
                    continue
                if official_name not in found:
                    found.append(official_name)

    return found


def get_blox_fruits_stock() -> dict:
    """Lấy dữ liệu Normal Stock và Mirage Stock từ Blox Fruits Wiki (prop=text), FruityBlox & Gamersberg."""
    normal_stock = []
    mirage_stock = []
    last_stock = []
    sources_used = []

    # 1. Lấy Normal Stock & Last Stock từ Blox Fruits Wiki (dùng prop=text để giải nén toàn bộ template)
    wiki_url = (
        "https://blox-fruits.fandom.com/api.php"
        "?action=parse&page=Blox_Fruits_%22Stock%22&prop=text&format=json"
    )
    raw_wiki = fetch_url_via_curl(wiki_url)
    if raw_wiki:
        try:
            data = json.loads(raw_wiki)
            html_text = data.get("parse", {}).get("text", {}).get("*", "")
            if html_text:
                # Tách phần "Current Stock" và "Last Stock" trên trang Wiki
                idx_current = html_text.find("Current Stock")
                idx_last = html_text.find("Last Stock")
                idx_before_last = html_text.find("Before Last Stock")

                if idx_current != -1 and idx_last != -1 and idx_last > idx_current:
                    current_block = html_text[idx_current:idx_last]
                    normal_stock = extract_fruits_from_html(current_block)
                    if idx_before_last != -1 and idx_before_last > idx_last:
                        last_block = html_text[idx_last:idx_before_last]
                    else:
                        last_block = html_text[idx_last:idx_last + 5000]
                    last_stock = extract_fruits_from_html(last_block)
                else:
                    normal_stock = extract_fruits_from_html(html_text[:8000])

                if normal_stock:
                    sources_used.append("Blox Fruits Wiki")
        except Exception as err:
            print("Lỗi đọc Wiki JSON:", err)

    # 2. Lấy Mirage Stock (và Normal Stock dự phòng) từ FruityBlox
    html_fb = fetch_url_via_curl("https://fruityblox.com/stock")
    if html_fb:
        parts = re.split(r"Mirage\s+Stock", html_fb, flags=re.IGNORECASE)
        if len(parts) > 1:
            fb_normal = extract_fruits_from_html(parts[0])
            fb_mirage = extract_fruits_from_html(parts[1][:10000])
            if not normal_stock and fb_normal:
                normal_stock = fb_normal[:7]
            if fb_mirage:
                mirage_stock = fb_mirage[:7]
                sources_used.append("FruityBlox")

    # 3. Lấy Mirage Stock (và Normal Stock dự phòng) từ Gamersberg nếu FruityBlox bị chặn JS
    if not mirage_stock:
        html_gb_mirage = fetch_url_via_curl("https://www.gamersberg.com/blox-fruits/stock?tab=mirage")
        if html_gb_mirage:
            gb_mirage = extract_fruits_from_html(html_gb_mirage, exclude_always_in_stock=True)
            if gb_mirage:
                mirage_stock = gb_mirage[:7]
                sources_used.append("Gamersberg")

    if not normal_stock:
        html_gb_normal = fetch_url_via_curl("https://www.gamersberg.com/blox-fruits/stock?tab=normal")
        if html_gb_normal:
            gb_normal = extract_fruits_from_html(html_gb_normal, exclude_always_in_stock=True)
            if gb_normal:
                normal_stock = gb_normal[:7]
                if "Gamersberg" not in sources_used:
                    sources_used.append("Gamersberg")

    return {
        "normal": normal_stock[:8],
        "mirage": mirage_stock[:8],
        "last": last_stock[:8],
        "source": " + ".join(sources_used) if sources_used else "Blox Fruits Wiki",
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
    elif last_list:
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
                "url": "https://blox-fruits.fandom.com/wiki/Blox_Fruits_%22Stock%22",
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
