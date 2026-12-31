# Havuz sayfalarının (TR, FR, NL) Odoo sürümünü üretir: odoo/havuz-tr.xml, havuz-fr.xml, havuz-nl.xml
#
# Odoo'da her sayfa, website.layout kullanmayan bağımsız bir QWeb görünümüdür. Görseller ve video Odoo'daki
# herkese açık eklerden (/web/content/<id>/...) gelir. Sayaç önce Odoo'daki veri ekini okur; o ek 20 dakikadan
# eskiyse ya da okunamazsa GitHub'daki veri/havuz.json yedek olarak okunur.
#
# Türkçe sayfa ya da havuz-dil.py değişince: önce `python3 araclar/havuz-dil.py`, sonra bu betik çalıştırılır,
# depoya gönderilir ve Odoo'daki üç görünüm yeniden yüklenir (bkz. claude/1-Euro-Havuzu-durum.md).
#
# Not: Odoo QWeb sabit metni kaçışsız basar (&lt; → <). Bu yüzden XML'e çevirirken script ve style içerikleri
# XML kaçışlı yazılır, Odoo bunları olduğu gibi tarayıcıya verir.
import os, re, sys, json
import html5lib
from lxml import etree

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.bxlfatih.com"
GH_MEDYA = "https://bdvfatihbruxelles.github.io/fatih-ekran/havuz/media/"
GH_VERI = "https://bdvfatihbruxelles.github.io/fatih-ekran/veri/havuz.json"

# Odoo'daki ekler (ir.attachment, herkese açık). Kimlikler 25.11.2026'da oluşturuldu.
EK = {
    "drone.mp4": 3419, "drone-ekran.mp4": 3420, "kusbakisi.jpg": 3421, "logo-white.png": 3422,
    "paylasim.jpg": 3423, "paylasim-fr.jpg": 3424, "paylasim-nl.jpg": 3425,
    "qr-10.png": 3426, "qr-20.png": 3427, "qr-50.png": 3428, "qr-100.png": 3429, "qr-1000.png": 3430,
    "qr-sayfa.png": 3418,
    # 11.12.2026: E görünümü — renkli logo ve üstteki döngü film (telefon ve bilgisayar sürümleri, bekleme kareleri)
    "logo.png": 3511, "site-film-tel.mp4": 3512, "site-film-tel.jpg": 3513, "site-film-masa.mp4": 3514, "site-film-masa.jpg": 3515,
    # 11.12.2026 akşam: 5 Bina görünümü — açılış filmi (telefon ve bilgisayar sürümleri, bekleme kareleri) ve 3D maketin yedi karesi
    "5b-film-tel.mp4": 3525, "5b-film-tel.jpg": 3526, "5b-film-masa.mp4": 3527, "5b-film-masa.jpg": 3528,
    "5b-maket-0.webp": 3529, "5b-maket-1.webp": 3530, "5b-maket-2.webp": 3531, "5b-maket-3.webp": 3532,
    "5b-maket-4.webp": 3533, "5b-maket-5.webp": 3534, "5b-maket-6.webp": 3535,
    # 12.12.2026: akım havuzu — su içi ışık desenleri (After Effects, döşemeli karolar)
    "5b-kostik-1.webp": 3540, "5b-kostik-2.webp": 3541,
}
VERI_EK = 3431  # havuz-veri.json


def url(ad, mutlak=False):
    u = "/web/content/%d/havuz-%s" % (EK[ad], ad)
    return SITE + u if mutlak else u


SAYFALAR = [("index.html", "tr", "havuz"), ("fr.html", "fr", "cagnotte"), ("nl.html", "nl", "donatiepot")]

QR_TABLO = "{" + ", ".join('%s: "%s"' % (a, url("qr-%s.png" % a)) for a in (10, 20, 50, 100, 1000)) + "}"

VERI_AL = """
/* Odoo sürümü: sayaç önce bxlfatih.com'daki veri ekini okur; ek 20 dakikadan eskiyse ya da okunamazsa
   GitHub'daki kopya yedek olarak okunur. */
function veriAl(u) {
  return fetch(u, { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
    var t = d && d.odooYazim ? Date.parse(d.odooYazim) : 0;
    if (t && Math.abs(Date.now() - t) < 20 * 60 * 1000) return d;
    throw new Error("eski");
  }).catch(function () {
    return fetch(CONFIG.apiYedek + "?t=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.json(); });
  });
}
function startLive() {"""


def degistir(s, eski, yeni, adet=1):
    n = s.count(eski)
    if n != adet:
        sys.exit("beklenen %d, bulunan %d: %s" % (adet, n, eski[:70]))
    return s.replace(eski, yeni)


def uret(dosya, dil, yol):
    s = open(os.path.join(KOK, "havuz", dosya), encoding="utf-8").read()
    # medya: sayfadaki bütün "media/..." adresleri Odoo eklerine çevrilir. Bağlantı kapağı (og:image) bilerek GitHub'da
    # kalır, onu sayaç işi toplamla birlikte yeniden çizer (araclar/kapak-ciz.mjs).
    s = degistir(s, 'img.src = "media/qr-" + a + ".png";', "img.src = QR_URL[a];")
    s = re.sub(r'"media/([\w.-]+)"', lambda m: '"%s"' % url(m.group(1)), s)
    kalan = s
    for ad in ("paylasim.jpg", "paylasim-fr.jpg", "paylasim-nl.jpg"):
        kalan = kalan.replace(GH_MEDYA + ad, "")
    if "media/" in kalan:
        sys.exit("çevrilmemiş medya adresi kaldı: " + dosya)
    # dil düğmeleri
    # Dil düğmeleri tam adresle yazılır; Odoo göreli adreslerin başına site dilini (/fr, /nl) ekliyor.
    s = degistir(s, 'href="./"', 'href="%s/havuz"' % SITE)
    s = degistir(s, 'href="fr.html"', 'href="%s/cagnotte"' % SITE)
    s = degistir(s, 'href="nl.html"', 'href="%s/donatiepot"' % SITE)
    # veri
    s = degistir(s, 'api: "../veri/havuz.json",', 'api: "/web/content/%d/havuz-veri.json",\n  apiYedek: "%s",' % (VERI_EK, GH_VERI))
    # Odoo, ziyaretçinin site dilini adresin başına ekleyip yönlendiriyor (/donatiepot → /fr/donatiepot).
    # Sayfa açılınca adres çubuğu kendi temiz adresine döndürülür (QR'lardaki, videolardaki adres).
    temiz = ('(function () { try { var p = "/%s"; if (location.pathname !== p) '
             'history.replaceState(null, "", p + location.search + location.hash); } catch (e) {} })();\n') % yol
    s = degistir(s, "<script>\n", "<script>\n%svar QR_URL = %s;\n" % (temiz, QR_TABLO))
    s = degistir(s, 'fetch(u, { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {',
                 "veriAl(u).then(function (d) {")
    s = degistir(s, "\nfunction startLive() {", VERI_AL)
    kalan = s.replace(GH_VERI, "")
    for ad in ("paylasim.jpg", "paylasim-fr.jpg", "paylasim-nl.jpg"):
        kalan = kalan.replace(GH_MEDYA + ad, "")  # bağlantı kapağı bilerek GitHub adresinde kalır
    if "github.io" in kalan:
        sys.exit("GitHub adresi kaldı: " + dosya)

    # HTML → iyi biçimli XML (QWeb)
    kok = html5lib.parse(s, treebuilder="lxml", namespaceHTMLElements=False)
    html = kok.getroot()
    govde = etree.tostring(html, encoding="unicode", method="xml")
    # html5lib SVG öğelerini ad alanı önekiyle yazar (ns0:svg), tarayıcı HTML içinde bunları tanımaz: önek kaldırılır
    onek = re.search(r'xmlns:(\w+)="http://www.w3.org/2000/svg"', govde)
    if onek:
        o = onek.group(1)
        govde = govde.replace('xmlns:%s="http://www.w3.org/2000/svg"' % o, 'xmlns="http://www.w3.org/2000/svg"')
        govde = re.sub(r'<(/?)%s:' % o, r'<\1', govde)
    if re.search(r'</?\w+:\w', govde):
        sys.exit("önekli öğe kaldı: " + dosya)
    if "<t " in govde or "<t>" in govde or ' t-' in govde:
        sys.exit("QWeb ile çakışan öğe ya da öznitelik var: " + dosya)
    xml = '<t t-name="website.havuz_odoo_%s">&lt;!DOCTYPE html&gt;\n%s</t>\n' % (dil, govde)
    etree.fromstring(xml.encode("utf-8"))  # iyi biçimli mi
    os.makedirs(os.path.join(KOK, "odoo"), exist_ok=True)
    hedef = os.path.join(KOK, "odoo", "havuz-%s.xml" % dil)
    open(hedef, "w", encoding="utf-8").write(xml)
    print("yazıldı:", os.path.relpath(hedef, KOK), len(xml), "karakter")


for dosya, dil, yol in SAYFALAR:
    uret(dosya, dil, yol)
json.dump({"ekler": EK, "veri": VERI_EK}, open(os.path.join(KOK, "odoo", "ekler.json"), "w"), indent=1)
