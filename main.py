import os
import time
import threading
import requests

from http.server import BaseHTTPRequestHandler, HTTPServer


# =====================================
# AYARLAR
# =====================================

USERNAME = (
    os.getenv("X_USERNAME") or os.getenv("USERNAME", "")
).strip().lstrip("@")
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()
X_BEARER_TOKEN = os.getenv("X_BEARER_TOKEN", "").strip()

CHECK_INTERVAL = 60

last_status = None

TELEGRAM_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"


# =====================================
# WEB SUNUCUSU (Render için)
# =====================================

class Ping(BaseHTTPRequestHandler):

    def do_GET(self):
        self.send_response(200)
        self.end_headers()

    do_HEAD = do_GET

    def log_message(self, *args):
        pass


def start_web():
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), Ping)
    threading.Thread(target=server.serve_forever, daemon=True).start()


# =====================================
# TELEGRAM MESAJI
# =====================================

def send_telegram(message):

    try:
        response = requests.post(
            TELEGRAM_URL,
            json={"chat_id": CHAT_ID, "text": message},
            timeout=15
        )

        print("TELEGRAM STATUS:", response.status_code)
        return response.status_code == 200

    except requests.RequestException as e:
        # Hata metni token içerebilir, sadece türünü yaz
        print("TELEGRAM ERROR:", type(e).__name__)
        return False


# =====================================
# HESAP KONTROLÜ
# =====================================

def check_account():

    print("\nYENİ KONTROL:", USERNAME)

    try:
        response = requests.get(
            f"https://api.x.com/2/users/by/username/{USERNAME}",
            params={"user.fields": "protected"},
            headers={"Authorization": f"Bearer {X_BEARER_TOKEN}"},
            timeout=20
        )

        if response.status_code != 200:
            print("X API HATASI:", response.status_code, response.text[:300])
            return None

        result = response.json()

        # Kapatılmış, silinmiş veya askıdaki hesapta "data" gelmez
        errors = {e.get("title") for e in result.get("errors", [])}
        if "data" not in result and errors & {"Not Found Error", "Forbidden"}:
            print("HESAP BULUNAMADI:", response.text[:300])
            return "YOK"

        protected = result.get("data", {}).get("protected")

        if protected is None:
            print("HESAP BİLGİSİ ALINAMADI:", response.text[:300])
            return None

        return "AKTİF" if protected else "PASİF"

    except (requests.RequestException, ValueError) as e:
        print("X KONTROL HATASI:", type(e).__name__)
        return None


# =====================================
# ANA PROGRAM
# =====================================

def main():

    global last_status

    if not USERNAME:
        raise ValueError("X_USERNAME TANIMLANMAMIŞ!")

    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN TANIMLANMAMIŞ!")

    if not CHAT_ID:
        raise ValueError("CHAT_ID TANIMLANMAMIŞ!")

    if not X_BEARER_TOKEN:
        raise ValueError("X_BEARER_TOKEN TANIMLANMAMIŞ!")

    start_web()

    print("BOT STARTED")
    print("İZLENEN HESAP:", USERNAME)

    send_telegram(
        "✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{USERNAME}\n"
        "Kontrol sistemi başlatıldı.\n"
        f"Kontrol aralığı: {CHECK_INTERVAL} saniye."
    )

    while True:

        new_status = check_account()

        if new_status is None:
            print("DURUM BELİRLENEMEDİ. TEKRAR DENENECEK.")

        elif last_status is None:
            # İlk kontrol: durumu sadece kaydet, mesaj atma
            last_status = new_status
            print("BAŞLANGIÇ DURUMU:", new_status)

        elif new_status != last_status:

            print("DURUM DEĞİŞTİ:", new_status)

            if new_status == "AKTİF":
                message = (
                    "🟢 HESAP AKTİF!\n\n"
                    f"İzlenen hesap: @{USERNAME}\n"
                    "Hesap korumalı."
                )
            elif new_status == "YOK":
                message = (
                    "🔴 HESAP PASİF!\n\n"
                    f"İzlenen hesap: @{USERNAME}\n"
                    "Hesap bulunamadı veya askıda."
                )
            else:
                message = (
                    "🔴 HESAP PASİF!\n\n"
                    f"İzlenen hesap: @{USERNAME}\n"
                    "Hesap korumalı değil."
                )

            if send_telegram(message):
                last_status = new_status

        else:
            print("DURUM DEĞİŞMEDİ:", new_status)

        print("SONRAKİ KONTROL", CHECK_INTERVAL, "SANİYE SONRA.")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("BOT DURDURULDU")

    except Exception as e:
        print("MAIN ERROR:", str(e))
        raise
