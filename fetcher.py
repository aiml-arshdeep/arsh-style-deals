import urllib.request
import xml.etree.ElementTree as ET
import json
import re

SUPABASE_URL = "https://qbykfhvdfzsadvepclti.supabase.co"
SUPABASE_KEY = "sb_publishable_W0fFRnLhreUB1XQresPERA_UIZ-d_DM"

FEEDS = [
    "https://www.desidime.com/deals.rss",
    "https://freekaamaal.com/feed"
]

ALLOWED_STORES = ["myntra", "ajio", "amazon", "flipkart", "meesho", "nykaa"]

def get_existing_urls():
    req = urllib.request.Request(
        f"{SUPABASE_URL}/rest/v1/products?select=original_url",
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            data = json.loads(res.read().decode())
            return {item["original_url"] for item in data}
    except Exception:
        return set()

def extract_store(text):
    lower = text.lower()
    for store in ALLOWED_STORES:
        if store in lower:
            return store.capitalize()
    return None

def extract_price(title):
    match = re.search(r'(?:₹|Rs\.?|INR)\s?(\d[\d,]*)', title, re.IGNORECASE)
    return f"₹{match.group(1)}" if match else "Check Deal"

def extract_discount(title):
    match = re.search(r'(\d{2}%\s*off)', title, re.IGNORECASE)
    return match.group(1).upper() if match else "Hot Deal"

def categorize(title):
    lower = title.lower()
    if any(k in lower for k in ["kurti", "dress", "top", "jeans", "shirt", "shoe", "bag", "watch", "earring", "fashion", "saree"]):
        return "Fashion"
    if any(k in lower for k in ["lamp", "light", "decor", "organizer", "desk", "bottle", "aesthetic", "mirror"]):
        return "Aesthetic"
    return "Loot Deal"

def run():
    existing = get_existing_urls()
    added = 0

    for feed_url in FEEDS:
        try:
            req = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)

            for item in root.findall(".//item")[:20]:
                title_el = item.find("title")
                link_el = item.find("link")
                desc_el = item.find("description")
                if title_el is None or link_el is None:
                    continue

                title = title_el.text.strip()
                link = link_el.text.strip()
                desc = desc_el.text if (desc_el is not None and desc_el.text) else ""

                if link in existing:
                    continue

                store = extract_store(title + " " + desc)
                if not store:
                    continue

                img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', desc)
                image_url = img_match.group(1) if img_match else "https://images.unsplash.com/photo-1483985988355-763728e1935b?w=500"

                payload = {
                    "title": title[:140],
                    "price": extract_price(title),
                    "discount": extract_discount(title),
                    "store": store,
                    "image_url": image_url,
                    "original_url": link,
                    "category": categorize(title),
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
                existing.add(link)
                added += 1
                if added >= 6:
                    break
        except Exception as e:
            print("Feed skip:", e)

    print(f"Done. Added {added} new deals.")

if __name__ == "__main__":
    run()
