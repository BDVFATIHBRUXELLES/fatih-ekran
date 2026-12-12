/*
  Fatih havuz köprüsü (Cloudflare Worker)

  Mollie'de bir bağış ödendiğinde Mollie bu adrese haber verir (Developers > Webhooks, olay: payment-link.paid).
  Köprü haberi doğrular ve GitHub'daki "Bağış havuzu sayımı" işini hemen başlatır. Böylece toplam 5 dakika
  beklemeden, yaklaşık 2–3 dakikada ekranlara ve siteye düşer. 5 dakikalık sayım yedek olarak çalışmaya devam eder.

  Köprü hiçbir tutar, isim ya da ödeme bilgisi saklamaz ve iletmez; yalnızca sayımı başlatır.
  Sayımın kendisi (Mollie'den okuma, toplam) GitHub'daki işte olduğu gibi kalır.

  Cloudflare'de Worker ayarlarına girilecek gizli değişkenler (Settings > Variables and Secrets, tür: Secret):
    GITHUB_TOKEN           GitHub'da yalnız BDVFATIHBRUXELLES/fatih-ekran deposu için, "Actions: Read and write"
                           izinli ince ayarlı (fine-grained) jeton
    MOLLIE_WEBHOOK_SECRET  Mollie webhook'u oluşturulunca gösterilen imza sırrı (signing secret)
  İkisini de başkan kendisi girer; bu dosyada ve depoda hiçbir gizli değer yoktur.

  İmza sırrı girilmemişse köprü hiçbir isteği kabul etmez (yanlışlıkla açık kalmasın diye).
*/

const DEPO = "BDVFATIHBRUXELLES/fatih-ekran";
const IS = "havuz.yml";

export default {
  async fetch(istek, env, ctx) {
    if (istek.method !== "POST") {
      return new Response("Fatih havuz köprüsü çalışıyor.", { status: 200, headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    const govde = await istek.text();

    if (!env.MOLLIE_WEBHOOK_SECRET || !env.GITHUB_TOKEN) {
      return new Response("Köprü henüz ayarlanmadı.", { status: 503 });
    }
    const imza = istek.headers.get("x-mollie-signature") || "";
    if (!(await imzaDogru(env.MOLLIE_WEBHOOK_SECRET, govde, imza))) {
      return new Response("İmza geçersiz.", { status: 401 });
    }

    /* Mollie'ye hemen yanıt ver; sayımı arkada başlat */
    ctx.waitUntil(sayimiBaslat(env.GITHUB_TOKEN));
    return new Response("ok", { status: 200 });
  },
};

/* Mollie: X-Mollie-Signature = "sha256=<hex>", ham gövdenin HMAC-SHA256'sı. Başlık birden çok değer taşıyabilir (virgülle). */
async function imzaDogru(sir, govde, baslik) {
  if (!baslik) return false;
  const anahtar = await crypto.subtle.importKey("raw", new TextEncoder().encode(sir), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const ham = await crypto.subtle.sign("HMAC", anahtar, new TextEncoder().encode(govde));
  const beklenen = [...new Uint8Array(ham)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return baslik.split(",").some((d) => esit(d.trim().replace(/^sha256=/, "").toLowerCase(), beklenen));
}
function esit(a, b) {
  if (a.length !== b.length) return false;
  let f = 0;
  for (let i = 0; i < a.length; i++) f |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return f === 0;
}

/* GitHub'da sayımı başlat. Aynı anda gelen birkaç bağış tek sayımda birleşir: işin "havuz-sayim" grubu
   en çok bir bekleyen çalışma tutar. */
async function sayimiBaslat(jeton) {
  const yanit = await fetch(`https://api.github.com/repos/${DEPO}/actions/workflows/${IS}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${jeton}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "fatih-havuz-kopru",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref: "main" }),
  });
  if (yanit.status !== 204) console.log("GitHub sayımı başlatmadı:", yanit.status, (await yanit.text()).slice(0, 200));
}
