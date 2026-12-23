
import os
import time
import requests
from playwright.sync_api import sync_playwright

USERNAME = os.getenv("USERNAME", "xndvjo").strip().lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

CHECK_INTERVAL = 15
last_status = None


def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("TELEGRAM TOKEN VEYA CHAT ID EKSİK!")
        return False

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": CHAT_ID, "text": message},
            timeout=20
        )
        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)
        return response.ok and response.json().get("ok") is True

    except Exception as e:
        print("TELEGRAM ERROR:", str(e))
        return False


def check_account():
    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    profile_url = f"https://x.com/{USERNAME}"

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox"]
        )

        try:
            context = browser.new_context(
                locale="tr-TR",
                viewport={"width": 1366, "height": 768},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                )
            )

            page = context.new_page()

            # Önce X ana sayfasını aç
            try:
                page.goto(
                    "https://twitter.com/",
                    wait_until="domcontentloaded",
                    timeout=30000
                )
                page.wait_for_timeout(3000)
            except Exception as e:
                print("ANA SAYFA UYARISI:", str(e))

            # Ardından profil sayfasına git
            response = page.goto(
                profile_url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            if response is None:
                raise RuntimeError("X sayfasından yanıt alınamadı.")

            print("X HTTP STATUS:", response.status)

            page.wait_for_timeout(7000)

            page_text = page.locator("body").inner_text().lower()

            target_message = (
                "yalnızca onaylı takipçiler "
                f"@{USERNAME.lower()} hesabının gönderilerini görebilir"
            )

            if target_message in page_text:
                print("KORUMA MESAJI BULUNDU!")
                return "ACTIVE"

            if response.status != 200:
                raise RuntimeError(
                    f"X erişimi reddetti: HTTP {response.status}"
                )

            if not page_text.strip():
                raise RuntimeError("X sayfası boş döndü.")

            unavailable_markers = [
                "something went wrong",
                "try again",
                "log in to x",
                "bu isteği tamamlayamıyoruz"
            ]

            if any(x in page_text for x in unavailable_markers):
                raise RuntimeError("X profil içeriği yüklenemedi.")

            print("KORUMA MESAJI BULUNAMADI!")
            return "PASSIVE"

        finally:
            browser.close()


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

            print("HESAP DURUMU:", current_status)

            if current_status != last_status:
                if current_status == "ACTIVE":
                    send_telegram(
                        f"🟢 HESAP AKTİF\n\n"
                        f"@{USERNAME} koruma mesajı bulundu."
                    )
                else:
                    send_telegram(
                        f"🔴 HESAP PASİF\n\n"
                        f"@{USERNAME} koruma mesajı bulunamadı."
                    )

                last_status = current_status

            else:
                print("Durum değişmedi.")

        except Exception as e:
            print("MAIN ERROR:", str(e))

            if last_status != "UNKNOWN":
                send_telegram(
                    f"⚠️ KONTROL EDİLEMEDİ\n\n"
                    f"@{USERNAME}\nHata: {str(e)}"
                )
                last_status = "UNKNOWN"

        print(f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra.")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
