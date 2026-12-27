import os
import time
import threading
import requests

from http.server import BaseHTTPRequestHandler, HTTPServer
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# =====================================
# AYARLAR
# =====================================

USERNAME = (
    os.getenv("X_USERNAME") or os.getenv("USERNAME", "")
).strip().lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()

CHECK_INTERVAL = 60

last_status = None

TELEGRAM_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"


# =====================================
# WEB SUNUCUSU (Render için)
# =====================================

class Ping(BaseHTTPRequestHandler):

    def do_GET(self):
        self.send_response(200)
        self.end_headers()

    do_HEAD = do_GET

    def log_message(self, *args):
        pass


def start_web():
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), Ping)
    threading.Thread(target=server.serve_forever, daemon=True).start()


# =====================================
# TELEGRAM MESAJI
# =====================================

def send_telegram(message):

    try:
        response = requests.post(
            TELEGRAM_URL,
            json={"chat_id": CHAT_ID, "text": message},
            timeout=15
        )

        print("TELEGRAM STATUS:", response.status_code)
        return response.status_code == 200

    except requests.RequestException as e:
        # Hata metni token içerebilir, sadece türünü yaz
        print("TELEGRAM ERROR:", type(e).__name__)
        return False


# =====================================
# HESAP KONTROLÜ
# =====================================

def check_account(page):

    url = f"https://x.com/{USERNAME}"

    print("\nYENİ KONTROL BAŞLIYOR...")
    print("HEDEF:", url)

    try:
        response = page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=45000
        )

        if response is None:
            print("X RESPONSE ALINAMADI")
            return None

        print("X HTTP STATUS:", response.status)

        if response.status != 200:
            print("X ERİŞİM HATASI")
            return None

        page.wait_for_timeout(4000)

        current_url = page.url.lower()

        if "/login" in current_url or "/i/flow/" in current_url:
            print("X LOGIN SAYFASINA YÖNLENDİRDİ")
            return None

        body = page.locator("body").inner_text(timeout=10000)
        body = " ".join(body.split()).lower()

        target_message = (
            f"yalnızca onaylı takipçiler "
            f"@{USERNAME.lower()} hesabının gönderilerini görebilir"
        )

        if target_message in body:
            print("KORUMA MESAJI BULUNDU!")
            return "AKTİF"

        if page.locator('article[data-testid="tweet"]').count() > 0:
            print("GÖNDERİLER GÖRÜNÜYOR")
            return "PASİF"

        print("NE MESAJ NE GÖNDERİ VAR:", body[:300])
        return None

    except PlaywrightTimeoutError:
        print("X SAYFA ZAMAN AŞIMI")
        return None

    except Exception as e:
        print("X KONTROL HATASI:", str(e))
        return None


# =====================================
# ANA PROGRAM
# =====================================

def main():

    global last_status

    if not USERNAME:
        raise ValueError("X_USERNAME TANIMLANMAMIŞ!")

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN TANIMLANMAMIŞ!")

    if not CHAT_ID:
        raise ValueError("CHAT_ID TANIMLANMAMIŞ!")

    start_web()

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME}\n"
        "Kontrol sistemi başlatıldı.\n"
        f"Kontrol aralığı: {CHECK_INTERVAL} saniye."
    )

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )

        context = browser.new_context(locale="tr-TR")
        page = context.new_page()

        try:
            while True:

                new_status = check_account(page)

                if new_status is None:
                    print("DURUM BELİRLENEMEDİ. TEKRAR DENENECEK.")

                elif new_status != last_status:

                    print("DURUM DEĞİŞTİ:", new_status)

                    if new_status == "AKTİF":
                        message = (
                            "🟢 HESAP AKTİF!\n\n"
                            f"İzlenen hesap: @{USERNAME}\n"
                            "Koruma mesajı bulundu."
                        )
                    else:
                        message = (
                            "🔴 HESAP PASİF!\n\n"
                            f"İzlenen hesap: @{USERNAME}\n"
                            "Koruma mesajı yok, gönderiler görünüyor."
                        )

                    if send_telegram(message):
                        last_status = new_status

                else:
                    print("DURUM DEĞİŞMEDİ:", new_status)

                print("SONRAKİ KONTROL", CHECK_INTERVAL, "SANİYE SONRA.")
                time.sleep(CHECK_INTERVAL)

        finally:
            browser.close()


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("BOT DURDURULDU")

    except Exception as e:
        print("MAIN ERROR:", str(e))
        raise
