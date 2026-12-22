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
