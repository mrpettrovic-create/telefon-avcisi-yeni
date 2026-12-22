
import streamlit as st
import requests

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

col1, col2 = st.columns(2)

with col1:
    st.subheader("🔎 Arama kriterleri")

    tarih = st.selectbox(
        "İlan tarihi",
        ["Tüm ilanlar", "Son 24 saat", "Son 3 gün",
         "Son 7 gün", "Son 30 gün"]
    )

    min_fiyat = st.number_input(
        "Minimum fiyat (TL)", min_value=0, value=0, step=1000
    )

    max_fiyat = st.number_input(
        "Maksimum fiyat (TL)", min_value=0, value=60000, step=1000
    )

    sehir = st.selectbox(
        "Şehir", ["Ankara + İstanbul", "Ankara", "İstanbul"]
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
            sehirler = (
                ["Ankara", "İstanbul"]
                if sehir == "Ankara + İstanbul"
                else [sehir]
            )

            freshness = {
                "Tüm ilanlar": None,
                "Son 24 saat": "pd",
                "Son 3 gün": "pd",
                "Son 7 gün": "pw",
                "Son 30 gün": "pm"
            }

            sonuclar = []
            gorulen_linkler = set()

            st.info("İlanlar aranıyor. Biraz bekleyebilirsin...")

            for kaynak in kaynaklar:
                domain = (
                    "sahibinden.com" if kaynak == "Sahibinden"
                    else "letgo.com"
                )

                for sehir_adi in sehirler:
                    model_metni = " OR ".join(
                        [f'"{model}"' for model in modeller]
                    )

                    sorgu = (
                        f"site:{domain} ({model_metni}) "
                        f"{sehir_adi} satılık telefon"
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
                            timeout=20
                        )
                        cevap.raise_for_status()
                        veriler = cevap.json()

                        for ilan in veriler.get("web", {}).get("results", []):
                            link = ilan.get("url", "")

                            if not link or link in gorulen_linkler:
                                continue

                            gorulen_linkler.add(link)

                            sonuclar.append({
                                "başlık": ilan.get("title", "Başlık yok"),
                                "açıklama": ilan.get("description", ""),
                                "link": link,
                                "kaynak": kaynak,
                                "şehir": sehir_adi
                            })

                    except requests.exceptions.HTTPError:
                        st.error(
                            f"{kaynak} aramasında API hatası: "
                            f"{cevap.status_code}"
                        )
                    except requests.exceptions.RequestException:
                        st.error(f"{kaynak} aramasına bağlanılamadı.")

            st.divider()
            st.subheader(f"📱 Bulunan sonuçlar: {len(sonuclar)}")

            if sonuclar:
                for ilan in sonuclar:
                    with st.container(border=True):
                        st.markdown(f"### {ilan['başlık']}")
                        st.write(ilan["açıklama"])
                        st.caption(
                            f"{ilan['kaynak']} · {ilan['şehir']}"
                        )
                        st.link_button("İlanı aç", ilan["link"])
            else:
                st.warning(
                    "Sonuç bulunamadı. Farklı model veya şehir seçerek tekrar dene."
                )

            st.caption(
                "Not: Arama motoru sonuçları güncel olmayabilir. "
                "Fiyat ve ilan tarihi bilgileri kaynakta doğrulanmalıdır."
            )

st.divider()
st.caption("Telefon Avcısı | Satın alma kararı tamamen sende.")
