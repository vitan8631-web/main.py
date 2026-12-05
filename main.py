import asyncio
from patchright.async_api import async_playwright
from playwright_captcha import CaptchaType, ClickSolver, FrameworkType

DONATE_URL = "https://donate.givedirect.org/?cid=16058"
CARD_NUMBER = "5104040287872188"
CARD_EXPIRY = "12/27"
CARD_CVV = "951"

CUSTOMER = {
    "first_name": "Wafa",
    "last_name": "Bro",
    "email": "wafabro65@gmail.com",
    "address": "W245",
    "city": "California",
    "zip": "90011",
    "phone": "(201) 364-4558",
}

async def main():
    async with async_playwright() as p:
        # headless=True عشان نوفر RAM على Railway
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Mobile Safari/537.36",
            viewport={"width": 412, "height": 915},
            locale="en-US",
        )
        page = await context.new_page()

        try:
            print("🌐 Opening donation page...")
            
            # استخدام ClickSolver مع Patchright
            async with ClickSolver(framework=FrameworkType.PATCHRIGHT, page=page) as solver:
                await page.goto(DONATE_URL, wait_until="domcontentloaded", timeout=60000)
                
                print("🛡️ Solving Cloudflare...")
                try:
                    await solver.solve_captcha(
                        captcha_container=page,
                        captcha_type=CaptchaType.CLOUDFLARE_TURNSTILE
                    )
                    print("✅ Cloudflare solved!")
                except Exception as e:
                    print(f"⚠️ Cloudflare failed: {e}")

            await page.wait_for_timeout(3000)

            # ملء الفورم
            print("📝 Filling form...")
            await page.locator('input[name="amount"]').first.fill("5.00")
            await page.locator('input[name="firstname"]').first.fill(CUSTOMER["first_name"])
            await page.locator('input[name="lastname"]').first.fill(CUSTOMER["last_name"])
            await page.locator('input[name="email"]').first.fill(CUSTOMER["email"])
            await page.locator('input[name="add1"]').first.fill(CUSTOMER["address"])
            await page.locator('input[name="city"]').first.fill(CUSTOMER["city"])
            await page.locator('input[name="zip"]').first.fill(CUSTOMER["zip"])
            await page.locator('input[name="phone"]').first.fill(CUSTOMER["phone"])

            # ملء الكارت (PayFields)
            print("💳 Filling card...")
            await page.locator('#number').first.click()
            await page.keyboard.type(CARD_NUMBER, delay=50)
            await page.locator('#expiration').first.click()
            await page.keyboard.type(CARD_EXPIRY.replace("/", ""), delay=50)
            await page.locator('#cvv').first.click()
            await page.keyboard.type(CARD_CVV, delay=50)

            await page.wait_for_timeout(2000)

            # الضغط على Donate
            print("🚀 Clicking Donate...")
            await page.locator('button:has-text("Donate"), input[type="submit"]').first.click()

            # انتظار الرد
            print("⏳ Waiting for response...")
            await page.wait_for_timeout(15000)

            # قراءة الرد
            page_text = await page.inner_text("body")
            print("\n" + "="*60)
            print("📄 PAGE RESPONSE:")
            print("="*60)
            print(page_text[:3000])

            # تصنيف الرد
            if "Insufficient funds" in page_text:
                print("\n❌ Result: DECLINED - INSUFFICIENT FUNDS")
            elif "Declined" in page_text:
                print("\n❌ Result: DECLINED")
            elif "Approved" in page_text or "Thank you" in page_text:
                print("\n✅ Result: APPROVED")
            else:
                print("\n⚠️ Result: UNKNOWN")

            await page.screenshot(path="result.png", full_page=True)
            print("📸 Screenshot saved")

        except Exception as e:
            print(f"❌ Error: {e}")
            await page.screenshot(path="error.png", full_page=True)
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
