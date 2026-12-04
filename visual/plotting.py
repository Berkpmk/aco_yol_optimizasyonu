"""
Harita çizimi (Folium & statik PNG) ve iterasyonlara göre yakınsama grafiği (Matplotlib)
üreten görselleştirme modülü.
"""

from pathlib import Path
from typing import Dict, List, Optional

import folium
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config import CONVERGENCE_IMAGE_PATH, ROUTE_IMAGE_PATH


def create_route_folium_map(
    locations_with_coords: List[Dict],
    best_tour: List[int],
    distance_matrix: Optional[np.ndarray] = None,
) -> folium.Map:
    """
    En kısa kapalı tur rotasını Folium haritası üzerinde işaretçiler (markers)
    ve sıralı bağlantı çizgisi (PolyLine) ile oluşturur.
    """
    lats = [loc["lat"] for loc in locations_with_coords]
    lngs = [loc["lng"] for loc in locations_with_coords]
    center_lat = float(np.mean(lats))
    center_lng = float(np.mean(lngs))

    fmap = folium.Map(
        location=[center_lat, center_lng],
        zoom_start=9,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    # Rota koordinat dizisi (0 -> ... -> 0)
    route_coords = [
        (locations_with_coords[idx]["lat"], locations_with_coords[idx]["lng"])
        for idx in best_tour
    ]

    # Rota çizgisini haritaya ekle
    folium.PolyLine(
        locations=route_coords,
        color="#1d4ed8",
        weight=4.5,
        opacity=0.85,
        tooltip="En Kısa Kitap Dağıtım Rotası",
    ).add_to(fmap)

    # Ziyaret sırasına göre işaretçileri ekle (son eleman tekrar başlangıç olduğu için hariç)
    for step_order, node_idx in enumerate(best_tour[:-1]):
        loc = locations_with_coords[node_idx]
        is_start = step_order == 0

        next_idx = best_tour[step_order + 1]
        next_loc = locations_with_coords[next_idx]
        leg_info = ""
        if distance_matrix is not None:
            leg_km = distance_matrix[node_idx, next_idx]
            leg_info = f"<br><b>Sonraki Durağa Mesafe:</b> {leg_km:.2f} km ({next_loc['district']})"

        popup_html = (
            f"<div style='font-family: Arial, sans-serif; min-width: 210px;'>"
            f"<b>{'Başlangıç / Bitiş Merkezi' if is_start else f'{step_order}. Dağıtım Durağı'}</b><br>"
            f"<b>Kurum:</b> {loc['name']}<br>"
            f"<b>İlçe:</b> {loc['district']}"
            f"{leg_info}"
            f"</div>"
        )

        tooltip_text = (
            f"0 (Başlangıç/Bitiş): {loc['name']} ({loc['district']})"
            if is_start
            else f"{step_order}. Durak: {loc['name']} ({loc['district']})"
        )

        if is_start:
            folium.Marker(
                location=[loc["lat"], loc["lng"]],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=tooltip_text,
                icon=folium.Icon(color="red", icon="home", prefix="fa"),
            ).add_to(fmap)
        else:
            # Okul noktası için mavi işaretçi ve üzerinde sıra numarası rozeti
            folium.Marker(
                location=[loc["lat"], loc["lng"]],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=tooltip_text,
                icon=folium.Icon(color="blue", icon="book", prefix="fa"),
            ).add_to(fmap)

            folium.map.Marker(
                [loc["lat"], loc["lng"]],
                icon=folium.DivIcon(
                    icon_size=(26, 26),
                    icon_anchor=(13, 42),
                    html=(
                        f"<div style='background:#0f172a;color:#ffffff;border-radius:50%;"
                        f"width:22px;height:22px;line-height:22px;text-align:center;"
                        f"font-size:11px;font-weight:700;border:2px solid #ffffff;"
                        f"box-shadow:0 1px 4px rgba(0,0,0,0.4);'>{step_order}</div>"
                    ),
                ),
            ).add_to(fmap)

    # Tüm noktaları kapsayacak şekilde harita sınırlarını ayarla
    sw = [min(lats) - 0.04, min(lngs) - 0.05]
    ne = [max(lats) + 0.04, max(lngs) + 0.05]
    fmap.fit_bounds([sw, ne])

    return fmap


def save_route_plot(
    locations_with_coords: List[Dict],
    best_tour: List[int],
    best_distance: float,
    save_path: str = ROUTE_IMAGE_PATH,
) -> plt.Figure:
    """
    En kısa rotayı coğrafi düzlemde yön okları, sıra numaraları ve ilçe etiketleriyle
    çizer ve figure/rota.png olarak kaydeder.
    """
    output_file = Path(save_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(11, 7), dpi=150)

    # Rota koordinatları
    xs = [locations_with_coords[idx]["lng"] for idx in best_tour]
    ys = [locations_with_coords[idx]["lat"] for idx in best_tour]

    # Bağlantı çizgileri ve yön okları
    ax.plot(xs, ys, color="#2563eb", linewidth=2.0, alpha=0.75, zorder=2, label="Optimum Tur")

    for i in range(len(best_tour) - 1):
        x_start, y_start = xs[i], ys[i]
        x_end, y_end = xs[i + 1], ys[i + 1]
        x_mid = (x_start + x_end) / 2.0
        y_mid = (y_start + y_end) / 2.0
        dx = (x_end - x_start) * 0.001
        dy = (y_end - y_start) * 0.001
        ax.annotate(
            "",
            xy=(x_mid + dx, y_mid + dy),
            xytext=(x_mid - dx, y_mid - dy),
            arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.6),
            zorder=3,
        )

    # Noktaları ve ilçe/sıra etiketlerini çiz
    for step_order, node_idx in enumerate(best_tour[:-1]):
        loc = locations_with_coords[node_idx]
        x, y = loc["lng"], loc["lat"]

        if step_order == 0:
            ax.scatter(
                x,
                y,
                color="#dc2626",
                s=190,
                marker="*",
                edgecolors="black",
                linewidths=0.8,
                zorder=5,
                label="Başlangıç/Bitiş: Samsun İl MEM (İlkadım)",
            )
            label_text = f"0 - İlkadım (İl MEM)"
        else:
            ax.scatter(
                x,
                y,
                color="#0f172a",
                s=95,
                edgecolors="white",
                linewidths=1.2,
                zorder=4,
            )
            label_text = f"{step_order}. {loc['district']}"

        ax.annotate(
            label_text,
            (x, y),
            textcoords="offset points",
            xytext=(6, 6),
            fontsize=8.5,
            fontweight="bold" if step_order == 0 else "normal",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#cbd5e1", alpha=0.85),
            zorder=6,
        )

    ax.set_title(
        f"Samsun İl MEM Kitap Dağıtım Optimum Rotası (Toplam Mesafe: {best_distance:.2f} km)",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Boylam (Longitude)", fontsize=10)
    ax.set_ylabel("Enlem (Latitude)", fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()

    fig.savefig(output_file, dpi=200, bbox_inches="tight")
    return fig


def plot_convergence(
    global_best_history: List[float],
    iteration_best_history: Optional[List[float]] = None,
    save_path: str = CONVERGENCE_IMAGE_PATH,
) -> plt.Figure:
    """
    İterasyonlara göre en kısa mesafe değişimini yakınsama grafiği olarak çizer
    ve figure/convergence.png olarak kaydeder.
    """
    output_file = Path(save_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    iterations = np.arange(1, len(global_best_history) + 1)

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)

    if iteration_best_history is not None and len(iteration_best_history) == len(global_best_history):
        ax.plot(
            iterations,
            iteration_best_history,
            color="#93c5fd",
            linestyle="--",
            linewidth=1.3,
            alpha=0.85,
            label="İterasyon İçi En Kısa Mesafe",
        )

    ax.plot(
        iterations,
        global_best_history,
        color="#1d4ed8",
        linewidth=2.5,
        label="Genel En Kısa Mesafe (Global Best)",
    )

    best_final = global_best_history[-1]
    ax.scatter(
        [iterations[-1]],
        [best_final],
        color="#dc2626",
        s=55,
        zorder=5,
        label=f"Optimum Sonuç: {best_final:.2f} km",
    )

    ax.set_title(
        "Karınca Kolonisi Algoritması (ACO) Yakınsama Grafiği",
        fontsize=12,
        fontweight="bold",
        pad=10,
    )
    ax.set_xlabel("İterasyon Sayısı", fontsize=10)
    ax.set_ylabel("En Kısa Mesafe (km)", fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.45)
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()

    fig.savefig(output_file, dpi=200, bbox_inches="tight")
    return fig
