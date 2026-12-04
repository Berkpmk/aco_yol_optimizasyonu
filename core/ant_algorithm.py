"""
Karınca Kolonisi Algoritması (Ant Colony Optimization - ACO) ile
Gezgin Satıcı Problemi (TSP) çözümü yapan çekirdek modül.
"""

from typing import List, Optional, Tuple
import numpy as np


class AntColonyOptimizer:
    """
    Kapalı tur (TSP) rota optimizasyonu için Karınca Kolonisi Algoritması sınıfı.
    Tüm karıncalar başlangıç düğümünden (0: Samsun İl MEM) yola çıkar,
    diğer tüm okulları tam bir kez ziyaret eder ve başlangıç düğümüne geri döner.
    """

    def __init__(
        self,
        distance_matrix: np.ndarray,
        ant_count: int = 30,
        iterations: int = 100,
        alpha: float = 1.0,
        beta: float = 3.0,
        evaporation_rate: float = 0.5,
        q: float = 100.0,
        initial_pheromone: float = 0.1,
        start_node: int = 0,
        seed: Optional[int] = None,
    ) -> None:
        """
        ACO parametrelerini ve başlangıç matrislerini hazırlar.

        :param distance_matrix: NxN boyutunda sürüş mesafesi matrisi (km)
        :param ant_count: Her iterasyonda tur atacak karınca sayısı
        :param iterations: Toplam iterasyon (nesil) sayısı
        :param alpha: Feromon izinin önem derecesi (α)
        :param beta: Sezgisel görünürlüğün (1/mesafe) önem derecesi (β)
        :param evaporation_rate: Feromon buharlaşma oranı (ρ, 0 ile 1 arasında)
        :param q: Karıncaların bıraktığı toplam feromon katsayısı (Q)
        :param initial_pheromone: Kenarlardaki başlangıç feromon düzeyi (τ₀)
        :param start_node: Başlangıç ve bitiş noktası indeksi (varsayılan 0)
        :param seed: Tekrarlanabilir sonuçlar için rastgelelik tohumu
        """
        self.distance_matrix = np.array(distance_matrix, dtype=float)
        self.num_nodes = self.distance_matrix.shape[0]
        self.ant_count = int(ant_count)
        self.iterations = int(iterations)
        self.alpha = float(alpha)
        self.beta = float(beta)
        self.evaporation_rate = float(evaporation_rate)
        self.q = float(q)
        self.start_node = int(start_node)
        self.rng = np.random.default_rng(seed)

        # Feromon matrisi (τ): Başlangıçta tüm yollara eşit miktarda feromon atanır
        self.pheromone_matrix = np.full(
            (self.num_nodes, self.num_nodes), float(initial_pheromone), dtype=float
        )

        # Sezgisellik (görünürlük) matrisi (η = 1 / mesafe):
        # Sıfıra bölünme hatasını önlemek için köşegen ve sıfır değerler güvenli tutulur
        safe_distances = np.where(self.distance_matrix > 1e-8, self.distance_matrix, np.inf)
        self.heuristic_matrix = 1.0 / safe_distances
        np.fill_diagonal(self.heuristic_matrix, 0.0)

    def _select_next_node(self, current_node: int, unvisited: List[int]) -> int:
        """
        Mevcut düğümdeki bir karıncanın ziyaret etmediği düğümler arasından
        bir sonraki durağını olasılıksal geçiş kuralına (rulet tekerleği) göre seçer.
        """
        unvisited_arr = np.array(unvisited, dtype=int)

        # Seçim ağırlıkları: [τ_ij]^α * [η_ij]^β
        pheromones = np.power(self.pheromone_matrix[current_node, unvisited_arr], self.alpha)
        heuristics = np.power(self.heuristic_matrix[current_node, unvisited_arr], self.beta)
        weights = pheromones * heuristics

        total_weight = np.sum(weights)
        if total_weight <= 0.0 or not np.isfinite(total_weight):
            # Ağırlıklar sayısal olarak sıfırlanırsa eşit olasılıkla rastgele seç
            probabilities = np.ones(len(unvisited_arr), dtype=float) / len(unvisited_arr)
        else:
            probabilities = weights / total_weight

        selected_node = int(self.rng.choice(unvisited_arr, p=probabilities))
        return selected_node

    def _construct_single_ant_tour(self) -> Tuple[List[int], float]:
        """
        Tek bir karıncanın 0. indeksten başlayıp tüm okulları gezip
        tekrar 0. indekse döndüğü kapalı turu oluşturur ve toplam mesafesini hesaplar.
        """
        tour = [self.start_node]
        unvisited = [node for node in range(self.num_nodes) if node != self.start_node]
        current_node = self.start_node

        # Ziyaret edilmemiş tüm okulları sırayla gez
        while unvisited:
            next_node = self._select_next_node(current_node, unvisited)
            tour.append(next_node)
            unvisited.remove(next_node)
            current_node = next_node

        # Turu kapatmak için başlangıç noktasına (Samsun İl MEM) geri dön
        tour.append(self.start_node)

        total_distance = self._calculate_tour_distance(tour)
        return tour, total_distance

    def _calculate_tour_distance(self, tour: List[int]) -> float:
        """
        Verilen düğüm dizisindeki ardışık kenarların mesafelerini toplar.
        """
        distance = 0.0
        for i in range(len(tour) - 1):
            from_node = tour[i]
            to_node = tour[i + 1]
            distance += float(self.distance_matrix[from_node, to_node])
        return distance

    def _update_pheromones(self, all_tours: List[Tuple[List[int], float]]) -> None:
        """
        1. Mevcut feromonları buharlaşma oranına (ρ) göre azaltır: τ <- (1 - ρ) * τ
        2. Her karıncanın geçtiği kenarlara tur uzunluğuyla ters orantılı (Q / L_k) feromon ekler.
        """
        # Feromon buharlaşması
        self.pheromone_matrix *= (1.0 - self.evaporation_rate)

        # Karıncaların bıraktığı yeni feromonların eklenmesi
        for tour, tour_distance in all_tours:
            if tour_distance <= 0.0:
                continue
            deposit = self.q / tour_distance
            for i in range(len(tour) - 1):
                u = tour[i]
                v = tour[i + 1]
                self.pheromone_matrix[u, v] += deposit

        # Feromonların tamamen sıfırlanmasını önlemek için alt sınır koruma
        self.pheromone_matrix = np.maximum(self.pheromone_matrix, 1e-10)

    def run(self) -> Tuple[List[int], float, List[float], List[float]]:
        """
        Karınca Kolonisi Algoritmasını belirlenen iterasyon sayısı boyunca çalıştırır.

        :return:
            - best_tour: En kısa kapalı tur indeks listesi (örn: [0, 2, 3, ..., 0])
            - best_distance: En kısa toplam sürüş mesafesi (km)
            - global_best_history: Her iterasyon sonunda şimdiye kadarki en kısa mesafe listesi
            - iteration_best_history: Her iterasyonun kendi içindeki en kısa mesafe listesi
        """
        best_tour: List[int] = []
        best_distance: float = float("inf")
        global_best_history: List[float] = []
        iteration_best_history: List[float] = []

        for _ in range(self.iterations):
            all_tours: List[Tuple[List[int], float]] = []
            iter_best_dist = float("inf")

            # Karınca döngüsü: tüm karıncalar kendi turlarını tamamlar
            for _ant in range(self.ant_count):
                tour, dist = self._construct_single_ant_tour()
                all_tours.append((tour, dist))

                if dist < iter_best_dist:
                    iter_best_dist = dist

                if dist < best_distance:
                    best_distance = dist
                    best_tour = tour

            # Tur sonunda feromon buharlaşması ve güncellemesi
            self._update_pheromones(all_tours)

            # Yakınsama grafiği için iterasyon verilerini kaydet
            global_best_history.append(best_distance)
            iteration_best_history.append(iter_best_dist)

        return best_tour, best_distance, global_best_history, iteration_best_history
