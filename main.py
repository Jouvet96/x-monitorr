
import os
import time
import json
import requests

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# =====================================
# AYARLAR
# =====================================

USERNAME = os.getenv("USERNAME")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# X çerezlerini Render Environment Variables
# bölümünde X_COOKIES değişkenine ekle.
X_COOKIES = os.getenv("X_COOKIES", "")

CHECK_INTERVAL = 15

last_status = None

session = requests.Session()


# =====================================
# TELEGRAM MESAJI
# =====================================

def send_telegram(message):

    try:
        response = session.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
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


# =====================================
# X ÇEREZLERİNİ YÜKLE
# =====================================

def load_x_cookies(context):

    if not X_COOKIES:
        print("X ÇEREZLERİ TANIMLANMAMIŞ!")
        return

    try:

        cookies_data = json.loads(X_COOKIES)

        if isinstance(cookies_data, dict):
            cookies_data = cookies_data.get("cookies", [])

        if not isinstance(cookies_data, list):
            raise ValueError("Çerez formatı geçersiz.")

        valid_cookies = []

        for cookie in cookies_data:

            if not isinstance(cookie, dict):
                continue

            if "name" not in cookie or "value" not in cookie:
                continue

            cookie = cookie.copy()

            if not cookie.get("domain"):
                cookie["domain"] = ".x.com"

            if not cookie.get("path"):
                cookie["path"] = "/"

            valid_cookies.append(cookie)

        if valid_cookies:
            context.add_cookies(valid_cookies)
            print("X OTURUM ÇEREZLERİ YÜKLENDİ!")
        else:
            print("GEÇERLİ X ÇEREZİ BULUNAMADI!")

    except Exception as e:
        print("COOKIE ERROR:", str(e))


# =====================================
# X HESAP DURUMU KONTROLÜ
# =====================================

def check_account(page):

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    username = USERNAME.lstrip("@").lower()

    url = f"https://x.com/{username}"

    print("YENİ KONTROL BAŞLIYOR...")
    print("X SAYFASI AÇILIYOR...")

    response = page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=45000
    )

    if response is None:
        raise RuntimeError("X sayfasından yanıt alınamadı.")

    print("X HTTP STATUS:", response.status)
    print("SON URL:", page.url)

    if response.status != 200:
        raise RuntimeError(
            f"X erişim hatası: HTTP {response.status}"
        )

    print("SAYFA BEKLEME AŞAMASINA GIRILDI")

    page.wait_for_timeout(5000)

    print("SAYFA BEKLEME TAMAMLANDI")

    title = page.title()

    print("SAYFA BAŞLIĞI:", repr(title))

    body_text = page.locator("body").inner_text(
        timeout=15000
    )

    body_lower = body_text.lower()

    print("BODY UZUNLUĞU:", len(body_text))
    print("BODY ÖRNEĞİ:", repr(body_text[:1200]))

    # Profilin gerçekten yüklendiğini doğrula.
    if (
        f"@{username}" not in body_lower
        or username not in page.url.lower()
    ):
        raise RuntimeError(
            "Profil içeriği doğrulanamadı. "
            "Hesap durumu belirlenemedi."
        )

    print("PROFİL İÇERİĞİ DOĞRULANDI.")

    # X'in korumalı hesap mesajları.
    target_messages = [
        "bu gönderiler korumalı",
        "adlı kişinin gönderilerini yalnızca onaylı takipçileri görebilir",
        "gönderilerini yalnızca onaylı takipçileri görebilir",
        "yalnızca onaylı takipçiler"
    ]

    if any(message in body_lower for message in target_messages):

        print("KORUMA MESAJI BULUNDU!")

        return "ACTIVE"

    print("KORUMA MESAJI BULUNAMADI.")

    return "PASSIVE"


# =====================================
# ANA PROGRAM
# =====================================

def main():

    global last_status

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN tanımlanmamış!")

    if not CHAT_ID:
        raise ValueError("CHAT_ID tanımlanmamış!")

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME.lstrip('@')}\n"
        "İzleme sistemi başlatıldı."
    )

    with sync_playwright() as p:

        browser = None

        try:

            print("CHROMIUM BAŞLATILIYOR...")

            browser = p.chromium.launch(
                headless=True,
                args=["--no-sandbox"]
            )

            print("CHROMIUM BAŞLATILDI.")

            context = browser.new_context(
                locale="tr-TR"
            )

            load_x_cookies(context)

            page = context.new_page()

            while True:

                try:

                    status = check_account(page)

                    print("HESAP DURUMU:", status)

                    # İlk kontrol veya durum değişikliği.
                    if status != last_status:

                        if status == "ACTIVE":

                            message = (
                                "🟢 HESAP AKTİF\n\n"
                                f"@{USERNAME.lstrip('@')} "
                                "korumalı hesap olarak algılandı."
                            )

                        else:

                            message = (
                                "🔴 HESAP PASİF\n\n"
                                f"@{USERNAME.lstrip('@')} "
                                "koruma mesajı bulunamadı."
                            )

                        send_telegram(message)

                        last_status = status

                    else:

                        print("Durum değişmedi.")

                except PlaywrightTimeoutError as e:

                    print("PLAYWRIGHT TIMEOUT:", str(e))

                except Exception as e:

                    print("MAIN ERROR:", str(e))
                    print("Hesap durumu korunuyor.")

                print(
                    f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra."
                )

                time.sleep(CHECK_INTERVAL)

        finally:

            if browser is not None:
                try:
                    browser.close()
                    print("CHROMIUM KAPATILDI.")
                except Exception as e:
                    print("BROWSER CLOSE ERROR:", str(e))


# =====================================
# PROGRAMI BAŞLAT
# =====================================

if __name__ == "__main__":
    main()
