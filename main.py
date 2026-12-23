
import os
import time
import requests
from playwright.sync_api import sync_playwright

# =========================
# AYARLAR
# =========================

USERNAME = os.getenv("USERNAME")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

CHECK_INTERVAL = 15

last_status = None

# =========================
# TELEGRAM MESAJI
# =========================

def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

        response = requests.post(
            url,
            data={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=15
        )

        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)

        return response.status_code == 200

    except Exception as e:
        print("TELEGRAM ERROR:", str(e))
        return False


# =========================
# X HESAP KONTROLÜ
# =========================

def check_account():

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    url = f"https://x.com/{USERNAME.lstrip('@')}"

    browser = None

    try:
        with sync_playwright() as p:

            browser = p.chromium.launch(
                headless=True,
                args=["--no-sandbox"]
            )

            page = browser.new_page(locale="tr-TR")

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            if response is None:
                raise RuntimeError("X sunucusundan yanıt alınamadı!")

            print("X HTTP STATUS:", response.status)

            if response.status != 200:
                raise RuntimeError(
                    f"X sayfası yüklenemedi: HTTP {response.status}"
                )

            page.wait_for_timeout(5000)

            text = page.locator("body").inner_text().lower()

            print("========== X SAYFA METNİ ==========")
            print(text[:5000])
            print("===================================")

            target_message = (
                "yalnızca onaylı takipçiler "
                f"@{USERNAME.lstrip('@').lower()} "
                "hesabının gönderilerini görebilir"
            )

            print("ARAMA MESAJI:", target_message)

            found = target_message in text

            print("KORUMA MESAJI BULUNDU:", found)

            if found:
                return "PASSIVE"

            return "ACTIVE"

    finally:
        if browser:
            browser.close()


# =========================
# ANA BOT
# =========================

def main():

    global last_status

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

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

                if status == "ACTIVE":

                    send_telegram(
                        f"🟢 HESAP AKTİF!\n\n"
                        f"@{USERNAME.lstrip('@')} hesabı aktif."
                    )

                else:

                    send_telegram(
                        f"🔴 HESAP PASİF!\n\n"
                        f"@{USERNAME.lstrip('@')} hesabının koruma mesajı bulundu."
                    )

            elif status != last_status:

                last_status = status

                if status == "ACTIVE":

                    send_telegram(
                        f"🟢 HESAP AKTİF!\n\n"
                        f"@{USERNAME.lstrip('@')} hesabı artık aktif."
                    )

                else:

                    send_telegram(
                        f"🔴 HESAP PASİF!\n\n"
                        f"@{USERNAME.lstrip('@')} hesabı artık pasif."
                    )

            else:

                print("Durum değişmedi.")

        except Exception as e:

            print("MAIN ERROR:", str(e))

        print(
            f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra."
        )

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
