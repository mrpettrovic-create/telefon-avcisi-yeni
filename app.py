import streamlit as st
import requests
import re
import html
import time
from urllib.parse import urlparse

st.set_page_config(
    page_title="Telefon Avcısı",
    page_icon="📱",
    layout="wide"
)

st.title("📱 Telefon Avcısı")
st.caption("Ankara ve İstanbul'daki iPhone ilanlarını keşfet.")

MODELLER = [
    "iPhone 13", "iPhone 13 Pro", "iPhone 13 Pro Max",
    "iPhone 14", "iPhone 14 Pro", "iPhone 14 Pro Max",
    "iPhone 15", "iPhone 15 Pro", "iPhone 15 Pro Max",
    "iPhone 16", "iPhone 16 Pro", "iPhone 16 Pro Max",
    "iPhone 17", "iPhone 17 Pro", "iPhone 17 Pro Max"
]


def temizle(metin):
    metin = html.unescape(str(metin or ""))
    metin = re.sub(r"<[^>]*>", " ", metin)
    metin = re.sub(r"\s+", " ", metin)
    return metin.strip()


def normalize(metin):
    metin = temizle(metin).lower()
    metin = metin.replace("ı", "i")
    metin = re.sub(r"[^a-z0-9]+", " ", metin)
    return re.sub(r"\s+", " ", metin).strip()


def model_eslesiyor(metin, model):
    """
    Seçilen modelin gerçekten geçmesini sağlar.
    Örneğin iPhone 15 Pro aramasında 15 Pro Max'i kabul etmez.
    """
    metin_n = normalize(metin)
    model_n = normalize(model)

    desen = r"(?<!\w)" + re.escape(model_n) + r"(?!\s+max\b)(?!\w)"
    return re.search(desen, metin_n) is not None


def uygun_sayfa(link, baslik):
    try:
        alan_adi = urlparse(link).netloc.lower().split(":")[0]
    except Exception:
        return False

    sahibinden_mi = (
        alan_adi == "sahibinden.com"
        or alan_adi.endswith(".sahibinden.com")
    )
    letgo_mu = (
        alan_adi == "letgo.com"
        or alan_adi.endswith(".letgo.com")
    )

    if not (sahibinden_mi or letgo_mu):
        return False

    yol = urlparse(link).path.lower()
    engelli_yollar = [
        "/kategori/", "/arama", "/search", "/magaza/",
        "/store/", "/marka/", "/category/"
    ]
    if any(parca in yol for parca in engelli_yollar):
        return False

    baslik_n = normalize(baslik)
    engelli_basliklar = [
        "fiyatlari modelleri",
        "fiyatlari ve modelleri",
        "tum ilanlar",
        "arama sonuclari",
        "cep telefonu fiyatlari"
    ]
    if any(normalize(ifade) in baslik_n for ifade in engelli_basliklar):
        return False

    return True


def fiyat_bul(metin):
    metin = temizle(metin)

    eslesmeler = re.findall(
        r"(?<!\d)(\d{1,3}(?:[.,]\d{3})+|\d{4,6})\s*(?:TL|₺)",
        metin,
        flags=re.IGNORECASE
    )

    for deger in eslesmeler:
        try:
            fiyat = int(re.sub(r"[.,]", "", deger))
            if 1000 <= fiyat <= 1000000:
                return fiyat
        except ValueError:
            continue

    return None


def brave_ara(api_key, sorgu, freshness):
    parametreler = {
        "q": sorgu,
        "count": 20,
        "country": "TR",
        "search_lang": "tr",
        "safesearch": "moderate"
    }

    if freshness:
        parametreler["freshness"] = freshness

    cevap = requests.get(
        "https://api.search.brave.com/res/v1/web/search",
        headers={
            "Accept": "application/json",
            "X-Subscription-Token": api_key
        },
        params=parametreler,
        timeout=30
    )
    cevap.raise_for_status()
    return cevap.json().get("web", {}).get("results", [])


col1, col2 = st.columns(2)

with col1:
    st.subheader("🔎 Arama kriterleri")

    tarih = st.selectbox(
        "İlan tarihi",
        ["Tüm ilanlar", "Son 24 saat", "Son 3 gün", "Son 7 gün", "Son 30 gün"]
    )

    min_fiyat = st.number_input(
        "Minimum fiyat (TL)",
        min_value=0,
        value=0,
        step=1000
    )

    max_fiyat = st.number_input(
        "Maksimum fiyat (TL)",
        min_value=0,
        value=60000,
        step=1000
    )

    sehir = st.text_input(
        "Şehir bilgisi (isteğe bağlı)",
        value="Ankara, İstanbul",
        help="Bir şehir veya birden fazla şehir yazabilirsin. Örn: Ankara, İstanbul"
    )

    modeller = st.multiselect(
        "iPhone modelleri",
        MODELLER,
        default=["iPhone 15 Pro", "iPhone 16 Pro", "iPhone 17 Pro"]
    )

    kaynaklar = st.multiselect(
        "İlan kaynakları",
        ["Sahibinden", "Letgo"],
        default=["Sahibinden", "Letgo"]
    )

    ara = st.button("🔍 İlanları Ara", type="primary")

with col2:
    st.subheader("📋 Arama özeti")
    st.write(f"**Tarih:** {tarih}")
    st.write(f"**Fiyat:** {min_fiyat:,} - {max_fiyat:,} TL")
    st.write(f"**Şehir:** {sehir}")
    st.write(f"**Modeller:** {', '.join(modeller) if modeller else 'Seçilmedi'}")
    st.write(f"**Kaynaklar:** {', '.join(kaynaklar) if kaynaklar else 'Seçilmedi'}")

if ara:
    if min_fiyat > max_fiyat:
        st.error("Minimum fiyat maksimum fiyattan büyük olamaz.")
    elif not modeller or not kaynaklar:
        st.warning("En az bir model ve ilan kaynağı seçmelisin.")
    else:
        try:
            api_key = st.secrets["BRAVE_API_KEY"]
        except Exception:
            api_key = ""

        if not api_key:
            st.error("Brave API anahtarı bulunamadı. Streamlit Secrets ayarını kontrol et.")
        else:
            sehirler = [
                parca.strip()
                for parca in sehir.split(",")
                if parca.strip()
            ]

            freshness = {
                "Tüm ilanlar": None,
                "Son 24 saat": "pd",
                "Son 3 gün": "pw",
                "Son 7 gün": "pw",
                "Son 30 gün": "pm"
            }

            sonuclar = {}
            model_eslesmedi = 0
            fiyat_yok = 0
            fiyat_disinda = 0
            uygun_link_sayisi = 0
            hata_sayisi = 0

            toplam_arama = len(kaynaklar) * len(sehirler) * len(modeller)
            tamamlanan = 0

            ilerleme = st.progress(0)
            durum = st.empty()

            for kaynak in kaynaklar:
                domain = "sahibinden.com" if kaynak == "Sahibinden" else "letgo.com"

                for sehir_adi in sehirler:
                    for model in modeller:
                        # Şehir ve model sorguda birlikte kullanılıyor.
                        # Tırnaklı şehir şartı kaldırıldı; daha fazla ilan yakalanabilir.
                        sorgular = [
                            f'site:{domain} "{model}" {sehir_adi} satılık',
                            f'site:{domain} {model} {sehir_adi} ikinci el telefon'
                        ]

                        for sorgu in sorgular:
                            try:
                                ilanlar = brave_ara(
                                    api_key,
                                    sorgu,
                                    freshness[tarih]
                                )

                                for ilan in ilanlar:
                                    link = ilan.get("url", "").strip()
                                    baslik = temizle(ilan.get("title", ""))
                                    aciklama = temizle(ilan.get("description", ""))
                                    icerik = f"{baslik} {aciklama}"

                                    if not link or link in sonuclar:
                                        continue

                                    if not uygun_sayfa(link, baslik):
                                        continue

                                    uygun_link_sayisi += 1

                                    if not model_eslesiyor(icerik, model):
                                        model_eslesmedi += 1
                                        continue

                                    # Şehir filtresi uygulanmaz. Kullanıcının girdiği
                                    # şehir yalnızca Brave arama sorgusunu yönlendirir.
                                    sehir_notu = "Şehir kullanıcı girişine göre arandı; ilan metninden doğrulanmadı"

                                    fiyat = fiyat_bul(icerik)

                                    if fiyat is None:
                                        fiyat_yok += 1
                                        continue

                                    if fiyat < min_fiyat or fiyat > max_fiyat:
                                        fiyat_disinda += 1
                                        continue

                                    sonuclar[link] = {
                                        "başlık": baslik or "Başlık bulunamadı",
                                        "açıklama": aciklama,
                                        "link": link,
                                        "kaynak": kaynak,
                                        "şehir": sehir_adi,
                                        "şehir_notu": sehir_notu,
                                        "model": model,
                                        "fiyat": fiyat
                                    }

                            except requests.exceptions.HTTPError as hata:
                                hata_sayisi += 1
                                durum.warning(
                                    f"{kaynak} aramasında HTTP hatası: {hata}"
                                )
                            except requests.exceptions.RequestException:
                                hata_sayisi += 1

                            # API'ye çok sık istek göndermemek için kısa ara.
                            time.sleep(0.15)

                        tamamlanan += 1
                        durum.write(f"Aramalar yapılıyor: {tamamlanan}/{toplam_arama}")
                        ilerleme.progress(tamamlanan / toplam_arama)

            ilerleme.empty()
            durum.empty()

            liste = list(sonuclar.values())
            liste.sort(key=lambda x: x["fiyat"])

            st.divider()
            st.subheader(f"📱 Bulunan ilanlar: {len(liste)}")

            st.caption(
                f"Uygun ilan sayfası: {uygun_link_sayisi} · "
                f"Model eşleşmeyen: {model_eslesmedi} · "
                f"Fiyatı bulunamayan: {fiyat_yok} · "
                f"Fiyat aralığı dışındaki: {fiyat_disinda} · "
                f"İstek hatası: {hata_sayisi}"
            )

            if tarih in ["Son 3 gün", "Son 7 gün"]:
                st.warning(
                    "Brave bu iki seçenek için haftalık zaman filtresi kullanabilir. "
                    "Son 3 gün kesin ilan yayın tarihi olarak doğrulanamaz."
                )

            if tarih != "Tüm ilanlar":
                st.info(
                    "Tarih filtresi arama motorunun sayfa güncelliğine göre çalışır; "
                    "ilanın gerçek yayın tarihi olmayabilir."
                )

            if liste:
                for ilan in liste:
                    with st.container(border=True):
                        st.markdown(f"### {ilan['başlık']}")
                        st.subheader(f"{ilan['fiyat']:,} TL")
                        if ilan["açıklama"]:
                            st.write(ilan["açıklama"])

                        st.caption(
                            f"{ilan['kaynak']} · {ilan['şehir']} · "
                            f"{ilan['model']} · {ilan['şehir_notu']}"
                        )
                        st.link_button("İlanı aç", ilan["link"])
            else:
                st.warning(
                    "Bu kriterlerde fiyatı tespit edilebilen ilan bulunamadı. "
                    "Bazı ilanlarda arama motoru fiyat bilgisini göstermeyebilir."
                )

st.divider()
st.caption(
    "Telefon Avcısı | Arama motoru sonuçları her zaman güncel veya yayında olmayabilir. "
    "İlanı açarak kaynak sayfasından kontrol et. Satın alma kararı tamamen sende."
)
