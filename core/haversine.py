"""
İki coğrafi koordinat arasındaki kuş uçuşu (Haversine) mesafeyi hesaplayan yardımcı modül.
Yedek (fallback) modda ve gerçek sürüş mesafesi ile karşılaştırma yapmak için kullanılır.
"""

import math
from typing import Dict, List, Tuple
import numpy as np

EARTH_RADIUS_KM = 6371.0


def haversine_distance(coord1: Tuple[float, float], coord2: Tuple[float, float]) -> float:
    """
    İki (enlem, boylam) noktası arasındaki kuş uçuşu mesafeyi kilometre cinsinden hesaplar.
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    return EARTH_RADIUS_KM * c


def build_haversine_matrix(coordinates: List[Dict]) -> np.ndarray:
    """
    Koordinat listesini kullanarak NxN boyutunda simetrik kuş uçuşu mesafe matrisi (km) üretir.
    """
    n = len(coordinates)
    matrix = np.zeros((n, n), dtype=float)

    for i in range(n):
        c1 = (coordinates[i]["lat"], coordinates[i]["lng"])
        for j in range(i + 1, n):
            c2 = (coordinates[j]["lat"], coordinates[j]["lng"])
            dist = haversine_distance(c1, c2)
            matrix[i, j] = dist
            matrix[j, i] = dist

    return matrix


def calculate_route_haversine_distance(route: List[int], coordinates: List[Dict]) -> float:
    """
    Verilen kapalı tur rotasının kuş uçuşu toplam mesafesini (km) karşılaştırma amacıyla hesaplar.
    """
    total = 0.0
    for i in range(len(route) - 1):
        u, v = route[i], route[i + 1]
        c1 = (coordinates[u]["lat"], coordinates[u]["lng"])
        c2 = (coordinates[v]["lat"], coordinates[v]["lng"])
        total += haversine_distance(c1, c2)
    return total
