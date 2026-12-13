"""Motor de simulação headless v4.2: teto simétrico de ciclo, OD inteiro, buffer 2 passos e tempo a bordo."""

from collections import Counter
from dataclasses import dataclass, field
import math
from typing import Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from src import config
from src.construtor_rotas import LinhaFixa, construir_malha_fixa
from src.mapa_jp import MapaJoaoPessoa
from src.rede_neural import RedeNeuralMLP


def classificar_porte_onibus(pico_a_bordo: int) -> str:
    """Sugere o porte da frota a partir do pico de ocupação da linha (ponte operacional)."""
    if pico_a_bordo <= 40:
        return "Micro (<=40)"
    if pico_a_bordo < config.CAPACIDADE_ONIBUS:
        return "Padron (41-80)"
    return "Padron Lotado - Avaliar Articulado ou +Frequência (=80)"


def _embarcar_inteiros_proporcional(
    fila_vec: np.ndarray,
    mask_validos: np.ndarray,
    vagas: int,
) -> Tuple[Optional[np.ndarray], int]:
    """Aloca até `vagas` passageiros inteiros (Hamilton / maiores restos) respeitando `mask_validos`."""
    if vagas <= 0:
        return None, 0

    cand = np.where(mask_validos, fila_vec, 0)
    total_cand = int(cand.sum())
    if total_cand <= 0:
        return None, 0

    if total_cand <= vagas:
        return cand, total_cand

    quotas = cand * (float(vagas) / float(total_cand))
    embarc = np.floor(quotas).astype(np.int64)
    faltam = vagas - int(embarc.sum())
    if faltam > 0:
        restos = quotas - embarc
        restos = np.where(embarc < cand, restos, -1.0)
        top_idx = np.argsort(-restos, kind="mergesort")[:faltam]
        embarc[top_idx] += 1

    return embarc, int(embarc.sum())


@dataclass
class EstadoOnibus:
    """Estado operacional estritamente inteiro de cada ônibus em sua linha fixa."""

    id_onibus: int
    linha: LinhaFixa
    terminal_inicial: str
    no_atual: str
    no_atual_idx: int
    sentido_atual: str = "INICIO"
    eh_circular: bool = False
    perfil_alcance: float = 0.5
    passageiros: int = 0
    distancia_percorrida: float = 0.0
    total_sobem: int = 0
    entregues_diretos: int = 0
    entregues_pos_integracao: int = 0
    desembarques_integracao: int = 0
    pico_a_bordo: int = 0
    tempo_paradas_seg: float = 0.0
    passos_executados: int = 0
    historico_rota: List[str] = field(default_factory=list)
    historico_idx: List[int] = field(default_factory=list)

    @property
    def entregues_onibus(self) -> int:
        return self.entregues_diretos + self.entregues_pos_integracao


class AmbienteJoaoPessoa:
    """Motor OD inteiro sobre linhas fixas em ciclo (MAX_PASSOS = 60, buffer de baldeação de 2 passos)."""

    def __init__(
        self,
        mapa: Optional[MapaJoaoPessoa] = None,
        num_onibus: int = config.NUM_ONIBUS,
        capacidade_onibus: int = config.CAPACIDADE_ONIBUS,
        max_passos: int = config.MAX_PASSOS,
    ) -> None:
        if num_onibus < 1:
            raise ValueError(f"num_onibus deve ser >= 1, recebido: {num_onibus}")
        if capacidade_onibus < 1:
            raise ValueError(f"capacidade_onibus deve ser >= 1, recebido: {capacidade_onibus}")
        if max_passos < 1:
            raise ValueError(f"max_passos deve ser >= 1, recebido: {max_passos}")

        self.mapa: MapaJoaoPessoa = mapa if mapa is not None else MapaJoaoPessoa()
        self.num_nos: int = self.mapa.num_nos
        self.num_onibus: int = int(num_onibus)
        self.capacidade_onibus: int = int(capacidade_onibus)
        self.max_passos: int = int(max_passos)

        # Fase inicial determinística [0, 1) por par OD para suavizar discretização inteira
        fases = np.zeros((self.num_nos, self.num_nos), dtype=np.float64)
        for o in range(self.num_nos):
            for d in range(self.num_nos):
                if o != d and self.mapa.matriz_geracao_od[o, d] > 0.0:
                    fases[o, d] = ((o * 37 + d * 17) % 32) / 32.0
        self._fase_inicial_od: np.ndarray = fases
        self._acumulador_od: np.ndarray = np.zeros((self.num_nos, self.num_nos), dtype=np.float64)
        self._paradas_arr: np.ndarray = np.array(self.mapa.paradas_idx, dtype=np.int64)

        self.linhas_fixas: List[LinhaFixa] = []
        self.onibus: List[EstadoOnibus] = []

        # Filas, buffer de transferência (2 passos) e ocupação estritamente inteiras (np.int64)
        self.fila_od: np.ndarray = np.zeros((self.num_nos, self.num_nos), dtype=np.int64)
        self.fila_integracao: np.ndarray = np.zeros(
            (self.num_nos, self.num_nos), dtype=np.int64
        )
        # s0 = desembarcou no passo s (elegível em s+2); s1 = desembarcou em s-1 (elegível em s+1)
        self.buffer_transf_s0: np.ndarray = np.zeros(
            (self.num_nos, self.num_nos), dtype=np.int64
        )
        self.buffer_transf_s1: np.ndarray = np.zeros(
            (self.num_nos, self.num_nos), dtype=np.int64
        )
        self.a_bordo_direto: np.ndarray = np.zeros(
            (self.num_onibus, self.num_nos), dtype=np.int64
        )
        self.a_bordo_integrado: np.ndarray = np.zeros(
            (self.num_onibus, self.num_nos), dtype=np.int64
        )
        self.fila_total_no: np.ndarray = np.zeros(self.num_nos, dtype=np.int64)

        # Máscaras de roteamento inteligente pré-computadas a partir das linhas fixas
        self.nos_linha_mask: np.ndarray = np.zeros(
            (self.num_onibus, self.num_nos), dtype=bool
        )
        self.existe_linha_direta: np.ndarray = np.zeros(
            (self.num_nos, self.num_nos), dtype=bool
        )
        self.terminal_conecta_destino: np.ndarray = np.zeros(
            (self.num_nos, self.num_onibus, self.num_nos), dtype=bool
        )
        self.od_indireto_util_mask: np.ndarray = np.zeros(
            (self.num_onibus, self.num_nos, self.num_nos), dtype=bool
        )
        # Máscaras direcionais (dir_mode=0: IDA/CIRCULAR, dir_mode=1: VOLTA) para embarque sem contra-fluxo
        self.od_direto_dir_mask: np.ndarray = np.zeros(
            (self.num_onibus, 2, self.num_nos, self.num_nos), dtype=bool
        )
        self.od_indireto_dir_mask: np.ndarray = np.zeros(
            (self.num_onibus, 2, self.num_nos, self.num_nos), dtype=bool
        )

        self.tempo_sem_visita_np: np.ndarray = np.zeros(self.num_nos, dtype=np.float64)
        self.max_espera_por_no_np: np.ndarray = np.zeros(self.num_nos, dtype=np.float64)
        self.visitas_por_no_np: np.ndarray = np.zeros(self.num_nos, dtype=np.int64)

        self.passo_atual: int = 0
        self.total_gerado: int = 0
        self.entregues_diretos: int = 0
        self.entregues_pos_integracao: int = 0
        self.integracoes_realizadas: int = 0
        self.embarcados: int = 0
        self.passageiros_passos_a_bordo: int = 0
        self.distancia_total: float = 0.0
        self.penalidade_fila_espera: float = 0.0
        self.penalidade_espera_quadratica: float = 0.0
        self.max_espera: float = 0.0

    @property
    def concluido(self) -> bool:
        return self.passo_atual >= self.max_passos

    @property
    def entregues(self) -> int:
        return self.entregues_diretos + self.entregues_pos_integracao

    @property
    def integracoes_uteis(self) -> int:
        return self.integracoes_realizadas

    @property
    def passageiros_passo_a_bordo(self) -> int:
        return self.passageiros_passos_a_bordo

    @property
    def tempo_medio_viagem_passos(self) -> float:
        return float(self.passageiros_passos_a_bordo) / float(max(1, self.entregues))

    @property
    def fila(self) -> Dict[str, int]:
        return {
            self.mapa.idx_para_no[i]: int(self.fila_total_no[i])
            for i in range(self.num_nos)
        }

    @property
    def tempo_sem_visita(self) -> Dict[str, float]:
        return {
            self.mapa.idx_para_no[i]: float(self.tempo_sem_visita_np[i])
            for i in range(self.num_nos)
        }

    @property
    def visitas_por_no(self) -> Dict[str, int]:
        return {
            self.mapa.idx_para_no[i]: int(self.visitas_por_no_np[i])
            for i in range(self.num_nos)
        }

    def _precomputar_roteamento_malha(self, linhas: Sequence[LinhaFixa]) -> None:
        """Pré-computa conectividade direta, direcional (Ida vs Volta) e de 1 baldeação nos 5 terminais."""
        self.nos_linha_mask.fill(False)
        self.existe_linha_direta.fill(False)
        self.terminal_conecta_destino.fill(False)
        self.od_indireto_util_mask.fill(False)
        self.od_direto_dir_mask.fill(False)
        self.od_indireto_dir_mask.fill(False)

        linhas_no_terminal: Dict[int, List[int]] = {
            t_idx: [] for t_idx in self.mapa.terminais_idx
        }

        for k, linha in enumerate(linhas):
            for no_idx in linha.nos_atendidos_idx:
                self.nos_linha_mask[k, no_idx] = True
            for t_idx in linha.terminais_atendidos_idx:
                linhas_no_terminal[t_idx].append(k)

        # Pares (o, d) cobertos por pelo menos 1 linha direta: passageiro espera linha direta em vez de baldear
        nos_int = self.nos_linha_mask.astype(np.int64)
        self.existe_linha_direta[:] = (nos_int.T @ nos_int) > 0

        for t_idx, lista_linhas in linhas_no_terminal.items():
            if len(lista_linhas) < 2:
                continue
            for k in lista_linhas:
                alcan_outros = np.zeros(self.num_nos, dtype=bool)
                for m in lista_linhas:
                    if m != k:
                        alcan_outros |= self.nos_linha_mask[m]
                mascara = alcan_outros & (~self.nos_linha_mask[k])
                mascara[t_idx] = False
                self.terminal_conecta_destino[t_idx, k] = mascara

        for k, linha in enumerate(linhas):
            terms_k = linha.terminais_atendidos_idx
            for v in range(self.num_nos):
                uniao = np.zeros(self.num_nos, dtype=bool)
                for t_idx in terms_k:
                    if t_idx != v:
                        uniao |= self.terminal_conecta_destino[t_idx, k]
                uniao &= ~self.existe_linha_direta[v]
                uniao[v] = False
                self.od_indireto_util_mask[k, v] = uniao

            if linha.eh_circular:
                for v in linha.nos_atendidos_idx:
                    m_dir = self.nos_linha_mask[k].copy()
                    m_dir[v] = False
                    self.od_direto_dir_mask[k, 0, v] = m_dir
                    self.od_indireto_dir_mask[k, 0, v] = self.od_indireto_util_mask[k, v]
            else:
                rota = linha.rota_ida_idx
                m_len = len(rota) - 1
                t_ini = rota[0]
                t_fim = rota[m_len]
                # dir_mode=0 (rumo a t_fim): em r_i (0 <= i < M), destinos à frente {r_{i+1}..r_M} + baldeação em t_fim
                for i in range(m_len):
                    v = rota[i]
                    for j in range(i + 1, m_len + 1):
                        self.od_direto_dir_mask[k, 0, v, rota[j]] = True
                    m_ind = self.terminal_conecta_destino[t_fim, k] & (
                        ~self.existe_linha_direta[v]
                    )
                    m_ind[v] = False
                    self.od_indireto_dir_mask[k, 0, v] = m_ind
                # dir_mode=1 (rumo a t_ini): em r_i (0 < i <= M), destinos à frente {r_0..r_{i-1}} + baldeação em t_ini
                for i in range(1, m_len + 1):
                    v = rota[i]
                    for j in range(0, i):
                        self.od_direto_dir_mask[k, 1, v, rota[j]] = True
                    m_ind = self.terminal_conecta_destino[t_ini, k] & (
                        ~self.existe_linha_direta[v]
                    )
                    m_ind[v] = False
                    self.od_indireto_dir_mask[k, 1, v] = m_ind

    def reset(self, linhas_fixas: Sequence[LinhaFixa]) -> Dict[str, object]:
        """Reinicia o motor OD inteiro posicionando cada ônibus no início da sua linha fixa."""
        if len(linhas_fixas) != self.num_onibus:
            raise ValueError(
                f"Esperadas {self.num_onibus} linhas fixas, recebidas {len(linhas_fixas)}."
            )

        self.linhas_fixas = list(linhas_fixas)
        self._precomputar_roteamento_malha(self.linhas_fixas)

        self.onibus = []
        for k, linha in enumerate(self.linhas_fixas):
            t_idx = linha.terminal_inicio_idx
            self.onibus.append(
                EstadoOnibus(
                    id_onibus=k,
                    linha=linha,
                    terminal_inicial=linha.terminal_inicio,
                    no_atual=linha.terminal_inicio,
                    no_atual_idx=t_idx,
                    sentido_atual="CIRCULAR" if linha.eh_circular else "IDA",
                    eh_circular=linha.eh_circular,
                    perfil_alcance=linha.perfil_alcance,
                    historico_rota=[linha.terminal_inicio],
                    historico_idx=[t_idx],
                )
            )

        self._acumulador_od[:] = self._fase_inicial_od
        self.fila_od.fill(0)
        self.fila_integracao.fill(0)
        self.buffer_transf_s0.fill(0)
        self.buffer_transf_s1.fill(0)
        self.a_bordo_direto.fill(0)
        self.a_bordo_integrado.fill(0)
        self.fila_total_no.fill(0)
        self.tempo_sem_visita_np.fill(0.0)
        self.max_espera_por_no_np.fill(0.0)
        self.visitas_por_no_np.fill(0)

        self.passo_atual = 0
        self.total_gerado = 0
        self.entregues_diretos = 0
        self.entregues_pos_integracao = 0
        self.integracoes_realizadas = 0
        self.embarcados = 0
        self.passageiros_passos_a_bordo = 0
        self.distancia_total = 0.0
        self.penalidade_fila_espera = 0.0
        self.penalidade_espera_quadratica = 0.0
        self.max_espera = 0.0

        return self.obter_metricas()

    def maior_espera_atual(self) -> float:
        return float(self.tempo_sem_visita_np[self._paradas_arr].max())

    def executar_passo_ciclo(self) -> bool:
        """Avança 1 passo em ciclo para todos os N ônibus com passageiros inteiros e buffer de 2 passos."""
        if self.concluido:
            raise RuntimeError("A simulação já foi concluída; chame reset() primeiro.")

        # 0. Libera buffer de transferência (quem desembarcou no passo s-2 torna-se elegível agora)
        self.fila_integracao += self.buffer_transf_s1
        self.buffer_transf_s1[:] = self.buffer_transf_s0
        self.buffer_transf_s0.fill(0)

        # 1. Geração determinística de passageiros inteiros OD + incremento de espera
        self._acumulador_od += self.mapa.matriz_geracao_od
        novos = np.floor(self._acumulador_od).astype(np.int64)
        self._acumulador_od -= novos
        self.fila_od += novos
        novos_por_no = novos.sum(axis=1)
        self.fila_total_no += novos_por_no
        self.total_gerado += int(novos_por_no.sum())
        self.tempo_sem_visita_np[self._paradas_arr] += 1.0

        mapa = self.mapa
        eh_term = mapa.eh_terminal_idx
        custo_mat = mapa.custo_aresta_np
        i_to_no = mapa.idx_para_no
        s = self.passo_atual

        fila_od = self.fila_od
        fila_int = self.fila_integracao
        buf_s0 = self.buffer_transf_s0
        ab_dir = self.a_bordo_direto
        ab_int = self.a_bordo_integrado
        fila_tot = self.fila_total_no
        tsv_np = self.tempo_sem_visita_np
        vis_np = self.visitas_por_no_np
        term_conecta = self.terminal_conecta_destino
        od_dir_dir = self.od_direto_dir_mask
        od_ind_dir = self.od_indireto_dir_mask
        cap = self.capacidade_onibus

        t_base = config.TEMPO_BASE_PARADA_SEG
        t_emb = config.TEMPO_POR_EMBARQUE_SEG
        t_des = config.TEMPO_POR_DESEMBARQUE_SEG

        for k, bus in enumerate(self.onibus):
            linha = bus.linha
            ciclo = linha.ciclo_passos_idx
            pos_c = s % len(ciclo)
            atu_idx = bus.no_atual_idx
            dest_idx = ciclo[pos_c]

            custo_km = float(custo_mat[atu_idx, dest_idx])
            bus.no_atual_idx = dest_idx
            bus.no_atual = i_to_no[dest_idx]
            bus.sentido_atual = linha.sentido_passo_ciclo[pos_c]
            bus.distancia_percorrida += custo_km
            bus.passos_executados += 1
            self.distancia_total += custo_km
            bus.historico_rota.append(bus.no_atual)
            bus.historico_idx.append(dest_idx)

            # A) Desembarque Direto / Pós-Integração em QUALQUER nó v
            d_dir = int(ab_dir[k, dest_idx])
            d_int = int(ab_int[k, dest_idx])
            if d_dir > 0:
                ab_dir[k, dest_idx] = 0
                self.entregues_diretos += d_dir
                bus.entregues_diretos += d_dir
            if d_int > 0:
                ab_int[k, dest_idx] = 0
                self.entregues_pos_integracao += d_int
                bus.entregues_pos_integracao += d_int
            descem_direto = d_dir + d_int

            # B) Integração (apenas nos 5 Terminais -> entra no buffer de transferência de 2 passos)
            descem_integ = 0
            recem_deixados: Optional[np.ndarray] = None
            if eh_term[dest_idx]:
                vec_dir = ab_dir[k]
                if int(vec_dir.sum()) > 0:
                    m_int = term_conecta[dest_idx, k]
                    if m_int.any():
                        deix = np.where(m_int, vec_dir, 0)
                        qtd_i = int(deix.sum())
                        if qtd_i > 0:
                            ab_dir[k, m_int] = 0
                            recem_deixados = deix
                            descem_integ = qtd_i
                            self.integracoes_realizadas += qtd_i
                            bus.desembarques_integracao += qtd_i

            # C) Embarque direcional inteligente (evita embarque contra-fluxo em linhas Ida e Volta)
            lot_pre = int(ab_dir[k].sum() + ab_int[k].sum())
            vagas = cap - lot_pre
            sobem = 0
            if linha.eh_circular:
                dir_mode = 0
            else:
                n_ida = len(linha.rota_ida_idx) - 1
                dir_mode = 0 if (pos_c < n_ida - 1 or pos_c == 2 * n_ida - 1) else 1

            mask_direto_k = od_dir_dir[k, dir_mode, dest_idx]
            mask_indireto_k = od_ind_dir[k, dir_mode, dest_idx]

            if vagas > 0:
                emb_int, s_int = _embarcar_inteiros_proporcional(
                    fila_int[dest_idx], mask_direto_k, vagas
                )
                if emb_int is not None and s_int > 0:
                    fila_int[dest_idx] -= emb_int
                    ab_int[k] += emb_int
                    sobem += s_int
                    vagas -= s_int

            if vagas > 0:
                emb_od_dir, s_od_dir = _embarcar_inteiros_proporcional(
                    fila_od[dest_idx], mask_direto_k, vagas
                )
                if emb_od_dir is not None and s_od_dir > 0:
                    fila_od[dest_idx] -= emb_od_dir
                    ab_dir[k] += emb_od_dir
                    sobem += s_od_dir
                    vagas -= s_od_dir

            if vagas > 0:
                emb_od_ind, s_od_ind = _embarcar_inteiros_proporcional(
                    fila_od[dest_idx], mask_indireto_k, vagas
                )
                if emb_od_ind is not None and s_od_ind > 0:
                    fila_od[dest_idx] -= emb_od_ind
                    ab_dir[k] += emb_od_ind
                    sobem += s_od_ind

            if sobem > 0:
                fila_tot[dest_idx] -= sobem

            # Deposita recém-integrados no buffer de 2 passos (elegíveis somente em s + 2)
            if recem_deixados is not None and descem_integ > 0:
                buf_s0[dest_idx] += recem_deixados
                fila_tot[dest_idx] += descem_integ

            descem_total = descem_direto + descem_integ
            lot_apos = int(ab_dir[k].sum() + ab_int[k].sum())
            bus.passageiros = lot_apos
            bus.total_sobem += sobem
            self.embarcados += sobem
            if lot_apos > bus.pico_a_bordo:
                bus.pico_a_bordo = lot_apos

            # Tempo operacional NUBUS nas paradas (10 + 2*sobem + 1*descem)
            bus.tempo_paradas_seg += t_base + t_emb * sobem + t_des * descem_total

            # Atualização de visitas e tempo sem visita
            vis_np[dest_idx] += 1
            if not eh_term[dest_idx]:
                fila_rest = int(fila_tot[dest_idx])
                if fila_rest <= 0:
                    tsv_np[dest_idx] = 0.0
                elif sobem > 0:
                    tsv_np[dest_idx] *= float(fila_rest) / float(fila_rest + sobem)

        # In-Vehicle Time: soma de todos os passageiros viajando a bordo neste passo
        total_a_bordo_no_passo = int(ab_dir.sum() + ab_int.sum())
        self.passageiros_passos_a_bordo += total_a_bordo_no_passo

        # Métricas de espera acumuladas ao final do passo
        p_arr = self._paradas_arr
        t_p = tsv_np[p_arr]
        f_p = fila_tot[p_arr].astype(np.float64)
        quad_p = t_p * t_p
        quad_p = np.where(
            t_p > config.LIMITE_SLA_ESPERA, quad_p * config.FATOR_SLA_ESPERA, quad_p
        )

        self.penalidade_fila_espera += float(np.dot(f_p, t_p))
        self.penalidade_espera_quadratica += float(quad_p.sum())
        np.maximum(
            self.max_espera_por_no_np[p_arr], t_p, out=self.max_espera_por_no_np[p_arr]
        )
        espera_atual = float(t_p.max())
        if espera_atual > self.max_espera:
            self.max_espera = espera_atual

        self.passo_atual += 1
        return self.concluido

    def simular_episodio_completo(self) -> None:
        while not self.concluido:
            self.executar_passo_ciclo()

    def calcular_similaridade_rotas(
        self,
    ) -> Tuple[float, float, List[Set[str]], List[Set[str]], float]:
        """Calcula Jaccard médio entre paradas intermediárias (sem terminais) e excesso anti-clone."""
        conjuntos: List[Set[str]] = [
            set(linha.paradas_intermediarias_ids) for linha in self.linhas_fixas
        ]

        if self.num_onibus <= 1:
            exclusivas = [set(conjuntos[0])] if conjuntos else []
            return 0.0, 1.0, conjuntos, exclusivas, 0.0

        soma_jaccard = 0.0
        excesso_clones = 0.0
        total_pares = 0
        lim_clone = config.LIMIAR_CLONE_JACCARD_PAR

        for i in range(self.num_onibus):
            r_i = conjuntos[i]
            for j in range(i + 1, self.num_onibus):
                r_j = conjuntos[j]
                if not r_i and not r_j:
                    jaccard = 1.0
                else:
                    jaccard = len(r_i & r_j) / max(1, len(r_i | r_j))
                soma_jaccard += jaccard
                if jaccard > lim_clone:
                    excesso_clones += jaccard - lim_clone
                total_pares += 1

        sobreposicao_media = soma_jaccard / max(1, total_pares)
        diversidade_rotas = 1.0 - sobreposicao_media

        exclusivas: List[Set[str]] = []
        for i in range(self.num_onibus):
            outros: Set[str] = set()
            for j in range(self.num_onibus):
                if j != i:
                    outros.update(conjuntos[j])
            exclusivas.append(conjuntos[i] - outros)

        return sobreposicao_media, diversidade_rotas, conjuntos, exclusivas, excesso_clones

    def calcular_tempos_volta(self) -> Tuple[List[float], List[float], List[int]]:
        """Retorna `(tempo_volta_min, tempo_viagem_unica_min, voltas_completas)` por ônibus."""
        tempos_volta: List[float] = []
        tempos_ida: List[float] = []
        voltas_comp: List[int] = []

        for bus in self.onibus:
            linha = bus.linha
            passos_ciclo = len(linha.ciclo_passos_idx)
            passos_ida = len(linha.rota_ida_idx) - 1
            voltas_comp.append(bus.passos_executados // max(1, passos_ciclo))

            if bus.passos_executados > 0:
                t_desloc_min = (bus.distancia_percorrida / config.VELOCIDADE_MEDIA_KMH) * 60.0
                t_parada_min = bus.tempo_paradas_seg / 60.0
                t_tot_min = t_desloc_min + t_parada_min
                ciclos_eq = bus.passos_executados / float(max(1, passos_ciclo))
                viagens_eq = bus.passos_executados / float(max(1, passos_ida))
                tempos_volta.append(t_tot_min / ciclos_eq)
                tempos_ida.append(t_tot_min / viagens_eq)
            else:
                t_desl_c = (linha.distancia_ciclo_completo_km / config.VELOCIDADE_MEDIA_KMH) * 60.0
                t_par_c = (passos_ciclo * config.TEMPO_BASE_PARADA_SEG) / 60.0
                t_desl_i = (linha.distancia_viagem_unica_km / config.VELOCIDADE_MEDIA_KMH) * 60.0
                t_par_i = (passos_ida * config.TEMPO_BASE_PARADA_SEG) / 60.0
                tempos_volta.append(t_desl_c + t_par_c)
                tempos_ida.append(t_desl_i + t_par_i)

        return tempos_volta, tempos_ida, voltas_comp

    def decompor_fitness(self) -> Dict[str, float]:
        """Calcula fitness desenviesado v4.2 (Deadzone Jaccard <= 0.25, anti-clone > 0.65, In-Vehicle Time)."""
        paradas_idx = self.mapa.paradas_idx
        total_paradas = len(paradas_idx)
        visitadas_qtd = sum(1 for p in paradas_idx if self.visitas_por_no_np[p] > 0)
        nao_visitadas_qtd = total_paradas - visitadas_qtd
        cobertura_frac = visitadas_qtd / max(1, total_paradas)

        retidos_a_bordo = int(self.a_bordo_direto.sum() + self.a_bordo_integrado.sum())
        abandonados_integracao = int(
            self.fila_integracao.sum()
            + self.buffer_transf_s0.sum()
            + self.buffer_transf_s1.sum()
        )
        demanda_restante = int(self.fila_od.sum()) + abandonados_integracao

        sobreposicao_media, _, _, conj_excl, excesso_clones = (
            self.calcular_similaridade_rotas()
        )
        total_exclusivas = sum(len(e) for e in conj_excl)

        # Equilíbrio de terminais iniciais (evita concentrar frota enquanto outros terminais ficam vazios)
        custo_deseq_term = 0.0
        if self.num_onibus > 1:
            cont_ini = Counter(linha.terminal_inicio for linha in self.linhas_fixas)
            n_terms = len(self.mapa.terminais)
            vazios = sum(1 for t in self.mapa.terminais if cont_ini[t] == 0)
            vazios_evitaveis = max(0, vazios - max(0, n_terms - self.num_onibus))
            quota_max = int(math.ceil(self.num_onibus / float(n_terms))) + 1
            excesso = sum(max(0, cont_ini[t] - quota_max) for t in self.mapa.terminais)
            custo_deseq_term = config.PENALIDADE_TERMINAL_DESEQUILIBRIO * float(
                vazios_evitaveis + excesso
            )

        bonus_entregas_diretas = config.W_ENTREGA_DIRETA * float(self.entregues_diretos)
        bonus_entregas_integradas = config.W_ENTREGA_POS_INTEGRACAO * float(
            self.entregues_pos_integracao
        )
        bonus_cobertura = config.W_COBERTURA_PCT * cobertura_frac
        if nao_visitadas_qtd == 0:
            bonus_cobertura += config.BONUS_COBERTURA_TOTAL

        limite_sla = config.LIMITE_SLA_ESPERA
        pen_picos_no = sum(
            (max(0.0, float(self.max_espera_por_no_np[p]) - limite_sla) ** 2)
            for p in paradas_idx
        )
        pen_pico_global = config.W_MAX_ESPERA_GLOBAL * max(
            0.0, self.max_espera - limite_sla
        )
        custo_espera_fila = config.W_ESPERA_FILA * self.penalidade_fila_espera
        custo_espera_quadratica = (
            config.W_ESPERA_QUADRATICA * self.penalidade_espera_quadratica
            + config.W_SLA_PICO_NO * pen_picos_no
            + pen_pico_global
        )
        custo_nao_visitados = config.PENALIDADE_NO_NAO_VISITADO * float(nao_visitadas_qtd)

        # Zona livre (Deadzone) no Jaccard: só penaliza excesso acima de 0.28 + trava anti-clone por par > 0.65
        excesso_jaccard = (
            max(0.0, sobreposicao_media - config.LIMIAR_DEADZONE_JACCARD)
            if self.num_onibus > 1
            else 0.0
        )
        custo_similaridade_jaccard = config.W_EXCESSO_JACCARD * excesso_jaccard
        custo_anti_clone = (
            config.W_ANTI_CLONE_PAR * excesso_clones if self.num_onibus > 1 else 0.0
        )

        custo_demanda_restante = config.W_DEMANDA_RESTANTE * float(demanda_restante)
        custo_abandono_integracao = config.W_ABANDONO_INTEGRACAO * float(
            abandonados_integracao
        )
        custo_retidos_a_bordo = config.PENALIDADE_RETIDOS_A_BORDO * float(retidos_a_bordo)
        custo_tempo_viagem = config.W_TEMPO_A_BORDO * float(
            self.passageiros_passos_a_bordo
        )
        custo_distancia = config.W_DISTANCIA * self.distancia_total

        fitness = (
            bonus_entregas_diretas
            + bonus_entregas_integradas
            + bonus_cobertura
            - custo_espera_fila
            - custo_espera_quadratica
            - custo_nao_visitados
            - custo_similaridade_jaccard
            - custo_anti_clone
            - custo_demanda_restante
            - custo_abandono_integracao
            - custo_retidos_a_bordo
            - custo_tempo_viagem
            - custo_distancia
            - custo_deseq_term
        )

        return {
            "bonus_entregas_diretas": bonus_entregas_diretas,
            "bonus_entregas_integradas": bonus_entregas_integradas,
            "bonus_cobertura": bonus_cobertura,
            "bonus_diversidade": 0.0,
            "bonus_exclusivas": 0.0,
            "custo_espera_fila": custo_espera_fila,
            "custo_espera_quadratica": custo_espera_quadratica,
            "custo_nao_visitados": custo_nao_visitados,
            "custo_similaridade_jaccard": custo_similaridade_jaccard,
            "custo_anti_clone": custo_anti_clone,
            "custo_demanda_restante": custo_demanda_restante,
            "custo_abandono_integracao": custo_abandono_integracao,
            "custo_retidos_a_bordo": custo_retidos_a_bordo,
            "custo_tempo_viagem": custo_tempo_viagem,
            "custo_distancia": custo_distancia,
            "custo_desequilibrio_terminais": custo_deseq_term,
            "retidos_a_bordo": float(retidos_a_bordo),
            "abandonados_integracao": float(abandonados_integracao),
            "demanda_restante": float(demanda_restante),
            "passageiros_passos_a_bordo": float(self.passageiros_passos_a_bordo),
            "passageiros_passo_a_bordo": float(self.passageiros_passos_a_bordo),
            "total_exclusivas": float(total_exclusivas),
            "excesso_clones_pares": float(excesso_clones),
            "fitness": fitness,
        }

    def calcular_fitness(self) -> float:
        return self.decompor_fitness()["fitness"]

    def obter_metricas(self) -> Dict[str, object]:
        """Retorna métricas consolidadas (contagens estritamente inteiras + KPIs v4.2)."""
        paradas_idx = self.mapa.paradas_idx
        i_to_no = self.mapa.idx_para_no
        total_paradas = len(paradas_idx)
        nos_nao_visitados = [
            i_to_no[p] for p in paradas_idx if self.visitas_por_no_np[p] == 0
        ]
        paradas_visitadas_qtd = total_paradas - len(nos_nao_visitados)
        cobertura_pct = (paradas_visitadas_qtd / max(1, total_paradas)) * 100.0

        sobreposicao_media, diversidade_rotas, conj_rotas, conj_exclusivas, excesso_clones = (
            self.calcular_similaridade_rotas()
        )
        tempos_volta, tempos_ida, voltas_comp = self.calcular_tempos_volta()
        termos = self.decompor_fitness()

        linhas_validas = sum(1 for ln in self.linhas_fixas if ln.eh_valida_fechada)
        qtd_circ = sum(1 for ln in self.linhas_fixas if ln.eh_circular)
        retidos_por_bus = [
            int(self.a_bordo_direto[k].sum() + self.a_bordo_integrado[k].sum())
            for k in range(self.num_onibus)
        ]
        total_ent = int(self.entregues)
        pct_diretas = (
            (float(self.entregues_diretos) / float(total_ent)) * 100.0
            if total_ent > 0
            else 0.0
        )

        return {
            "passo_atual": self.passo_atual,
            "total_gerado": int(self.total_gerado),
            "entregues": total_ent,
            "entregues_diretos": int(self.entregues_diretos),
            "entregues_pos_integracao": int(self.entregues_pos_integracao),
            "pct_entregas_diretas": pct_diretas,
            "integracoes_realizadas": int(self.integracoes_realizadas),
            "integracoes_uteis": int(self.integracoes_realizadas),
            "abandonados_integracao": int(termos["abandonados_integracao"]),
            "embarcados": int(self.embarcados),
            "retidos_a_bordo": int(termos["retidos_a_bordo"]),
            "demanda_restante": int(termos["demanda_restante"]),
            "em_fila_total": int(termos["demanda_restante"]),
            "distancia_total": self.distancia_total,
            "penalidade_fila_espera": self.penalidade_fila_espera,
            "penalidade_espera_quadratica": self.penalidade_espera_quadratica,
            "max_espera": self.max_espera,
            "espera_atual": self.maior_espera_atual(),
            "cobertura_pct": cobertura_pct,
            "paradas_visitadas_qtd": paradas_visitadas_qtd,
            "total_paradas": total_paradas,
            "nos_nao_visitados": nos_nao_visitados,
            "qtd_nos_nao_visitados": len(nos_nao_visitados),
            "sobreposicao_media": sobreposicao_media,
            "diversidade_rotas": diversidade_rotas,
            "excesso_clones_pares": float(excesso_clones),
            "total_paradas_exclusivas": int(termos["total_exclusivas"]),
            "qtd_linhas_circulares": int(qtd_circ),
            "qtd_linhas_ida_volta": int(self.num_onibus - qtd_circ),
            "paradas_por_onibus": [sorted(r) for r in conj_rotas],
            "paradas_exclusivas_por_onibus": [sorted(e) for e in conj_exclusivas],
            "terminais_intermediarios_por_onibus": [
                list(ln.terminais_intermediarios_ids) for ln in self.linhas_fixas
            ],
            "tipos_operacao_onibus": [ln.tipo_operacao for ln in self.linhas_fixas],
            "perfis_onibus": [ln.perfil_linha for ln in self.linhas_fixas],
            "itinerarios_fixos_ids": [list(ln.rota_ida_ids) for ln in self.linhas_fixas],
            "entregues_diretos_por_onibus": [int(b.entregues_diretos) for b in self.onibus],
            "entregues_integrados_por_onibus": [
                int(b.entregues_pos_integracao) for b in self.onibus
            ],
            "integracoes_por_onibus": [int(b.desembarques_integracao) for b in self.onibus],
            "sobem_por_onibus": [int(b.total_sobem) for b in self.onibus],
            "retidos_por_onibus": retidos_por_bus,
            "pico_a_bordo_por_onibus": [int(b.pico_a_bordo) for b in self.onibus],
            "portes_sugeridos_por_onibus": [
                classificar_porte_onibus(int(b.pico_a_bordo)) for b in self.onibus
            ],
            "distancia_por_onibus": [b.distancia_percorrida for b in self.onibus],
            "tempo_paradas_seg_por_onibus": [b.tempo_paradas_seg for b in self.onibus],
            "tempo_volta_min_por_onibus": tempos_volta,
            "volta_max_min": max(tempos_volta) if tempos_volta else 0.0,
            "tempo_viagem_unica_min_por_onibus": tempos_ida,
            "voltas_completas_por_onibus": voltas_comp,
            "passos_executados_por_onibus": [int(b.passos_executados) for b in self.onibus],
            "linhas_validas_fechadas": linhas_validas,
            "todas_linhas_validas": linhas_validas == self.num_onibus,
            "onibus_no_terminal": linhas_validas,
            "todos_no_terminal": linhas_validas == self.num_onibus,
            "terminais_iniciais": [ln.terminal_inicio for ln in self.linhas_fixas],
            "terminais_finais": [ln.terminal_fim for ln in self.linhas_fixas],
            "posicoes_finais": [b.no_atual for b in self.onibus],
            "passageiros_a_bordo": [int(b.passageiros) for b in self.onibus],
            "historico_rotas": [list(b.historico_rota) for b in self.onibus],
            "fitness": termos["fitness"],
            "bonus_entregas_diretas": termos["bonus_entregas_diretas"],
            "bonus_entregas_integradas": termos["bonus_entregas_integradas"],
            "bonus_cobertura": termos["bonus_cobertura"],
            "bonus_diversidade": termos["bonus_diversidade"],
            "bonus_exclusivas": termos["bonus_exclusivas"],
            "custo_espera_fila": termos["custo_espera_fila"],
            "custo_espera_quadratica": termos["custo_espera_quadratica"],
            "custo_nao_visitados": termos["custo_nao_visitados"],
            "custo_similaridade_jaccard": termos["custo_similaridade_jaccard"],
            "custo_anti_clone": termos["custo_anti_clone"],
            "custo_demanda_restante": termos["custo_demanda_restante"],
            "custo_abandono_integracao": termos["custo_abandono_integracao"],
            "custo_retidos_a_bordo": termos["custo_retidos_a_bordo"],
            "custo_tempo_viagem": termos["custo_tempo_viagem"],
            "passageiros_passos_a_bordo": int(self.passageiros_passos_a_bordo),
            "passageiros_passo_a_bordo": int(self.passageiros_passos_a_bordo),
            "tempo_medio_viagem_passos": self.tempo_medio_viagem_passos,
            "custo_distancia": termos["custo_distancia"],
            "custo_desequilibrio_terminais": termos["custo_desequilibrio_terminais"],
        }


def _rodar_teste_smoke_v42(num_onibus: int, seed: int = 42) -> Dict[str, object]:
    from src.individuo import inicializar_dna_frota

    rng = np.random.default_rng(seed)
    mapa = MapaJoaoPessoa()
    rede = RedeNeuralMLP(rng=rng)
    terminais, dna = inicializar_dna_frota(num_onibus, rng, mapa=mapa)
    linhas = construir_malha_fixa(mapa, rede, terminais, dna)

    # Invariantes estruturais das linhas fixas (Circulares + Ida e Volta + Teto Simétrico)
    for ln in linhas:
        assert ln.eh_valida_fechada, f"Linha inválida: {ln}"
        assert ln.distancia_ciclo_completo_km <= config.MAX_KM_VOLTA + 1e-6
        assert ln.tempo_volta_estimado_min <= config.MAX_TEMPO_VOLTA_MIN + 1e-6
        miolo = ln.rota_ida_idx[1:-1]
        assert len(miolo) == len(set(miolo)), f"Repetição no miolo: {ln.rota_ida_ids}"
        if ln.eh_circular:
            assert ln.terminal_fim == ln.terminal_inicio
            assert ln.qtd_intermediarias >= config.MIN_PARADAS_CIRCULAR
        else:
            assert ln.terminal_fim != ln.terminal_inicio
            assert ln.qtd_intermediarias >= config.MIN_PARADAS_IDA_VOLTA
            assert len(ln.terminais_intermediarios_ids) == 0

    env = AmbienteJoaoPessoa(mapa=mapa, num_onibus=num_onibus)
    env.reset(linhas_fixas=linhas)

    # Verifica funcionamento do buffer de transferência de 2 passos (s0 -> s1 -> fila_integracao)
    houve_buffer_ativo = False
    while not env.concluido:
        buf_s1_antes = env.buffer_transf_s1.copy()
        buf_s0_antes = env.buffer_transf_s0.copy()
        env.executar_passo_ciclo()

        assert np.array_equal(env.buffer_transf_s1, buf_s0_antes), (
            "Falha no deslocamento do buffer de transferência s0 -> s1!"
        )
        if int(buf_s1_antes.sum()) > 0 or int(env.buffer_transf_s0.sum()) > 0:
            houve_buffer_ativo = True

        assert env.fila_od.dtype == np.int64 and int(env.fila_od.min()) >= 0
        assert env.fila_integracao.dtype == np.int64 and int(env.fila_integracao.min()) >= 0
        assert env.buffer_transf_s0.dtype == np.int64 and int(env.buffer_transf_s0.min()) >= 0
        assert env.buffer_transf_s1.dtype == np.int64 and int(env.buffer_transf_s1.min()) >= 0
        assert env.a_bordo_direto.dtype == np.int64 and int(env.a_bordo_direto.min()) >= 0
        assert env.a_bordo_integrado.dtype == np.int64 and int(env.a_bordo_integrado.min()) >= 0

        soma_filas = (
            env.fila_od
            + env.fila_integracao
            + env.buffer_transf_s0
            + env.buffer_transf_s1
        ).sum(axis=1)
        assert np.array_equal(env.fila_total_no, soma_filas), (
            "Inconsistência em fila_total_no vs filas + buffers!"
        )

        for k in range(num_onibus):
            lot = int(env.a_bordo_direto[k].sum() + env.a_bordo_integrado[k].sum())
            assert 0 <= lot <= env.capacidade_onibus, f"Lotação inválida no B{k+1}: {lot}"
            assert env.onibus[k].passageiros == lot

    m = env.obter_metricas()
    if int(m["integracoes_realizadas"]) > 0:
        assert houve_buffer_ativo, "Esperava ativação do buffer de 2 passos ao haver integrações."

    assert int(m["passageiros_passos_a_bordo"]) > 0
    assert float(m["tempo_medio_viagem_passos"]) > 0.0
    assert float(m["volta_max_min"]) <= 125.0, (
        f"Volta simulada excedeu 125 min: {m['volta_max_min']:.1f} min"
    )

    # Conservação exata de massa inteira (erro == 0!)
    massa_atual = int(m["demanda_restante"]) + int(m["retidos_a_bordo"]) + int(m["entregues"])
    assert massa_atual == int(m["total_gerado"]), (
        f"Erro de conservação inteira OD: {massa_atual} != {m['total_gerado']}"
    )
    for k, passos_k in enumerate(m["passos_executados_por_onibus"]):
        assert passos_k == config.MAX_PASSOS, (
            f"Ônibus B{k+1} executou {passos_k} passos != {config.MAX_PASSOS}"
        )
        assert len(env.onibus[k].historico_rota) - 1 == config.MAX_PASSOS

    return m


if __name__ == "__main__":
    print("=== Smoke Test v4.2: Teto Simétrico (<=115m) + Tempo a Bordo + OD Inteiro + Buffer 2p ===")
    for frota in (5, 7, 8, 10):
        m = _rodar_teste_smoke_v42(num_onibus=frota, seed=42)
        print(f"\n--- Frota = {frota} ônibus (MLP inicial, exatamente {config.MAX_PASSOS} passos) ---")
        print(
            f"Composição           : {m['qtd_linhas_circulares']} Circulares | "
            f"{m['qtd_linhas_ida_volta']} Ida e Volta | Válidas: {m['linhas_validas_fechadas']}/{frota} | "
            f"Volta Máx: {m['volta_max_min']:.1f} min"
        )
        print(f"Total gerado OD      : {m['total_gerado']} passageiros (100% inteiros)")
        print(
            f"Entregues            : {m['entregues']} "
            f"(Diretos: {m['entregues_diretos']} [{m['pct_entregas_diretas']:.1f}%] | "
            f"Pós-Integração: {m['entregues_pos_integracao']})"
        )
        print(
            f"Tempo Médio a Bordo  : {m['tempo_medio_viagem_passos']:.2f} passos/pax "
            f"({m['passageiros_passos_a_bordo']} pax-passos) | "
            f"Baldeações: {m['integracoes_realizadas']} (Aband: {m['abandonados_integracao']})"
        )
        print(
            f"Cobertura / Divers.  : {m['paradas_visitadas_qtd']}/{m['total_paradas']} "
            f"({m['cobertura_pct']:.1f}%) | Diversidade: {m['diversidade_rotas'] * 100:.1f}% "
            f"(Jaccard: {m['sobreposicao_media'] * 100:.1f}%)"
        )
        print(
            f"Espera Máxima / Fit  : {m['max_espera']:.1f} passos | "
            f"Fitness={m['fitness']:.1f}"
        )
    print("\nTodos os invariantes v4.2 (Teto simétrico <=125m, Tempo a bordo, Buffer 2p, massa exata) validados!")
