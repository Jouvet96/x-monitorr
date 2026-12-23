
import os
import time
import re
import unicodedata
import requests

from playwright.sync_api import sync_playwright


# =====================================
# AYARLAR
# =====================================

USERNAME = (os.getenv("USERNAME") or "").strip().lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

X_AUTH_TOKEN = os.getenv("X_AUTH_TOKEN")
X_CT0 = os.getenv("X_CT0")

CHECK_INTERVAL = 15

last_status = None


# =====================================
# METİN NORMALİZASYONU
# =====================================

def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# =====================================
# TELEGRAM MESAJI
# =====================================

def send_telegram(message):

    if not BOT_TOKEN or not CHAT_ID:
        print("TELEGRAM TOKEN VEYA CHAT ID EKSİK!")
        return False

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=20
        )

        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)

        return (
            response.ok
            and response.json().get("ok") is True
        )

    except Exception as e:

        print("TELEGRAM ERROR:", str(e))
        return False


# =====================================
# X HESAP KONTROLÜ
# =====================================

def check_account():

    if not USERNAME:
        raise RuntimeError("USERNAME tanımlanmamış!")

    if not X_AUTH_TOKEN or not X_CT0:
        raise RuntimeError("X oturum bilgileri eksik!")

    profile_url = f"https://x.com/{USERNAME}"

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        try:

            context = browser.new_context(
                locale="tr-TR",
                viewport={
                    "width": 1366,
                    "height": 768
                }
            )

            # X oturum çerezleri

            context.add_cookies([

                {
                    "name": "auth_token",
                    "value": X_AUTH_TOKEN,
                    "domain": ".x.com",
                    "path": "/",
                    "secure": True,
                    "httpOnly": True,
                    "sameSite": "Lax"
                },

                {
                    "name": "ct0",
                    "value": X_CT0,
                    "domain": ".x.com",
                    "path": "/",
                    "secure": True,
                    "httpOnly": False,
                    "sameSite": "Lax"
                }

            ])

            print("X OTURUM ÇEREZLERİ YÜKLENDİ!")

            page = context.new_page()

            response = page.goto(
                profile_url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            if response is None:
                raise RuntimeError(
                    "X sayfasından yanıt alınamadı."
                )

            print("X HTTP STATUS:", response.status)
            print("SON URL:", page.url)
            print("SAYFA BAŞLIĞI:", page.title())

            if response.status != 200:
                raise RuntimeError(
                    f"X HTTP HATASI: {response.status}"
                )

            # Sayfanın yüklenmesini bekle

            page.wait_for_timeout(10000)

            page_text = page.locator("body").inner_text(
                timeout=15000
            )

            text = normalize(page_text)

            print(
                "SAYFA METİN UZUNLUĞU:",
                len(page_text)
            )

            print(
                "SAYFA METİN ÖRNEĞİ:",
                page_text[:2000]
            )

            if not text:
                raise RuntimeError(
                    "X sayfası boş döndü."
                )

            # Koruma mesajı kontrolü

            protection_markers = [
                "yalnızca onaylı takipçiler",
                "yalnızca onaylanmış takipçiler",
                "only approved followers",
                "only confirmed followers"
            ]

            protection_endings = [
                "gönderilerini görebilir",
                "gönderilerini görüntüleyebilir",
                "can see their posts",
                "can view their posts"
            ]

            protection_found = (
                any(
                    marker in text
                    for marker in protection_markers
                )
                and
                any(
                    ending in text
                    for ending in protection_endings
                )
            )

            if protection_found:

                print("KORUMA MESAJI BULUNDU!")

                return "ACTIVE"

            # X hata ekranı kontrolü

            unavailable_markers = [

                "something went wrong",
                "try again",
                "log in to x",
                "bu isteği tamamlayamıyoruz",
                "something unexpected happened",
                "oturum aç",
                "giriş yap"

            ]

            if any(
                marker in text
                for marker in unavailable_markers
            ):

                raise RuntimeError(
                    "X hata veya giriş ekranı gösteriyor."
                )

            # Profilin gerçekten yüklendiğini kontrol et

            profile_markers = [

                "gönderiler",
                "yanıtlar",
                "medya",
                "beğeniler",
                "posts",
                "replies",
                "media",
                "likes"

            ]

            profile_loaded = (
                any(
                    marker in text
                    for marker in profile_markers
                )
                and
                (
                    f"@{USERNAME.casefold()}" in text
                    or USERNAME.casefold() in text
                )
            )

            if not profile_loaded:

                raise RuntimeError(
                    "Profil doğrulanamadı. "
                    "Yanlış PASİF sonucu engellendi."
                )

            print("PROFİL DOĞRULANDI.")
            print("KORUMA MESAJI BULUNAMADI!")

            return "PASSIVE"

        finally:

            browser.close()


# =====================================
# ANA BOT
# =====================================

def main():

    global last_status

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME}\n"
        "İzleme sistemi başlatıldı."
    )

    while True:

        try:

            current_status = check_account()

            print(
                "HESAP DURUMU:",
                current_status
            )

            # Durum değişikliği

            if current_status != last_status:

                if current_status == "ACTIVE":

                    send_telegram(
                        "🟢 HESAP AKTİF\n\n"
                        f"@{USERNAME} koruma mesajı bulundu."
                    )

                elif current_status == "PASSIVE":

                    send_telegram(
                        "🔴 HESAP PASİF\n\n"
                        f"@{USERNAME} koruma mesajı bulunamadı."
                    )

                last_status = current_status

            else:

                print("Durum değişmedi.")

        except Exception as e:

            print("MAIN ERROR:", str(e))

            if last_status != "UNKNOWN":

                send_telegram(
                    "⚠️ KONTROL EDİLEMEDİ\n\n"
                    f"@{USERNAME}\n"
                    f"Hata: {str(e)}"
                )

                last_status = "UNKNOWN"

        print(
            f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra."
        )

        time.sleep(CHECK_INTERVAL)


# =====================================
# BAŞLAT
# =====================================

if __name__ == "__main__":
    main()
