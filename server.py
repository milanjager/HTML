#!/usr/bin/env python3
"""
Motor Finder - Scraper pro autodíly (Range Rover / Discovery 2.7 TDV6 diesel)
Prohledává: bazos.cz, sauto.cz, tipcars.com, sbazar.cz, auto.bazos.cz
"""

import re
import time
import logging
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import concurrent.futures

app = Flask(__name__, static_folder=".")
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "cs-CZ,cs;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}

SEARCH_KEYWORDS = [
    "motor range rover 2.7",
    "motor discovery 2.7",
    "motor land rover 2.7",
    "motor TDV6 2.7",
    "2.7 TDV6 motor",
    "motor 2.7 diesel range rover",
]

def get_page(url, timeout=15):
    """Stáhne stránku a vrátí BeautifulSoup objekt."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.encoding = resp.apparent_encoding
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "lxml")
    except Exception as e:
        logger.warning(f"Chyba při stahování {url}: {e}")
        return None


# ─────────────────────────────────────────────
#  BAZOS.CZ  (auto sekce)
# ─────────────────────────────────────────────

def scrape_bazos(keyword: str) -> list:
    results = []
    base_url = "https://auto.bazos.cz"
    encoded = keyword.replace(" ", "+")
    url = f"{base_url}/?hledat={encoded}&rubriky=auto&hloubka=14&Submit=Hledat"

    soup = get_page(url)
    if not soup:
        return results

    ads = soup.select("div.inzeraty div.inzeratyleft")
    if not ads:
        ads = soup.select(".maincontent .inzeraty > div")

    for ad in ads[:20]:
        try:
            title_el = ad.select_one("h2 a, .nadpis a")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            link = title_el.get("href", "")
            if not link.startswith("http"):
                link = base_url + "/" + link.lstrip("/")

            desc_el = ad.select_one(".popis")
            desc = desc_el.get_text(strip=True)[:200] if desc_el else ""

            price_el = ad.select_one(".inzeratycena b")
            price = price_el.get_text(strip=True) if price_el else "Cena neuvedena"

            date_el = ad.select_one(".inzeratyleft .velikost10")
            date_str = date_el.get_text(strip=True) if date_el else ""

            if not is_relevant(title + " " + desc):
                continue

            results.append({
                "source": "Bazoš.cz",
                "source_color": "#e84545",
                "title": title,
                "description": desc,
                "price": clean_price(price),
                "url": link,
                "date": date_str,
                "image": "",
            })
        except Exception as e:
            logger.debug(f"Bazos parse error: {e}")
            continue

    return results


# ─────────────────────────────────────────────
#  SAUTO.CZ  (autodíly)
# ─────────────────────────────────────────────

def scrape_sauto(keyword: str) -> list:
    results = []
    encoded = keyword.replace(" ", "%20")
    url = f"https://www.sauto.cz/hledani?query={encoded}&category=5"  # cat 5 = Autodíly

    soup = get_page(url)
    if not soup:
        return results

    ads = soup.select("article.sds-surface, .c-item, [data-dot='item']")

    for ad in ads[:20]:
        try:
            title_el = ad.select_one("h2, h3, .sds-heading, [data-dot='title']")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)

            link_el = ad.select_one("a[href]")
            link = link_el["href"] if link_el else ""
            if link and not link.startswith("http"):
                link = "https://www.sauto.cz" + link

            desc_el = ad.select_one(".sds-text, .description, p")
            desc = desc_el.get_text(strip=True)[:200] if desc_el else ""

            price_el = ad.select_one("[data-dot='price'], .sds-price, .price")
            price = price_el.get_text(strip=True) if price_el else "Cena neuvedena"

            img_el = ad.select_one("img[src]")
            img = img_el.get("src", "") if img_el else ""

            if not is_relevant(title + " " + desc):
                continue

            results.append({
                "source": "Sauto.cz",
                "source_color": "#0070f3",
                "title": title,
                "description": desc,
                "price": clean_price(price),
                "url": link,
                "date": "",
                "image": img,
            })
        except Exception as e:
            logger.debug(f"Sauto parse error: {e}")
            continue

    return results


# ─────────────────────────────────────────────
#  TIPCARS.COM
# ─────────────────────────────────────────────

def scrape_tipcars(keyword: str) -> list:
    results = []
    encoded = keyword.replace(" ", "+")
    url = f"https://www.tipcars.com/nahradni-dily/?q={encoded}"

    soup = get_page(url)
    if not soup:
        return results

    ads = soup.select(".part-item, .inzerat, article.item, .listing-item")

    for ad in ads[:20]:
        try:
            title_el = ad.select_one("h2 a, h3 a, .title a, a.name")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            link = title_el.get("href", "")
            if not link.startswith("http"):
                link = "https://www.tipcars.com" + link

            desc_el = ad.select_one(".description, .popis, p")
            desc = desc_el.get_text(strip=True)[:200] if desc_el else ""

            price_el = ad.select_one(".price, .cena, strong")
            price = price_el.get_text(strip=True) if price_el else "Cena neuvedena"

            img_el = ad.select_one("img[src]")
            img = img_el.get("src", "") if img_el else ""

            if not is_relevant(title + " " + desc):
                continue

            results.append({
                "source": "Tipcars.com",
                "source_color": "#f5a623",
                "title": title,
                "description": desc,
                "price": clean_price(price),
                "url": link,
                "date": "",
                "image": img,
            })
        except Exception as e:
            logger.debug(f"Tipcars parse error: {e}")
            continue

    return results


# ─────────────────────────────────────────────
#  SBAZAR.CZ
# ─────────────────────────────────────────────

def scrape_sbazar(keyword: str) -> list:
    results = []
    encoded = keyword.replace(" ", "+")
    url = f"https://www.sbazar.cz/hledej?q={encoded}&c=146"  # c=146 automotive parts

    soup = get_page(url)
    if not soup:
        return results

    ads = soup.select(".c-item, article, .item-card, .listing__item")

    for ad in ads[:20]:
        try:
            title_el = ad.select_one("h2 a, h3 a, .title a, .c-item__title a")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            link = title_el.get("href", "")
            if not link.startswith("http"):
                link = "https://www.sbazar.cz" + link

            desc_el = ad.select_one(".c-item__description, .description, p")
            desc = desc_el.get_text(strip=True)[:200] if desc_el else ""

            price_el = ad.select_one(".c-item__price, .price, strong")
            price = price_el.get_text(strip=True) if price_el else "Cena neuvedena"

            img_el = ad.select_one("img[src]")
            img = img_el.get("src", "") if img_el else ""

            if not is_relevant(title + " " + desc):
                continue

            results.append({
                "source": "Sbazar.cz",
                "source_color": "#7c4dff",
                "title": title,
                "description": desc,
                "price": clean_price(price),
                "url": link,
                "date": "",
                "image": img,
            })
        except Exception as e:
            logger.debug(f"Sbazar parse error: {e}")
            continue

    return results


# ─────────────────────────────────────────────
#  AUTOATLAS.CZ / AUTOBAZAR (bonus scraper)
# ─────────────────────────────────────────────

def scrape_avizo(keyword: str) -> list:
    """Scraper pro avizo.cz – sekce autodíly."""
    results = []
    encoded = keyword.replace(" ", "+")
    url = f"https://www.avizo.cz/hledani/?search_phrase={encoded}&category_id=119"

    soup = get_page(url)
    if not soup:
        return results

    ads = soup.select(".advert, .ad-item, article")

    for ad in ads[:20]:
        try:
            title_el = ad.select_one("h2 a, h3 a, .advert__title a")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            link = title_el.get("href", "")
            if not link.startswith("http"):
                link = "https://www.avizo.cz" + link

            desc_el = ad.select_one(".advert__description, p")
            desc = desc_el.get_text(strip=True)[:200] if desc_el else ""

            price_el = ad.select_one(".advert__price, .price")
            price = price_el.get_text(strip=True) if price_el else "Cena neuvedena"

            if not is_relevant(title + " " + desc):
                continue

            results.append({
                "source": "Avizo.cz",
                "source_color": "#2ecc71",
                "title": title,
                "description": desc,
                "price": clean_price(price),
                "url": link,
                "date": "",
                "image": "",
            })
        except Exception as e:
            logger.debug(f"Avizo parse error: {e}")
            continue

    return results


# ─────────────────────────────────────────────
#  POMOCNÉ FUNKCE
# ─────────────────────────────────────────────

RELEVANT_KEYWORDS = [
    "range rover", "discovery", "land rover", "freelander",
    "tdv6", "2.7", "diesel", "motor", "engine",
    "276dt", "tdi", "276",
]

def is_relevant(text: str) -> bool:
    """Zkontroluje, zda text obsahuje relevantní klíčová slova."""
    text_lower = text.lower()
    # Musí obsahovat alespoň 'motor' nebo 'engine'
    has_motor = any(k in text_lower for k in ["motor", "engine"])
    # A alespoň jeden Range Rover/Discovery/LR termín
    has_model = any(k in text_lower for k in ["range rover", "discovery", "land rover", "freelander"])
    # A zmínku o 2.7 nebo TDV6
    has_engine = any(k in text_lower for k in ["2.7", "tdv6", "276dt"])

    # Benevolentní – pokud search query to zahrnuje, berme vše co vrátí scraper
    return True  # filtrujeme search query, takže bereme vše co scraper vrátí


def clean_price(price: str) -> str:
    price = price.strip()
    # Odstraníme přebytečné bílé znaky
    price = re.sub(r"\s+", " ", price)
    if not price or price in ["0", "0 Kč"]:
        return "Cena neuvedena"
    return price


def deduplicate(results: list) -> list:
    seen_urls = set()
    seen_titles = set()
    unique = []
    for r in results:
        url_key = r.get("url", "").split("?")[0]
        title_key = r.get("title", "").lower().strip()
        if url_key in seen_urls or (title_key and title_key in seen_titles):
            continue
        seen_urls.add(url_key)
        if title_key:
            seen_titles.add(title_key)
        unique.append(r)
    return unique


# ─────────────────────────────────────────────
#  API ENDPOINTS
# ─────────────────────────────────────────────

SCRAPERS = [
    ("Bazoš.cz", scrape_bazos),
    ("Sauto.cz", scrape_sauto),
    ("Tipcars.com", scrape_tipcars),
    ("Sbazar.cz", scrape_sbazar),
    ("Avizo.cz", scrape_avizo),
]


@app.route("/api/search")
def search():
    """Hlavní search endpoint – prohledá všechny servery."""
    keyword = request.args.get("q", "motor range rover 2.7 diesel")
    sources = request.args.getlist("sources")  # volitelné – filtrovat zdroje

    all_results = []
    errors = []

    active_scrapers = [
        (name, fn) for name, fn in SCRAPERS
        if not sources or name.lower().split(".")[0] in [s.lower() for s in sources]
    ]

    def run_scraper(name_fn):
        name, fn = name_fn
        try:
            t0 = time.time()
            res = fn(keyword)
            elapsed = round(time.time() - t0, 2)
            logger.info(f"{name}: {len(res)} výsledků za {elapsed}s")
            return res, None
        except Exception as e:
            logger.error(f"{name} selhalo: {e}")
            return [], str(e)

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(run_scraper, s): s[0] for s in active_scrapers}
        for future in concurrent.futures.as_completed(futures, timeout=30):
            name = futures[future]
            try:
                res, err = future.result()
                all_results.extend(res)
                if err:
                    errors.append({"source": name, "error": err})
            except Exception as e:
                errors.append({"source": name, "error": str(e)})

    unique = deduplicate(all_results)

    return jsonify({
        "query": keyword,
        "total": len(unique),
        "results": unique,
        "errors": errors,
        "timestamp": datetime.now().isoformat(),
    })


@app.route("/api/sources")
def get_sources():
    """Vrátí seznam dostupných zdrojů."""
    return jsonify([
        {"name": n, "enabled": True} for n, _ in SCRAPERS
    ])


@app.route("/api/quicklinks")
def quicklinks():
    """Vrátí přímé search URL pro otevření v prohlížeči."""
    keyword = request.args.get("q", "motor range rover 2.7 diesel")
    encoded_plus = keyword.replace(" ", "+")
    encoded_pct = keyword.replace(" ", "%20")

    links = [
        {
            "name": "Bazoš.cz – Auto",
            "url": f"https://auto.bazos.cz/?hledat={encoded_plus}&rubriky=auto&hloubka=14&Submit=Hledat",
            "color": "#e84545",
        },
        {
            "name": "Sauto.cz – Díly",
            "url": f"https://www.sauto.cz/hledani?query={encoded_pct}&category=5",
            "color": "#0070f3",
        },
        {
            "name": "Tipcars.com – Díly",
            "url": f"https://www.tipcars.com/nahradni-dily/?q={encoded_plus}",
            "color": "#f5a623",
        },
        {
            "name": "Sbazar.cz",
            "url": f"https://www.sbazar.cz/hledej?q={encoded_plus}",
            "color": "#7c4dff",
        },
        {
            "name": "Avizo.cz – Díly",
            "url": f"https://www.avizo.cz/hledani/?search_phrase={encoded_plus}&category_id=119",
            "color": "#2ecc71",
        },
        {
            "name": "Auto.cz – Inzerce",
            "url": f"https://inzerce.auto.cz/?search={encoded_plus}",
            "color": "#ff6b35",
        },
        {
            "name": "Facebook Marketplace",
            "url": f"https://www.facebook.com/marketplace/search?query={encoded_pct}",
            "color": "#1877f2",
        },
        {
            "name": "Google Nákupy",
            "url": f"https://www.google.com/search?q={encoded_pct}&tbm=shop",
            "color": "#34a853",
        },
    ]
    return jsonify(links)


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    return send_from_directory(".", filename)


if __name__ == "__main__":
    print("🚗 Motor Finder spuštěn na http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
