import re
import asyncio
from playwright.async_api import async_playwright

async def scrape_cars():
    results = []
    url = "https://www.carsensor.net/usedcar/free/index.html"
    max_retries = 3
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={'width': 1280, 'height': 800}
        )
        page = await context.new_page()
        
        await page.route("**/*.{png,jpg,jpeg,svg,css,woff,woff2}", lambda route: route.abort())

        success = False
        for attempt in range(max_retries):
            try:
                print(f"Попытка {attempt + 1}: Заходим на {url}...")
                await page.goto(url, wait_until="commit", timeout=30000)
                await page.wait_for_timeout(2000)
                success = True
                break
            except Exception as e:
                print(f"Ошибка при попытке {attempt + 1}: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)
        
        if not success:
            print("Не удалось загрузить страницу после всех попыток.")
            await browser.close()
            return []

        try:
            cards = await page.query_selector_all('div[class*="cassette"], .carCardList__item')
            if not cards:
                cards = await page.query_selector_all('a[href*="/usedcar/detail/"]')

            print(f"Найдено блоков для анализа: {len(cards)}")

            for card in cards:
                try:
                    href = await card.evaluate("el => el.querySelector('a')?.href || el.href || ''")
                    
                    if "/usedcar/detail/" not in href or "javascript" in href:
                        continue

                    text_content = await card.inner_text()
                    if not text_content: continue

                    lines = [l.strip() for l in text_content.split('\n') if l.strip()]
                    full_name = lines[0] if lines else "Car"

                    price_match = re.search(r'([\d,.]+)\s*万円', text_content)
                    if price_match:
                        raw_price = price_match.group(1).replace(',', '')
                        price_val = float(raw_price)
                    else:
                        price_val = 0.0

                    year_match = re.search(r'(20\d{2}|19\d{2})', text_content)
                    year = int(year_match.group(1)) if year_match else 2023

                    colors = ["White", "Black", "Silver", "Blue", "Red", "Pearl"]
                    found_color = "Other"
                    for c in colors:
                        if c.lower() in text_content.lower():
                            found_color = c
                            break

                    parts = full_name.split(' ', 1)
                    brand = parts[0] if len(parts) > 1 else "Import"
                    model = parts[1] if len(parts) > 1 else full_name

                    results.append({
                        "brand": brand[:50],
                        "model": model[:100],
                        "year": year,
                        "price": price_val,
                        "color": found_color,
                        "url": href
                    })
                    
                    if len(results) >= 50: break

                except Exception:
                    continue

        except Exception as e:
            print(f"Ошибка во время парсинга: {e}")
        finally:
            await browser.close()
            
    print(f"ФИНАЛЬНО СОБРАНО: {len(results)}")
    return results