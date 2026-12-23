
import os
import time
import glob
import requests

from playwright.sync_api import sync_playwright


# =========================
# AYARLAR
# =========================

USERNAME = os.getenv("USERNAME", "").strip()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()

CHECK_INTERVAL = 15

TARGET_MESSAGE = "bu gönderiler korumalı"

last_status = None


# =========================
# TELEGRAM MESAJI
# =========================

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("TELEGRAM ERROR: BOT_TOKEN veya CHAT_ID eksik!")
        return False

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    for attempt in range(1, 4):
        try:
            response = requests.post(
                url,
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

        except Exception as error:
            print(f"TELEGRAM ERROR ({attempt}/3):", error)

        time.sleep(3)

    return False


# =========================
# CHROMIUM DOSYASINI BUL
# =========================

def find_chromium():
    browser_path = os.environ.get(
        "PLAYWRIGHT_BROWSERS_PATH",
        "/opt/render/.cache/ms-playwright"
    )

    patterns = [
        os.path.join(
            browser_path,
            "chromium-*",
            "chrome-linux64",
            "chrome"
        ),
        os.path.join(
            browser_path,
            "chromium-*",
            "chrome-linux",
            "chrome"
        )
    ]

    candidates = []

    for pattern in patterns:
        candidates.extend(glob.glob(pattern))

    if not candidates:
        raise FileNotFoundError(
            "Chromium bulunamadı. Playwright tarayıcı kurulumu kontrol edilmeli."
        )

    executable = max(candidates, key=os.path.getmtime)

    print("CHROMIUM BULUNDU:", executable)

    return executable


# =========================
# X HESABI KONTROLÜ
# =========================

def check_account(page):
    username = USERNAME.lstrip("@")

    if not username:
        raise ValueError("USERNAME tanımlanmamış!")

    url = f"https://x.com/{username}"

    print("\nYENİ KONTROL BAŞLIYOR")
    print("X URL:", url)

    response = page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=45000
    )

    page.wait_for_timeout(4000)

    if response is None:
        raise RuntimeError("X sitesinden yanıt alınamadı.")

    print("X HTTP STATUS:", response.status)

    if response.status >= 400:
        raise RuntimeError(
            f"X erişimi başarısız. HTTP: {response.status}"
        )

    body_text = page.locator("body").inner_text().casefold()
    page_title = page.title()

    print("X SAYFA BAŞLIĞI:", page_title)

    # Sayfanın gerçekten izlenen hesaba ait olduğunu doğrula.
    username_marker = f"@{username.casefold()}"

    if username_marker not in body_text and username_marker not in page_title.casefold():
        raise RuntimeError(
            "Profil doğrulanamadı. Durum belirlenemedi."
        )

    # İstenen korumalı hesap mesajı varsa ACTIVE.
    if TARGET_MESSAGE in body_text:
        print("KORUMA MESAJI BULUNDU!")
        return "ACTIVE"

    # Sayfa başarıyla yüklendi ve profil doğrulandı.
    print("KORUMA MESAJI BULUNAMADI!")
    return "PASSIVE"


# =========================
# DURUM DEĞİŞİKLİĞİ
# =========================

def notify_status(status):
    global last_status

    if status == last_status:
        print("Durum değişmedi.")
        return

    if status == "ACTIVE":
        message = (
            "🟢 HESAP AKTİF!\n\n"
            f"İzlenen hesap: @{USERNAME.lstrip('@')}\n"
            "X sayfasında korumalı gönderi mesajı bulundu."
        )

    else:
        message = (
            "🔴 HESAP PASİF!\n\n"
            f"İzlenen hesap: @{USERNAME.lstrip('@')}\n"
            "X sayfasında korumalı gönderi mesajı bulunamadı."
        )

    if send_telegram(message):
        last_status = status
        print("YENİ DURUM TELEGRAM'A GÖNDERİLDİ:", status)
    else:
        print("Telegram mesajı gönderilemedi. Sonraki kontrolde tekrar denenecek.")


# =========================
# ANA PROGRAM
# =========================

def main():
    global last_status

    if not USERNAME:
        raise ValueError("Render USERNAME değişkeni eksik!")

    if not BOT_TOKEN:
        raise ValueError("Render BOT_TOKEN değişkeni eksik!")

    if not CHAT_ID:
        raise ValueError("Render CHAT_ID değişkeni eksik!")

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME.lstrip("@"))

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME.lstrip('@')}\n"
        "İzleme sistemi başlatıldı."
    )

    with sync_playwright() as p:

        while True:
            browser = None
            context = None

            try:
                executable = find_chromium()

                browser = p.chromium.launch(
                    headless=True,
                    executable_path=executable,
                    args=[
                        "--no-sandbox",
                        "--disable-dev-shm-usage"
                    ]
                )

                context = browser.new_context(
                    locale="tr-TR",
                    user_agent=(
                        "Mozilla/5.0 (X11; Linux x86_64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/131.0.0.0 Safari/537.36"
                    )
                )

                page = context.new_page()

                while True:
                    try:
                        status = check_account(page)
                        print("HESAP DURUMU:", status)

                        notify_status(status)

                    except Exception as error:
                        print("KONTROL HATASI:", error)
                        print(
                            "Durum belirlenemedi. "
                            "Son bilinen durum korunuyor."
                        )

                    print(
                        f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra."
                    )

                    time.sleep(CHECK_INTERVAL)

            except Exception as error:
                print("MAIN ERROR:", error)
                print("15 saniye sonra yeniden denenecek.")

                time.sleep(CHECK_INTERVAL)

            finally:
                if context is not None:
                    try:
                        context.close()
                    except Exception as error:
                        print("CONTEXT CLOSE ERROR:", error)

                if browser is not None:
                    try:
                        browser.close()
                    except Exception as error:
                        print("BROWSER CLOSE ERROR:", error)


if __name__ == "__main__":
    main()
