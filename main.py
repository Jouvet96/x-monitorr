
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
            page = browser.new_page(locale="tr-TR")
            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            page.wait_for_timeout(5000)

            if response is None or response.status >= 400:
                raise RuntimeError(
                    f"X profili yüklenemedi. HTTP: "
                    f"{response.status if response else 'Yanıt yok'}"
                )

            text = page.locator("body").inner_text().lower()

            target_message = (
                "yalnızca onaylı takipçiler "
                "@xndvjo hesabının gönderilerini görebilir"
            )

            if target_message in text:
                return "ACTIVE"

            return "PASSIVE"

        finally:
            browser.close()
