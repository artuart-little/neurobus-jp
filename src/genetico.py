"""Algoritmo Genético v4.2: evolui MLP construtora (11->14->1) + DNA 3 genes/linha sob física realista."""

from concurrent.futures import ProcessPoolExecutor
import os
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from src import config
from src.ambiente import AmbienteJoaoPessoa
from src.individuo import Individuo, avaliar_individuo
from src.mapa_jp import MapaJoaoPessoa

# Estado persistente por processo worker (inicializado 1x por núcleo)
_WORKER_MAPA: Optional[MapaJoaoPessoa] = None
_WORKER_ENV: Optional[AmbienteJoaoPessoa] = None
_WORKER_NUM_ONIBUS: int = 0


def _inicializar_worker(num_onibus: int) -> None:
    global _WORKER_MAPA, _WORKER_ENV, _WORKER_NUM_ONIBUS
    _WORKER_MAPA = MapaJoaoPessoa()
    _WORKER_ENV = AmbienteJoaoPessoa(mapa=_WORKER_MAPA, num_onibus=num_onibus)
    _WORKER_NUM_ONIBUS = int(num_onibus)


def _avaliar_gene_worker(
    args: Tuple[np.ndarray, List[str], np.ndarray]
) -> float:
    """Constrói a malha fixa (Circular + Ida e Volta) e simula MAX_PASSOS (60) dentro do worker."""
    pesos, terminais, dna_frota = args
    assert _WORKER_MAPA is not None and _WORKER_ENV is not None
    ind = Individuo(
        num_onibus=_WORKER_NUM_ONIBUS,
        pesos=pesos,
        terminais_iniciais=terminais,
        dna_frota=dna_frota,
        mapa=_WORKER_MAPA,
    )
    linhas = ind.construir_linhas(_WORKER_MAPA)
    _WORKER_ENV.reset(linhas_fixas=linhas)
    _WORKER_ENV.simular_episodio_completo()
    return float(_WORKER_ENV.calcular_fitness())


class AlgoritmoGenetico:
    """Evolui 1 MLP construtora (183 pesos) + DNA (3xN genes) com BLX-0.2 e mutação adaptativa."""

    def __init__(
        self,
        mapa: MapaJoaoPessoa,
        num_onibus: int = config.NUM_ONIBUS,
        tamanho_populacao: int = config.TAMANHO_POPULACAO,
        tamanho_elite: int = config.TAMANHO_ELITE,
        k_torneio: int = config.K_TORNEIO,
        taxa_crossover: float = config.TAXA_CROSSOVER,
        taxa_mutacao_peso: float = config.TAXA_MUTACAO_PESO,
        desvio_mutacao_peso: float = config.DESVIO_MUTACAO_PESO_INICIAL,
        desvio_mutacao_peso_final: float = config.DESVIO_MUTACAO_PESO_FINAL,
        taxa_mutacao_dna: float = config.TAXA_MUTACAO_DNA,
        desvio_mutacao_dna: float = config.DESVIO_MUTACAO_DNA,
        taxa_flip_modo_circular: float = config.TAXA_FLIP_MODO_CIRCULAR,
        taxa_mutacao_terminal: float = config.TAXA_MUTACAO_TERMINAL,
        total_geracoes: int = config.GERACOES_PADRAO,
        semente: Optional[int] = config.SEMENTE_PADRAO,
        num_workers: Optional[int] = None,
    ) -> None:
        if tamanho_populacao < 4:
            raise ValueError("tamanho_populacao deve ser >= 4.")
        if not (1 <= tamanho_elite < tamanho_populacao):
            raise ValueError(
                f"tamanho_elite ({tamanho_elite}) deve estar entre 1 e {tamanho_populacao - 1}."
            )

        self.mapa = mapa
        self.num_onibus = int(num_onibus)
        self.tamanho_populacao = int(tamanho_populacao)
        self.tamanho_elite = int(tamanho_elite)
        self.k_torneio = min(int(k_torneio), self.tamanho_populacao)
        self.taxa_crossover = float(taxa_crossover)
        self.taxa_mutacao_peso_inicial = float(taxa_mutacao_peso)
        self.desvio_mutacao_peso_inicial = float(desvio_mutacao_peso)
        self.desvio_mutacao_peso_final = float(desvio_mutacao_peso_final)
        self.taxa_mutacao_dna_inicial = float(taxa_mutacao_dna)
        self.desvio_mutacao_dna_inicial = float(desvio_mutacao_dna)
        self.taxa_flip_modo_circular_inicial = float(taxa_flip_modo_circular)
        self.taxa_mutacao_terminal_inicial = float(taxa_mutacao_terminal)
        self.total_geracoes = max(1, int(total_geracoes))
        self.geracoes_estagnacao_limite = config.GERACOES_ESTAGNACAO
        self.fracao_imigrantes = config.FRACAO_IMIGRANTES
        self.rng = np.random.default_rng(semente)

        cpus = os.cpu_count() or 1
        if num_workers is None:
            self.num_workers = min(10, max(1, (cpus * 2) // 3)) if self.num_onibus >= 2 else 1
        else:
            self.num_workers = max(1, int(num_workers))

        self._executor: Optional[ProcessPoolExecutor] = None
        self._pool_falhou: bool = False
        self._ambiente = AmbienteJoaoPessoa(mapa=self.mapa, num_onibus=self.num_onibus)

        self.geracao_atual: int = 0
        self.geracoes_sem_melhoria: int = 0
        self.total_intervencoes_estagnacao: int = 0

        self.populacao: List[Individuo] = [
            Individuo(num_onibus=self.num_onibus, mapa=self.mapa, rng=self.rng)
            for _ in range(self.tamanho_populacao)
        ]

        self.melhor_global: Optional[Individuo] = None
        self.historico_melhor_fitness: List[float] = []
        self.historico_media_fitness: List[float] = []
        self.historico_entregues_melhor: List[int] = []
        self.historico_entregues_diretos_melhor: List[int] = []
        self.historico_entregues_integrados_melhor: List[int] = []
        self.historico_integracoes_melhor: List[int] = []
        self.historico_cobertura_melhor: List[float] = []
        self.historico_diversidade_melhor: List[float] = []
        self.historico_max_espera_melhor: List[float] = []
        self.historico_circulares_melhor: List[int] = []
        self._avaliada: bool = False

    def __enter__(self) -> "AlgoritmoGenetico":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.fechar()

    def fechar(self) -> None:
        if self._executor is not None:
            self._executor.shutdown(wait=True, cancel_futures=False)
            self._executor = None

    def _garantir_executor(self) -> Optional[ProcessPoolExecutor]:
        if self.num_workers <= 1 or self._pool_falhou:
            return None
        if self._executor is None:
            try:
                self._executor = ProcessPoolExecutor(
                    max_workers=self.num_workers,
                    initializer=_inicializar_worker,
                    initargs=(self.num_onibus,),
                )
            except Exception:
                self._pool_falhou = True
                self._executor = None
        return self._executor

    def _parametros_mutacao_atuais(self) -> Tuple[float, float, float, float, float, float]:
        """Decaimento suave da mutação: desvio de pesos decai de 0.45 até 0.10."""
        progresso = min(1.0, self.geracao_atual / float(self.total_geracoes))
        taxa_w = self.taxa_mutacao_peso_inicial * (1.0 - 0.40 * progresso)
        desvio_w = self.desvio_mutacao_peso_inicial + (
            self.desvio_mutacao_peso_final - self.desvio_mutacao_peso_inicial
        ) * progresso
        taxa_dna = self.taxa_mutacao_dna_inicial * (1.0 - 0.35 * progresso)
        desvio_dna = self.desvio_mutacao_dna_inicial * (1.0 - 0.50 * progresso)
        taxa_flip = self.taxa_flip_modo_circular_inicial * (1.0 - 0.35 * progresso)
        taxa_term = self.taxa_mutacao_terminal_inicial * (1.0 - 0.30 * progresso)
        return taxa_w, desvio_w, taxa_dna, desvio_dna, taxa_flip, taxa_term

    def _avaliar_pendentes(self, pendentes: Sequence[Individuo]) -> None:
        if not pendentes:
            return

        executor = self._garantir_executor() if len(pendentes) >= 12 else None
        if executor is not None:
            try:
                tarefas = [
                    (ind.rede.get_pesos(), list(ind.terminais_iniciais), ind.dna_frota)
                    for ind in pendentes
                ]
                chunk = max(1, len(tarefas) // (self.num_workers * 2))
                fitness_lista = list(executor.map(_avaliar_gene_worker, tarefas, chunksize=chunk))
                for ind, fit in zip(pendentes, fitness_lista):
                    ind.fitness = float(fit)
                    ind.metricas = None
                return
            except Exception:
                self._pool_falhou = True
                self.fechar()

        for ind in pendentes:
            avaliar_individuo(
                ind,
                self.mapa,
                num_onibus=self.num_onibus,
                ambiente=self._ambiente,
            )

    def avaliar_populacao(self) -> Dict[str, object]:
        pendentes = [ind for ind in self.populacao if ind.fitness is None]
        self._avaliar_pendentes(pendentes)

        self.populacao.sort(key=lambda x: float(x.fitness), reverse=True)
        melhor = self.populacao[0]
        if melhor.metricas is None:
            avaliar_individuo(
                melhor,
                self.mapa,
                num_onibus=self.num_onibus,
                ambiente=self._ambiente,
            )

        fitness_valores = [float(ind.fitness) for ind in self.populacao]
        media_fitness = float(np.mean(fitness_valores))

        if (
            self.melhor_global is None
            or float(melhor.fitness) > float(self.melhor_global.fitness) + 1e-6
        ):
            self.melhor_global = melhor.clonar()
            self.geracoes_sem_melhoria = 0
        else:
            self.geracoes_sem_melhoria += 1

        m = melhor.metricas
        self.historico_melhor_fitness.append(float(melhor.fitness))
        self.historico_media_fitness.append(media_fitness)
        self.historico_entregues_melhor.append(int(m["entregues"]))
        self.historico_entregues_diretos_melhor.append(int(m["entregues_diretos"]))
        self.historico_entregues_integrados_melhor.append(
            int(m["entregues_pos_integracao"])
        )
        self.historico_integracoes_melhor.append(int(m["integracoes_realizadas"]))
        self.historico_cobertura_melhor.append(float(m["cobertura_pct"]))
        self.historico_diversidade_melhor.append(float(m["diversidade_rotas"]) * 100.0)
        self.historico_max_espera_melhor.append(float(m["max_espera"]))
        self.historico_circulares_melhor.append(int(m["qtd_linhas_circulares"]))
        self._avaliada = True

        return self._montar_resumo(melhor, media_fitness)

    def _montar_resumo(
        self, melhor: Individuo, media_fitness: float
    ) -> Dict[str, object]:
        m = melhor.metricas
        return {
            "geracao": self.geracao_atual,
            "melhor_fitness": float(melhor.fitness),
            "media_fitness": media_fitness,
            "total_gerado": int(m["total_gerado"]),
            "entregues": int(m["entregues"]),
            "entregues_diretos": int(m["entregues_diretos"]),
            "entregues_pos_integracao": int(m["entregues_pos_integracao"]),
            "pct_entregas_diretas": float(m["pct_entregas_diretas"]),
            "integracoes_realizadas": int(m["integracoes_realizadas"]),
            "abandonados_integracao": int(m["abandonados_integracao"]),
            "embarcados": int(m["embarcados"]),
            "retidos_a_bordo": int(m["retidos_a_bordo"]),
            "demanda_restante": int(m["demanda_restante"]),
            "distancia_total": float(m["distancia_total"]),
            "max_espera": float(m["max_espera"]),
            "cobertura_pct": float(m["cobertura_pct"]),
            "paradas_visitadas_qtd": int(m["paradas_visitadas_qtd"]),
            "total_paradas": int(m["total_paradas"]),
            "nos_nao_visitados": list(m["nos_nao_visitados"]),
            "qtd_nos_nao_visitados": int(m["qtd_nos_nao_visitados"]),
            "sobreposicao_media": float(m["sobreposicao_media"]),
            "diversidade_rotas": float(m["diversidade_rotas"]),
            "excesso_clones_pares": float(m["excesso_clones_pares"]),
            "total_paradas_exclusivas": int(m["total_paradas_exclusivas"]),
            "qtd_linhas_circulares": int(m["qtd_linhas_circulares"]),
            "qtd_linhas_ida_volta": int(m["qtd_linhas_ida_volta"]),
            "linhas_validas_fechadas": int(m["linhas_validas_fechadas"]),
            "todas_linhas_validas": bool(m["todas_linhas_validas"]),
            "terminais_iniciais": list(melhor.terminais_iniciais),
            "bonus_entregas_diretas": float(m["bonus_entregas_diretas"]),
            "bonus_entregas_integradas": float(m["bonus_entregas_integradas"]),
            "bonus_cobertura": float(m["bonus_cobertura"]),
            "custo_espera_fila": float(m["custo_espera_fila"]),
            "custo_espera_quadratica": float(m["custo_espera_quadratica"]),
            "custo_nao_visitados": float(m["custo_nao_visitados"]),
            "custo_similaridade_jaccard": float(m["custo_similaridade_jaccard"]),
            "custo_anti_clone": float(m["custo_anti_clone"]),
            "custo_demanda_restante": float(m["custo_demanda_restante"]),
            "custo_abandono_integracao": float(m["custo_abandono_integracao"]),
            "custo_retidos_a_bordo": float(m["custo_retidos_a_bordo"]),
            "custo_tempo_viagem": float(m["custo_tempo_viagem"]),
            "passageiros_passos_a_bordo": int(m["passageiros_passos_a_bordo"]),
            "passageiros_passo_a_bordo": int(m["passageiros_passos_a_bordo"]),
            "tempo_medio_viagem_passos": float(m["tempo_medio_viagem_passos"]),
            "volta_max_min": float(m["volta_max_min"]),
            "custo_distancia": float(m["custo_distancia"]),
            "custo_desequilibrio_terminais": float(m["custo_desequilibrio_terminais"]),
        }

    def selecao_torneio(self) -> Individuo:
        indices = self.rng.choice(
            self.tamanho_populacao, size=self.k_torneio, replace=False
        )
        melhor_idx = max(indices, key=lambda idx: float(self.populacao[int(idx)].fitness))
        return self.populacao[int(melhor_idx)]

    def crossover(self, pai1: Individuo, pai2: Individuo) -> Individuo:
        """Crossover BLX-0.2 / uniforme da MLP + crossover pareado linha a linha do DNA (3 genes)."""
        w1 = pai1.rede.get_pesos()
        w2 = pai2.rede.get_pesos()
        if self.rng.random() < self.taxa_crossover:
            if self.rng.random() < 0.5:
                # BLX-0.2 evita encolhimento artificial da variância dos pesos
                alfa = self.rng.uniform(-0.20, 1.20, size=w1.shape)
                pesos_filho = alfa * w1 + (1.0 - alfa) * w2
            else:
                mascara = self.rng.random(size=w1.shape) < 0.5
                pesos_filho = np.where(mascara, w1, w2)
        else:
            pesos_filho = w1.copy()

        dna_filho = np.empty_like(pai1.dna_frota)
        terminais_filho: List[str] = []
        for k in range(self.num_onibus):
            d1 = pai1.dna_frota[k]
            d2 = pai2.dna_frota[k]
            if self.rng.random() < self.taxa_crossover:
                # perfil_alcance: BLX-0.15 ou uniforme
                if self.rng.random() < 0.5:
                    alfa_a = float(self.rng.uniform(-0.15, 1.15))
                    dna_filho[k, 0] = alfa_a * d1[0] + (1.0 - alfa_a) * d2[0]
                else:
                    dna_filho[k, 0] = d1[0] if self.rng.random() < 0.5 else d2[0]
                # modo_circular: herança discreta (preserva modo Circular vs Ida/Volta sem diluir em 0.5)
                dna_filho[k, 1] = d1[1] if self.rng.random() < 0.5 else d2[1]
            else:
                dna_filho[k] = d1.copy()

            termo_k = (
                pai1.terminais_iniciais[k]
                if self.rng.random() < 0.5
                else pai2.terminais_iniciais[k]
            )
            terminais_filho.append(termo_k)

        return Individuo(
            num_onibus=self.num_onibus,
            pesos=pesos_filho,
            terminais_iniciais=terminais_filho,
            dna_frota=dna_filho,
            mapa=self.mapa,
            rng=self.rng,
        )

    def mutar(
        self,
        individuo: Individuo,
        taxa_override: Optional[float] = None,
        desvio_override: Optional[float] = None,
    ) -> None:
        taxa_w, desvio_w, taxa_dna, desvio_dna, taxa_flip, taxa_term = (
            self._parametros_mutacao_atuais()
        )
        if taxa_override is not None:
            taxa_w = taxa_override
            taxa_dna = min(0.65, taxa_override * 1.25)
            taxa_flip = min(0.35, taxa_override * 0.70)
            taxa_term = min(0.45, taxa_override * 0.80)
        if desvio_override is not None:
            desvio_w = desvio_override
            desvio_dna = min(0.40, desvio_override * 0.45)

        pesos = individuo.rede.get_pesos()
        mascara_w = self.rng.random(size=pesos.shape) < taxa_w
        if mascara_w.any():
            ruido_w = self.rng.normal(0.0, desvio_w, size=pesos.shape)
            individuo.rede.set_pesos(pesos + ruido_w * mascara_w)

        dna = individuo.dna_frota.copy()
        alterou_dna = False
        # 1) Mutação gaussiana em perfil_alcance
        masc_alc = self.rng.random(size=self.num_onibus) < taxa_dna
        if masc_alc.any():
            dna[:, 0] += self.rng.normal(0.0, desvio_dna, size=self.num_onibus) * masc_alc
            alterou_dna = True

        # 2) Flip explícito + leve jitter em modo_circular
        masc_flip = self.rng.random(size=self.num_onibus) < taxa_flip
        if masc_flip.any():
            dna[masc_flip, 1] = 1.0 - dna[masc_flip, 1]
            alterou_dna = True
        masc_jit = self.rng.random(size=self.num_onibus) < (taxa_dna * 0.45)
        if masc_jit.any():
            dna[:, 1] += self.rng.normal(0.0, 0.08, size=self.num_onibus) * masc_jit
            alterou_dna = True

        if alterou_dna:
            dna[:, 0] = np.clip(dna[:, 0], 0.0, 1.0)
            dna[:, 1] = np.clip(dna[:, 1], 0.0, 1.0)
            individuo.dna_frota = dna

        # 3) Mutação de terminal inicial
        terminais_disp = self.mapa.terminais
        for k in range(self.num_onibus):
            if self.rng.random() < taxa_term:
                atual = individuo.terminais_iniciais[k]
                alternativos = [t for t in terminais_disp if t != atual]
                if alternativos:
                    individuo.terminais_iniciais[k] = alternativos[
                        int(self.rng.integers(0, len(alternativos)))
                    ]

        individuo.invalidar_cache()

    def evoluir_geracao(self) -> Dict[str, object]:
        if not self._avaliada:
            self.avaliar_populacao()

        nova_populacao: List[Individuo] = [
            self.populacao[i].clonar() for i in range(self.tamanho_elite)
        ]

        injetar_diversidade = (
            self.geracoes_sem_melhoria >= self.geracoes_estagnacao_limite
        )
        n_imigrantes = (
            max(2, int(round(self.tamanho_populacao * self.fracao_imigrantes)))
            if injetar_diversidade
            else 0
        )
        if injetar_diversidade:
            self.total_intervencoes_estagnacao += 1
            self.geracoes_sem_melhoria = 0
            n_novos = n_imigrantes // 2
            n_perturb = n_imigrantes - n_novos

            for _ in range(n_novos):
                nova_populacao.append(
                    Individuo(num_onibus=self.num_onibus, mapa=self.mapa, rng=self.rng)
                )

            for idx_p in range(n_perturb):
                base = self.populacao[idx_p % self.tamanho_elite].clonar()
                self.mutar(base, taxa_override=0.38, desvio_override=0.65)
                nova_populacao.append(base)

        while len(nova_populacao) < self.tamanho_populacao:
            pai1 = self.selecao_torneio()
            pai2 = self.selecao_torneio()
            filho = self.crossover(pai1, pai2)
            self.mutar(filho)
            nova_populacao.append(filho)

        self.populacao = nova_populacao[: self.tamanho_populacao]
        self.geracao_atual += 1
        self._avaliada = False
        return self.avaliar_populacao()
