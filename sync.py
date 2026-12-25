"""Reads the featured listings from the public Zome profile page and writes listings.json."""
import json, sys
from playwright.sync_api import sync_playwright

PROFILE = "https://www.zome.pt/pt/emma-chou-u17822"
JS = r"""() => {
  const out = new Map();
  const count = n => new Set([...n.querySelectorAll('a[href*="MPT"]')].map(a => a.pathname)).size;
  for (const a of document.querySelectorAll('a[href*="MPT"]')) {
    if (!/(ZMPT|EMPT)\d+$/.test(a.pathname) || out.has(a.pathname)) continue;
    let card = a;
    while (card.parentElement && count(card.parentElement) <= 1) card = card.parentElement;
    const lines = card.innerText.split('\n').map(s => s.trim()).filter(Boolean);
    const price = lines.find(l => /\d\s*€/.test(l));
    if (!price || lines.some(l => /vendido|arrendado/i.test(l))) continue;
    const type = lines.find(l => /^(Apartamento|Moradia|Prédio|Comércio|Loja|Terreno|Escritório|Armazém|Garagem|Quinta)\b/.test(l));
    const place = lines.find(l => l.includes(',') && !/€/.test(l));
    const imgs = [...card.querySelectorAll('.swiper-slide-active img'), ...card.querySelectorAll('img')];
    const img = imgs.map(i => i.currentSrc || i.src).find(s => s.startsWith('https://images.zome.pt/'));
    if (!type || !place || !img) continue;
    const p = place.split(',').map(s => s.trim());
    const item = {type, place: p.length > 2 ? p[0] + ', ' + p[p.length - 2] : p.join(', '),
                  price, url: a.href.split('?')[0], img: img.split('?')[0]};
    if (lines.includes('Desde')) item.from = true;
    out.set(a.pathname, item);
  }
  return [...out.values()].slice(0, 8);
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1366, "height": 900}, locale="pt-PT")
    page.goto(PROFILE, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector('a[href*="MPT"]', timeout=60000)
    for _ in range(8):
        page.mouse.wheel(0, 700)
        page.wait_for_timeout(1000)
    page.wait_for_timeout(3000)
    items = page.evaluate(JS)
    browser.close()

if not items:
    sys.exit("No listings found; keeping the previous listings.json")
with open("listings.json", "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=1)
print(len(items), "listings")
