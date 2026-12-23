
import os
import time
import requests
import re
from html import unescape

USERNAME = os.getenv("USERNAME", "xndvjo").strip().lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

CHECK_INTERVAL = 15
last_status = None

session = requests.Session()


def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("HATA: BOT_TOKEN veya CHAT_ID eksik!")
        return False

    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

        response = session.post(
            url,
            data={
                "chat_id": CHAT_ID,
                "text": message
            },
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

    url = f"https://x.com/{USERNAME}"

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8"
    }

    response = session.get(
        url,
        headers=headers,
        timeout=20
    )

    print("X HTTP STATUS:", response.status_code)

    if response.status_code != 200:
        raise RuntimeError(
            f"X profili yüklenemedi: HTTP {response.status_code}"
        )

    page_text = unescape(
        re.sub(r"<[^>]+>", " ", response.text)
    ).lower()

    page_text = re.sub(r"\s+", " ", page_text)

    target_message = (
        "yalnızca onaylı takipçiler "
        f"@{USERNAME.lower()} hesabının gönderilerini görebilir"
    )

    if target_message in page_text:
        print("KORUMA MESAJI BULUNDU!")
        return "ACTIVE"

    print("KORUMA MESAJI BULUNAMADI!")
    return "PASSIVE"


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
                        f"@{USERNAME} hesabının koruma mesajı bulundu."
                    )

                elif current_status == "PASSIVE":
                    send_telegram(
                        f"🔴 HESAP PASİF\n\n"
                        f"@{USERNAME} hesabının koruma mesajı bulunamadı."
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
