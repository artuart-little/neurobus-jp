"""Construtor determinístico v4.2 de malha fixa com teto simétrico de ciclo completo (115 min / 38 km)."""

from dataclasses import dataclass
import heapq
from typing import List, Sequence, Tuple

import numpy as np

from src import config
from src.mapa_jp import MapaJoaoPessoa
from src.rede_neural import RedeNeuralMLP


@dataclass(frozen=True)
class LinhaFixa:
    """Representação estrutural imutável de uma linha fixa construída pela MLP v4.2."""

    indice_linha: int
    terminal_inicio: str
    terminal_fim: str
    terminal_inicio_idx: int
    terminal_fim_idx: int
    tipo_operacao: str  # "Circular" ou "Ida e Volta"
    perfil_linha: str  # "Alimentadora / Micro-ciclo" ou "Troncal / Circular"
    eh_circular: bool
    modo_circular_gene: float
    perfil_alcance: float
    alvo_intermediarias: int
    rota_ida_idx: Tuple[int, ...]
    rota_ida_ids: Tuple[str, ...]
    paradas_intermediarias_idx: Tuple[int, ...]
    paradas_intermediarias_ids: Tuple[str, ...]
    terminais_intermediarios_ids: Tuple[str, ...]
    nos_atendidos_idx: Tuple[int, ...]
    terminais_atendidos_idx: Tuple[int, ...]
    ciclo_passos_idx: Tuple[int, ...]
    sentido_passo_ciclo: Tuple[str, ...]
    distancia_viagem_unica_km: float
    distancia_ciclo_completo_km: float
    tempo_volta_estimado_min: float

    @property
    def qtd_intermediarias(self) -> int:
        return len(self.paradas_intermediarias_idx)

    @property
    def eh_valida_fechada(self) -> bool:
        min_req = (
            config.MIN_PARADAS_CIRCULAR
            if self.eh_circular
            else config.MIN_PARADAS_IDA_VOLTA
        )
        fechamento_ok = (
            self.terminal_fim_idx == self.terminal_inicio_idx
            if self.eh_circular
            else self.terminal_fim_idx != self.terminal_inicio_idx
        )
        miolo = self.rota_ida_idx[1:-1]
        return (
            self.terminal_inicio in config.TERMINAIS_SET
            and self.terminal_fim in config.TERMINAIS_SET
            and fechamento_ok
            and self.qtd_intermediarias >= min_req
            and len(miolo) == len(set(miolo))
            and len(self.paradas_intermediarias_idx)
            == len(set(self.paradas_intermediarias_idx))
            and self.distancia_ciclo_completo_km <= config.MAX_KM_VOLTA + 1e-6
            and self.tempo_volta_estimado_min <= config.MAX_TEMPO_VOLTA_MIN + 1e-6
        )


def estimar_ciclo_completo(
    dist_ida_km: float,
    passos_ida: int,
    eh_circular: bool,
) -> Tuple[float, float]:
    """Estima `(dist_ciclo_km, tempo_ciclo_min)` de forma simétrica para Circular (1x) e Ida e Volta (2x)."""
    if eh_circular:
        dist_ciclo = dist_ida_km
        passos_ciclo = passos_ida
    else:
        dist_ciclo = 2.0 * dist_ida_km
        passos_ciclo = 2 * passos_ida

    tempo_ciclo = (dist_ciclo / config.VELOCIDADE_MEDIA_KMH) * 60.0 + (
        passos_ciclo * config.TEMPO_MEDIO_PARADA_EST_SEG
    ) / 60.0
    return dist_ciclo, tempo_ciclo


def _dijkstra_fechamento_simples(
    mapa: MapaJoaoPessoa,
    u: int,
    bloq_mask: int,
    alvo_mask: int,
    eh_circular: bool,
    t_ini_idx: int,
) -> Tuple[float, int, List[int]]:
    """Menor caminho simples de `u` até `alvo_mask` evitando `bloq_mask` (~10 µs em 33 nós)."""
    n = mapa.num_nos
    viz_idx = mapa.vizinhos_idx
    eh_term = mapa.eh_terminal_idx
    custo_mat = mapa.custo_aresta_np

    dist = [1e18] * n
    passos = [999] * n
    pai = [-1] * n
    dist[u] = 0.0
    passos[u] = 0
    pq: List[Tuple[float, int, int]] = [(0.0, 0, u)]

    while pq:
        d, pas, cur = heapq.heappop(pq)
        if d > dist[cur]:
            continue
        if cur != u and (alvo_mask & (1 << cur)):
            trecho: List[int] = []
            x = cur
            while x != u:
                trecho.append(x)
                x = pai[x]
            trecho.reverse()
            return d, pas, trecho

        for nxt in viz_idx[cur]:
            b = 1 << nxt
            if alvo_mask & b:
                pass
            elif eh_term[nxt]:
                if (not eh_circular) or (bloq_mask & b) or nxt == t_ini_idx:
                    continue
            else:
                if bloq_mask & b:
                    continue

            nd = d + float(custo_mat[cur, nxt])
            if nd < dist[nxt]:
                dist[nxt] = nd
                passos[nxt] = pas + 1
                pai[nxt] = cur
                heapq.heappush(pq, (nd, pas + 1, nxt))

    return 1e18, 999, []


def _existe_fechamento_dentro_teto(
    mapa: MapaJoaoPessoa,
    start_idx: int,
    dist_acum_km: float,
    passos_acum: int,
    n_paradas_atual: int,
    bloq_mask: int,
    t_ini_idx: int,
    eh_circular: bool,
    alvo_mask: int,
    dist_fech_km: np.ndarray,
) -> Tuple[bool, float, float]:
    """Verifica se existe fechamento simples válido cumprindo min paradas e o teto simétrico de ciclo."""
    min_paradas = (
        config.MIN_PARADAS_CIRCULAR if eh_circular else config.MIN_PARADAS_IDA_VOLTA
    )
    max_t = config.MAX_TEMPO_VOLTA_MIN
    max_km = config.MAX_KM_VOLTA
    faltam = min_paradas - n_paradas_atual

    if faltam <= 0:
        d_f, p_f, tr = _dijkstra_fechamento_simples(
            mapa, start_idx, bloq_mask, alvo_mask, eh_circular, t_ini_idx
        )
        if not tr:
            return False, 1e18, 1e18
        dc, tc = estimar_ciclo_completo(
            dist_acum_km + d_f, passos_acum + p_f, eh_circular
        )
        return (tc <= max_t and dc <= max_km), dc, tc

    viz_idx = mapa.vizinhos_idx
    eh_term = mapa.eh_terminal_idx
    custo_mat = mapa.custo_aresta_np

    def _dfs_any(
        cur: int, d_ac: float, p_ac: int, rest_p: int, bloq: int
    ) -> bool:
        dc_lb, tc_lb = estimar_ciclo_completo(
            d_ac + float(dist_fech_km[cur]), p_ac + max(1, rest_p), eh_circular
        )
        if tc_lb > max_t or dc_lb > max_km:
            return False

        if rest_p <= 0:
            d_f, p_f, tr = _dijkstra_fechamento_simples(
                mapa, cur, bloq, alvo_mask, eh_circular, t_ini_idx
            )
            if not tr:
                return False
            dc, tc = estimar_ciclo_completo(d_ac + d_f, p_ac + p_f, eh_circular)
            return tc <= max_t and dc <= max_km

        # Ordena vizinhos pela heurística de fechamento mais curto para early-exit imediato
        vizs = sorted(
            viz_idx[cur],
            key=lambda w: float(custo_mat[cur, w]) + float(dist_fech_km[w]),
        )
        for nxt in vizs:
            b = 1 << nxt
            if (bloq & b) or (alvo_mask & b):
                continue
            if eh_term[nxt] and not eh_circular:
                continue
            novo_rest = rest_p if eh_term[nxt] else (rest_p - 1)
            if _dfs_any(
                nxt,
                d_ac + float(custo_mat[cur, nxt]),
                p_ac + 1,
                novo_rest,
                bloq | b,
            ):
                return True
        return False

    ok = _dfs_any(start_idx, dist_acum_km, passos_acum, faltam, bloq_mask)
    return ok, 0.0, 0.0


def _fechar_rota_dentro_teto(
    mapa: MapaJoaoPessoa,
    rota: List[int],
    dist_acum_km: float,
    vis_miolo_mask: int,
    n_paradas_atual: int,
    t_ini_idx: int,
    eh_circular: bool,
    alvo_mask: int,
    dist_fech_km: np.ndarray,
) -> List[int]:
    """Fecha a rota pelo menor caminho simples válido respeitando min paradas e o teto de ciclo."""
    u = rota[-1]
    pas_acum = len(rota) - 1
    bloq0 = vis_miolo_mask | (1 << t_ini_idx)
    min_paradas = (
        config.MIN_PARADAS_CIRCULAR if eh_circular else config.MIN_PARADAS_IDA_VOLTA
    )
    faltam = max(0, min_paradas - n_paradas_atual)

    if faltam == 0:
        _, _, trecho = _dijkstra_fechamento_simples(
            mapa, u, bloq0, alvo_mask, eh_circular, t_ini_idx
        )
        if trecho:
            return rota + trecho

    viz_idx = mapa.vizinhos_idx
    eh_term = mapa.eh_terminal_idx
    custo_mat = mapa.custo_aresta_np
    melhor_tempo = 1e18
    melhor_trecho: List[int] = []

    def _dfs_best(
        cur: int,
        d_ac: float,
        p_ac: int,
        rest_p: int,
        bloq: int,
        caminho: List[int],
    ) -> None:
        nonlocal melhor_tempo, melhor_trecho
        _, tc_lb = estimar_ciclo_completo(
            d_ac + float(dist_fech_km[cur]), p_ac + max(1, rest_p), eh_circular
        )
        if tc_lb >= melhor_tempo:
            return

        if rest_p <= 0:
            d_f, p_f, tr = _dijkstra_fechamento_simples(
                mapa, cur, bloq, alvo_mask, eh_circular, t_ini_idx
            )
            if tr:
                _, tc = estimar_ciclo_completo(d_ac + d_f, p_ac + p_f, eh_circular)
                if tc < melhor_tempo:
                    melhor_tempo = tc
                    melhor_trecho = caminho + tr
            return

        for nxt in viz_idx[cur]:
            b = 1 << nxt
            if (bloq & b) or (alvo_mask & b):
                continue
            if eh_term[nxt] and not eh_circular:
                continue
            novo_rest = rest_p if eh_term[nxt] else (rest_p - 1)
            caminho.append(nxt)
            _dfs_best(
                nxt,
                d_ac + float(custo_mat[cur, nxt]),
                p_ac + 1,
                novo_rest,
                bloq | b,
                caminho,
            )
            caminho.pop()

    _dfs_best(u, dist_acum_km, pas_acum, faltam, bloq0, [])
    if melhor_trecho:
        return rota + melhor_trecho

    raise RuntimeError(
        f"Impossível fechar rota simples dentro do teto (circular={eh_circular}) a partir de {rota}."
    )


def extrair_sensores_construcao(
    mapa: MapaJoaoPessoa,
    rota: Sequence[int],
    vis_miolo_mask: int,
    n_paradas: int,
    candidato_v: int,
    t_ini_idx: int,
    eh_circular: bool,
    max_intermediarias: int,
    cobertura_anterior: np.ndarray,
    num_onibus: int,
) -> np.ndarray:
    """Extrai o vetor de referência de 11 sensores normalizados v4.2 para `candidato_v`."""
    u = rota[-1]
    ant = rota[-2] if len(rota) >= 2 else -1
    eh_term = mapa.eh_terminal_idx
    min_paradas = (
        config.MIN_PARADAS_CIRCULAR if eh_circular else config.MIN_PARADAS_IDA_VOLTA
    )
    v = candidato_v

    # 1. taxa_geracao_v
    s1 = float(mapa.taxa_geracao_norm_np[v])

    # 2. peso_atratividade_v
    s2 = float(mapa.atratividade_norm_np[v])

    # 3. afinidade_od_rota (fluxo OD esperado nos 2 sentidos entre nós já na rota e v)
    soma_od = float(mapa.fluxo_od_simetrico_np[v, list(rota)].sum())
    s3 = min(1.0, soma_od / max(mapa.max_fluxo_od_par * 3.5, 1e-6))

    # 4. cobertura_outras_linhas_v
    s4 = float(cobertura_anterior[v]) / float(max(1, num_onibus))

    # 5. demanda_nao_coberta_vizinhanca (visão de 2 saltos)
    viz_v = mapa.vizinhos_idx[v]
    if viz_v:
        soma_nc = 0.0
        for w in viz_v:
            if (
                (not eh_term[w])
                and int(cobertura_anterior[w]) == 0
                and not (vis_miolo_mask & (1 << w))
            ):
                soma_nc += float(mapa.taxa_geracao_norm_np[w])
        s5 = soma_nc / float(len(viz_v))
    else:
        s5 = 0.0

    # 6. eh_terminal_fechamento
    eh_alvo = (v == t_ini_idx) if eh_circular else (eh_term[v] and v != t_ini_idx)
    s6 = 1.0 if (eh_alvo and n_paradas >= min_paradas) else 0.0

    # 7. eh_terminal_intermediario (outro terminal usável como hub em linha circular)
    s7 = 1.0 if (eh_circular and eh_term[v] and v != t_ini_idx) else 0.0

    # 8. progresso_comprimento (simétrico: máximo entre progresso de paradas e de tempo de ciclo)
    dist_acum = sum(
        float(mapa.custo_aresta_np[a, b]) for a, b in zip(rota[:-1], rota[1:])
    )
    alvo_mask = (
        (1 << t_ini_idx)
        if eh_circular
        else (mapa.term_bitmask & ~(1 << t_ini_idx))
    )
    if n_paradas >= min_paradas:
        d_f, p_f, tr_f = _dijkstra_fechamento_simples(
            mapa, u, vis_miolo_mask | (1 << t_ini_idx), alvo_mask, eh_circular, t_ini_idx
        )
        if tr_f:
            _, tempo_atual = estimar_ciclo_completo(
                dist_acum + d_f, len(rota) - 1 + p_f, eh_circular
            )
        else:
            tempo_atual = config.MAX_TEMPO_VOLTA_MIN
    else:
        d_lb = (
            float(mapa.dist_np[u, t_ini_idx])
            if eh_circular
            else float(mapa.dist_outro_terminal_norm_np[t_ini_idx, u] * mapa.max_dist_mapa)
        )
        _, tempo_atual = estimar_ciclo_completo(
            dist_acum + d_lb,
            len(rota) - 1 + max(1, min_paradas - n_paradas + 1),
            eh_circular,
        )
    s8 = min(
        1.5,
        max(
            float(n_paradas) / float(max(1, max_intermediarias)),
            tempo_atual / config.MAX_TEMPO_VOLTA_MIN,
        ),
    )

    # 9. dist_terminal_fechamento
    if eh_circular:
        s9 = float(mapa.dist_norm_np[v, t_ini_idx])
    else:
        s9 = float(mapa.dist_outro_terminal_norm_np[t_ini_idx, v])

    # 10. suavidade_direcional (cos theta entre (ant -> u) e (u -> v))
    if ant == -1:
        s10 = 0.0
    else:
        du_vec = mapa.dir_unit_np[ant, u]
        dv_vec = mapa.dir_unit_np[u, v]
        s10 = float(du_vec[0] * dv_vec[0] + du_vec[1] * dv_vec[1])

    # 11. custo_aresta
    s11 = float(mapa.custo_aresta_np[u, v]) / mapa.max_custo_aresta

    return np.array([s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11], dtype=np.float64)


def construir_linha_fixa(
    mapa: MapaJoaoPessoa,
    rede: RedeNeuralMLP,
    indice_linha: int,
    terminal_inicio: str,
    perfil_alcance: float,
    modo_circular_gene: float,
    cobertura_anterior: np.ndarray,
    num_onibus: int,
) -> LinhaFixa:
    """Constrói linha fixa (Circular ou Ida e Volta) sob teto simétrico de ciclo (115 min / 38 km)."""
    t_ini_idx = mapa.no_para_idx[terminal_inicio]
    eh_circular = bool(modo_circular_gene >= 0.5)
    min_paradas = (
        config.MIN_PARADAS_CIRCULAR if eh_circular else config.MIN_PARADAS_IDA_VOLTA
    )
    max_interm = int(
        round(
            config.MIN_ALVO_INTERMEDIARIAS
            + (config.MAX_ALVO_INTERMEDIARIAS - config.MIN_ALVO_INTERMEDIARIAS)
            * perfil_alcance
        )
    )
    max_interm = max(min_paradas, max_interm)

    viz_idx = mapa.vizinhos_idx
    eh_term = mapa.eh_terminal_idx
    taxa_norm = mapa.taxa_geracao_norm_np
    atrat_norm = mapa.atratividade_norm_np
    fluxo_od = mapa.fluxo_od_simetrico_np
    escala_od = max(mapa.max_fluxo_od_par * 3.5, 1e-6)
    dist_fech_norm = (
        mapa.dist_norm_np[:, t_ini_idx]
        if eh_circular
        else mapa.dist_outro_terminal_norm_np[t_ini_idx, :]
    )
    dist_fech_km = (
        mapa.dist_np[:, t_ini_idx]
        if eh_circular
        else (mapa.dist_outro_terminal_norm_np[t_ini_idx, :] * mapa.max_dist_mapa)
    )
    dir_unit = mapa.dir_unit_np
    custo_mat = mapa.custo_aresta_np
    inv_max_custo = 1.0 / mapa.max_custo_aresta
    inv_n_bus = 1.0 / float(max(1, num_onibus))

    alvo_mask = (
        (1 << t_ini_idx)
        if eh_circular
        else (mapa.term_bitmask & ~(1 << t_ini_idx))
    )
    max_t = config.MAX_TEMPO_VOLTA_MIN
    max_km = config.MAX_KM_VOLTA

    W1 = rede.W1
    b1 = rede.b1
    w2_1d = rede._w2_1d
    b2_0 = rede._b2_0

    rota: List[int] = [t_ini_idx]
    vis_miolo_mask = 0
    n_paradas = 0
    dist_acum_km = 0.0
    fechou = False

    while n_paradas < max_interm:
        u = rota[-1]
        ant = rota[-2] if len(rota) >= 2 else -1
        pas_proximo = len(rota)

        cands: List[int] = []
        for v in viz_idx[u]:
            bit_v = 1 << v
            d_step = float(custo_mat[u, v])
            if alvo_mask & bit_v:
                if n_paradas >= min_paradas:
                    dc, tc = estimar_ciclo_completo(
                        dist_acum_km + d_step, pas_proximo, eh_circular
                    )
                    if tc <= max_t and dc <= max_km:
                        cands.append(v)
            elif not (vis_miolo_mask & bit_v) and v != t_ini_idx:
                if eh_term[v] and not eh_circular:
                    continue
                novo_n_paradas = n_paradas if eh_term[v] else (n_paradas + 1)
                bloq = vis_miolo_mask | (1 << t_ini_idx) | bit_v
                ok, _, _ = _existe_fechamento_dentro_teto(
                    mapa=mapa,
                    start_idx=v,
                    dist_acum_km=dist_acum_km + d_step,
                    passos_acum=pas_proximo,
                    n_paradas_atual=novo_n_paradas,
                    bloq_mask=bloq,
                    t_ini_idx=t_ini_idx,
                    eh_circular=eh_circular,
                    alvo_mask=alvo_mask,
                    dist_fech_km=dist_fech_km,
                )
                if ok:
                    cands.append(v)

        if not cands:
            break

        # Sensor 8 simétrico: combina progresso de paradas e proximidade ao teto de 115 min
        if n_paradas >= min_paradas:
            d_f_u, p_f_u, tr_u = _dijkstra_fechamento_simples(
                mapa, u, vis_miolo_mask | (1 << t_ini_idx), alvo_mask, eh_circular, t_ini_idx
            )
            if tr_u:
                _, tempo_atual_u = estimar_ciclo_completo(
                    dist_acum_km + d_f_u, len(rota) - 1 + p_f_u, eh_circular
                )
            else:
                tempo_atual_u = max_t
        else:
            _, tempo_atual_u = estimar_ciclo_completo(
                dist_acum_km + float(dist_fech_km[u]),
                len(rota) - 1 + max(1, min_paradas - n_paradas + 1),
                eh_circular,
            )

        prog_comp = min(
            1.5,
            max(
                float(n_paradas) / float(max(1, max_interm)),
                tempo_atual_u / max_t,
            ),
        )

        n_c = len(cands)
        mat = np.empty((n_c, config.NUM_SENSORES), dtype=np.float64)
        if ant != -1:
            dux = float(dir_unit[ant, u, 0])
            duy = float(dir_unit[ant, u, 1])
        else:
            dux = 0.0
            duy = 0.0

        for r_i, v in enumerate(cands):
            mat[r_i, 0] = taxa_norm[v]
            mat[r_i, 1] = atrat_norm[v]
            soma_od = float(fluxo_od[v, rota].sum())
            mat[r_i, 2] = 1.0 if soma_od >= escala_od else (soma_od / escala_od)
            mat[r_i, 3] = cobertura_anterior[v] * inv_n_bus

            viz_v = viz_idx[v]
            soma_nc = 0.0
            for w in viz_v:
                if (
                    (not eh_term[w])
                    and int(cobertura_anterior[w]) == 0
                    and not (vis_miolo_mask & (1 << w))
                ):
                    soma_nc += float(taxa_norm[w])
            mat[r_i, 4] = soma_nc / float(len(viz_v))

            eh_alvo = bool(alvo_mask & (1 << v))
            mat[r_i, 5] = 1.0 if (eh_alvo and n_paradas >= min_paradas) else 0.0
            mat[r_i, 6] = 1.0 if (eh_circular and eh_term[v] and v != t_ini_idx) else 0.0
            mat[r_i, 7] = prog_comp
            mat[r_i, 8] = dist_fech_norm[v]
            mat[r_i, 9] = (
                0.0
                if ant == -1
                else (dux * float(dir_unit[u, v, 0]) + duy * float(dir_unit[u, v, 1]))
            )
            mat[r_i, 10] = float(custo_mat[u, v]) * inv_max_custo

        scores = np.tanh(mat @ W1 + b1) @ w2_1d + b2_0
        esc = cands[int(scores.argmax())]
        dist_acum_km += float(custo_mat[u, esc])
        rota.append(esc)

        if alvo_mask & (1 << esc):
            fechou = True
            break

        vis_miolo_mask |= 1 << esc
        if not eh_term[esc]:
            n_paradas += 1

    if not fechou:
        rota = _fechar_rota_dentro_teto(
            mapa=mapa,
            rota=rota,
            dist_acum_km=dist_acum_km,
            vis_miolo_mask=vis_miolo_mask,
            n_paradas_atual=n_paradas,
            t_ini_idx=t_ini_idx,
            eh_circular=eh_circular,
            alvo_mask=alvo_mask,
            dist_fech_km=dist_fech_km,
        )

    # Validações estruturais estritas da linha fixa v4.2
    t_fim_idx = rota[-1]
    miolo_idx = tuple(rota[1:-1])
    interm_idx = tuple(x for x in miolo_idx if not eh_term[x])
    term_interm_idx = tuple(x for x in miolo_idx if eh_term[x])

    assert eh_term[rota[0]] and eh_term[t_fim_idx], f"Linha não fecha em terminais: {rota}"
    if eh_circular:
        assert t_fim_idx == t_ini_idx, f"Linha circular não fechou em t_ini: {rota}"
    else:
        assert t_fim_idx != t_ini_idx, f"Linha Ida e Volta fechou no mesmo terminal: {rota}"
        assert len(term_interm_idx) == 0, f"Terminal intermediário em Ida e Volta: {rota}"

    assert len(interm_idx) >= min_paradas, (
        f"Linha com menos de {min_paradas} paradas intermediárias: {rota}"
    )
    assert len(miolo_idx) == len(set(miolo_idx)), (
        f"Nó repetido no mesmo sentido da rota: {rota}"
    )
    assert t_ini_idx not in miolo_idx, f"Terminal inicial repetido no miolo: {rota}"

    i_to_no = mapa.idx_para_no
    rota_ida_idx = tuple(rota)
    rota_ida_ids = tuple(i_to_no[i] for i in rota_ida_idx)
    interm_ids = tuple(i_to_no[i] for i in interm_idx)
    term_interm_ids = tuple(i_to_no[i] for i in term_interm_idx)

    dist_ida = sum(
        float(custo_mat[a, b]) for a, b in zip(rota_ida_idx[:-1], rota_ida_idx[1:])
    )
    dist_ciclo, tempo_volta_est = estimar_ciclo_completo(
        dist_ida, len(rota_ida_idx) - 1, eh_circular
    )
    assert dist_ciclo <= max_km + 1e-6 and tempo_volta_est <= max_t + 1e-6, (
        f"Linha violou teto simétrico de ciclo: {dist_ciclo:.2f}km, {tempo_volta_est:.1f}min | {rota_ida_ids}"
    )

    terminais_atend = tuple(dict.fromkeys(x for x in rota_ida_idx if eh_term[x]))

    if eh_circular:
        tipo_operacao = "Circular"
        ciclo_passos_idx = rota_ida_idx[1:]
        sentido_ciclo = tuple("CIRCULAR" for _ in ciclo_passos_idx)
    else:
        tipo_operacao = "Ida e Volta"
        volta_idx = tuple(reversed(rota_ida_idx[:-1]))
        ciclo_passos_idx = rota_ida_idx[1:] + volta_idx
        n_ida = len(rota_ida_idx) - 1
        sentido_ciclo = tuple(
            "IDA" if i < n_ida else "VOLTA" for i in range(len(ciclo_passos_idx))
        )

    perfil_linha = (
        "Alimentadora / Micro-ciclo"
        if len(interm_idx) <= config.LIMIAR_ALIMENTADORA_MAX_PARADAS
        else "Troncal / Circular"
    )

    nos_unicos = tuple(dict.fromkeys(rota_ida_idx))

    return LinhaFixa(
        indice_linha=indice_linha,
        terminal_inicio=i_to_no[t_ini_idx],
        terminal_fim=i_to_no[t_fim_idx],
        terminal_inicio_idx=t_ini_idx,
        terminal_fim_idx=t_fim_idx,
        tipo_operacao=tipo_operacao,
        perfil_linha=perfil_linha,
        eh_circular=eh_circular,
        modo_circular_gene=float(modo_circular_gene),
        perfil_alcance=float(perfil_alcance),
        alvo_intermediarias=max_interm,
        rota_ida_idx=rota_ida_idx,
        rota_ida_ids=rota_ida_ids,
        paradas_intermediarias_idx=interm_idx,
        paradas_intermediarias_ids=interm_ids,
        terminais_intermediarios_ids=term_interm_ids,
        nos_atendidos_idx=nos_unicos,
        terminais_atendidos_idx=terminais_atend,
        ciclo_passos_idx=ciclo_passos_idx,
        sentido_passo_ciclo=sentido_ciclo,
        distancia_viagem_unica_km=dist_ida,
        distancia_ciclo_completo_km=dist_ciclo,
        tempo_volta_estimado_min=tempo_volta_est,
    )


def construir_malha_fixa(
    mapa: MapaJoaoPessoa,
    rede: RedeNeuralMLP,
    terminais_iniciais: Sequence[str],
    dna_frota: np.ndarray,
) -> List[LinhaFixa]:
    """Constrói sequencialmente as N linhas fixas (k=0..N-1), atualizando cobertura a cada linha."""
    num_onibus = len(terminais_iniciais)
    cobertura_anterior = np.zeros(mapa.num_nos, dtype=np.int64)
    linhas: List[LinhaFixa] = []

    for k in range(num_onibus):
        linha_k = construir_linha_fixa(
            mapa=mapa,
            rede=rede,
            indice_linha=k,
            terminal_inicio=terminais_iniciais[k],
            perfil_alcance=float(dna_frota[k, 0]),
            modo_circular_gene=float(dna_frota[k, 1]),
            cobertura_anterior=cobertura_anterior,
            num_onibus=num_onibus,
        )
        linhas.append(linha_k)
        for no_idx in linha_k.nos_atendidos_idx:
            cobertura_anterior[no_idx] += 1

    return linhas


if __name__ == "__main__":
    mapa_t = MapaJoaoPessoa()
    rng_t = np.random.default_rng(42)
    rede_t = RedeNeuralMLP(rng=rng_t)
    terms_t = [mapa_t.terminais[i % len(mapa_t.terminais)] for i in range(10)]
    dna_t = np.column_stack(
        [
            np.linspace(0.05, 0.95, 10),
            np.array([0.8, 0.2, 0.85, 0.15, 0.75, 0.25, 0.9, 0.1, 0.7, 0.3]),
        ]
    )
    malha = construir_malha_fixa(mapa_t, rede_t, terms_t, dna_t)
    print(f"=== Validação do Construtor de Malha Fixa v4.2 ({len(malha)} linhas, teto <= {config.MAX_TEMPO_VOLTA_MIN:.0f} min / {config.MAX_KM_VOLTA:.0f} km) ===")
    n_circ = 0
    for ln in malha:
        assert ln.eh_valida_fechada
        if ln.eh_circular:
            n_circ += 1
        hubs_txt = (
            f" | hubs={','.join(ln.terminais_intermediarios_ids)}"
            if ln.terminais_intermediarios_ids
            else ""
        )
        print(
            f"  B{ln.indice_linha + 1:02d} | {ln.tipo_operacao:<11s} | {ln.perfil_linha:<26s} | "
            f"{ln.qtd_intermediarias:2d}p | ciclo={ln.distancia_ciclo_completo_km:4.1f}km ({ln.tempo_volta_estimado_min:5.1f}m){hubs_txt} | "
            f"{' -> '.join(ln.rota_ida_ids)}"
        )
    assert n_circ == 5, f"Esperadas 5 circulares no teste, obtidas {n_circ}"
    print("Todas as 10 linhas v4.2 validadas sob teto simétrico de ciclo com 0 repetições!")
