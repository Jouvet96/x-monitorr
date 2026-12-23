
import os
import time
import re
import unicodedata
import requests
import traceback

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


def log(*args):
    print(*args, flush=True)


# =====================================
# METİN NORMALİZASYONU
# =====================================

def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# =====================================
# TELEGRAM
# =====================================

def send_telegram(message):

    if not BOT_TOKEN or not CHAT_ID:
        log("TELEGRAM TOKEN VEYA CHAT ID EKSİK!")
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

        log("TELEGRAM STATUS:", response.status_code)
        log("TELEGRAM RESPONSE:", response.text)

        return (
            response.ok
            and response.json().get("ok") is True
        )

    except Exception as e:
        log("TELEGRAM ERROR:", str(e))
        return False


# =====================================
# X HESAP KONTROLÜ
# =====================================

def check_account():

    if not USERNAME:
        raise RuntimeError("USERNAME eksik!")

    if not X_AUTH_TOKEN or not X_CT0:
        raise RuntimeError("X oturum bilgileri eksik!")

    profile_url = f"https://x.com/{USERNAME}"

    browser = None

    try:

        with sync_playwright() as p:

            log("CHROMIUM BAŞLATILIYOR...")

            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-background-networking"
                ]
            )

            log("CHROMIUM BAŞLATILDI.")

            context = browser.new_context(
                locale="tr-TR",
                viewport={
                    "width": 1366,
                    "height": 768
                }
            )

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

            log("X OTURUM ÇEREZLERİ YÜKLENDİ!")

            page = context.new_page()

            page.on(
                "pageerror",
                lambda error: log("PAGE ERROR:", str(error))
            )

            page.on(
                "crash",
                lambda: log("PAGE CRASH!")
            )

            log("X SAYFASI AÇILIYOR...")

            response = page.goto(
                profile_url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            if response is None:
                raise RuntimeError("X yanıt vermedi.")

            log("X HTTP STATUS:", response.status)
            log("SON URL:", page.url)

            if response.status != 200:
                raise RuntimeError(
                    f"X HTTP HATASI: {response.status}"
                )

            log("SAYFA BEKLEME AŞAMASINA GIRILDI")

            page.wait_for_timeout(5000)

            log("SAYFA BEKLEME TAMAMLANDI")

            title = page.title()
            html = page.content()

            body = page.locator("body").inner_text(
                timeout=15000
            )

            log("SAYFA BAŞLIĞI:", repr(title))
            log("HTML UZUNLUĞU:", len(html))
            log("BODY UZUNLUĞU:", len(body))
            log("BODY ÖRNEĞİ:", repr(body[:2000]))

            text = normalize(body)

            if not text:
                raise RuntimeError(
                    "X sayfası boş döndü."
                )

            # Koruma mesajı

            protection_phrases = [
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

            if (
                any(x in text for x in protection_phrases)
                and
                any(x in text for x in protection_endings)
            ):

                log("KORUMA MESAJI BULUNDU!")

                return "ACTIVE"

            # Hata sayfası

            error_markers = [
                "something went wrong",
                "try again",
                "log in to x",
                "bu isteği tamamlayamıyoruz",
                "something unexpected happened"
            ]

            if any(x in text for x in error_markers):
                raise RuntimeError(
                    "X hata veya giriş ekranı gösteriyor."
                )

            # Profil doğrulama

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

            if not any(x in text for x in profile_markers):
                raise RuntimeError(
                    "Profil doğrulanamadı."
                )

            log("PROFİL İÇERİĞİ DOĞRULANDI.")
            log("KORUMA MESAJI BULUNAMADI.")

            return "PASSIVE"

    except Exception:
        log("X KONTROL HATASI:")
        log(traceback.format_exc())
        raise

    finally:

        if browser:
            try:
                browser.close()
                log("CHROMIUM KAPATILDI.")
            except Exception as e:
                log("BROWSER CLOSE ERROR:", str(e))


# =====================================
# ANA BOT
# =====================================

def main():

    global last_status

    log("BOT STARTED")
    log("İZLENEN HESAP:", USERNAME)
    log("KONTROL ARALIĞI:", CHECK_INTERVAL)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME}\n"
        "İzleme sistemi başlatıldı."
    )

    while True:

        try:

            log("YENİ KONTROL BAŞLIYOR...")

            current_status = check_account()

            log("HESAP DURUMU:", current_status)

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

                log("Durum değişmedi.")

        except Exception as e:

            log("MAIN ERROR:", str(e))

            if last_status != "UNKNOWN":

                send_telegram(
                    "⚠️ KONTROL EDİLEMEDİ\n\n"
                    f"@{USERNAME}\n"
                    f"Hata: {str(e)}"
                )

                last_status = "UNKNOWN"

        log(
            f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra."
        )

        time.sleep(CHECK_INTERVAL)


# =====================================
# BAŞLAT
# =====================================

if __name__ == "__main__":
    main()
