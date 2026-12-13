"""Rede Neural MLP construtora compartilhada (11 -> 14 -> 1) em NumPy puro."""

from typing import Optional, Union

import numpy as np

from src import config


class RedeNeuralMLP:
    """Perceptron Multicamadas com camada oculta tanh e saída linear."""

    def __init__(
        self,
        n_entradas: int = config.NUM_SENSORES,
        n_ocultos: int = config.NUM_OCULTOS,
        n_saidas: int = config.NUM_SAIDAS,
        pesos: Optional[np.ndarray] = None,
        rng: Optional[np.random.Generator] = None,
    ) -> None:
        self.n_entradas = int(n_entradas)
        self.n_ocultos = int(n_ocultos)
        self.n_saidas = int(n_saidas)

        self._tam_w1 = self.n_entradas * self.n_ocultos
        self._tam_b1 = self.n_ocultos
        self._tam_w2 = self.n_ocultos * self.n_saidas
        self._tam_b2 = self.n_saidas
        self.num_pesos = self._tam_w1 + self._tam_b1 + self._tam_w2 + self._tam_b2

        self.W1 = np.zeros((self.n_entradas, self.n_ocultos), dtype=np.float64)
        self.b1 = np.zeros((self.n_ocultos,), dtype=np.float64)
        self.W2 = np.zeros((self.n_ocultos, self.n_saidas), dtype=np.float64)
        self.b2 = np.zeros((self.n_saidas,), dtype=np.float64)
        self._w2_1d = np.zeros((self.n_ocultos,), dtype=np.float64)
        self._b2_0 = 0.0

        if pesos is not None:
            self.set_pesos(pesos)
        else:
            gerador = rng if rng is not None else np.random.default_rng()
            vetor_inicial = gerador.normal(
                0.0, config.DESVIO_INIT_PESOS_MLP, size=self.num_pesos
            )
            self.set_pesos(vetor_inicial)

    def get_pesos(self) -> np.ndarray:
        """Retorna todos os parâmetros da MLP como vetor 1D (cópia)."""
        return np.concatenate(
            [self.W1.ravel(), self.b1.ravel(), self.W2.ravel(), self.b2.ravel()]
        ).astype(np.float64, copy=True)

    def set_pesos(self, vetor: np.ndarray) -> None:
        """Atualiza W1, b1, W2 e b2 a partir de um vetor 1D de tamanho `num_pesos`."""
        arr = np.asarray(vetor, dtype=np.float64).ravel()
        if arr.size != self.num_pesos:
            raise ValueError(
                f"Tamanho de vetor de pesos inválido: esperado {self.num_pesos}, recebido {arr.size}."
            )
        lim = float(config.LIMITE_CLIP_PESOS_MLP)
        arr = np.clip(arr, -lim, lim)

        idx = 0
        self.W1 = arr[idx : idx + self._tam_w1].reshape(
            (self.n_entradas, self.n_ocultos)
        ).copy()
        idx += self._tam_w1

        self.b1 = arr[idx : idx + self._tam_b1].copy()
        idx += self._tam_b1

        self.W2 = arr[idx : idx + self._tam_w2].reshape(
            (self.n_ocultos, self.n_saidas)
        ).copy()
        idx += self._tam_w2

        self.b2 = arr[idx : idx + self._tam_b2].copy()
        if self.n_saidas == 1:
            self._w2_1d = self.W2[:, 0]
            self._b2_0 = float(self.b2[0])

    def forward(self, x: np.ndarray) -> Union[float, np.ndarray]:
        """Propaga 1 vetor `(11,)` ou lote `(K, 11)` e retorna score(s) linear(es)."""
        arr = np.asarray(x, dtype=np.float64)
        if arr.ndim == 1:
            oculto = np.tanh(arr @ self.W1 + self.b1)
            if self.n_saidas == 1:
                return float(oculto @ self._w2_1d + self._b2_0)
            return oculto @ self.W2 + self.b2

        if arr.ndim == 2:
            oculto = np.tanh(arr @ self.W1 + self.b1)
            if self.n_saidas == 1:
                return oculto @ self._w2_1d + self._b2_0
            return oculto @ self.W2 + self.b2

        raise ValueError(f"Entrada esperada com 1 ou 2 dimensões, recebida ndim={arr.ndim}.")

    def clonar(self) -> "RedeNeuralMLP":
        """Cria cópia independente desta rede neural."""
        return RedeNeuralMLP(
            n_entradas=self.n_entradas,
            n_ocultos=self.n_ocultos,
            n_saidas=self.n_saidas,
            pesos=self.get_pesos(),
        )
