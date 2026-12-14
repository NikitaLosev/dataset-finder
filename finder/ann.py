"""IVF, PQ и IVF-PQ руками (из лабы 3)

Векторы L2-нормированы, поэтому L2^2 = 2 - 2 cos и порядок по L2 совпадает с порядком по косинусу
"""

import math
from pathlib import Path

import numpy as np


def squared_l2(q: np.ndarray, X: np.ndarray) -> np.ndarray:
    """Квадраты L2-расстояний от запроса q до каждой строки X

    Через |x|^2 - 2 x.q + |q|^2: одно умножение матрицы на вектор вместо разности
    матриц. Все сравнения скорости в проекте считают расстояния этим одним способом
    """
    return (X**2).sum(axis=1) - 2 * (X @ q) + (q**2).sum()


def topk_by_distance(distances: np.ndarray, ids: np.ndarray, k: int) -> np.ndarray:
    """k id с наименьшим расстоянием, при равенстве меньший id раньше

    Сначала argpartition отбирает k кандидатов, и только они сортируются: полная
    сортировка всех N расстояний дала бы те же id, но мерила бы сортировку, а не поиск
    """
    if k >= len(distances):
        return ids[np.lexsort((ids, distances))]
    part = np.argpartition(distances, k)[:k]
    order = np.lexsort((ids[part], distances[part]))
    return ids[part][order]


def exact_topk(q: np.ndarray, X: np.ndarray, k: int) -> np.ndarray:
    """Точный top-k по L2^2"""
    return topk_by_distance(squared_l2(q, X), np.arange(len(X)), k)


def flat_search(q: np.ndarray, X: np.ndarray, norms: np.ndarray, k: int) -> np.ndarray:
    """Быстрый точный top-k: L2^2 = |x|^2 - 2 x.q + |q|^2 через одно умножение и argpartition

    Это честная база для сравнения скорости: без полной сортировки всех N расстояний.
    |q|^2 одинаков для всех документов и на порядок не влияет
    """
    distances = norms - 2 * (X @ q)
    return topk_by_distance(distances, np.arange(len(X)), k)


def recall_at_k(ann: np.ndarray, exact: np.ndarray) -> float:
    """Доля точного top-k, найденная ANN: |ANN & exact| / k"""
    return len(set(np.asarray(ann).tolist()) & set(np.asarray(exact).tolist())) / len(
        exact
    )


def pairwise_squared_l2(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Матрица L2^2 между строками A и B через |a|^2 - 2ab + |b|^2"""
    distances = (A**2).sum(axis=1)[:, None] - 2 * A @ B.T + (B**2).sum(axis=1)
    return np.maximum(distances, 0)


def lloyd_kmeans(
    X: np.ndarray, k: int, n_iter: int, seed: int
) -> tuple[np.ndarray, list[float]]:
    """k-means Ллойда: центроиды и inertia после каждой итерации"""
    rng = np.random.default_rng(seed)
    centroids = X[rng.choice(len(X), size=k, replace=False)].copy()
    inertia = []
    for _ in range(n_iter):
        distances = pairwise_squared_l2(X, centroids)
        labels = distances.argmin(axis=1)
        inertia.append(float(distances[np.arange(len(X)), labels].sum()))
        for cell in range(k):
            members = X[labels == cell]
            if len(members):
                centroids[cell] = members.mean(axis=0)
    return centroids, inertia


def assign(X: np.ndarray, centroids: np.ndarray, chunk: int = 50_000) -> np.ndarray:
    """Номер ближайшего центроида для каждой строки X, кусками, чтобы не держать N x k в памяти"""
    return np.concatenate(
        [
            pairwise_squared_l2(X[i : i + chunk], centroids).argmin(axis=1)
            for i in range(0, len(X), chunk)
        ]
    )


def split_subvectors(X: np.ndarray, m: int) -> np.ndarray:
    """(n, d) -> (n, m, d / m)"""
    n, d = X.shape
    if d % m:
        raise ValueError(f"m = {m} не делит размерность {d}")
    return X.reshape(n, m, d // m)


def adc_table(q: np.ndarray, codebooks: np.ndarray) -> np.ndarray:
    """Таблица ADC (m, k): L2^2 от подвектора запроса до каждого центроида"""
    q_sub = q.reshape(len(codebooks), -1)
    return ((codebooks - q_sub[:, None, :]) ** 2).sum(axis=2)


def adc_scores(codes: np.ndarray, table: np.ndarray) -> np.ndarray:
    """Расстояние до каждого кода: m поисков в таблице и m - 1 сложений"""
    return table[np.arange(table.shape[0]), codes].sum(axis=1)


def pq_bytes(m: int, k: int) -> float:
    """Упакованный размер кода: m * ceil(log2 k) / 8 байт

    Мы коды не упаковываем, а держим по байту на подвектор (uint8 при k <= 256),
    поэтому реальный размер при k < 256 больше, см. stored_bytes
    """
    return m * math.ceil(math.log2(k)) / 8


def stored_bytes(m: int, k: int) -> int:
    """Сколько байт на вектор занимают коды в нашей реализации: байт или два на подвектор"""
    return m * (1 if k <= 256 else 2)


def load_trained(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Центроиды и кодбуки, сохраненные IvfPq.save_trained"""
    with np.load(path) as saved:
        return saved["centroids"], saved["codebooks"]


class IvfPq:
    """IVF (k-means по векторам) + PQ (m подпространств по k центроидов) + точный реранк шортлиста"""

    def __init__(
        self,
        X: np.ndarray,
        nlist: int,
        m: int,
        k: int,
        seed: int,
        n_iter: int = 20,
        train_size: int | None = None,
        trained: tuple[np.ndarray, np.ndarray] | None = None,
    ) -> None:
        self.X = X.astype(np.float32, copy=False)
        self.norms = (self.X**2).sum(axis=1)
        self.nlist, self.m, self.k = nlist, m, k
        # на большом корпусе k-means учится на выборке, а назначаются все векторы
        train = self.X
        if train_size and train_size < len(self.X):
            rng = np.random.default_rng(seed)
            train = self.X[np.sort(rng.choice(len(self.X), train_size, replace=False))]
        if trained is not None:
            # замороженные центроиды и кодбуки: k-means расходится уже от разницы
            # эмбеддингов порядка 1e-7 между CPU и MPS, и выдача IVF-PQ менялась бы
            self.centroids, self.codebooks = trained
            if len(self.centroids) != nlist or self.codebooks.shape[:2] != (m, k):
                raise ValueError(
                    f"замороженный индекс не совпадает с параметрами nlist={nlist}, m={m}, k={k}: "
                    "удалите data/ann/*.npz, чтобы обучить заново"
                )
            self.ivf_inertia = []
            self.assignment = assign(self.X, self.centroids)
        elif nlist == 1:
            self.centroids = train.mean(axis=0, keepdims=True)
            self.ivf_inertia = []
            self.assignment = np.zeros(len(self.X), dtype=np.int64)
        else:
            self.centroids, self.ivf_inertia = lloyd_kmeans(train, nlist, n_iter, seed)
            self.assignment = assign(self.X, self.centroids)
        self.invlists = [
            np.flatnonzero(self.assignment == c).astype(np.int32) for c in range(nlist)
        ]
        # PQ квантует сами векторы, а не остатки от центроида IVF (так проще и так в лабе)
        if trained is None:
            train_sub = split_subvectors(train, m)
            fits = [lloyd_kmeans(train_sub[:, j], k, n_iter, seed) for j in range(m)]
            self.codebooks = np.stack([c for c, _ in fits])
        all_sub = split_subvectors(self.X, m)
        code_type = np.uint8 if k <= 256 else np.uint16
        self.codes = np.stack(
            [assign(all_sub[:, j], self.codebooks[j]) for j in range(m)], axis=1
        ).astype(code_type)

    def save_trained(self, path: Path) -> None:
        """Центроиды IVF и кодбуки PQ в npz, чтобы другой компьютер получил тот же индекс"""
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, centroids=self.centroids, codebooks=self.codebooks)

    def candidates(self, q: np.ndarray, nprobe: int) -> np.ndarray:
        """Индексы документов из nprobe ближайших ячеек"""
        cells = exact_topk(q, self.centroids, nprobe)
        return np.concatenate([self.invlists[c] for c in cells])

    def search_ivf(self, q: np.ndarray, nprobe: int, k: int) -> tuple[np.ndarray, int]:
        """Точный скан только nprobe ближайших ячеек (через то же ядро, что flat_search)"""
        cands = self.candidates(q, nprobe)
        if not len(cands):
            return cands, 0
        dists = self.norms[cands] - 2 * (self.X[cands] @ q)
        return topk_by_distance(dists, cands, k), len(cands)

    def search_pq(
        self, q: np.ndarray, k: int, shortlist: int | None = None
    ) -> np.ndarray:
        """ADC по всем кодам, опционально точный реранк шортлиста"""
        table = adc_table(q, self.codebooks)
        ids = np.arange(len(self.codes))
        if not shortlist:
            return topk_by_distance(adc_scores(self.codes, table), ids, k)
        short = topk_by_distance(adc_scores(self.codes, table), ids, shortlist)
        return topk_by_distance(squared_l2(q, self.X[short]), short, k)

    def search(
        self, q: np.ndarray, nprobe: int, shortlist: int, k: int
    ) -> tuple[np.ndarray, int]:
        """IVF выбирает ячейки, ADC оценивает их коды, точный реранк шортлиста; возвращает id и число просмотренных кодов"""
        cands = self.candidates(q, nprobe)
        table = adc_table(q, self.codebooks)
        short = topk_by_distance(adc_scores(self.codes[cands], table), cands, shortlist)
        return topk_by_distance(squared_l2(q, self.X[short]), short, k), len(cands)

    def memory(self) -> dict[str, int]:
        """Реальные байты массивов индекса

        Полные float32 векторы нужны для точного реранка шортлиста: без них
        работает только ADC по кодам, и recall заметно ниже. index_without_vectors
        это все, что нужно держать для поиска по кодам
        """
        parts = {
            "float32_vectors": int(self.X.nbytes),
            "pq_codes": int(self.codes.nbytes),
            "pq_codes_packed": int(len(self.X) * pq_bytes(self.m, self.k)),
            "ivf_centroids": int(self.centroids.nbytes),
            "pq_codebooks": int(self.codebooks.nbytes),
            "ivf_lists": int(sum(cell.nbytes for cell in self.invlists)),
            "ivf_assignment": int(self.assignment.nbytes),
        }
        parts["index_without_vectors"] = (
            parts["pq_codes"]
            + parts["ivf_centroids"]
            + parts["pq_codebooks"]
            + parts["ivf_lists"]
        )
        return parts
