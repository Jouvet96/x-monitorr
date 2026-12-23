
import os
import time
import requests
from playwright.sync_api import sync_playwright

# =================================
# AYARLAR
# =================================

USERNAME = os.getenv("USERNAME")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

CHECK_INTERVAL = 15

last_status = None

# =================================
# TELEGRAM
# =================================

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

        if response.status_code != 200:
            print("TELEGRAM ERROR:", response.text)

        return response.status_code == 200

    except Exception as e:
        print("TELEGRAM ERROR:", str(e))
        return False


# =================================
# X HESAP KONTROLÜ
# =================================

def check_account(page):

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    username = USERNAME.lstrip("@").lower()

    url = f"https://x.com/{username}"

    response = page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=45000
    )

    if response is None:
        raise RuntimeError("X sunucusundan yanıt alınamadı.")

    print("X HTTP STATUS:", response.status)

    if response.status == 403:
        raise RuntimeError("X erişimi engelledi: HTTP 403")

    if response.status != 200:
        raise RuntimeError(
            f"X sayfası yüklenemedi: HTTP {response.status}"
        )

    page.wait_for_timeout(5000)

    text = page.locator("body").inner_text().lower()

    print("========== X SAYFA METNİ ==========")
    print(text[:3000])
    print("===================================")

    target_message = (
        "yalnızca onaylı takipçiler "
        f"@{username} "
        "hesabının gönderilerini görebilir"
    )

    print("ARAMA MESAJI:", target_message)

    if target_message in text:
        print("KORUMA MESAJI BULUNDU")
        return "PASSIVE"

    # Sayfa içeriğinin gerçekten yüklenip yüklenmediğini kontrol et.
    if not text.strip():
        raise RuntimeError("X sayfası boş içerik döndürdü.")

    print("KORUMA MESAJI BULUNAMADI")

    return "ACTIVE"


# =================================
# ANA BOT
# =================================

def main():

    global last_status

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    if not BOT_TOKEN or not CHAT_ID:
        raise ValueError("BOT_TOKEN veya CHAT_ID eksik!")

    username = USERNAME.lstrip("@")

    print("BOT STARTED")
    print("İZLENEN HESAP:", username)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{username}\n"
        "İzleme sistemi başlatıldı."
    )

    # Playwright ve tarayıcı bir defa başlatılır.
    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        context = browser.new_context(
            locale="tr-TR"
        )

        page = context.new_page()

        try:

            while True:

                try:

                    status = check_account(page)

                    print("HESAP DURUMU:", status)

                    if last_status is None:

                        last_status = status

                        if status == "ACTIVE":

                            send_telegram(
                                f"🟢 HESAP AKTİF!\n\n"
                                f"@{username} hesabı aktif."
                            )

                        else:

                            send_telegram(
                                f"🔴 HESAP PASİF!\n\n"
                                f"@{username} hesabının koruma mesajı bulundu."
                            )

                    elif status != last_status:

                        last_status = status

                        if status == "ACTIVE":

                            send_telegram(
                                f"🟢 HESAP AKTİF!\n\n"
                                f"@{username} hesabı artık aktif."
                            )

                        else:

                            send_telegram(
                                f"🔴 HESAP PASİF!\n\n"
                                f"@{username} hesabı artık pasif."
                            )

                    else:

                        print("Durum değişmedi.")

                except Exception as e:

                    print("KONTROL HATASI:", str(e))
                    print("Hesap durumu değiştirilmedi.")

                print(
                    f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra."
                )

                time.sleep(CHECK_INTERVAL)

        finally:

            context.close()
            browser.close()


if __name__ == "__main__":
    main()
