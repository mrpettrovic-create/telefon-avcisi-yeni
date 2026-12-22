import streamlit as st

st.set_page_config(
    page_title="Telefon Avcısı",
    page_icon="📱",
    layout="wide"
)

st.title("📱 Telefon Avcısı")
st.caption("Ankara ve İstanbul'daki iPhone ilanlarını keşfet.")

st.divider()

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

    sehir = st.selectbox(
        "Şehir",
        ["Ankara + İstanbul", "Ankara", "İstanbul"]
    )

    modeller = st.multiselect(
        "iPhone modelleri",
        [
            "iPhone 13", "iPhone 13 Pro", "iPhone 13 Pro Max",
            "iPhone 14", "iPhone 14 Pro", "iPhone 14 Pro Max",
            "iPhone 15", "iPhone 15 Pro", "iPhone 15 Pro Max",
            "iPhone 16", "iPhone 16 Pro", "iPhone 16 Pro Max",
            "iPhone 17", "iPhone 17 Pro", "iPhone 17 Pro Max"
        ],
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
        st.info("Arama ekranı hazır. Bir sonraki aşamada izinli ilan kaynaklarını bağlayacağız.")

st.divider()
st.caption("Telefon Avcısı | Satın alma kararı tamamen sende.")
