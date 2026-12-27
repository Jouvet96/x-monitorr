
import os
import re
import time
import requests

from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# =====================================
# AYARLAR
# =====================================

USERNAME = os.getenv("USERNAME", "").strip().lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()

CHECK_INTERVAL = 15

last_status = None

TELEGRAM_URL = (
    f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
)


# =====================================
# TELEGRAM MESAJI
# =====================================

def send_telegram(message):

    if not BOT_TOKEN or not CHAT_ID:
        print("TELEGRAM TOKEN VEYA CHAT ID EKSİK")
        return False

    try:

        response = requests.post(
            TELEGRAM_URL,
            json={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=15
        )

        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)

        return response.status_code == 200

    except requests.RequestException as e:

        print("TELEGRAM ERROR:", str(e))
        return False


# =====================================
# RAILWAY IP VE X BAĞLANTI TESTİ
# =====================================

def diagnose_network():

    print("\n===== NETWORK TEST =====")

    try:

        response = requests.get(
            "https://api.ipify.org",
            timeout=15
        )

        print("RAILWAY IP:", response.text)
        print("IP STATUS:", response.status_code)

    except Exception as e:

        print("IP ERROR:", str(e))

    urls = [
        "https://x.com/",
        f"https://x.com/{USERNAME}"
    ]

    for url in urls:

        try:

            response = requests.get(
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 Chrome/131.0.0.0 "
                        "Safari/537.36"
                    ),
                    "Accept": "text/html,application/xhtml+xml"
                },
                timeout=20,
                allow_redirects=True
            )

            print("TEST URL:", url)
            print("HTTP:", response.status_code)
            print("FINAL URL:", response.url)
            print("BODY LENGTH:", len(response.text))

        except Exception as e:

            print("X TEST ERROR:", str(e))

    print("===== NETWORK TEST FINISHED =====\n")


# =====================================
# KORUMA MESAJI KONTROLÜ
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

        body = page.locator("body").inner_text(
            timeout=10000
        ).lower()

        if len(body.strip()) < 20:

            print("SAYFA İÇERİĞİ YETERSİZ")
            return None

        target_message = (
            f"yalnızca onaylı takipçiler "
            f"@{USERNAME.lower()} hesabının gönderilerini görebilir"
        )

        print("TARGET MESSAGE:", target_message)

        if target_message in body:

            print("KORUMA MESAJI BULUNDU!")
            return "AKTİF"

        print("KORUMA MESAJI BULUNAMADI!")
        return "PASİF"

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
        raise ValueError("USERNAME TANIMLANMAMIŞ!")

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN TANIMLANMAMIŞ!")

    if not CHAT_ID:
        raise ValueError("CHAT_ID TANIMLANMAMIŞ!")

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

    # Başlangıç bildirimi
    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME}\n"
        "Kontrol sistemi başlatıldı.\n"
        "Kontrol aralığı: 15 saniye."
    )

    # Ağ teşhisi
    diagnose_network()

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        context = browser.new_context(
            locale="tr-TR"
        )

        page = context.new_page()

        try:

            while True:

                new_status = check_account(page)

                if new_status is None:

                    print(
                        "DURUM BELİRLENEMEDİ. "
                        "TEKRAR DENENECEK."
                    )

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
                            "Koruma mesajı bulunamadı."
                        )

                    if send_telegram(message):

                        last_status = new_status

                else:

                    print(
                        "DURUM DEĞİŞMEDİ:",
                        new_status
                    )

                print(
                    "SONRAKİ KONTROL",
                    CHECK_INTERVAL,
                    "SANİYE SONRA."
                )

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
