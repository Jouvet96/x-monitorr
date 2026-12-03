
def check_account():
    if not USERNAME:
        raise ValueError("USERNAME tanımlanmamış!")

    url = f"https://x.com/{USERNAME.lstrip('@')}"

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept-Language": "tr-TR,tr;q=0.9"
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=20
    )

    if response.status_code == 403:
        raise RuntimeError("X erişimi reddetti: HTTP 403")

    if response.status_code != 200:
        raise RuntimeError(
            f"X profili yüklenemedi: HTTP {response.status_code}"
        )

    from html import unescape
    import re

    text = unescape(
        re.sub(r"<[^>]+>", " ", response.text)
    ).lower()

    target_message = (
        "yalnızca onaylı takipçiler "
        f"@{USERNAME.lstrip('@').lower()} hesabının gönderilerini görebilir"
    )

    if target_message in text:
        return "ACTIVE"

    return "PASSIVE"
