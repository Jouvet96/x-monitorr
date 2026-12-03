
import os
import time
import requests
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

USERNAME = os.getenv("USERNAME")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

CHECK_INTERVAL = 60
last_status = None


def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("HATA: BOT_TOKEN veya CHAT_ID eksik!")
        return False

    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

        response = requests.post(
            url,
            data={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=20
        )

        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)

        return response.ok and response.json().get("ok") is True

    except Exception as e:
        print("TELEGRAM ERROR:", str(e))
        return False


def check_account():
    if not USERNAME:
        raise ValueError("USERNAME environment variable eksik!")

    url = f"https://x.com/{USERNAME.lstrip('@')}"

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        try:
            page = browser.new_page(
                locale="tr-TR",
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0 Safari/537.36"
                )
            )

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            page.wait_for_timeout(5000)

            if response is None or response.status >= 400:
                raise RuntimeError(
                    f"X sayfası yüklenemedi. HTTP: "
                    f"{response.status if response else 'Bilinmiyor'}"
                )

            text = page.locator("body").inner_text().lower()

            print("PAGE TEXT:")
            print(text[:1500])

            # Geçici dondurulma / askıya alınma göstergeleri
            frozen_messages = [
                "account suspended",
                "account is suspended",
                "hesap askıya alındı",
                "hesabın askıya alındı",
                "hesap geçici olarak donduruldu",
                "your account is temporarily locked",
                "account locked"
            ]

            # Korunan hesap göstergesi
            protected_messages = [
                "gönderilerini yalnızca onaylı takipçiler görebilir",
                "gönderilerini yalnızca takipçilerin görebilir",
                "these posts are protected"
            ]

            if any(msg in text for msg in frozen_messages):
                return "FROZEN"

            if any(msg in text for msg in protected_messages):
                return "ACTIVE"

            # Sayfanın normal profil olarak açıldığını doğrula
            if (
                page.locator('[data-testid="UserName"]').count() > 0
                or page.locator('[data-testid="UserProfileHeader_Items"]').count() > 0
            ):
                return "ACTIVE"

            raise RuntimeError(
                "Hesap durumu doğrulanamadı. X sayfasında "
                "beklenen profil veya durum bilgisi bulunamadı."
            )

        finally:
            browser.close()


def main():
    global last_status

    print("BOT STARTED")

    send_telegram("✅ BOT ONLINE - Telegram bağlantısı test edildi.")

    while True:
        try:
            current_status = check_account()

            print("CURRENT STATUS:", current_status)
            print("LAST STATUS:", last_status)

            if current_status != last_status:

                if current_status == "ACTIVE":
                    send_telegram(
                        f"🟢 @{USERNAME} AKTİF!\n"
                        "Hesap erişilebilir durumda."
                    )

                elif current_status == "FROZEN":
                    send_telegram(
                        f"🔴 @{USERNAME} DONDURULMUŞ / ASKIYA ALINMIŞ!"
                    )

                last_status = current_status

            else:
                print("Durum değişmedi.")

        except Exception as e:
            print("MAIN ERROR:", str(e))
            # Belirsiz durumlarda yanlış aktif/pasif bildirimi gönderilmez.

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
