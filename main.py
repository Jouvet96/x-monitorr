
import os

# Tarayıcıyı Playwright paketinin kendi dizinine kur
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "0"

import time
import requests
from playwright.sync_api import sync_playwright

# ==================================
# AYARLAR
# ==================================

USERNAME = os.getenv("USERNAME", "").strip()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()

CHECK_INTERVAL = 15

TARGET_MESSAGE = (
    f"yalnızca onaylı takipçiler "
    f"@{USERNAME.lstrip('@')} hesabının gönderilerini görebilir"
).lower()

last_status = None


# ==================================
# TELEGRAM
# ==================================

def send_telegram(message):

    if not BOT_TOKEN or not CHAT_ID:
        print("TELEGRAM AYARLARI EKSİK!")
        return False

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
        print("TELEGRAM RESPONSE:", response.text)

        return response.ok

    except Exception as e:
        print("TELEGRAM ERROR:", str(e))
        return False


# ==================================
# X HESAP KONTROLÜ
# ==================================

def check_account():

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    url = f"https://x.com/{USERNAME.lstrip('@')}"

    with sync_playwright() as p:

        executable = p.chromium.executable_path

        print("CHROMIUM EXECUTABLE:", executable)
        print("CHROMIUM DOSYASI VAR MI:", os.path.exists(executable))

        if not os.path.exists(executable):
            raise RuntimeError(
                "Chromium dosyası bulunamadı. "
                "Render Build Command kontrol edilmeli."
            )

        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        try:

            page = browser.new_page(locale="tr-TR")

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            page.wait_for_timeout(5000)

            if response is None:
                raise RuntimeError("X yanıt vermedi.")

            print("X HTTP STATUS:", response.status)

            if response.status >= 400:
                raise RuntimeError(
                    f"X profili yüklenemedi: HTTP {response.status}"
                )

            text = page.locator("body").inner_text().lower()

            print("X SAYFA METNİ ALINDI.")

            if TARGET_MESSAGE in text:
                print("KORUMA MESAJI BULUNDU!")
                return "ACTIVE"

            print("KORUMA MESAJI BULUNAMADI!")
            return "PASSIVE"

        finally:
            browser.close()


# ==================================
# ANA PROGRAM
# ==================================

def main():

    global last_status

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)
    print("TARGET MESSAGE:", TARGET_MESSAGE)
    print("PLAYWRIGHT BROWSERS PATH:",
          os.environ["PLAYWRIGHT_BROWSERS_PATH"])

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME.lstrip('@')}\n"
        "İzleme sistemi başlatıldı."
    )

    while True:

        try:

            status = check_account()

            print("HESAP DURUMU:", status)

            if last_status is None:

                last_status = status

                send_telegram(
                    f"📊 İLK HESAP DURUMU: {status}\n"
                    f"İzlenen hesap: @{USERNAME.lstrip('@')}"
                )

            elif status != last_status:

                if status == "ACTIVE":

                    send_telegram(
                        "🟢 HESAP AKTİF!\n"
                        f"@{USERNAME.lstrip('@')}"
                    )

                else:

                    send_telegram(
                        "🔴 HESAP PASİF!\n"
                        f"@{USERNAME.lstrip('@')}"
                    )

                last_status = status

            else:

                print("Durum değişmedi.")

        except Exception as e:

            print("MAIN ERROR:", str(e))

        print(
            f"{CHECK_INTERVAL} saniye sonra yeniden kontrol edilecek."
        )

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
