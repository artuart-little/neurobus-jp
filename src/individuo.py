"""Cromossomo v4.2: 1 MLP Construtora Compartilhada (11->14->1, 183 pesos) + DNA de 3 genes por linha."""

from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from src import config
from src.construtor_rotas import LinhaFixa, construir_malha_fixa
from src.mapa_jp import MapaJoaoPessoa
from src.rede_neural import RedeNeuralMLP

_MAPA_PADRAO_CACHE: Optional[MapaJoaoPessoa] = None


def _obter_mapa_ref(mapa: Optional[MapaJoaoPessoa] = None) -> MapaJoaoPessoa:
    global _MAPA_PADRAO_CACHE
    if mapa is not None:
        return mapa
    if _MAPA_PADRAO_CACHE is None:
        _MAPA_PADRAO_CACHE = MapaJoaoPessoa()
    return _MAPA_PADRAO_CACHE


def inicializar_dna_frota(
    num_onibus: int,
    rng: np.random.Generator,
    mapa: Optional[MapaJoaoPessoa] = None,
) -> Tuple[List[str], np.ndarray]:
    """Gera terminais equilibrados entre os 5 terminais + mistura ~45%-50% Circular e alcances variados."""
    mapa_ref = _obter_mapa_ref(mapa)
    dna = np.empty((num_onibus, config.GENES_DNA_CONTINUOS), dtype=np.float64)
    n_terms = len(mapa_ref.terminais)

    if num_onibus == 1:
        term = mapa_ref.terminais[int(rng.integers(0, n_terms))]
        dna[0, 0] = float(rng.uniform(0.65, 1.00))
        dna[0, 1] = float(rng.uniform(0.55, 0.95) if rng.random() < 0.5 else rng.uniform(0.05, 0.45))
        return [term], dna

    # Distribui terminais iniciais equilibradamente entre os 5 terminais com embaralhamento
    ordem_terms = list(mapa_ref.terminais)
    rng.shuffle(ordem_terms)
    terminais: List[str] = [ordem_terms[k % n_terms] for k in range(num_onibus)]

    # Mistura equilibrada: ~45%-50% Circular e ~50%-55% Ida e Volta
    n_circ = int(round(num_onibus * float(rng.uniform(0.40, 0.55))))
    n_circ = max(1, min(num_onibus - 1, n_circ))
    flags_circ = [True] * n_circ + [False] * (num_onibus - n_circ)
    rng.shuffle(flags_circ)

    # Mistura de alcances curtos/alimentadoras (~35%-45%) e médios/longos (~55%-65%)
    n_curtas = max(1, int(round(num_onibus * 0.40)))
    flags_troncal = [False] * n_curtas + [True] * (num_onibus - n_curtas)
    rng.shuffle(flags_troncal)

    for k in range(num_onibus):
        alcance = (
            float(rng.uniform(0.35, 0.98))
            if flags_troncal[k]
            else float(rng.uniform(0.02, 0.30))
        )
        modo_circ = (
            float(rng.uniform(0.55, 0.95))
            if flags_circ[k]
            else float(rng.uniform(0.05, 0.45))
        )
        dna[k, 0] = alcance
        dna[k, 1] = modo_circ

    return terminais, dna


# Alias compatível para eventuais chamadas legadas
inicializar_dna_geografico = inicializar_dna_frota


class Individuo:
    """Cromossomo v4.2: 1 MLP construtora (183 pesos) + DNA de 3 genes por linha."""

    def __init__(
        self,
        num_onibus: int = config.NUM_ONIBUS,
        pesos: Optional[np.ndarray] = None,
        terminais_iniciais: Optional[Sequence[str]] = None,
        dna_frota: Optional[np.ndarray] = None,
        mapa: Optional[MapaJoaoPessoa] = None,
        rng: Optional[np.random.Generator] = None,
    ) -> None:
        if num_onibus < 1:
            raise ValueError(f"num_onibus deve ser >= 1, recebido: {num_onibus}")

        gerador = rng if rng is not None else np.random.default_rng()
        self.num_onibus: int = int(num_onibus)
        self.rede: RedeNeuralMLP = (
            RedeNeuralMLP(pesos=pesos)
            if pesos is not None
            else RedeNeuralMLP(rng=gerador)
        )

        if terminais_iniciais is None or dna_frota is None:
            term_auto, dna_auto = inicializar_dna_frota(
                self.num_onibus, gerador, mapa=mapa
            )
            self.terminais_iniciais: List[str] = (
                term_auto
                if terminais_iniciais is None
                else self._validar_terminais(terminais_iniciais)
            )
            self.dna_frota: np.ndarray = (
                dna_auto if dna_frota is None else self._validar_dna(dna_frota)
            )
        else:
            self.terminais_iniciais = self._validar_terminais(terminais_iniciais)
            self.dna_frota = self._validar_dna(dna_frota)

        self.linhas_fixas: Optional[List[LinhaFixa]] = None
        self.fitness: Optional[float] = None
        self.metricas: Optional[Dict[str, object]] = None

    def _validar_terminais(self, terminais: Sequence[str]) -> List[str]:
        lista = list(terminais)
        if len(lista) != self.num_onibus:
            raise ValueError(
                f"Esperados {self.num_onibus} terminais iniciais, recebidos {len(lista)}."
            )
        for terminal in lista:
            if terminal not in config.TERMINAIS_SET:
                raise ValueError(f"Terminal inválido no cromossomo: '{terminal}'.")
        return lista

    def _validar_dna(self, dna_frota: np.ndarray) -> np.ndarray:
        arr = np.asarray(dna_frota, dtype=np.float64).copy()
        if arr.shape != (self.num_onibus, config.GENES_DNA_CONTINUOS):
            raise ValueError(
                f"dna_frota esperado {(self.num_onibus, config.GENES_DNA_CONTINUOS)}, recebido {arr.shape}."
            )
        arr[:, 0] = np.clip(arr[:, 0], 0.0, 1.0)
        arr[:, 1] = np.clip(arr[:, 1], 0.0, 1.0)
        return arr

    @property
    def pesos(self) -> np.ndarray:
        """Retorna vetor 1D com os 183 pesos da MLP construtora compartilhada."""
        return self.rede.get_pesos()

    def invalidar_cache(self) -> None:
        self.linhas_fixas = None
        self.fitness = None
        self.metricas = None

    def construir_linhas(
        self, mapa: MapaJoaoPessoa, forcar: bool = False
    ) -> List[LinhaFixa]:
        """Constrói (ou reutiliza em cache) a malha fixa de N linhas deste indivíduo."""
        if self.linhas_fixas is None or forcar:
            self.linhas_fixas = construir_malha_fixa(
                mapa=mapa,
                rede=self.rede,
                terminais_iniciais=self.terminais_iniciais,
                dna_frota=self.dna_frota,
            )
        return self.linhas_fixas

    def clonar(self) -> "Individuo":
        """Retorna cópia independente da MLP, DNA, terminais e cache de linhas."""
        copia = Individuo(
            num_onibus=self.num_onibus,
            pesos=self.rede.get_pesos(),
            terminais_iniciais=list(self.terminais_iniciais),
            dna_frota=self.dna_frota.copy(),
        )
        copia.linhas_fixas = list(self.linhas_fixas) if self.linhas_fixas is not None else None
        copia.fitness = self.fitness
        copia.metricas = dict(self.metricas) if self.metricas is not None else None
        return copia

    def salvar(
        self,
        caminho: Union[str, Path],
        geracao: int = 0,
        historico_melhor: Optional[Sequence[float]] = None,
        historico_media: Optional[Sequence[float]] = None,
        historico_entregues: Optional[Sequence[int]] = None,
        historico_entregues_diretos: Optional[Sequence[int]] = None,
        historico_entregues_integrados: Optional[Sequence[int]] = None,
        historico_integracoes: Optional[Sequence[int]] = None,
        historico_cobertura: Optional[Sequence[float]] = None,
        historico_diversidade: Optional[Sequence[float]] = None,
        historico_max_espera: Optional[Sequence[float]] = None,
        historico_circulares: Optional[Sequence[int]] = None,
    ) -> Path:
        """Salva MLP construtora, DNA da frota, terminais iniciais e históricos em `.npz` (v4.2)."""
        destino = Path(caminho)
        destino.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "versao": np.array(42, dtype=np.int64),
            "pesos": self.rede.get_pesos(),
            "dna_frota": self.dna_frota.astype(np.float64),
            "terminais_iniciais": np.array(self.terminais_iniciais, dtype="<U32"),
            "num_onibus": np.array(self.num_onibus, dtype=np.int64),
            "num_sensores": np.array(config.NUM_SENSORES, dtype=np.int64),
            "num_ocultos": np.array(config.NUM_OCULTOS, dtype=np.int64),
            "geracao": np.array(int(geracao), dtype=np.int64),
            "fitness": np.array(
                float(self.fitness) if self.fitness is not None else np.nan,
                dtype=np.float64,
            ),
        }
        opcionais_float = {
            "historico_melhor": historico_melhor,
            "historico_media": historico_media,
            "historico_cobertura": historico_cobertura,
            "historico_diversidade": historico_diversidade,
            "historico_max_espera": historico_max_espera,
        }
        opcionais_int = {
            "historico_entregues": historico_entregues,
            "historico_entregues_diretos": historico_entregues_diretos,
            "historico_entregues_integrados": historico_entregues_integrados,
            "historico_integracoes": historico_integracoes,
            "historico_circulares": historico_circulares,
        }
        for chave, serie in opcionais_float.items():
            if serie is not None:
                payload[chave] = np.asarray(serie, dtype=np.float64)
        for chave, serie in opcionais_int.items():
            if serie is not None:
                payload[chave] = np.asarray(serie, dtype=np.int64)

        np.savez(destino, **payload)
        return destino

    @classmethod
    def carregar(
        cls,
        caminho: Union[str, Path],
        num_onibus: Optional[int] = None,
    ) -> Tuple["Individuo", Dict[str, object]]:
        """Carrega modelo v4.2 `.npz` e retorna `(individuo, metadados)`."""
        origem = Path(caminho)
        if not origem.exists():
            raise FileNotFoundError(f"Modelo não encontrado: {origem}")

        with np.load(origem, allow_pickle=False) as dados:
            versao = int(dados["versao"].item()) if "versao" in dados else 0
            if versao != 42:
                raise ValueError(
                    f"Modelo '{origem.name}' é da versão v{versao}, incompatível com v4.2 (versao=42)."
                )
            n_salvo = int(dados["num_onibus"].item())
            if num_onibus is not None and num_onibus != n_salvo:
                raise ValueError(
                    f"Modelo '{origem.name}' foi treinado para frota={n_salvo}, "
                    f"mas foi solicitado frota={num_onibus}."
                )
            pesos = dados["pesos"].astype(np.float64)
            terminais = [str(t) for t in dados["terminais_iniciais"].tolist()]
            dna_frota = dados["dna_frota"].astype(np.float64)

            metadados: Dict[str, object] = {
                "versao": versao,
                "geracao": int(dados["geracao"].item()) if "geracao" in dados else 0,
                "fitness": (
                    float(dados["fitness"].item()) if "fitness" in dados else float("nan")
                ),
                "num_onibus": n_salvo,
            }
            for chave in (
                "historico_melhor",
                "historico_media",
                "historico_entregues",
                "historico_entregues_diretos",
                "historico_entregues_integrados",
                "historico_integracoes",
                "historico_cobertura",
                "historico_diversidade",
                "historico_max_espera",
                "historico_circulares",
            ):
                if chave in dados:
                    metadados[chave] = dados[chave].tolist()

        ind = cls(
            num_onibus=n_salvo,
            pesos=pesos,
            terminais_iniciais=terminais,
            dna_frota=dna_frota,
        )
        if not np.isnan(metadados["fitness"]):
            ind.fitness = float(metadados["fitness"])
        return ind, metadados


def avaliar_individuo(
    individuo: Individuo,
    mapa: MapaJoaoPessoa,
    num_onibus: int = config.NUM_ONIBUS,
    ambiente=None,
) -> Tuple[float, Dict[str, object]]:
    """Constrói a malha fixa do indivíduo e simula MAX_PASSOS (60) no motor OD inteiro."""
    from src.ambiente import AmbienteJoaoPessoa

    linhas = individuo.construir_linhas(mapa)
    env = (
        ambiente
        if (ambiente is not None and ambiente.num_onibus == num_onibus)
        else AmbienteJoaoPessoa(mapa=mapa, num_onibus=num_onibus)
    )
    env.reset(linhas_fixas=linhas)
    env.simular_episodio_completo()

    metricas = env.obter_metricas()
    fitness = float(metricas["fitness"])
    individuo.fitness = fitness
    individuo.metricas = metricas
    return fitness, metricas


if __name__ == "__main__":
    mapa_teste = MapaJoaoPessoa()
    rng_teste = np.random.default_rng(42)
    print("=== Validação do Cromossomo v4.2 (183 pesos + DNA 3 genes/linha) ===")
    for frota in (5, 7, 8, 10):
        ind_t = Individuo(num_onibus=frota, mapa=mapa_teste, rng=rng_teste)
        assert ind_t.rede.num_pesos == config.TOTAL_PESOS_MLP == 183
        assert ind_t.dna_frota.shape == (frota, 2)
        fit_t, m_t = avaliar_individuo(ind_t, mapa_teste, num_onibus=frota)
        assert m_t["todas_linhas_validas"]
        n_c = sum(1 for ln in ind_t.construir_linhas(mapa_teste) if ln.eh_circular)
        print(
            f"  [OK] Frota {frota:2d} | 183 pesos + {3 * frota:2d} DNA ({n_c} Circ) | Fit={fit_t:9.1f} | "
            f"Ent={m_t['entregues']:4d} (Dir={m_t['entregues_diretos']:3d} [{m_t['pct_entregas_diretas']:4.1f}%], "
            f"PósInt={m_t['entregues_pos_integracao']:3d}) | Cob={m_t['cobertura_pct']:5.1f}% | "
            f"Div={m_t['diversidade_rotas'] * 100:5.1f}%"
        )
    print("Validação do cromossomo v4.2 concluída com sucesso!")
