"""
Senaryo 9: Samsun İl Milli Eğitim Müdürlüğü Kitap Dağıtım Rota Optimizasyonu
Streamlit Ana Uygulama Dosyası
"""

from pathlib import Path
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from config import (
    CACHE_FILE_PATH,
    CONVERGENCE_IMAGE_PATH,
    DEFAULT_ALPHA,
    DEFAULT_ANT_COUNT,
    DEFAULT_BETA,
    DEFAULT_EVAPORATION_RATE,
    DEFAULT_INITIAL_PHEROMONE,
    DEFAULT_ITERATIONS,
    DEFAULT_Q,
    ROUTE_IMAGE_PATH,
    START_NODE_INDEX,
)
from core.ant_algorithm import AntColonyOptimizer
from core.haversine import calculate_route_haversine_distance
from core.matrix_utils import get_api_key, get_locations_and_matrix
from data.coordinates import LOCATIONS
from visual.plotting import create_route_folium_map, plot_convergence, save_route_plot


st.set_page_config(
    page_title="Samsun İl MEM - ACO Rota Optimizasyonu",
    page_icon="📚",
    layout="wide",
)

# Başlık ve Senaryo Açıklaması
st.title("📚 Samsun İl Milli Eğitim Müdürlüğü Kitap Dağıtım Rota Optimizasyonu")
st.markdown(
    """
    **Senaryo 9:** **Samsun İl Milli Eğitim Müdürlüğü (İlkadım)** merkezinden başlayarak,
    Samsun'un **15 farklı ilçesindeki 15 okula** yeni müfredat kitaplarını ulaştırıp tekrar merkeze dönen
    **en kısa kapalı tur (TSP)** rotasının **Karınca Kolonisi Algoritması (ACO)** ile belirlenmesi.
    """
)

# Kenar Çubuğu (Sidebar) - ACO Parametre Kontrolleri
st.sidebar.header("🐜 ACO Algoritma Parametreleri")

ant_count = st.sidebar.slider(
    "Karınca Sayısı",
    min_value=5,
    max_value=150,
    value=DEFAULT_ANT_COUNT,
    step=5,
    help="Her iterasyonda tüm okulları dolaşacak karınca sayısı.",
)

iterations = st.sidebar.slider(
    "İterasyon Sayısı",
    min_value=10,
    max_value=500,
    value=DEFAULT_ITERATIONS,
    step=10,
    help="Algoritmanın tekrarlanacağı toplam nesil sayısı.",
)

alpha = st.sidebar.slider(
    "Alpha (α - Feromon Önemi)",
    min_value=0.1,
    max_value=5.0,
    value=float(DEFAULT_ALPHA),
    step=0.1,
    help="Yollardaki feromon birikiminin karınca tercihine etkisi.",
)

beta = st.sidebar.slider(
    "Beta (β - Sezgisellik Önemi)",
    min_value=0.1,
    max_value=10.0,
    value=float(DEFAULT_BETA),
    step=0.1,
    help="Mesafe kısalığının (1 / mesafe) karınca tercihine etkisi.",
)

evaporation_rate = st.sidebar.slider(
    "Buharlaşma Oranı (ρ)",
    min_value=0.05,
    max_value=0.95,
    value=float(DEFAULT_EVAPORATION_RATE),
    step=0.05,
    help="Her iterasyon sonunda mevcut feromonların buharlaşma yüzdesi.",
)

st.sidebar.divider()
st.sidebar.subheader("🗺️ Veri ve API Durumu")

cache_exists = Path(CACHE_FILE_PATH).exists()
api_key_available = get_api_key() is not None

if cache_exists:
    st.sidebar.success("Önbellek hazır (`data/cache.json`). Kota harcamadan okunacak.")
elif api_key_available:
    st.sidebar.info("Google Maps API anahtarı algılandı. İlk çalıştırmada veriler çekilip önbelleklenecek.")
else:
    st.sidebar.warning("`GOOGLE_MAPS_API_KEY` henüz tanımlanmamış.")

use_fallback_if_no_key = st.sidebar.checkbox(
    "API anahtarı yoksa kuş uçuşu (Haversine) yedek modu kullan",
    value=False,
    help="Google Maps API anahtarı girilmediğinde algoritmayı test etmek için kuş uçuşu mesafeleri kullanır.",
)

calculate_btn = st.sidebar.button(
    "🚀 Rotayı Hesapla",
    type="primary",
    width="stretch",
)

# Dağıtım Yapılacak 16 Noktanın Listesi
with st.expander("📍 Dağıtım Yapılacak 16 Nokta (Başlangıç Merkezi + 15 İlçe Okulu)", expanded=True):
    locations_df = pd.DataFrame(
        [
            {
                "İndeks": loc["id"],
                "Rol": "Başlangıç & Bitiş" if loc["id"] == 0 else "Dağıtım Okulu",
                "Kurum / Okul Adı": loc["name"],
                "İlçe": loc["district"],
                "Adres": loc["address"],
            }
            for loc in LOCATIONS
        ]
    )
    st.dataframe(locations_df, width="stretch", hide_index=True)

# Algoritmayı Çalıştırma
if calculate_btn:
    try:
        with st.spinner("Mesafe matrisi hazırlanıyor ve Karınca Kolonisi Algoritması çalıştırılıyor..."):
            coords_data, distance_matrix, data_source = get_locations_and_matrix(
                locations=LOCATIONS,
                cache_path=CACHE_FILE_PATH,
                force_refresh=False,
                allow_haversine_fallback=use_fallback_if_no_key,
            )

            optimizer = AntColonyOptimizer(
                distance_matrix=distance_matrix,
                ant_count=ant_count,
                iterations=iterations,
                alpha=alpha,
                beta=beta,
                evaporation_rate=evaporation_rate,
                q=DEFAULT_Q,
                initial_pheromone=DEFAULT_INITIAL_PHEROMONE,
                start_node=START_NODE_INDEX,
            )

            best_tour, best_distance, global_best_history, iter_best_history = optimizer.run()

            # Görselleri oluştur ve figure/ klasörüne kaydet
            save_route_plot(
                locations_with_coords=coords_data,
                best_tour=best_tour,
                best_distance=best_distance,
                save_path=ROUTE_IMAGE_PATH,
            )
            plot_convergence(
                global_best_history=global_best_history,
                iteration_best_history=iter_best_history,
                save_path=CONVERGENCE_IMAGE_PATH,
            )

            haversine_total = calculate_route_haversine_distance(best_tour, coords_data)

            st.session_state["aco_results"] = {
                "coords_data": coords_data,
                "distance_matrix": distance_matrix,
                "data_source": data_source,
                "best_tour": best_tour,
                "best_distance": best_distance,
                "haversine_total": haversine_total,
                "global_best_history": global_best_history,
                "iter_best_history": iter_best_history,
                "params": {
                    "ant_count": ant_count,
                    "iterations": iterations,
                    "alpha": alpha,
                    "beta": beta,
                    "evaporation_rate": evaporation_rate,
                },
            }
    except ValueError as err:
        st.error(str(err))
    except Exception as exc:
        st.error(f"Rota hesaplanırken beklenmeyen bir hata oluştu: {exc}")

# Sonuçların Gösterimi
if "aco_results" in st.session_state:
    res = st.session_state["aco_results"]
    coords_data = res["coords_data"]
    distance_matrix = res["distance_matrix"]
    best_tour = res["best_tour"]
    best_distance = res["best_distance"]
    haversine_total = res["haversine_total"]
    data_source = res["data_source"]

    source_labels = {
        "cache": "Google Routes API (Önbellek - data/cache.json)",
        "google_routes_api": "Google Routes API (Canlı Çekildi & Önbelleklendi)",
        "google_maps_api": "Google Maps API (Önbelleklendi)",
        "haversine": "Haversine Kuş Uçuşu (Yedek Mod)",
    }

    st.divider()
    st.subheader("🏆 Optimizasyon Sonuçları")

    col_m1, col_m2, col_m3 = st.columns(3)
    col_m1.metric(
        label="En Kısa Toplam Sürüş Mesafesi" if data_source != "haversine" else "En Kısa Kuş Uçuşu Mesafe",
        value=f"{best_distance:.2f} km",
    )
    col_m2.metric(
        label="Aynı Rotanın Kuş Uçuşu Karşılaştırması",
        value=f"{haversine_total:.2f} km",
    )
    col_m3.metric(
        label="Toplam Nokta / Kapalı Tur Adımı",
        value="16 Nokta (15 İlçe Okulu + İl MEM)",
    )
    st.caption(f"**Veri Kaynağı:** {source_labels.get(data_source, data_source)}")

    # 1. Sıralı Rota Metni ve Detay Tablosu
    st.markdown("### 📋 Optimum Dağıtım Sırası")
    route_names_chain = " ➔ ".join(
        [f"**{step}. {coords_data[idx]['district']}** ({coords_data[idx]['name']})" for step, idx in enumerate(best_tour[:-1])]
        + [f"**Bitiş: {coords_data[best_tour[-1]]['district']}** ({coords_data[best_tour[-1]]['name']})"]
    )
    st.info(route_names_chain)

    steps_rows = []
    cumulative_km = 0.0
    for step_idx in range(len(best_tour) - 1):
        u = best_tour[step_idx]
        v = best_tour[step_idx + 1]
        leg_km = float(distance_matrix[u, v])
        cumulative_km += leg_km
        steps_rows.append(
            {
                "Adım": f"{step_idx + 1}",
                "Çıkış Noktası": f"{coords_data[u]['name']} ({coords_data[u]['district']})",
                "Varış Noktası": f"{coords_data[v]['name']} ({coords_data[v]['district']})",
                "Etap Mesafesi (km)": round(leg_km, 2),
                "Kümülatif Mesafe (km)": round(cumulative_km, 2),
            }
        )

    with st.expander("🔍 Adım Adım Etap Mesafeleri Tablosu", expanded=False):
        st.dataframe(pd.DataFrame(steps_rows), width="stretch", hide_index=True)

    # 2. Harita ve Yakınsama Grafiği Yan Yana / Alt Alta Görünüm
    col_map, col_chart = st.columns([1.35, 1.0], gap="large")

    with col_map:
        st.markdown("### 🗺️ Harita Üzerinde En Kısa Rota")
        folium_map = create_route_folium_map(
            locations_with_coords=coords_data,
            best_tour=best_tour,
            distance_matrix=distance_matrix,
        )
        st_folium(folium_map, use_container_width=True, height=520, returned_objects=[])
        st.caption(f"Rota görseli ayrıca `{ROUTE_IMAGE_PATH}` dosyasına kaydedildi.")

    with col_chart:
        st.markdown("### 📈 İterasyonlara Göre Yakınsama Grafiği")
        conv_fig = plot_convergence(
            global_best_history=res["global_best_history"],
            iteration_best_history=res["iter_best_history"],
            save_path=CONVERGENCE_IMAGE_PATH,
        )
        st.pyplot(conv_fig, width="stretch")
        st.caption(f"Yakınsama grafiği `{CONVERGENCE_IMAGE_PATH}` dosyasına kaydedildi.")
else:
    st.info(
        "Sol menüden Karınca Kolonisi Algoritması parametrelerini ayarlayıp **🚀 Rotayı Hesapla** butonuna basarak optimizasyonu başlatabilirsiniz."
    )
