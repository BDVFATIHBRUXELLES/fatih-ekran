#!/usr/bin/env python3
"""Bağış havuzu sayfasını üç dilde üretir.

Kaynak: araclar/havuz-sablon.html (tasarım ve betik) ve aşağıdaki METIN tablosu (her satır: Türkçe, Fransızca, Flemenkçe).
Çıktı: havuz/index.html, havuz/fr.html, havuz/nl.html. Bu üç dosya elle düzenlenmez:
    python3 araclar/havuz-dil.py
Şablonda karşılığı olmayan ya da kullanılmayan metin varsa betik durur.
"""
import json, re
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SITE = "https://www.bxlfatih.com"
SAYFA = (("tr", "index.html", "havuz"), ("fr", "fr.html", "cagnotte"), ("nl", "nl.html", "donatiepot"))
B = "\u00a0"  # bölünmeyen boşluk

METIN = {
    "oglocale": ("tr_TR", "fr_BE", "nl_BE"),
    "kapak": ("paylasim.jpg", "paylasim-fr.jpg", "paylasim-nl.jpg"),
    "baslik": ("5 Ek Bina Bağış Havuzu · Brüksel Fatih Camii", "Cagnotte du projet 5 bâtiments · Mosquée Fatih de Bruxelles", "Donatiepot project 5 gebouwen · Fatih Moskee Brussel"),
    "tanim": ("Beş ek bina hedefimize sizin desteğinizle yaklaşıyoruz. Her katkı bizi bir adım ileri taşıyor.",
              "Grâce à votre soutien, nous nous rapprochons de notre objectif de cinq bâtiments. Chaque contribution nous fait avancer d'un pas.",
              "Dankzij uw steun komen we dichter bij ons doel van vijf gebouwen. Elke bijdrage brengt ons een stap vooruit."),
    "ogtanim": ("Birlikte büyüyen bir gelecek. Her katkı bizi bir adım ileri taşıyor.", "Ensemble, faisons grandir notre avenir. Chaque contribution nous fait avancer d'un pas.", "Samen laten we onze toekomst groeien. Elke bijdrage brengt ons een stap vooruit."),
    "cami": ("Brüksel Fatih Camii", "Mosquée Fatih de Bruxelles", "Fatih Moskee Brussel"),
    "kampanya": ("5 Ek Bina Kampanyası", "Projet 5 bâtiments", "Project 5 gebouwen"),
    # --- ilk ekran ---
    "h1": ("Birlikte büyüyen bir gelecek.", "Ensemble, faisons grandir notre avenir.", "Samen laten we onze toekomst groeien."),
    "giris": ("Beş ek bina hedefimize sizin desteğinizle yaklaşıyoruz. Her katkı bizi bir adım ileri taşıyor.",
              "Grâce à votre soutien, nous nous rapprochons de notre objectif de cinq bâtiments. Chaque contribution nous fait avancer d'un pas.",
              "Dankzij uw steun komen we dichter bij ons doel van vijf gebouwen. Elke bijdrage brengt ons een stap vooruit."),
    "toplanan": ("Havuzda toplanan", "Déjà réuni dans la cagnotte", "Al samen in de pot"),
    "yenibagis": ("Yeni bağış · Allah razı olsun", "Nouveau don · Qu'Allah vous en récompense", "Nieuwe gift · Moge Allah u belonen"),
    "canli": ("Canlı", "En direct", "Live"),
    "evlerad": ("Bugünkü camimiz mavi, beş ek bina hedefi sarı. Sarı seviye, hedefin tamamlanan oranını gösterir.",
                "Notre mosquée aujourd'hui en bleu, l'objectif des cinq bâtiments en jaune. Le niveau jaune indique la part de l'objectif déjà atteinte.",
                "Onze moskee vandaag in het blauw, het doel van vijf gebouwen in het geel. Het gele niveau toont welk deel van het doel bereikt is."),
    "tamamlanan": ("Tamamlanan", "Atteint", "Bereikt"),
    "hedef": ("Hedef", "Objectif", "Doel"),
    "kalan": ("Hedefe kalan", "Reste à réunir", "Nog nodig"),
    "yukleniyor": ("Güncel tutar yükleniyor", "Chargement du montant actuel", "Actueel bedrag wordt geladen"),
    "qralt": ("Bu sayfayı telefonda açan QR kod", "QR code qui ouvre cette page sur votre téléphone", "QR-code die deze pagina op uw telefoon opent"),
    "okut": ("Telefonunuzla okutun, bağışınızı yapın", "Scannez avec votre téléphone et faites un don", "Scan met uw telefoon en doe een gift"),
    "tutarsec": ("Bağış tutarınızı seçin", "Choisissez le montant de votre don", "Kies het bedrag van uw gift"),
    "farkli": ("Farklı tutar", "Autre montant", "Ander bedrag"),
    "bagisyap": ("Bağış yap", "Faire un don", "Doe een gift"),
    "guven": ("Ödeme, Mollie'nin güvenli sayfasında Bancontact ile yapılır.", "Le paiement se fait par Bancontact sur la page sécurisée de Mollie.", "U betaalt met Bancontact op de beveiligde pagina van Mollie."),
    "havaleile": ("Havaleyle bağış", "Donner par virement", "Geven via overschrijving"),
    # --- beş bina ---
    "mavi": ("Mavi bugünümüz.", "Le bleu, notre présent.", "Blauw is ons heden."),
    "sari": ("Sarı geleceğimiz.", "Le jaune, notre avenir.", "Geel is onze toekomst."),
    "gsoz": ("Mavi, bugün ibadet ettiğimiz camimiz. Sarı, camimize katmayı hedeflediğimiz beş bina. Hepsi camiye bitişik ve bağlantılı. Bir binaya dokunun, yerini makette görün.",
             "En bleu, la mosquée où nous prions aujourd'hui. En jaune, les cinq bâtiments que nous souhaitons y ajouter. Tous sont attenants et reliés à la mosquée. Touchez un bâtiment pour le voir sur la maquette.",
             "In het blauw de moskee waar we vandaag bidden. In het geel de vijf gebouwen die we eraan willen toevoegen. Ze zijn allemaal aangrenzend aan en verbonden met de moskee. Tik op een gebouw om het op de maquette te zien."),
    "maketalt": ("Fatih Camii'nin ve satın almayı hedeflediğimiz beş binanın maketi", "Maquette de la Mosquée Fatih et des cinq bâtiments que nous souhaitons acquérir", "Maquette van de Fatih Moskee en de vijf gebouwen die we willen aankopen"),
    "l_bugun": ("Bugünkü camimiz", "Notre mosquée aujourd'hui", "Onze moskee vandaag"),
    "l_hedef": ("Hedeflediğimiz 5 bina", "Les 5 bâtiments visés", "De 5 beoogde gebouwen"),
    "l_bahce": ("Bahçe", "Jardin", "Tuin"),
    "b1": ("İdari bina ve kütüphane", "Bâtiment administratif et bibliothèque", "Administratief gebouw en bibliotheek"),
    "b1a": ("Lojmanlar ve bahçe", "Logements de fonction et jardin", "Dienstwoningen en tuin"),
    "b2": ("Hanımlar, gençler, yaşlılar", "Femmes, jeunes, aînés", "Vrouwen, jongeren, ouderen"),
    "b2a": ("Her birine ayrı lokal", "Un local pour chacun", "Voor elk een eigen lokaal"),
    "b3": ("Eğitim", "Enseignement", "Onderwijs"),
    "b3a": ("Hafta sonu eğitimleri, okul sonrası etüt", "Cours du week-end, étude après l'école", "Weekendlessen, studiebegeleiding na school"),
    "b4": ("Gelir getiren daireler", "Appartements de rapport", "Appartementen met huurinkomsten"),
    "b4a": ("Hizmetlerin kalıcı desteği", "Un soutien durable aux services", "Blijvende steun voor de dienstverlening"),
    "b5": ("Çok amaçlı salon", "Salle polyvalente", "Polyvalente zaal"),
    "b5a": ("Hayır çarşısı, konferans, taziye, gasilhane", "Marché caritatif, conférences, condoléances, toilette mortuaire", "Liefdadigheidsmarkt, lezingen, condoleances, rituele wassing"),
    "b6a": ("Binaların arasında", "Entre les bâtiments", "Tussen de gebouwen"),
    "filmad": ("Kuşbakışı bugünkü görünümden beş binanın maketine kısa bir film.", "Un court film, de la vue aérienne actuelle à la maquette des cinq bâtiments.", "Een korte film, van het huidige luchtbeeld naar de maquette van de vijf gebouwen."),
    # --- diğer yollar ---
    "havalebas": ("Banka uygulamasıyla havale", "Virement avec votre application bancaire", "Overschrijven met uw bankapp"),
    "qr10alt": ("10 euro havale için QR kod", "QR code pour un virement de 10 €", "QR-code voor een overschrijving van 10 €"),
    "qrsec": ("QR tutarını seçin", "Choisir le montant du QR code", "Kies het bedrag van de QR-code"),
    "qryardim": ("Banka uygulamanızı açın ve bu kodu QR ile havale bölümünden okutun. Hesap, tutar ve açıklama hazır gelir. Kod telefonun kamerasıyla değil, banka uygulamasıyla okutulur.",
                 "Ouvrez votre application bancaire et scannez ce code avec la fonction de virement par QR code. Le compte, le montant et la communication sont déjà remplis. Scannez-le avec l'application bancaire, pas avec l'appareil photo du téléphone.",
                 "Open uw bankapp en scan deze code met de functie om over te schrijven via QR-code. Rekening, bedrag en mededeling worden vooraf ingevuld. Scan met de bankapp, niet met de camera van uw telefoon."),
    "hesapsahibi": ("Hesap sahibi", "Titulaire", "Begunstigde"),
    "aciklama": ("Açıklama", "Communication", "Mededeling"),
    "ibankopya": ("IBAN'ı kopyala", "Copier l'IBAN", "IBAN kopiëren"),
    "nasil": ("Nasıl çalışır", "Comment ça marche", "Hoe werkt het"),
    "a1": ("Tutarınızı seçin ve “Bağış yap” düğmesine dokunun", "Choisissez un montant et touchez « Faire un don »", "Kies een bedrag en tik op ‘Doe een gift’"),
    "a2": ("Ödemeyi banka uygulamanızda onaylayın", "Confirmez le paiement dans votre application bancaire", "Bevestig de betaling in uw bankapp"),
    "a3": ("Katkınız havuza eklensin, toplam herkes için büyüsün", "Votre don rejoint la cagnotte et le total grandit pour tous", "Uw gift komt in de pot en het totaal groeit voor iedereen"),
    "sayim": ("Başlangıç: 24 Kasım 2026 itibarıyla 2.650.000 €. Sonrasında çevrim içi bağış linklerimizden gelen bağışlar yaklaşık 5 dakikada bir eklenir. Banka havaleleri ve elden verilen bağışlar günde bir kez eklenir.",
              "Point de départ : 2.650.000 € au 24 novembre 2026. Ensuite, les dons faits via nos liens en ligne sont ajoutés environ toutes les 5 minutes. Les virements bancaires et les dons remis en main propre sont ajoutés une fois par jour.",
              "Vertrekpunt: 2.650.000 € op 24 november 2026. Daarna worden giften via onze onlinelinks ongeveer om de 5 minuten toegevoegd. Overschrijvingen en contante giften worden één keer per dag toegevoegd."),
    "paylasbas": ("Birlikte daha güçlüyüz", "Ensemble, nous sommes plus forts", "Samen staan we sterker"),
    "paylassoz": ("Bu sayfayı ailenizle ve dostlarınızla paylaşın.", "Partagez cette page avec votre famille et vos proches.", "Deel deze pagina met uw familie en vrienden."),
    "paylas": ("Paylaş", "Partager", "Delen"),
    "linkkopya": ("Linki kopyala", "Copier le lien", "Link kopiëren"),
    # --- alt bilgi ---
    "yasal": ('Ödeme Mollie\'nin güvenli ödeme sayfasında yapılır. Bu sayfada bağışçı adı ya da kişisel bilgi gösterilmez, yalnızca toplam tutar ve güncelleme zamanı görünür. Bağışlar <a href="https://www.bxlfatih.com/terms">Şartlar</a> ve <a href="https://www.bxlfatih.com/privacy">Gizlilik Politikası</a> çerçevesinde alınır.',
              'Le paiement s\'effectue sur la page de paiement sécurisée de Mollie. Cette page n\'affiche ni le nom des donateurs ni aucune donnée personnelle, seulement le montant total et l\'heure de mise à jour. Les dons sont reçus conformément à nos <a href="https://www.bxlfatih.com/fr/terms">Conditions</a> et à notre <a href="https://www.bxlfatih.com/fr/privacy">Politique de confidentialité</a>.',
              'De betaling gebeurt op de beveiligde betaalpagina van Mollie. Deze pagina toont geen namen van schenkers of persoonsgegevens, alleen het totaalbedrag en het tijdstip van de update. Giften worden ontvangen volgens onze <a href="https://www.bxlfatih.com/nl/terms">Voorwaarden</a> en ons <a href="https://www.bxlfatih.com/nl/privacy">Privacybeleid</a>.'),
    "adressatir": ("Chaussée de Haecht 88, 1030 Schaerbeek, Belçika<br>İşletme no 0414.002.928 · RPM Bruxelles", "Chaussée de Haecht 88, 1030 Schaerbeek, Belgique<br>N° d'entreprise 0414.002.928 · RPM Bruxelles", "Haachtsesteenweg 88, 1030 Schaarbeek, België<br>Ondernemingsnr. 0414.002.928 · RPR Brussel"),
    "cerez": ('<a href="https://www.bxlfatih.com/cookie-policy">Çerez Politikası</a>', '<a href="https://www.bxlfatih.com/fr/cookie-policy">Politique de cookies</a>', '<a href="https://www.bxlfatih.com/nl/cookie-policy">Cookiebeleid</a>'),
    # --- teşekkür ---
    "tsk": ("Allah razı olsun.", "Qu'Allah vous en récompense.", "Moge Allah u belonen."),
    "tsksoz": ("Bağışınız kısa süre içinde havuza eklenir. Dilerseniz sayfayı sevdiklerinizle paylaşın.", "Votre don sera bientôt ajouté à la cagnotte. Si vous le souhaitez, partagez la page avec vos proches.", "Uw gift wordt binnenkort aan de pot toegevoegd. Deel de pagina gerust met uw naasten."),
    "tskkapat": ("Sayfaya dön", "Retour à la page", "Terug naar de pagina"),
}

# Betiğin kullandığı metinler ("#" yerine sayı gelir)
TXT = {
    "sayi": ("tr-TR", "nl-BE", "nl-BE"),   # Fransızca sayfa da sitedeki gibi 2.650.000 € biçimini kullanır
    "tarih": ("tr-TR", "fr-BE", "nl-BE"),
    "yuzde": ("%#", "#" + B + "%", "#%"),
    "bagis": METIN["bagisyap"],
    "bagisfarkli": ("Tutarı kendim yazacağım", "Je choisis le montant moi-même", "Ik vul zelf het bedrag in"),
    "bugun": ("Bugün gelen", "Aujourd'hui", "Vandaag"),
    "dun": ("Dün gelen", "Hier", "Gisteren"),
    "guncel": ("Son güncelleme:", "Mise à jour :", "Bijgewerkt:"),
    "veriyok": ("Güncel tutar şu an alınamıyor. Bağış düğmeleri çalışmaya devam ediyor.", "Le montant actuel est momentanément indisponible. Vous pouvez toujours faire un don.", "Het actuele bedrag is even niet beschikbaar. U kunt nog steeds een gift doen."),
    "qralt": ("# euro havale için QR kod", "QR code pour un virement de # €", "QR-code voor een overschrijving van # €"),
    "ibanok": ("IBAN kopyalandı", "IBAN copié", "IBAN gekopieerd"),
    "linkok": ("Link kopyalandı", "Lien copié", "Link gekopieerd"),
    "paylasim": ("Brüksel Fatih Camii'nin 5 Ek Bina kampanyası. Birlikte büyüyen bir gelecek için siz de katkıda bulunun.",
                 "Le projet 5 bâtiments de la Mosquée Fatih de Bruxelles. Contribuez vous aussi à faire grandir notre avenir.",
                 "Het project 5 gebouwen van de Fatih Moskee Brussel. Draag ook bij aan onze gezamenlijke toekomst."),
}

# İlk ekrandaki QR kod sayfanın kendi adresini açar (resim sayfanın içinde)
QR = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACEAAAAhAQAAAAB/n//CAAAAzUlEQVR42mP8z8DA0MjEwMDAwMB00OUFEwNz/R1FcSamT6w7TjCwMNw8o8fAxMBswMDAxMf0yYKB6SGrTAsDk30Dzz8GhrsCLLwNLP9u/pFhYBEylJBhYPmawuK8neG3xpvfDYxXH074bc943235z92Mh29c5mZnvOz6Zf1RJua1r/0YWJTtv59Zzfh1472v7AynYl7wNjD8vxN7t4HhgPtF1wYmeZkZ0xiYPr3fr8fAxKB5ZRMDE8NHLjUGJj4u+wwGpoenT1xiYERyOQD61UOeln9TKAAAAABJRU5ErkJggg==",
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACEAAAAhAQAAAAB/n//CAAAAzUlEQVR42mP8z8DA0MjEwMDAwMB0MC2FiYFF/uViKQamT9InTjAwMQhLMTAwMVz5wMDAxKfrYMHA9PBGUAsDw//3S/83MF0rkbnDwBz599tGLsavap9S+Jn9hX4xCTPxHD/Gx8A8hfPyIy3G19oXD11n+n1/thMD03cbNzsGJo5yFhsGll8bf6ceZ3z4U+31VKavxTkmDEyafQ83MTAcSDrp2cAkL7unjYHp0510PwYmBr7PWxiYGG7w7WFg4jOL8WNgevj4wDoGRiSXAwA1xUJOu6j0hgAAAABJRU5ErkJggg==",
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACEAAAAhAQAAAAB/n//CAAAAzElEQVR42mP8z8DA0MjEwMDAwMB0MCuFiYFF/uZ6KQamT/onTjAwMXy3YmBgYnh1gYGBiU87wYKB6eENoxYGJvsJBv8YmK61xdxhYLzF9atfmOWduw8LA5Nq+9VXDEwvLh/jY2CewPnikhbL+9mTTl1n4i4/7cTAdKHEzo6B8QXbu05ppm/aE0IYGB5tY3jdwPQt3MeEgUn9iOAmBqaDC3sqGJjkvx5pYWD69O5+AAMTg6rzFgYWhou3LRiY+CTX+DEwPbyXsY6BEcnlAIz7QFf+FQPlAAAAAElFTkSuQmCC",
)


def fr(s):   # Fransızcada iki noktadan önce ve tırnak içlerinde bölünmeyen boşluk
    return s.replace(" :", B + ":").replace("« ", "«" + B).replace(" »", B + "»")


def uret():
    sablon = (KOK / "araclar" / "havuz-sablon.html").read_text(encoding="utf-8")
    for i, (dil, dosya, yol) in enumerate(SAYFA):
        d = {k: (fr(v[i]) if dil == "fr" else v[i]) for k, v in METIN.items()}
        txt = {k: (fr(v[i]) if dil == "fr" else v[i]) for k, v in TXT.items()}
        d.update(dil=dil, site=SITE + ("" if dil == "tr" else "/" + dil), adres=SITE + "/" + yol, kisaadres="bxlfatih.com/" + yol, qr=QR[i],
                 txt=json.dumps(txt, ensure_ascii=False))
        for k in ("tr", "fr", "nl"):
            d["sec_" + k] = ' aria-current="page"' if k == dil else ""
        kullanilan = set(re.findall(r"\[\[(\w+)\]\]", sablon))
        if kullanilan != set(d):
            raise SystemExit("eşleşmeyen metin: %s" % sorted(kullanilan ^ set(d)))
        s = re.sub(r"\[\[(\w+)\]\]", lambda m: d[m.group(1)], sablon)
        (KOK / "havuz" / dosya).write_text(s, encoding="utf-8")
        print("yazıldı: havuz/" + dosya, len(s))


if __name__ == "__main__":
    uret()
