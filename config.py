"""
Karınca Kolonisi Algoritması (ACO) ve uygulama için varsayılan yapılandırma ayarları.
"""

# Varsayılan ACO Hiperparametreleri
DEFAULT_ANT_COUNT = 30          # Her iterasyonda yola çıkacak karınca sayısı
DEFAULT_ITERATIONS = 100        # Algoritmanın çalışacağı toplam iterasyon sayısı
DEFAULT_ALPHA = 1.0             # Feromon izinin önem katsayısı (α)
DEFAULT_BETA = 3.0              # Sezgisel bilginin (1 / mesafe) önem katsayısı (β)
DEFAULT_EVAPORATION_RATE = 0.5  # Feromon buharlaşma oranı (ρ)
DEFAULT_Q = 100.0               # Karıncaların bıraktığı feromon sabiti (Q)
DEFAULT_INITIAL_PHEROMONE = 0.1 # Başlangıç feromon miktarı (τ₀)

# Dosya ve Klasör Yolları
CACHE_FILE_PATH = "data/cache.json"
FIGURE_DIR = "figure"
ROUTE_IMAGE_PATH = "figure/rota.png"
CONVERGENCE_IMAGE_PATH = "figure/convergence.png"

# Başlangıç Noktası İndeksi (Samsun İl Milli Eğitim Müdürlüğü - İlkadım)
START_NODE_INDEX = 0
