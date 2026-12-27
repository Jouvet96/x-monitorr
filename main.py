
import os
import time
import requests

from playwright.sync_api import sync_playwright

USERNAME = os.getenv("USERNAME", "").strip().lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()

X_AUTH_TOKEN = os.getenv("X_AUTH_TOKEN", "").strip()
X_CT0 = os.getenv("X_CT0", "").strip()

CHECK_INTERVAL = 15

last_status = None


def send_telegram(message):
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=15
        )

        print("TELEGRAM STATUS:", response.status_code)
        return response.status_code == 200

    except Exception as e:
        print("TELEGRAM ERROR:", e)
        return False


def check_account(page):

    url = f"https://x.com/{USERNAME}"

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

        if "/login" in page.url.lower():
            print("X LOGIN SAYFASINA YÖNLENDİRDİ")
            return None

        body = page.locator("body").inner_text(
            timeout=10000
        ).lower()

        target_message = (
            f"yalnızca onaylı takipçiler "
            f"@{USERNAME.lower()} hesabının gönderilerini görebilir"
        )

        print("KORUMA MESAJI:", target_message)

        if target_message in body:
            print("KORUMA MESAJI BULUNDU!")
            return "AKTİF"

        print("KORUMA MESAJI BULUNAMADI!")
        return "PASİF"

    except Exception as e:
        print("X KONTROL HATASI:", e)
        return None


def main():

    global last_status

    if not USERNAME:
        raise ValueError("USERNAME eksik!")

    if not BOT_TOKEN or not CHAT_ID:
        raise ValueError("BOT_TOKEN veya CHAT_ID eksik!")

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME}\n"
        "Kontrol aralığı: 15 saniye."
    )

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

        cookies = []

        if X_AUTH_TOKEN:
            cookies.append({
                "name": "auth_token",
                "value": X_AUTH_TOKEN,
                "domain": ".x.com",
                "path": "/",
                "secure": True
            })

        if X_CT0:
            cookies.append({
                "name": "ct0",
                "value": X_CT0,
                "domain": ".x.com",
                "path": "/",
                "secure": True
            })

        if cookies:
            context.add_cookies(cookies)

        page = context.new_page()

        try:

            while True:

                print("\nYENİ KONTROL BAŞLIYOR...")

                new_status = check_account(page)

                if new_status is None:
                    print("DURUM BELİRLENEMEDİ. TEKRAR DENENECEK.")

                elif new_status != last_status:

                    print("DURUM DEĞİŞTİ:", new_status)

                    if new_status == "AKTİF":

                        message = (
                            f"🟢 HESAP AKTİF!\n\n"
                            f"İzlenen hesap: @{USERNAME}\n"
                            "Koruma mesajı bulundu."
                        )

                    else:

                        message = (
                            f"🔴 HESAP PASİF!\n\n"
                            f"İzlenen hesap: @{USERNAME}\n"
                            "Koruma mesajı bulunamadı."
                        )

                    if send_telegram(message):
                        last_status = new_status

                else:
                    print("DURUM DEĞİŞMEDİ:", new_status)

                print("SONRAKİ KONTROL 15 SANİYE SONRA.")

                time.sleep(CHECK_INTERVAL)

        finally:
            browser.close()


if __name__ == "__main__":
    main()
