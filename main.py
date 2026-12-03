
import os
import time
import requests
from playwright.sync_api import sync_playwright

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
            data={"chat_id": CHAT_ID, "text": message},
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
        raise ValueError("USERNAME tanımlanmamış!")

    url = f"https://x.com/{USERNAME.lstrip('@')}"

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        try:
            page = browser.new_page(locale="tr-TR")

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            page.wait_for_timeout(5000)

            if response is None or response.status >= 400:
                raise RuntimeError("X profili yüklenemedi.")

            text = page.locator("body").inner_text().lower()

            print("PAGE TEXT:", text[:1500])

            frozen_messages = [
                "account suspended",
                "account is suspended",
                "hesap askıya alındı",
                "hesabın askıya alındı",
                "account locked",
                "hesabın kilitlendi"
            ]

            if any(x in text for x in frozen_messages):
                return "FROZEN"

            # Normal profilin görünür olduğunu doğrula.
            profile_visible = (
                page.locator('[data-testid="UserName"]').count() > 0
            )

            if profile_visible:
                return "ACTIVE"

            raise RuntimeError("Hesap durumu doğrulanamadı.")

        finally:
            browser.close()


def main():
    global last_status

    print("BOT STARTED")

    send_telegram("✅ BOT ONLINE - Telegram bağlantı testi")

    while True:
        try:
            status = check_account()

            print("CURRENT STATUS:", status)
            print("LAST STATUS:", last_status)

            if status != last_status:
                if status == "ACTIVE":
                    send_telegram(
                        f"🟢 @{USERNAME} AKTİF!"
                    )

                elif status == "FROZEN":
                    send_telegram(
                        f"🔴 @{USERNAME} DONDURULMUŞ!"
                    )

                last_status = status

            else:
                print("Durum değişmedi.")

        except Exception as e:
            print("MAIN ERROR:", str(e))

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
