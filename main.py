
import os
import time
import requests

USERNAME = os.getenv("USERNAME")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
X_BEARER_TOKEN = os.getenv("X_BEARER_TOKEN")

CHECK_INTERVAL = 15
last_status = None

session = requests.Session()


def send_telegram(message):
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={
                "chat_id": CHAT_ID,
                "text": message
            },
            timeout=15
        )

        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)

        return response.ok

    except requests.RequestException as e:
        print("TELEGRAM ERROR:", e)
        return False


def check_account():
    username = USERNAME.lstrip("@")

    url = (
        "https://api.x.com/2/users/by/username/"
        f"{username}"
    )

    headers = {
        "Authorization": f"Bearer {X_BEARER_TOKEN}"
    }

    params = {
        "user.fields": "protected"
    }

    response = session.get(
        url,
        headers=headers,
        params=params,
        timeout=20
    )

    print("X API STATUS:", response.status_code)

    if response.status_code != 200:
        raise RuntimeError(
            f"X API hatası: {response.status_code} "
            f"{response.text[:500]}"
        )

    data = response.json().get("data")

    if not data or "protected" not in data:
        raise RuntimeError(
            "X API koruma durumu bilgisini döndürmedi."
        )

    print("X PROTECTED:", data["protected"])

    return "PASSIVE" if data["protected"] else "ACTIVE"


def main():
    global last_status

    if not all([USERNAME, BOT_TOKEN, CHAT_ID, X_BEARER_TOKEN]):
        raise ValueError("Gerekli environment değişkenleri eksik!")

    username = USERNAME.lstrip("@")

    print("BOT STARTED")
    print("İZLENEN HESAP:", username)

    send_telegram(
        f"✅ BOT AKTİF!\n\n"
        f"İzlenen hesap: @{username}\n"
        "İzleme sistemi başlatıldı."
    )

    while True:
        try:
            status = check_account()

            print("HESAP DURUMU:", status)

            if status != last_status:
                last_status = status

                if status == "PASSIVE":
                    send_telegram(
                        f"🔴 HESAP PASİF!\n\n"
                        f"@{username} korumalı hesap."
                    )
                else:
                    send_telegram(
                        f"🟢 HESAP AKTİF!\n\n"
                        f"@{username} herkese açık."
                    )

            else:
                print("Durum değişmedi.")

        except Exception as e:
            print("KONTROL HATASI:", str(e))
            print("Önceki hesap durumu korundu.")

        print(f"Sonraki kontrol {CHECK_INTERVAL} saniye sonra.")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
