
import os
import time
import requests
from playwright.sync_api import sync_playwright

# =====================================
# AYARLAR
# =====================================

USERNAME = os.getenv("USERNAME")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

CHECK_INTERVAL = 60

last_status = None


# =====================================
# TELEGRAM MESAJ GÖNDERME
# =====================================

def send_telegram(message):

    if not BOT_TOKEN or not CHAT_ID:
        print("HATA: BOT_TOKEN veya CHAT_ID eksik!")
        return False

    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

        response = requests.post(
            url,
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
# X HESABI KONTROLÜ
# =====================================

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

            page = browser.new_page(
                locale="tr-TR",
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 "
                    "(KHTML, like Gecko) "
                    "Chrome/124.0 Safari/537.36"
                ),
                extra_http_headers={
                    "Accept-Language": "tr-TR,tr;q=0.9"
                }
            )

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            page.wait_for_timeout(5000)

            if response is None or response.status >= 400:
                raise RuntimeError(
                    "X profili yüklenemedi. "
                    f"HTTP: {response.status if response else 'Bilinmiyor'}"
                )

            text = page.locator("body").inner_text().lower()

            print("PAGE TEXT:")
            print(text[:1500])

            # Dondurulmuş / askıya alınmış hesap ifadeleri

            frozen_messages = [
                "account suspended",
                "account is suspended",
                "hesap askıya alındı",
                "hesabın askıya alındı",
                "account locked",
                "your account is temporarily locked",
                "hesabın kilitlendi"
            ]

            if any(msg in text for msg in frozen_messages):
                return "FROZEN"

            # Profil görünüyorsa aktif kabul et

            profile_visible = (
                page.locator('[data-testid="UserName"]').count() > 0
            )

            if profile_visible:
                return "ACTIVE"

            raise RuntimeError(
                "Hesap durumu doğrulanamadı. "
                "X sayfasında profil bilgisi bulunamadı."
            )

        finally:
            browser.close()


# =====================================
# ANA BOT
# =====================================

def main():

    global last_status

    print("BOT STARTED")

    # 1. BOT BAŞLANGIÇ MESAJI

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        "İzleme sistemi başarıyla başlatıldı."
    )

    # 2. SÜREKLİ HESAP KONTROLÜ

    while True:

        try:

            current_status = check_account()

            print("CURRENT STATUS:", current_status)
            print("LAST STATUS:", last_status)

            # 3. İLK DURUM VE DURUM DEĞİŞİKLİĞİ

            if current_status != last_status:

                if current_status == "ACTIVE":

                    if last_status == "FROZEN":

                        send_telegram(
                            f"🟢 HESAP YENİDEN AKTİF!\n\n"
                            f"@{USERNAME} hesabı tekrar açıldı."
                        )

                    else:

                        send_telegram(
                            f"🟢 HESAP AKTİF!\n\n"
                            f"@{USERNAME} hesabı erişilebilir durumda."
                        )

                elif current_status == "FROZEN":

                    send_telegram(
                        f"🔴 HESAP DONDURULMUŞ!\n\n"
                        f"@{USERNAME} hesabı askıya alınmış veya kilitlenmiş."
                    )

                last_status = current_status

            else:

                print("Durum değişmedi. Yeni mesaj gönderilmedi.")

        except Exception as e:

            print("MAIN ERROR:", str(e))

            # Belirsiz durumlarda yanlış hesap bildirimi gönderme.

        print(f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra.")

        time.sleep(CHECK_INTERVAL)


# =====================================
# PROGRAMI BAŞLAT
# =====================================

if __name__ == "__main__":
    main()
