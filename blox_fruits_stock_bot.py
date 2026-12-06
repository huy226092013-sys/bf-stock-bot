"""
Bot Discord Thông Báo Stock Blox Fruits Tự Động 24/7 (Miễn Phí 100%)
===================================================================
Script này dùng thư viện chuẩn của Python (không cần cài thêm thư viện ngoài),
tự động lấy dữ liệu Normal Stock (reset mỗi 4 giờ) và Mirage Stock (reset mỗi 2 giờ)
từ Blox Fruits Wiki API và gửi bảng thông báo Embed đẹp mắt vào kênh Discord qua Webhook.

HƯỚNG DẪN CHẠY TỰ ĐỘNG KHI TẮT MÁY BẰNG GITHUB ACTIONS:
Trong kho lưu trữ (Repository) GitHub của bạn, tạo file `.github/workflows/stock.yml`
với nội dung sau:

name: Blox Fruits Stock Notifier
on:
  schedule:
    # Chạy tự động vào phút thứ 5 của mỗi 2 giờ (00:05, 02:05, 04:05... UTC)
    - cron: '5 */2 * * *'
  workflow_dispatch: # Cho phép bấm nút chạy thử ngay lập tức

jobs:
  notify:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      - name: Run Stock Notifier
        env:
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
        run: python3 blox_fruits_stock_bot.py
"""

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta

WIKI_API_URL = (
    "https://blox-fruits.fandom.com/api.php"
    "?action=parse&page=Blox_Fruits_%22Stock%22&prop=wikitext&format=json"
)

# Danh sách các trái hiếm / được săn đón nhiều để làm nổi bật và thông báo
HIGHLIGHT_FRUITS = {
    "Rocket": "⚪",
    "Spin": "⚪",
    "Blade": "⚪",
    "Spring": "⚪",
    "Bomb": "⚪",
    "Smoke": "⚪",
    "Spike": "⚪",
    "Flame": "🟢",
    "Falcon": "🟢",
    "Ice": "🟢",
    "Sand": "🟢",
    "Dark": "🟢",
    "Diamond": "🟢",
    "Light": "🟡",
    "Rubber": "🟡",
    "Barrier": "🟡",
    "Ghost": "🟡",
    "Magma": "🟡",
    "Quake": "🟣",
    "Buddha": "🔥 **[HOT - Cày cấp]**",
    "Love": "🟣",
    "Spider": "🟣",
    "Sound": "🟣",
    "Phoenix": "🟣",
    "Portal": "🔥 **[HOT - Dịch chuyển/PvP]**",
    "Rumble": "🟣",
    "Pain": "🟣",
    "Blizzard": "🟣",
    "Gravity": "🔴",
    "Mammoth": "🔴 **[Mythical]**",
    "T-Rex": "🔴 **[Mythical]**",
    "Dough": "🔥 **[HOT Mythical]**",
    "Shadow": "🔴 **[Mythical]**",
    "Venom": "🔴 **[Mythical]**",
    "Control": "🔴 **[Mythical]**",
    "Gas": "🔥 **[HOT Mythical]**",
    "Spirit": "🔴 **[Mythical]**",
    "Leopard": "🔥 **[SIÊU HIẾM - Mythical]**",
    "Yeti": "🔥 **[SIÊU HIẾM - Mythical]**",
    "Kitsune": "💎 **[CỰC HIẾM - Mythical]**",
    "Dragon": "🐉 **[CỰC HIẾM - Mythical]**",
}

RARE_ALERT_FRUITS = {
    "Buddha", "Portal", "Dough", "T-Rex", "Mammoth",
    "Gas", "Leopard", "Yeti", "Kitsune", "Dragon"
}


def fetch_wiki_wikitext() -> str:
    """Lấy mã nguồn wikitext trực tiếp từ Blox Fruits Fandom API."""
    req = urllib.request.Request(
        WIKI_API_URL,
        headers={"User-Agent": "BloxFruitsStockDiscordNotifier/1.0"}
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))
        return data.get("parse", {}).get("wikitext", {}).get("*", "")


def parse_stock_sections(wikitext: str) -> dict:
    """Trích xuất danh sách trái ác quỷ từ Normal Stock và Mirage Stock."""
    normal_stock = []
    mirage_stock = []

    # Tách phần Current Stock (Normal) và Mirage Stock nếu có trên trang Wiki
    sections = re.split(r"==+\s*Mirage.*?==+", wikitext, flags=re.IGNORECASE)
    normal_part = sections[0]
    mirage_part = sections[1] if len(sections) > 1 else ""

    def extract_fruits(text_block: str) -> list:
        fruits = []
        # Tìm các mẫu template phổ biến trên Blox Fruits Wiki như {{Fruit|...}} hoặc [[... Fruit]]
        matches = re.findall(
            r"(?:\{\{Fruit\|([^}|]+)|\[\[([A-Za-z\-\s]+?)\s*(?:\|[^\]]*)?\]\])",
            text_block
        )
        for m1, m2 in matches:
            candidate = (m1 or m2).strip()
            for known_fruit in HIGHLIGHT_FRUITS:
                if candidate.lower() == known_fruit.lower() and known_fruit not in fruits:
                    fruits.append(known_fruit)
        return fruits

    normal_stock = extract_fruits(normal_part)
    mirage_stock = extract_fruits(mirage_part)

    return {
        "normal": normal_stock,
        "mirage": mirage_stock,
    }


def format_fruit_list(fruits: list) -> str:
    """Định dạng danh sách trái kèm biểu tượng độ hiếm."""
    if not fruits:
        return "_Đang cập nhật dữ liệu từ máy chủ..._"
    lines = []
    for fruit in fruits:
        badge = HIGHLIGHT_FRUITS.get(fruit, "🍏")
        lines.append(f"• **{fruit}** {badge}")
    return "\n".join(lines)


def send_discord_webhook(webhook_url: str, stock_data: dict) -> None:
    """Gửi bảng Embed thông báo Stock vào Discord."""
    vn_tz = timezone(timedelta(hours=7))
    now_vn = datetime.now(vn_tz).strftime("%H:%M - %d/%m/%Y")

    all_current = set(stock_data.get("normal", []) + stock_data.get("mirage", []))
    rare_found = [f for f in all_current if f in RARE_ALERT_FRUITS]

    content_ping = ""
    if rare_found:
        rare_names = ", ".join(rare_found)
        content_ping = f"🚨 **CẢNH BÁO TRÁI HIẾM TRONG STOCK:** **{rare_names}**! @everyone"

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
                "fields": [
                    {
                        "name": "🏪 Normal Stock (Người bán thường)",
                        "value": format_fruit_list(stock_data.get("normal", [])),
                        "inline": True,
                    },
                    {
                        "name": "🏝️ Mirage Stock (Đảo Bí Ẩn)",
                        "value": format_fruit_list(stock_data.get("mirage", [])),
                        "inline": True,
                    },
                ],
                "footer": {
                    "text": f"Cập nhật lúc: {now_vn} (Giờ Việt Nam) • Nguồn: Blox Fruits Wiki"
                },
            }
        ],
    }

    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "BloxFruitsStockDiscordNotifier/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"Đã gửi thông báo Discord thành công (HTTP {resp.status}).")


def main():
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook_url:
        print("LỖI: Chưa cấu hình biến môi trường DISCORD_WEBHOOK_URL.")
        print("Hãy thêm DISCORD_WEBHOOK_URL vào GitHub Secrets trước khi chạy.")
        return

    try:
        wikitext = fetch_wiki_wikitext()
        stock_data = parse_stock_sections(wikitext)
        send_discord_webhook(webhook_url, stock_data)
    except urllib.error.URLError as err:
        print(f"Lỗi kết nối mạng khi lấy dữ liệu hoặc gửi webhook: {err}")
    except Exception as exc:
        print(f"Đã xảy ra lỗi không mong muốn: {exc}")


if __name__ == "__main__":
    main()
