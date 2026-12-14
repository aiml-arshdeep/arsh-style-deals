export default async function handler(req, res) {
  const SUPABASE_URL = "https://qbykfhvdfzsadvepclti.supabase.co";
  const SUPABASE_KEY = "sb_publishable_W0fFRnLhreUB1XQresPERA_UIZ-d_DM";

  const feeds = [
    "https://www.desidime.com/deals.rss",
    "https://www.indiafreestuff.in/feed",
    "https://dealsheaven.in/feed"
  ];

  const stores = ["myntra", "ajio", "amazon", "flipkart", "meesho", "nykaa"];
  let added = 0;

  try {
    // Existing URLs check
    const existingRes = await fetch(`${SUPABASE_URL}/rest/v1/products?select=original_url`, {
      headers: { apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}` }
    });
    const existingData = await existingRes.json();
    const existingSet = new Set((existingData || []).map(i => i.original_url));

    for (const feedUrl of feeds) {
      if (added >= 6) break;
      try {
        const rssRes = await fetch(feedUrl, { headers: { "User-Agent": "Mozilla/5.0" } });
        const xml = await rssRes.text();
        const items = xml.split("<item>").slice(1, 15);

        for (const rawItem of items) {
          if (added >= 6) break;
          const titleMatch = rawItem.match(/<title><!\[CDATA\[(.*?)\]\]><\/title>|<title>(.*?)<\/title>/);
          const linkMatch = rawItem.match(/<link>(.*?)<\/link>/);
          const imgMatch = rawItem.match(/src=["'](https?:\/\/[^"']+\.(?:jpg|jpeg|png|webp)[^"']*)["']/i);

          if (!titleMatch || !linkMatch) continue;
          const title = (titleMatch[1] || titleMatch[2] || "").replace(/<[^>]*>/g, "").trim();
          const dealPageUrl = linkMatch[1].trim();
          const lower = (title + " " + rawItem).toLowerCase();

          const matchedStore = stores.find(s => lower.includes(s));
          if (!matchedStore || existingSet.has(dealPageUrl)) continue;

          const priceMatch = title.match(/(?:₹|Rs\.?|INR)\s?(\d[\d,]*)/i);
          const discMatch = title.match(/(\d{2}%\s*off)/i);

          const payload = {
            title: title.slice(0, 130),
            price: priceMatch ? `₹${priceMatch[1]}` : "Hot Deal",
            discount: discMatch ? discMatch[1].toUpperCase() : "50%+ OFF",
            store: matchedStore.charAt(0).toUpperCase() + matchedStore.slice(1),
            image_url: imgMatch ? imgMatch[1] : "https://images.unsplash.com/photo-1483985988355-763728e1935b?w=500",
            original_url: dealPageUrl,
            category: /kurti|dress|top|jeans|shirt|shoe|bag|fashion|saree|myntra|ajio/.test(lower) ? "Fashion" : "Loot Deal",
            status: "pending"
          };

          await fetch(`${SUPABASE_URL}/rest/v1/products`, {
            method: "POST",
            headers: {
              apikey: SUPABASE_KEY,
              Authorization: `Bearer ${SUPABASE_KEY}`,
              "Content-Type": "application/json",
              Prefer: "return=minimal"
            },
            body: JSON.stringify(payload)
          });

          existingSet.add(dealPageUrl);
          added++;
        }
      } catch (e) {}
    }

    return res.status(200).json({ success: true, added });
  } catch (err) {
    return res.status(500).json({ success: false, error: err.message });
  }
}
