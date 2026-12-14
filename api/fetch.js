export default async function handler(req, res) {
  const SUPABASE_URL = "https://qbykfhvdfzsadvepclti.supabase.co";
  const SUPABASE_KEY = "sb_publishable_W0fFRnLhreUB1XQresPERA_UIZ-d_DM";

  const subreddits = [
    "https://www.reddit.com/r/dealsforindia/new.json?limit=25",
    "https://www.reddit.com/r/IndianBeautyDeals/new.json?limit=25"
  ];

  const storeDomains = [
    { name: "Myntra", match: "myntra.com" },
    { name: "Ajio", match: "ajio.com" },
    { name: "Amazon", match: "amazon.in" },
    { name: "Amazon", match: "amzn.to" },
    { name: "Flipkart", match: "flipkart.com" },
    { name: "Flipkart", match: "fkrt.it" },
    { name: "Nykaa", match: "nykaa.com" },
    { name: "Meesho", match: "meesho.com" }
  ];

  let added = 0;
  let debugError = null;

  try {
    const existingRes = await fetch(`${SUPABASE_URL}/rest/v1/products?select=original_url`, {
      headers: { apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}` }
    });
    const existingData = await existingRes.json();
    const existingSet = new Set(Array.isArray(existingData) ? existingData.map(i => i.original_url) : []);

    for (const subUrl of subreddits) {
      if (added >= 6) break;
      try {
        const rRes = await fetch(subUrl, {
          headers: { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StyleCuratorBot/1.0" }
        });
        if (!rRes.ok) {
          debugError = `Reddit status: ${rRes.status}`;
          continue;
        }
        const json = await rRes.json();
        const posts = json?.data?.children || [];

        for (const p of posts) {
          if (added >= 6) break;
          const post = p.data;
          const title = (post.title || "").trim();
          const bodyText = `${post.url || ""} ${post.selftext || ""}`;

          // Extract real store URL from post
          const urls = bodyText.match(/https?:\/\/[^\s\)\]]+/g) || [];
          let targetUrl = null;
          let storeName = null;

          for (const u of urls) {
            const cleanU = u.replace(/&amp;/g, "&");
            const found = storeDomains.find(s => cleanU.toLowerCase().includes(s.match));
            if (found) {
              targetUrl = cleanU;
              storeName = found.name;
              break;
            }
          }

          if (!targetUrl || existingSet.has(targetUrl)) continue;

          // Extract image if available
          let imgUrl = "https://images.unsplash.com/photo-1483985988355-763728e1935b?w=500";
          if (post.preview?.images?.[0]?.source?.url) {
            imgUrl = post.preview.images[0].source.url.replace(/&amp;/g, "&");
          } else if (post.thumbnail && post.thumbnail.startsWith("http")) {
            imgUrl = post.thumbnail;
          }

          const priceMatch = title.match(/(?:₹|Rs\.?|INR|@)\s?(\d[\d,]*)/i);
          const discMatch = title.match(/(\d{2}%\s*off)/i);

          const payload = {
            title: title.slice(0, 130),
            price: priceMatch ? `₹${priceMatch[1]}` : "Loot Price",
            discount: discMatch ? discMatch[1].toUpperCase() : "HOT DEAL",
            store: storeName,
            image_url: imgUrl,
            original_url: targetUrl,
            category: /kurti|dress|top|jeans|shirt|shoe|bag|fashion|saree|myntra|ajio|nykaa|lipstick|serum/.test(title.toLowerCase()) ? "Fashion" : "Loot Deal",
            status: "pending"
          };

          const insRes = await fetch(`${SUPABASE_URL}/rest/v1/products`, {
            method: "POST",
            headers: {
              apikey: SUPABASE_KEY,
              Authorization: `Bearer ${SUPABASE_KEY}`,
              "Content-Type": "application/json",
              Prefer: "return=minimal"
            },
            body: JSON.stringify(payload)
          });

          if (insRes.ok) {
            existingSet.add(targetUrl);
            added++;
          } else {
            debugError = await insRes.text();
          }
        }
      } catch (e) {
        debugError = e.message;
      }
    }

    return res.status(200).json({ success: true, added, debugError });
  } catch (err) {
    return res.status(500).json({ success: false, error: err.message });
  }
}
