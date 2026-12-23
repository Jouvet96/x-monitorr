
import os
import time
import json
import requests

from playwright.sync_api import sync_playwright


# =====================================
# AYARLAR
# =====================================

USERNAME = os.getenv("USERNAME", "").strip()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()

X_COOKIES = os.getenv("X_COOKIES", "").strip()

CHECK_INTERVAL = 15

last_status = None


# =====================================
# TELEGRAM
# =====================================

def send_telegram(message):

    for attempt in range(3):

        try:

            response = requests.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                data={
                    "chat_id": CHAT_ID,
                    "text": message
                },
                timeout=30
            )

            print("TELEGRAM STATUS:", response.status_code)
            print("TELEGRAM RESPONSE:", response.text)

            if response.status_code == 200:
                return True

            print("TELEGRAM MESAJ HATASI.")

        except requests.RequestException as e:

            print(
                f"TELEGRAM ERROR ({attempt + 1}/3):",
                str(e)
            )

        if attempt < 2:
            time.sleep(3)

    return False


# =====================================
# X ÇEREZLERİ
# =====================================

def load_x_cookies(context):

    if not X_COOKIES:

        print("X ÇEREZLERİ YOK. OTURUMSUZ DEVAM EDİLİYOR.")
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

            if not cookie.get("name") or "value" not in cookie:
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

            print("GEÇERLİ ÇEREZ BULUNAMADI.")

    except Exception as e:

        print("COOKIE ERROR:", str(e))
        print("OTURUMSUZ DEVAM EDİLİYOR.")


# =====================================
# X HESAP KONTROLÜ
# =====================================

def check_account(page):

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    username = USERNAME.lstrip("@").lower()

    url = f"https://x.com/{username}"

    print("\nYENİ KONTROL BAŞLIYOR...")
    print("X SAYFASI AÇILIYOR...")

    response = page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=45000
    )

    if response is None:
        raise RuntimeError("X yanıt vermedi.")

    print("X HTTP STATUS:", response.status)
    print("SON URL:", page.url)

    if response.status != 200:

        raise RuntimeError(
            f"X erişim hatası: HTTP {response.status}"
        )

    page.wait_for_timeout(5000)

    title = page.title()

    print("SAYFA BAŞLIĞI:", repr(title))

    body_text = page.locator("body").inner_text(
        timeout=15000
    )

    body_lower = body_text.casefold()

    print("BODY UZUNLUĞU:", len(body_text))
    print("BODY ÖRNEĞİ:", repr(body_text[:1200]))

    # Profilin gerçekten yüklendiğini doğrula.
    if f"@{username}" not in body_lower:

        raise RuntimeError(
            "Profil doğrulanamadı. Durum belirlenemedi."
        )

    print("PROFİL İÇERİĞİ DOĞRULANDI.")

    # =================================
    # KORUMALI HESAP TESPİTİ
    # =================================

    target_message = "bu gönderiler korumalı"

    print("KORUMA METNİ KONTROL EDİLİYOR...")

    if target_message in body_lower:

        print("KORUMA MESAJI BULUNDU!")

        return "ACTIVE"

    print("KORUMA MESAJI BULUNAMADI.")

    return "PASSIVE"


# =====================================
# ANA PROGRAM
# =====================================

def main():

    global last_status

    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN tanımlanmamış!")

    if not CHAT_ID:
        raise ValueError("CHAT_ID tanımlanmamış!")

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME.lstrip('@')}\n"
        "İzleme sistemi başlatıldı."
    )

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        try:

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

                    if status != last_status:

                        if status == "ACTIVE":

                            message = (
                                "🟢 HESAP AKTİF\n\n"
                                f"@{USERNAME.lstrip('@')} "
                                "hesabında koruma mesajı bulundu."
                            )

                        else:

                            message = (
                                "🔴 HESAP PASİF\n\n"
                                f"@{USERNAME.lstrip('@')} "
                                "koruma mesajı bulunamadı."
                            )

                        sent = send_telegram(message)

                        if sent:
                            last_status = status

                    else:

                        print("Durum değişmedi.")

                except Exception as e:

                    print("MAIN ERROR:", str(e))
                    print("Hesap durumu korunuyor.")

                print(
                    f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra."
                )

                time.sleep(CHECK_INTERVAL)

        finally:

            try:
                context.close()
            except Exception:
                pass

            browser.close()

            print("CHROMIUM KAPATILDI.")


# =====================================
# BAŞLAT
# =====================================

if __name__ == "__main__":
    main()
