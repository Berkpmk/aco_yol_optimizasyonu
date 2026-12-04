"""
Google Maps Geocoding API ve yeni Google Routes API (computeRouteMatrix) kullanarak
16 noktanın gerçek koordinatlarını ve sürüş mesafesi matrisini oluşturan modül.
Sonuçları data/cache.json dosyasına önbellekler.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import googlemaps
import numpy as np
import requests
from dotenv import load_dotenv

from config import CACHE_FILE_PATH
from core.haversine import build_haversine_matrix, haversine_distance

ROUTES_MATRIX_URL = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"


def get_api_key() -> Optional[str]:
    """
    Google Maps API anahtarını önce .env dosyasından, bulunamazsa veya boşsa
    .streamlit/secrets.toml (st.secrets) içerisinden güvenli şekilde okur.
    """
    load_dotenv(override=True)
    env_key = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
    if env_key:
        return env_key

    # .env içinde yoksa Streamlit secrets mekanizmasını kontrol et
    try:
        import streamlit as st

        if "GOOGLE_MAPS_API_KEY" in st.secrets:
            secret_key = str(st.secrets["GOOGLE_MAPS_API_KEY"]).strip()
            if secret_key:
                return secret_key
    except Exception:
        pass

    # Streamlit çalışma zamanı dışında (.ipynb vb.) secrets.toml dosyasını doğrudan kontrol et
    secrets_path = Path(".streamlit/secrets.toml")
    if secrets_path.exists():
        try:
            for line in secrets_path.read_text(encoding="utf-8").splitlines():
                cleaned = line.strip()
                if cleaned.startswith("GOOGLE_MAPS_API_KEY"):
                    _, value = cleaned.split("=", 1)
                    parsed = value.strip().strip('"').strip("'")
                    if parsed:
                        return parsed
        except Exception:
            pass

    return None


def load_cached_data(
    cache_path: str = CACHE_FILE_PATH, expected_count: int = 16
) -> Optional[Tuple[List[Dict], np.ndarray]]:
    """
    data/cache.json dosyası mevcut ve geçerliyse koordinatları ve mesafe matrisini döndürür.
    """
    path = Path(cache_path)
    if not path.exists():
        return None

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        coords = raw.get("locations", [])
        matrix_list = raw.get("distance_matrix_km", [])
        matrix = np.array(matrix_list, dtype=float)

        if len(coords) == expected_count and matrix.shape == (expected_count, expected_count):
            return coords, matrix
    except Exception:
        return None

    return None


def save_cached_data(
    locations_with_coords: List[Dict],
    distance_matrix: np.ndarray,
    cache_path: str = CACHE_FILE_PATH,
) -> None:
    """
    Çekilen koordinatları ve sürüş mesafesi matrisini JSON formatında önbelleğe kaydeder.
    """
    path = Path(cache_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "source": "google_routes_api",
        "travelMode": "DRIVE",
        "unit": "km",
        "locations": locations_with_coords,
        "distance_matrix_km": np.round(distance_matrix, 4).tolist(),
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def geocode_locations(gmaps_client: googlemaps.Client, locations: List[Dict]) -> List[Dict]:
    """
    Listedeki her bir noktanın gerçek enlem-boylam bilgisini Google Geocoding API ile çeker.
    """
    enriched_locations: List[Dict] = []

    for loc in locations:
        query_primary = loc["address"]
        query_backup = f"{loc['name']}, {loc['district']}, Samsun, Türkiye"

        geocode_result = gmaps_client.geocode(query_primary, region="tr", language="tr")
        if not geocode_result:
            geocode_result = gmaps_client.geocode(query_backup, region="tr", language="tr")

        if geocode_result:
            geometry = geocode_result[0]["geometry"]["location"]
            lat = float(geometry["lat"])
            lng = float(geometry["lng"])
            formatted_address = geocode_result[0].get("formatted_address", loc["address"])
        else:
            # Geocoding sonuç döndürmezse yedek koordinatları kullan
            lat = float(loc["fallback_lat"])
            lng = float(loc["fallback_lng"])
            formatted_address = loc["address"]

        enriched_locations.append(
            {
                "id": loc["id"],
                "name": loc["name"],
                "district": loc["district"],
                "address": loc["address"],
                "formatted_address": formatted_address,
                "lat": lat,
                "lng": lng,
            }
        )

    return enriched_locations


def fetch_driving_distance_matrix(
    api_key: str, locations_with_coords: List[Dict]
) -> np.ndarray:
    """
    Google Routes API (computeRouteMatrix) kullanarak 16x16 karayolu sürüş mesafesi
    matrisini (km) oluşturur. condition == "ROUTE_EXISTS" olmayan hücrelerde
    kuş uçuşu (haversine) mesafeyi yedek olarak kullanır.
    """
    n = len(locations_with_coords)
    all_coords = [(loc["lat"], loc["lng"]) for loc in locations_with_coords]

    # Başlangıçta olası eksik öğelere karşı yedek olarak Haversine değerleriyle başlat
    matrix = build_haversine_matrix(locations_with_coords)
    np.fill_diagonal(matrix, 0.0)

    waypoints = [
        {
            "waypoint": {
                "location": {
                    "latLng": {
                        "latitude": float(loc["lat"]),
                        "longitude": float(loc["lng"]),
                    }
                }
            }
        }
        for loc in locations_with_coords
    ]

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "originIndex,destinationIndex,distanceMeters,condition",
    }

    payload = {
        "origins": waypoints,
        "destinations": waypoints,
        "travelMode": "DRIVE",
    }

    response = requests.post(
        ROUTES_MATRIX_URL,
        headers=headers,
        json=payload,
        timeout=60,
    )
    response.raise_for_status()

    results = response.json()
    if not isinstance(results, list):
        raise ValueError(f"Google Routes API beklenmeyen yanıt döndürdü: {results}")

    for item in results:
        origin_idx = int(item["originIndex"])
        dest_idx = int(item["destinationIndex"])

        if origin_idx == dest_idx:
            matrix[origin_idx, dest_idx] = 0.0
            continue

        condition = item.get("condition")
        if condition == "ROUTE_EXISTS" and "distanceMeters" in item:
            matrix[origin_idx, dest_idx] = float(item["distanceMeters"]) / 1000.0
        elif condition == "ROUTE_EXISTS" and item.get("distanceMeters", 0) == 0:
            # Aynı konum/çok yakın nokta durumunda 0 metre alanı JSON'da yer almayabilir
            haversine_km = haversine_distance(all_coords[origin_idx], all_coords[dest_idx])
            matrix[origin_idx, dest_idx] = 0.0 if haversine_km < 0.05 else haversine_km
        else:
            haversine_km = haversine_distance(all_coords[origin_idx], all_coords[dest_idx])
            matrix[origin_idx, dest_idx] = haversine_km

    return matrix


def get_fallback_haversine_data(locations: List[Dict]) -> Tuple[List[Dict], np.ndarray]:
    """
    API anahtarı olmadığında test/karşılaştırma yapılabilmesi için yedek koordinatlarla
    Haversine mesafe matrisi üretir (önbellek dosyasına yazılmaz).
    """
    coords = [
        {
            "id": loc["id"],
            "name": loc["name"],
            "district": loc["district"],
            "address": loc["address"],
            "formatted_address": loc["address"],
            "lat": float(loc["fallback_lat"]),
            "lng": float(loc["fallback_lng"]),
        }
        for loc in locations
    ]
    matrix = build_haversine_matrix(coords)
    return coords, matrix


def get_locations_and_matrix(
    locations: List[Dict],
    cache_path: str = CACHE_FILE_PATH,
    force_refresh: bool = False,
    allow_haversine_fallback: bool = False,
) -> Tuple[List[Dict], np.ndarray, str]:
    """
    Koordinat ve mesafe matrisi verisini hazırlar:
    1. Önbellek (data/cache.json) varsa doğrudan oradan okur (API'ye istek atmaz).
    2. Önbellek yoksa Google Geocoding API + Google Routes API ile çeker ve data/cache.json'a yazar.
    3. API anahtarı yoksa ve allow_haversine_fallback=True ise kuş uçuşu matrisi döndürür.

    Dönüş: (koordinatlı_lokasyonlar, mesafe_matrisi_km, veri_kaynağı)
    """
    if not force_refresh:
        cached = load_cached_data(cache_path=cache_path, expected_count=len(locations))
        if cached is not None:
            coords, matrix = cached
            return coords, matrix, "cache"

    api_key = get_api_key()
    if not api_key:
        if allow_haversine_fallback:
            coords, matrix = get_fallback_haversine_data(locations)
            return coords, matrix, "haversine"
        raise ValueError(
            "Google Maps API anahtarı bulunamadı! Lütfen .env dosyasına veya "
            ".streamlit/secrets.toml içerisine GOOGLE_MAPS_API_KEY değerini ekleyin."
        )

    gmaps_client = googlemaps.Client(key=api_key)
    coords = geocode_locations(gmaps_client, locations)
    matrix = fetch_driving_distance_matrix(api_key=api_key, locations_with_coords=coords)
    save_cached_data(coords, matrix, cache_path=cache_path)

    return coords, matrix, "google_routes_api"
