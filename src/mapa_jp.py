"""Grafo geográfico real de João Pessoa (33 nós, 5 terminais, lat/lon, Dijkstra e Web Mercator)."""

from collections import deque
import heapq
import math
from typing import Dict, List, Tuple

import numpy as np

from src import config


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância geodésica aproximada em quilômetros entre dois pares `(lat, lon)`."""
    r_terra = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = (
        math.sin(dp / 2.0) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    )
    return 2.0 * r_terra * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def mercator_x(lon: float) -> float:
    """Projeção Web Mercator normalizada X em `[0, 1]`."""
    return (lon + 180.0) / 360.0


def mercator_y(lat: float) -> float:
    """Projeção Web Mercator normalizada Y em `[0, 1]`."""
    rad = math.radians(lat)
    return (1.0 - math.log(math.tan(rad) + 1.0 / math.cos(rad)) / math.pi) / 2.0


def calcular_bounds_mercator(
    dados_nos: Dict[str, dict],
    largura_px: int = config.LARGURA_AREA_MAPA,
    altura_px: int = config.JANELA_ALTURA,
) -> Tuple[float, float, float, float]:
    """Calcula bounding box Web Mercator `(mx0, my0, mx1, my1)` na proporção exata da tela."""
    mxs = [mercator_x(d["lon"]) for d in dados_nos.values()]
    mys = [mercator_y(d["lat"]) for d in dados_nos.values()]
    cx = 0.5 * (min(mxs) + max(mxs))
    cy = 0.5 * (min(mys) + max(mys))

    aspecto = float(largura_px) / float(altura_px)
    span_y = (max(mys) - min(mys)) * 1.18
    span_x = max((max(mxs) - min(mxs)) * 1.24, span_y * aspecto)
    span_y = span_x / aspecto

    return (
        cx - 0.5 * span_x,
        cy - 0.5 * span_y,
        cx + 0.5 * span_x,
        cy + 0.5 * span_y,
    )


class MapaJoaoPessoa:
    """Malha viária georreferenciada de João Pessoa com Dijkstra, OD e tabelas No-U-Turn."""

    def __init__(self) -> None:
        self.dados_nos: Dict[str, dict] = dict(config.DADOS_NOS)
        self.taxa_geracao: Dict[str, float] = {
            no_id: float(taxa) for no_id, taxa in config.TAXA_GERACAO.items()
        }
        self.peso_atratividade: Dict[str, float] = {
            no_id: float(peso) for no_id, peso in config.PESO_ATRATIVIDADE.items()
        }
        self.nos: List[str] = list(self.dados_nos.keys())
        self.num_nos: int = len(self.nos)
        self.terminais: Tuple[str, ...] = tuple(config.TERMINAIS)
        self.terminais_set = frozenset(self.terminais)
        self.paradas: List[str] = [
            no_id for no_id in self.nos if no_id not in self.terminais_set
        ]

        assert len(self.terminais) == 5, (
            f"Esperados 5 terminais, encontrados {len(self.terminais)}."
        )
        assert set(self.taxa_geracao.keys()) == set(self.nos), (
            "TAXA_GERACAO deve conter exatamente os nós de DADOS_NOS."
        )
        assert set(self.peso_atratividade.keys()) == set(self.nos), (
            "PESO_ATRATIVIDADE deve conter exatamente os nós de DADOS_NOS."
        )
        for no_id in self.nos:
            assert self.peso_atratividade[no_id] > 0.0, (
                f"PESO_ATRATIVIDADE['{no_id}'] deve ser > 0."
            )

        # Projeção Web Mercator alinhada à área do mapa (pixel-perfeita com assets/mapa_jp.png)
        self.merc_bounds: Tuple[float, float, float, float] = calcular_bounds_mercator(
            self.dados_nos, config.LARGURA_AREA_MAPA, config.JANELA_ALTURA
        )
        mx0, my0, mx1, my1 = self.merc_bounds
        self.coords_norm: Dict[str, Tuple[float, float]] = {}
        for no_id, info in self.dados_nos.items():
            nx = (mercator_x(info["lon"]) - mx0) / (mx1 - mx0)
            ny = (mercator_y(info["lat"]) - my0) / (my1 - my0)
            self.coords_norm[no_id] = (nx, ny)

        # Arestas ponderadas pela distância viária aproximada em km
        self.arestas: List[Tuple[str, str, float]] = []
        self.adjacencia: Dict[str, List[Tuple[str, float]]] = {
            no_id: [] for no_id in self.nos
        }
        self._vizinhos_ids: Dict[str, List[str]] = {no_id: [] for no_id in self.nos}
        self.pesos_arestas: Dict[Tuple[str, str], float] = {}
        self._construir_adjacencia()

        self._validar_conectividade()
        self._validar_alcancabilidade_no_u_turn()

        # Pré-cálculo de menores distâncias via Dijkstra
        self.distancias: Dict[str, Dict[str, float]] = self._calcular_dijkstra_todos_pares()
        self.dist_terminal: Dict[str, float] = {
            no_id: min(self.distancias[no_id][t] for t in self.terminais)
            for no_id in self.nos
        }
        self.max_dist_mapa: float = max(
            self.distancias[u][v] for u in self.nos for v in self.nos
        )
        self.max_custo_aresta: float = max(w for _, _, w in self.arestas)
        assert math.isfinite(self.max_dist_mapa) and self.max_dist_mapa > 0.0

        # Estruturas indexadas por inteiro e tensores NumPy para simulação rápida (10+ ônibus)
        self.no_para_idx: Dict[str, int] = {no_id: i for i, no_id in enumerate(self.nos)}
        self.idx_para_no: Tuple[str, ...] = tuple(self.nos)
        self.terminais_idx: Tuple[int, ...] = tuple(
            self.no_para_idx[t] for t in self.terminais
        )
        self.paradas_idx: Tuple[int, ...] = tuple(
            self.no_para_idx[p] for p in self.paradas
        )
        self.eh_terminal_idx: Tuple[bool, ...] = tuple(
            no_id in self.terminais_set for no_id in self.nos
        )
        self.eh_terminal_np: np.ndarray = np.array(self.eh_terminal_idx, dtype=bool)
        self.coord_norm_np: np.ndarray = np.array(
            [self.coords_norm[no_id] for no_id in self.nos], dtype=np.float64
        )
        self.dist_np: np.ndarray = np.array(
            [[self.distancias[u][v] for v in self.nos] for u in self.nos],
            dtype=np.float64,
        )
        self.dist_norm_np: np.ndarray = self.dist_np / self.max_dist_mapa
        self.dist_terminal_np: np.ndarray = np.array(
            [self.dist_terminal[u] for u in self.nos], dtype=np.float64
        )
        self.dist_terminal_norm_np: np.ndarray = self.dist_terminal_np / self.max_dist_mapa

        self.vizinhos_idx: Tuple[Tuple[int, ...], ...] = tuple(
            tuple(self.no_para_idx[v] for v in self._vizinhos_ids[u]) for u in self.nos
        )
        self.custo_aresta_np: np.ndarray = np.zeros(
            (self.num_nos, self.num_nos), dtype=np.float64
        )
        for u, v, w in self.arestas:
            iu, iv = self.no_para_idx[u], self.no_para_idx[v]
            self.custo_aresta_np[iu, iv] = w
            self.custo_aresta_np[iv, iu] = w

        # Matriz OD de geração de passageiros por passo: (N, N), diagonal 0
        self.taxa_geracao_np: np.ndarray = np.array(
            [self.taxa_geracao[no_id] for no_id in self.nos], dtype=np.float64
        )
        self.atratividade_np: np.ndarray = np.array(
            [self.peso_atratividade[no_id] for no_id in self.nos], dtype=np.float64
        )
        self.matriz_geracao_od: np.ndarray = self._construir_matriz_geracao_od()

        # Tensores normalizados, vetores direcionais e bitmasks para o Construtor de Rotas v4
        self.taxa_geracao_norm_np: np.ndarray = self.taxa_geracao_np / max(
            float(np.max(self.taxa_geracao_np)), 1e-6
        )
        self.atratividade_norm_np: np.ndarray = self.atratividade_np / max(
            float(np.max(self.atratividade_np)), 1e-6
        )
        self.fluxo_od_simetrico_np: np.ndarray = (
            self.matriz_geracao_od + self.matriz_geracao_od.T
        )
        self.max_fluxo_od_par: float = max(
            float(np.max(self.fluxo_od_simetrico_np)), 1e-6
        )

        diff_coords = self.coord_norm_np[None, :, :] - self.coord_norm_np[:, None, :]
        norm_coords = np.hypot(diff_coords[:, :, 0], diff_coords[:, :, 1])
        self.dir_unit_np: np.ndarray = np.zeros(
            (self.num_nos, self.num_nos, 2), dtype=np.float64
        )
        mask_norm = norm_coords > 1e-12
        self.dir_unit_np[mask_norm, 0] = (
            diff_coords[mask_norm, 0] / norm_coords[mask_norm]
        )
        self.dir_unit_np[mask_norm, 1] = (
            diff_coords[mask_norm, 1] / norm_coords[mask_norm]
        )

        term_mask = 0
        for t_i in self.terminais_idx:
            term_mask |= 1 << t_i
        self.term_bitmask: int = term_mask
        self.non_term_bitmask: int = ((1 << self.num_nos) - 1) & ~self.term_bitmask

        self.dist_outro_terminal_norm_np: np.ndarray = np.broadcast_to(
            self.dist_terminal_norm_np[None, :], (self.num_nos, self.num_nos)
        ).copy()
        for t_ini_idx in self.terminais_idx:
            outros_t = [t for t in self.terminais_idx if t != t_ini_idx]
            self.dist_outro_terminal_norm_np[t_ini_idx, :] = np.min(
                self.dist_norm_np[:, outros_t], axis=1
            )

        viz_masks: List[int] = []
        for u in range(self.num_nos):
            m_u = 0
            for v in self.vizinhos_idx[u]:
                m_u |= 1 << v
            viz_masks.append(m_u)
        self.vizinhos_bitmask: Tuple[int, ...] = tuple(viz_masks)

        # Matriz de distância mínima em número de arestas (BFS não-ponderada)
        self.min_saltos_np: np.ndarray = self._calcular_bfs_min_saltos()

        # Pré-cálculo de vizinhos No-U-Turn e tensores (K, N) de ganho de distância
        self.vizinhos_validos_cache: Dict[Tuple[int, int, bool], Tuple[int, ...]] = {}
        self.delta_dist_cache: Dict[Tuple[int, int, bool], np.ndarray] = {}
        self.custo_bruto_cache: Dict[Tuple[int, int, bool], np.ndarray] = {}
        self.custo_norm_cache: Dict[Tuple[int, int, bool], np.ndarray] = {}
        self.eh_term_viz_cache: Dict[Tuple[int, int, bool], np.ndarray] = {}
        self.dist_term_norm_viz_cache: Dict[Tuple[int, int, bool], np.ndarray] = {}
        self._precomputar_tabelas_transicao()

    def _construir_adjacencia(self) -> None:
        arestas_vistas = set()
        for item in config.ARESTAS_VIARIAS:
            if len(item) == 3:
                u, v, peso_km = item[0], item[1], float(item[2])
            else:
                u, v = item[0], item[1]
                du, dv = self.dados_nos[u], self.dados_nos[v]
                peso_km = round(
                    max(
                        0.4,
                        haversine_km(du["lat"], du["lon"], dv["lat"], dv["lon"])
                        * config.FATOR_TORTUOSIDADE_VIARIA,
                    ),
                    2,
                )

            assert u in self.dados_nos, f"Nó de origem desconhecido: {u}"
            assert v in self.dados_nos, f"Nó de destino desconhecido: {v}"
            assert u != v, f"Laço inválido no nó: {u}"
            assert peso_km > 0.0, f"Distância inválida na aresta ({u}, {v})."

            par = (u, v) if u < v else (v, u)
            assert par not in arestas_vistas, f"Aresta duplicada: {par}"
            arestas_vistas.add(par)

            self.arestas.append((u, v, peso_km))
            self.adjacencia[u].append((v, peso_km))
            self.adjacencia[v].append((u, peso_km))
            self._vizinhos_ids[u].append(v)
            self._vizinhos_ids[v].append(u)
            self.pesos_arestas[(u, v)] = peso_km
            self.pesos_arestas[(v, u)] = peso_km

    def _validar_conectividade(self) -> None:
        origem = self.nos[0]
        visitados = {origem}
        fila = deque([origem])
        while fila:
            atual = fila.popleft()
            for vizinho, _ in self.adjacencia[atual]:
                if vizinho not in visitados:
                    visitados.add(vizinho)
                    fila.append(vizinho)

        nao_alcancados = set(self.nos) - visitados
        assert len(visitados) == len(self.nos), (
            f"Grafo desconexo! Nós inalcançáveis: {sorted(nao_alcancados)}"
        )

    def _validar_alcancabilidade_no_u_turn(self) -> None:
        """Valida que sob a regra No-U-Turn todo estado dirigido alcança toda a malha."""
        for cur in self.nos:
            for prev in self._vizinhos_ids[cur]:
                vis_estados = {(prev, cur)}
                vis_nos = {cur}
                fila = deque([(prev, cur)])
                while fila:
                    p_ant, p_atu = fila.popleft()
                    vizs = self._vizinhos_ids[p_atu]
                    if (p_atu in self.terminais_set) or (len(vizs) < 2):
                        cands = vizs
                    else:
                        cands = [w for w in vizs if w != p_ant]
                    for prox in cands:
                        vis_nos.add(prox)
                        if (p_atu, prox) not in vis_estados:
                            vis_estados.add((p_atu, prox))
                            fila.append((p_atu, prox))
                assert len(vis_nos) == len(self.nos), (
                    f"Estado dirigido ({prev}->{cur}) sob No-U-Turn não alcança: "
                    f"{sorted(set(self.nos) - vis_nos)}"
                )

    def _dijkstra(self, origem: str) -> Dict[str, float]:
        dist = {no_id: float("inf") for no_id in self.nos}
        dist[origem] = 0.0
        heap: List[Tuple[float, str]] = [(0.0, origem)]
        while heap:
            d_atu, u = heapq.heappop(heap)
            if d_atu > dist[u]:
                continue
            for v, peso in self.adjacencia[u]:
                nd = d_atu + peso
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        return dist

    def _calcular_dijkstra_todos_pares(self) -> Dict[str, Dict[str, float]]:
        matriz = {u: self._dijkstra(u) for u in self.nos}
        for u in self.nos:
            for v in self.nos:
                assert math.isfinite(matriz[u][v]), f"Sem caminho de {u} até {v}."
        return matriz

    def _calcular_bfs_min_saltos(self) -> np.ndarray:
        """Pré-computa menor número de arestas entre cada par `(u, v)`."""
        n = self.num_nos
        mat = np.full((n, n), n + 1, dtype=np.int64)
        for origem in range(n):
            mat[origem, origem] = 0
            fila = deque([origem])
            while fila:
                u = fila.popleft()
                du = int(mat[origem, u]) + 1
                for v in self.vizinhos_idx[u]:
                    if du < int(mat[origem, v]):
                        mat[origem, v] = du
                        fila.append(v)
        return mat

    def _construir_matriz_geracao_od(self) -> np.ndarray:
        mat = np.zeros((self.num_nos, self.num_nos), dtype=np.float64)
        for o in range(self.num_nos):
            pesos_dest = self.atratividade_np.copy()
            pesos_dest[o] = 0.0
            soma = float(np.sum(pesos_dest))
            if soma > 0.0 and self.taxa_geracao_np[o] > 0.0:
                mat[o] = self.taxa_geracao_np[o] * (pesos_dest / soma)
        return mat

    def _precomputar_tabelas_transicao(self) -> None:
        for atu in range(self.num_nos):
            todos_viz = self.vizinhos_idx[atu]
            ants = (-1,) + todos_viz
            for ant in ants:
                if ant != -1 and (not self.eh_terminal_idx[atu]) and len(todos_viz) >= 2:
                    base_validos = tuple(v for v in todos_viz if v != ant)
                else:
                    base_validos = todos_viz

                for permitir_estacionar in (False, True):
                    if permitir_estacionar and self.eh_terminal_idx[atu]:
                        validos = base_validos + (atu,)
                    else:
                        validos = base_validos

                    chave = (atu, ant, permitir_estacionar)
                    self.vizinhos_validos_cache[chave] = validos
                    idx_arr = np.array(validos, dtype=np.int64)
                    self.delta_dist_cache[chave] = (
                        self.dist_np[atu][None, :] - self.dist_np[idx_arr, :]
                    )
                    custos = self.custo_aresta_np[atu, idx_arr]
                    self.custo_bruto_cache[chave] = custos
                    self.custo_norm_cache[chave] = custos / self.max_custo_aresta
                    self.eh_term_viz_cache[chave] = self.eh_terminal_np[idx_arr].astype(
                        np.float64
                    )
                    self.dist_term_norm_viz_cache[chave] = self.dist_terminal_norm_np[
                        idx_arr
                    ]

    def vizinhos(self, no_id: str) -> List[str]:
        return self._vizinhos_ids[no_id]

    def peso_aresta(self, no_a: str, no_b: str) -> float:
        if no_a == no_b and self.eh_terminal(no_a):
            return 0.0
        if (no_a, no_b) not in self.pesos_arestas:
            raise ValueError(f"Não existe aresta direta entre '{no_a}' e '{no_b}'.")
        return self.pesos_arestas[(no_a, no_b)]

    def menor_distancia(self, no_a: str, no_b: str) -> float:
        return self.distancias[no_a][no_b]

    def eh_terminal(self, no_id: str) -> bool:
        return no_id in self.terminais_set

    def nome_no(self, no_id: str) -> str:
        return self.dados_nos[no_id]["nome"]

    def regiao_no(self, no_id: str) -> str:
        return self.dados_nos[no_id].get("regiao", "")

    def coordenada_no(self, no_id: str) -> Tuple[float, float]:
        """Retorna coordenada normalizada `(nx, ny)` em `[0, 1]^2` (Web Mercator)."""
        return self.coords_norm[no_id]

    def latlon_para_pixel(
        self,
        lat: float,
        lon: float,
        largura_px: int = config.LARGURA_AREA_MAPA,
        altura_px: int = config.JANELA_ALTURA,
    ) -> Tuple[int, int]:
        mx0, my0, mx1, my1 = self.merc_bounds
        px = int(round((mercator_x(lon) - mx0) / (mx1 - mx0) * largura_px))
        py = int(round((mercator_y(lat) - my0) / (my1 - my0) * altura_px))
        return px, py

    def no_para_pixel(
        self,
        no_id: str,
        largura_px: int = config.LARGURA_AREA_MAPA,
        altura_px: int = config.JANELA_ALTURA,
    ) -> Tuple[int, int]:
        info = self.dados_nos[no_id]
        return self.latlon_para_pixel(info["lat"], info["lon"], largura_px, altura_px)

    def no_mais_proximo_de_norm(self, nx: float, ny: float) -> str:
        """Retorna o ID do nó geograficamente mais próximo de `(nx, ny)`."""
        dx = self.coord_norm_np[:, 0] - nx
        dy = self.coord_norm_np[:, 1] - ny
        idx = int(np.argmin(dx * dx + dy * dy))
        return self.idx_para_no[idx]


if __name__ == "__main__":
    mapa = MapaJoaoPessoa()
    print("=== Validação do Mapa Real de João Pessoa (v4.2) ===")
    print(f"Total de nós       : {mapa.num_nos} ({len(mapa.terminais)} terminais + {len(mapa.paradas)} paradas)")
    print(f"Total de arestas   : {len(mapa.arestas)}")
    print(f"Terminais          : {', '.join(mapa.terminais)}")
    print("Conectividade 100% : SIM (incluindo alcançabilidade total sob No-U-Turn)")
    print(f"Maior distância    : {mapa.max_dist_mapa:.2f} km (Dijkstra)")
    print(f"Maior aresta       : {mapa.max_custo_aresta:.2f} km")
    print(f"Máx dist terminal  : {max(mapa.dist_terminal.values()):.2f} km")
    print(f"Geração OD total   : {float(np.sum(mapa.matriz_geracao_od)):.2f} passageiros/passo")
    print("\nAmostra dos 5 terminais + novos polos:")
    destaques = (
        "term_bessa",
        "varadouro",
        "lagoa",
        "term_penha",
        "term_mangabeira",
        "cabo_branco",
        "altiplano",
        "seixas",
        "penha",
        "valentina",
        "bairro_industrias",
        "ci_ufpb",
    )
    for no_id in destaques:
        info = mapa.dados_nos[no_id]
        px, py = mapa.no_para_pixel(no_id)
        print(
            f"  - {no_id:18s} | ({info['lat']:7.4f}, {info['lon']:8.4f}) | "
            f"px=({px:3d},{py:3d}) | dist_term={mapa.dist_terminal[no_id]:4.2f} km | "
            f"ger={mapa.taxa_geracao[no_id]:3.1f} | atr={mapa.peso_atratividade[no_id]:4.1f}"
        )
