import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import json
import re

SUPABASE_URL = "https://qbykfhvdfzsadvepclti.supabase.co"
SUPABASE_KEY = "sb_publishable_W0fFRnLhreUB1XQresPERA_UIZ-d_DM"

QUERIES = [
    "Myntra loot deal discount under 599 India",
    "Ajio fashion sale offer coupon India",
    "Amazon Flipkart loot deal 70% off India",
    "Meesho viral aesthetic finds under 399"
]

SAMPLE_IMAGES = {
    "Myntra": "https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=500",
    "Ajio": "https://images.unsplash.com/photo-1483985988355-763728e1935b?w=500",
    "Amazon": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500",
    "Flipkart": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500",
    "Meesho": "https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=500"
}

def get_existing_titles():
    req = urllib.request.Request(
        f"{SUPABASE_URL}/rest/v1/products?select=title",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            return {item["title"] for item in json.loads(res.read().decode())}
    except Exception:
        return set()

def detect_store(text):
    lower = text.lower()
    for s in ["Myntra", "Ajio", "Amazon", "Flipkart", "Meesho"]:
        if s.lower() in lower:
            return s
    return "Myntra"

def categorize(title):
    lower = title.lower()
    if any(k in lower for k in ["kurti", "dress", "top", "jeans", "shirt", "shoe", "bag", "fashion", "saree", "myntra", "ajio"]):
        return "Fashion"
    if any(k in lower for k in ["lamp", "light", "decor", "organizer", "desk", "aesthetic", "meesho"]):
        return "Aesthetic"
    return "Loot Deal"

def run():
    existing = get_existing_titles()
    added = 0

    for q in QUERIES:
        encoded = urllib.parse.quote(q)
        rss_url = f"https://news.google.com/rss/search?q={encoded}&hl=en-IN&gl=IN&ceid=IN:en"
        try:
            req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                root = ET.fromstring(resp.read())

            for item in root.findall(".//item")[:3]:
                title_el = item.find("title")
                link_el = item.find("link")
                if title_el is None or link_el is None:
                    continue

                clean_title = title_el.text.split(" - ")[0].strip()[:130]
                if clean_title in existing:
                    continue

                store = detect_store(clean_title + " " + q)
                price_match = re.search(r'(?:₹|Rs\.?)\s?(\d[\d,]*)', clean_title)
                price = f"₹{price_match.group(1)}" if price_match else "Under ₹599"

                payload = {
                    "title": clean_title,
                    "price": price,
                    "discount": "50%+ OFF",
                    "store": store,
                    "image_url": SAMPLE_IMAGES.get(store, SAMPLE_IMAGES["Myntra"]),
                    "original_url": link_el.text.strip(),
                    "category": categorize(clean_title),
                    "status": "pending"
                }

                post_req = urllib.request.Request(
                    f"{SUPABASE_URL}/rest/v1/products",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "apikey": SUPABASE_KEY,
                        "Authorization": f"Bearer {SUPABASE_KEY}",
                        "Content-Type": "application/json",
                        "Prefer": "return=minimal"
                    },
                    method="POST"
                )
                urllib.request.urlopen(post_req, timeout=15)
                existing.add(clean_title)
                added += 1
                if added >= 6:
                    break
        except Exception as e:
            print("Error:", e)
        if added >= 6:
            break

    print(f"Successfully added {added} deals!")

if __name__ == "__main__":
    run()
