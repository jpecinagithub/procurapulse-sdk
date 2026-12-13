// ProcuraPulse — JavaScript examples (Node 18+ / browser fetch).
// Subscribe and get your key:
// https://rapidapi.com/jpecina/api/procurapulse-spain-eu-public-tenders-api
//
// Run: RAPIDAPI_KEY=your_key node examples.mjs

const HOST = "procurapulse-spain-eu-public-tenders-api.p.rapidapi.com";
const BASE = `https://${HOST}`;

async function call(path, params = {}, options = {}) {
  const url = new URL(BASE + path);
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) url.searchParams.set(key, value);
  }
  const res = await fetch(url, {
    ...options,
    headers: {
      "X-RapidAPI-Key": process.env.RAPIDAPI_KEY,
      "X-RapidAPI-Host": HOST,
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const body = await res.json();
  if (!res.ok) throw new Error(`HTTP ${res.status}: ${body.error || res.statusText}`);
  console.log("Quota remaining:", res.headers.get("x-quota-remaining"));
  return body;
}

// 1) Open IT tenders from PLACSP
const page = await call("/v1/tenders", {
  source: "PLACSP", status: "open", cpv: "72", limit: 5,
});
for (const t of page.data) {
  console.log(t.buyer_name, "|", t.estimated_value, "EUR | closes", t.deadline);
}

// 2) Full-text search with relevance (Spanish, phrases and -exclusion work)
const hits = await call("/v1/search", { q: "limpieza hospital", status: "open" });
console.log(hits.pagination.total, "hospital-cleaning tenders open");

// 3) Closing this week in La Rioja (NUTS ES23)
const soon = await call("/v1/deadlines", { days: 7, region: "ES23" });
console.log(soon.pagination.total, "closing in 7 days in La Rioja");

// 4) Create a webhook alert (paid plans: PRO 3, ULTRA 10, MEGA 30)
if (process.env.CREATE_ALERT === "1") {
  const alert = await call("/v1/alerts", {}, {
    method: "POST",
    body: JSON.stringify({
      name: "La Rioja IT",
      webhook_url: "https://your-server.example.com/webhooks/procurapulse",
      region: "ES23", cpv: "72", min_value: 10000, status: "open",
    }),
  });
  console.log("Alert created. Signing secret (shown once):", alert.data.secret);
}
