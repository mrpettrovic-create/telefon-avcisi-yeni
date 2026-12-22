
import streamlit as st
import requests
import re
import html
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
    metin = html.unescape(metin or "")
    metin = re.sub(r"<[^>]*>", " ", metin)
    metin = re.sub(r"\s+", " ", metin)
    return metin.strip()


def model_eslesiyor(metin, model):
    metin = temizle(metin).lower()
    model = model.lower()

    # Örneğin 15 Pro aramasında 15 Pro Max ilanını kabul etme.
    desen = r"(?<!\w)" + re.escape(model) + r"(?!\s*max\b)(?!\w)"
    return re.search(desen, metin) is not None


def sehir_eslesiyor(metin, sehir):
    metin = temizle(metin).lower()

    if sehir == "İstanbul":
        return "istanbul" in metin or "ıstanbul" in metin

    return "ankara" in metin


def uygun_sayfa(link, baslik):
    link = link.lower()
    baslik = baslik.lower()

    try:
        alan_adi = urlparse(link).netloc.lower()
    except Exception:
        return False

    if not (
        alan_adi == "sahibinden.com"
        or alan_adi.endswith(".sahibinden.com")
        or alan_adi == "letgo.com"
        or alan_adi.endswith(".letgo.com")
    ):
        return False

    engelli_yollar = [
        "/kategori/",
        "/arama",
        "/search",
        "/magaza/",
        "/store/",
        "/marka/",
        "/category/"
    ]

    if any(yol in link for yol in engelli_yollar):
        return False

    engelli_basliklar = [
        "fiyatları & modelleri",
        "fiyatlari ve modelleri",
        "tüm ilanlar",
        "tum ilanlar",
        "arama sonuçları",
        "arama sonuclari",
        "cep telefonu fiyatları"
    ]

    if any(ifade in baslik for ifade in engelli_basliklar):
        return False

    return True


def fiyat_bul(metin):
    metin = temizle(metin)

    eslesmeler = re.findall(
        r"(?<!\d)(\d{1,3}(?:[.,]\d{3})+|\d{4,6})\s*(?:TL|₺)",
        metin,
        flags=re.IGNORECASE
    )

    fiyatlar = []

    for deger in eslesmeler:
        try:
            fiyat = int(re.sub(r"[.,]", "", deger))
            if 1000 <= fiyat <= 1000000:
                fiyatlar.append(fiyat)
        except ValueError:
            pass

    return fiyatlar[0] if fiyatlar else None


col1, col2 = st.columns(2)

with col1:
    st.subheader("🔎 Arama kriterleri")

    tarih = st.selectbox(
        "İlan tarihi",
        [
            "Tüm ilanlar",
            "Son 24 saat",
            "Son 3 gün",
            "Son 7 gün",
            "Son 30 gün"
        ]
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

    sehir = st.selectbox(
        "Şehir",
        ["Ankara + İstanbul", "Ankara", "İstanbul"]
    )

    modeller = st.multiselect(
        "iPhone modelleri",
        MODELLER,
        default=[
            "iPhone 15 Pro",
            "iPhone 16 Pro",
            "iPhone 17 Pro"
        ]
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
            sehirler = (
                ["Ankara", "İstanbul"]
                if sehir == "Ankara + İstanbul"
                else [sehir]
            )

            freshness = {
                "Tüm ilanlar": None,
                "Son 24 saat": "pd",
                "Son 3 gün": "pw",
                "Son 7 gün": "pw",
                "Son 30 gün": "pm"
            }

            sonuclar = []
            gorulen_linkler = set()
            fiyat_yok = 0
            fiyat_disinda = 0
            sehir_eslesmedi = 0
            model_eslesmedi = 0

            toplam_arama = len(kaynaklar) * len(sehirler) * len(modeller)
            tamamlanan = 0

            ilerleme = st.progress(0)
            durum = st.empty()

            for kaynak in kaynaklar:

                domain = (
                    "sahibinden.com"
                    if kaynak == "Sahibinden"
                    else "letgo.com"
                )

                for sehir_adi in sehirler:

                    for model in modeller:

                        sorgu = (
                            f'site:{domain} "{model}" '
                            f'"{sehir_adi}" satılık iPhone'
                        )

                        parametreler = {
                            "q": sorgu,
                            "count": 20,
                            "country": "TR",
                            "search_lang": "tr"
                        }

                        if freshness[tarih]:
                            parametreler["freshness"] = freshness[tarih]

                        try:
                            cevap = requests.get(
                                "https://api.search.brave.com/res/v1/web/search",
                                headers={
                                    "Accept": "application/json",
                                    "X-Subscription-Token": api_key
                                },
                                params=parametreler,
                                timeout=25
                            )

                            cevap.raise_for_status()
                            veriler = cevap.json()

                            ilanlar = veriler.get(
                                "web", {}
                            ).get("results", [])

                            for ilan in ilanlar:

                                link = ilan.get("url", "")
                                baslik = temizle(ilan.get("title", ""))
                                aciklama = temizle(
                                    ilan.get("description", "")
                                )

                                if not link or link in gorulen_linkler:
                                    continue

                                if not uygun_sayfa(link, baslik):
                                    continue

                                icerik = baslik + " " + aciklama

                                if not model_eslesiyor(icerik, model):
                                    model_eslesmedi += 1
                                    continue

                                if not sehir_eslesiyor(icerik, sehir_adi):
                                    sehir_eslesmedi += 1
                                    continue

                                fiyat = fiyat_bul(icerik)

                                if fiyat is None:
                                    fiyat_yok += 1
                                    continue

                                if fiyat < min_fiyat or fiyat > max_fiyat:
                                    fiyat_disinda += 1
                                    continue

                                gorulen_linkler.add(link)

                                sonuclar.append({
                                    "başlık": baslik,
                                    "açıklama": aciklama,
                                    "link": link,
                                    "kaynak": kaynak,
                                    "şehir": sehir_adi,
                                    "model": model,
                                    "fiyat": fiyat
                                })

                        except requests.exceptions.HTTPError:
                            st.error(
                                f"{kaynak} API hatası: {cevap.status_code}"
                            )

                        except requests.exceptions.RequestException:
                            st.error(
                                f"{kaynak} bağlantı hatası oluştu."
                            )

                        tamamlanan += 1
                        durum.write(
                            f"Aramalar yapılıyor: {tamamlanan}/{toplam_arama}"
                        )
                        ilerleme.progress(tamamlanan / toplam_arama)

            ilerleme.empty()
            durum.empty()

            st.divider()
            st.subheader(f"📱 Bulunan ilanlar: {len(sonuclar)}")

            st.caption(
                f"Model eşleşmeyen: {model_eslesmedi} · "
                f"Şehir eşleşmeyen: {sehir_eslesmedi} · "
                f"Fiyatı bulunamayan: {fiyat_yok} · "
                f"Fiyat aralığı dışındaki: {fiyat_disinda}"
            )

            if tarih in ["Son 3 gün", "Son 7 gün"]:
                st.warning(
                    "Brave bu iki seçenek için aynı haftalık zaman filtresini "
                    "kullanır. Son 3 gün kesin olarak doğrulanamaz."
                )

            if tarih != "Tüm ilanlar":
                st.info(
                    "Tarih filtresi arama motorunun sayfa güncelliğine "
                    "göre çalışır; kesin ilan yayın tarihi değildir."
                )

            if sonuclar:
                sonuclar.sort(key=lambda x: x["fiyat"])

                for ilan in sonuclar:

                    with st.container(border=True):
                        st.markdown(f"### {ilan['başlık']}")
                        st.subheader(f"{ilan['fiyat']:,} TL")
                        st.write(ilan["açıklama"])

                        st.caption(
                            f"{ilan['kaynak']} · "
                            f"{ilan['şehir']} · "
                            f"{ilan['model']}"
                        )

                        st.link_button(
                            "İlanı aç",
                            ilan["link"]
                        )

            else:
                st.warning(
                    "Bu kriterlerde doğrulanabilen sonuç bulunamadı. "
                    "Farklı model veya fiyat aralığı deneyebilirsin."
                )


st.divider()
st.caption(
    "Telefon Avcısı | İlanların güncelliğini kaynak sayfasından kontrol et. "
    "Satın alma kararı tamamen sende."
)
