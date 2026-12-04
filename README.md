# 📚 Karınca Kolonisi Algoritması (ACO) ile Kitap Dağıtım Rota Optimizasyonu

Bu proje, **Karınca Kolonisi Algoritması (Ant Colony Optimization - ACO)** kullanarak **Gezgin Satıcı Problemi (TSP)** kapsamında gerçek karayolu sürüş mesafeleri üzerinden en kısa kapalı tur dağıtım rotasını bulmak amacıyla geliştirilmiştir.

---

## 🎯 Senaryo 9 Açıklaması

**Samsun İl Milli Eğitim Müdürlüğü (İlkadım)** başlangıç ve bitiş noktası olacak şekilde, Samsun'un **15 farklı ilçesindeki 15 gerçek okula** yeni müfredat kitaplarını ulaştırıp tekrar başlangıç merkezine dönen **en kısa kapalı tur (TSP)** rotası hesaplanmaktadır (toplam **16 nokta**):

0. **İlkadım (Başlangıç & Bitiş):** Samsun İl Milli Eğitim Müdürlüğü  
1. **Atakum:** Samsun Garip Zeycan Yıldırım Fen Lisesi  
2. **Canik:** Karşıyaka Anadolu Lisesi  
3. **Tekkeköy:** Tekkeköy Necati Akçağlılar Anadolu Lisesi  
4. **Çarşamba:** Çarşamba Ali Fuat Başgil Anadolu Lisesi  
5. **Terme:** Terme Fen Lisesi  
6. **Salıpazarı:** Salıpazarı Anadolu Lisesi  
7. **Ayvacık:** Ayvacık Anadolu Lisesi  
8. **Asarcık:** Asarcık Anadolu Lisesi  
9. **Kavak:** Kavak Rıdvan Çelikel Fen Lisesi  
10. **Ladik:** Ladik Akpınar Fen Lisesi  
11. **Havza:** Havza Anadolu Lisesi  
12. **Vezirköprü:** Vezirköprü Hatice-Kemal Kayalıoğlu Fen Lisesi  
13. **Alaçam:** Alaçam Şadiye-Muzaffer Turhan Anadolu Lisesi  
14. **Bafra:** Bafra Fen Lisesi  
15. **19 Mayıs:** 19 Mayıs Anadolu Lisesi  

---

## 🛠️ Kullanılan Teknolojiler

- **Python:** Modüler algoritma ve veri işleme altyapısı (`numpy`, `pandas`, `matplotlib`, `requests`, `python-dotenv`)
- **Karınca Kolonisi Algoritması (ACO):** Feromon matrisi, sezgisellik ($\eta = 1/d$), olasılıksal rulet tekerleği geçiş kuralı ve feromon buharlaşma/güncelleme adımlarıyla sıfırdan kodlanmış TSP optimizasyon motoru
- **Google Maps Geocoding API:** `googlemaps` kütüphanesi ile 16 kurum/okul adresinin gerçek coğrafi koordinatlarının (enlem/boylam) elde edilmesi
- **Google Routes API (`computeRouteMatrix`):** Noktalar arasındaki 16×16 gerçek karayolu sürüş mesafelerinin (`travelMode: "DRIVE"`) çekilmesi ve `data/cache.json` dosyasında önbelleklenmesi
- **Streamlit:** Dinamik ACO parametre kontrolü ve sonuç raporlaması sağlayan etkileşimli web arayüzü
- **Folium & streamlit-folium:** En kısa rotanın işaretçiler ve bağlantı çizgileriyle etkileşimli harita üzerinde görselleştirilmesi

---

## 📂 Proje Klasör Yapısı

```text
aco_yol_optimizasyonu/
├── main.py                 # Streamlit ana uygulama dosyası
├── config.py               # Varsayılan ACO parametre ayarları ve dosya yolları
├── requirements.txt        # Gerekli Python kütüphaneleri
├── teslim.ipynb            # Teslim şablonu ve analiz içeren Jupyter Notebook
├── .env                    # GOOGLE_MAPS_API_KEY şablonu (Git'e gönderilmez)
├── .gitignore              # Gizli dosyalar, sanal ortam ve çıktı görselleri filtresi
├── README.md               # Proje dokümantasyonu
├── data/
│   ├── coordinates.py      # Başlangıç noktası + 15 ilçedeki gerçek okul bilgileri
│   └── cache.json          # Önbelleklenen koordinat ve sürüş mesafesi matrisi
├── core/
│   ├── haversine.py        # Kuş uçuşu mesafe hesaplama fonksiyonları (yedek/karşılaştırma)
│   ├── matrix_utils.py     # Google Maps Geocoding API & Google Routes API işlemleri
│   └── ant_algorithm.py    # Sıfırdan kodlanmış Karınca Kolonisi Algoritması (ACO) sınıfı
├── visual/
│   └── plotting.py         # Folium harita çizimi, statik rota görseli ve yakınsama grafiği
└── figure/                 # Çıktı görsellerinin (rota.png, convergence.png) kaydedildiği klasör
```

---

## ⚙️ Kurulum Adımları

### 1. Projeyi Klonlayın ve Klasöre Girin
```bash
git clone https://github.com/Berkpmk/aco_yol_optimizasyonu.git
cd aco_yol_optimizasyonu
```

### 2. Sanal Ortam (Virtual Environment) Oluşturun ve Etkinleştirin

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Gerekli Kütüphaneleri Yükleyin
```bash
pip install -r requirements.txt
```

---

## 🔑 `.env` Dosyasının Oluşturulması ve API Ayarı

1. [Google Cloud Console](https://console.cloud.google.com/) üzerinden bir proje oluşturup **Geocoding API** ve **Routes API** servislerini etkinleştirin ve bir API anahtarı oluşturun.
2. Proje kök dizininde `.env` adında bir dosya oluşturun ve içine kendi API anahtarınızı aşağıdaki şablona uygun şekilde yazın:

```env
GOOGLE_MAPS_API_KEY=BURAYA_KENDI_GOOGLE_MAPS_API_ANAHTARINIZI_YAZIN
```

*(Alternatif olarak `.streamlit/secrets.toml` dosyası içerisine `GOOGLE_MAPS_API_KEY = "BURAYA_API_ANAHTARINIZI_YAZIN"` şeklinde de ekleyebilirsiniz. Önbellek dosyası `data/cache.json` mevcutsa uygulama API kotası harcamadan doğrudan önbellekten çalışır.)*

---

## 🚀 Uygulamayı Çalıştırma

Sanal ortam etkinleştirildikten sonra Streamlit arayüzünü başlatmak için terminalde şu komutu çalıştırın:

```bash
streamlit run main.py
```

Arayüz açıldığında sol kenar çubuğundan **karınca sayısı**, **iterasyon sayısı**, **alpha ($\alpha$)**, **beta ($\beta$)** ve **buharlaşma oranı ($\rho$)** parametrelerini ayarlayıp **Rotayı Hesapla** butonuna tıklayarak optimum sürüş mesafesini, sıralı okul listesini, etkileşimli Folium haritasını ve yakınsama grafiğini görüntüleyebilirsiniz.
