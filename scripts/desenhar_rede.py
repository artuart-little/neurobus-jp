"""Gera diagrama limpo da MLP Construtora v4.2 (11 -> 14 -> 1) com os 11 sensores limpos."""

import argparse
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import matplotlib

matplotlib.use("Agg")
import matplotlib.lines as mlines
import matplotlib.pyplot as plt
import numpy as np

from src import config
from src.individuo import Individuo
from src.mapa_jp import MapaJoaoPessoa


def desenhar_rede_neural(
    caminho_modelo: Path,
    caminho_saida: Path,
) -> Path:
    """Lê um modelo v4.2 `.npz` e salva o diagrama da MLP Construtora de Linhas Fixas."""
    individuo, metadados = Individuo.carregar(caminho_modelo)
    mapa = MapaJoaoPessoa()
    linhas = individuo.construir_linhas(mapa)
    rede = individuo.rede
    W1, b1, W2, b2 = rede.W1, rede.b1, rede.W2, rede.b2
    max_abs = float(max(np.max(np.abs(W1)), np.max(np.abs(W2)), 1e-6))

    geracao = metadados.get("geracao", "?")
    fitness = metadados.get("fitness", float("nan"))

    fig, ax = plt.subplots(figsize=(14.2, 8.6))
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")

    x_entrada = 0.35
    x_oculta = 0.66
    x_saida = 0.89

    ys_entrada = np.linspace(0.90, 0.10, rede.n_entradas)
    ys_oculta = np.linspace(0.92, 0.08, rede.n_ocultos)
    y_saida = 0.50

    for i in range(rede.n_entradas):
        for j in range(rede.n_ocultos):
            peso = float(W1[i, j])
            intensidade = abs(peso) / max_abs
            cor = "#22c55e" if peso >= 0 else "#ef4444"
            largura = 0.35 + 2.8 * intensidade
            alfa = 0.14 + 0.80 * intensidade
            ax.plot(
                [x_entrada, x_oculta],
                [ys_entrada[i], ys_oculta[j]],
                color=cor,
                linewidth=largura,
                alpha=alfa,
                zorder=1,
            )

    for j in range(rede.n_ocultos):
        peso = float(W2[j, 0])
        intensidade = abs(peso) / max_abs
        cor = "#22c55e" if peso >= 0 else "#ef4444"
        largura = 0.55 + 3.45 * intensidade
        alfa = 0.22 + 0.78 * intensidade
        ax.plot(
            [x_oculta, x_saida],
            [ys_oculta[j], y_saida],
            color=cor,
            linewidth=largura,
            alpha=alfa,
            zorder=2,
        )

    for i, y in enumerate(ys_entrada):
        ax.scatter(
            x_entrada,
            y,
            s=260,
            color="#38bdf8",
            edgecolors="#f8fafc",
            linewidths=1.4,
            zorder=4,
        )
        nome_sensor = (
            config.NOMES_SENSORES[i]
            if i < len(config.NOMES_SENSORES)
            else f"Sensor {i + 1}"
        )
        ax.text(
            x_entrada - 0.025,
            y,
            f"{i + 1:02d}. {nome_sensor}",
            color="#e2e8f0",
            fontsize=10.3,
            fontweight="bold",
            ha="right",
            va="center",
            zorder=5,
        )

    for j, y in enumerate(ys_oculta):
        cor_borda = "#22c55e" if b1[j] >= 0 else "#ef4444"
        ax.scatter(
            x_oculta,
            y,
            s=260,
            color="#1e293b",
            edgecolors=cor_borda,
            linewidths=1.8,
            zorder=4,
        )
        ax.text(
            x_oculta,
            y,
            f"H{j + 1}",
            color="#f8fafc",
            fontsize=7.8,
            fontweight="bold",
            ha="center",
            va="center",
            zorder=5,
        )

    cor_borda_saida = "#22c55e" if b2[0] >= 0 else "#ef4444"
    ax.scatter(
        x_saida,
        y_saida,
        s=500,
        color="#f59e0b",
        edgecolors=cor_borda_saida,
        linewidths=2.4,
        zorder=4,
    )
    ax.text(
        x_saida,
        y_saida - 0.095,
        f"Score da Parada\n(linear, b={b2[0]:+.2f})",
        color="#fef3c7",
        fontsize=9.4,
        fontweight="bold",
        ha="center",
        va="top",
        zorder=5,
    )

    ax.text(
        x_entrada,
        0.975,
        f"Sensores de Construção ({rede.n_entradas})",
        color="#7dd3fc",
        fontsize=10.5,
        fontweight="bold",
        ha="center",
    )
    ax.text(
        x_oculta,
        0.975,
        f"Camada Oculta ({rede.n_ocultos} · tanh)",
        color="#cbd5e1",
        fontsize=10.5,
        fontweight="bold",
        ha="center",
    )
    ax.text(
        x_saida,
        0.975,
        "Saída (1)",
        color="#fcd34d",
        fontsize=10.5,
        fontweight="bold",
        ha="center",
    )

    n_alim = sum(1 for ln in linhas if ln.perfil_linha.startswith("Alim"))
    n_tronc = len(linhas) - n_alim
    n_circ = sum(1 for ln in linhas if ln.eh_circular)
    n_iv = len(linhas) - n_circ
    resumo_dna = (
        f"Arquitetura v4.2 (Física Realista)\n"
        f"• MLP construtora: {rede.num_pesos} pesos (máx |w| = {max_abs:.2f})\n"
        f"• DNA de linha: 3 genes × {individuo.num_onibus} linhas\n"
        f"• Perfis: {n_alim} Alimentadora · {n_tronc} Troncal\n"
        f"• Operação: {n_circ} Circular · {n_iv} Ida/Volta"
    )
    ax.text(
        0.985,
        0.04,
        resumo_dna,
        color="#cbd5e1",
        fontsize=8.6,
        ha="right",
        va="bottom",
        bbox={
            "boxstyle": "round,pad=0.55",
            "facecolor": "#1e293b",
            "edgecolor": "#334155",
            "linewidth": 1.1,
        },
        zorder=5,
    )

    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(0.01, 1.01)
    ax.axis("off")

    legenda_pos = mlines.Line2D([], [], color="#22c55e", linewidth=3.0, label="Peso Positivo (+)")
    legenda_neg = mlines.Line2D([], [], color="#ef4444", linewidth=3.0, label="Peso Negativo (-)")
    legenda_mag = mlines.Line2D(
        [],
        [],
        color="#94a3b8",
        linewidth=1.5,
        label=f"Espessura ∝ |peso| (máx |w| = {max_abs:.2f})",
    )
    leg = fig.legend(
        handles=[legenda_pos, legenda_neg, legenda_mag],
        loc="lower center",
        bbox_to_anchor=(0.5, 0.014),
        ncol=3,
        frameon=True,
        facecolor="#1e293b",
        edgecolor="#334155",
        fontsize=9.8,
    )
    for txt in leg.get_texts():
        txt.set_color("#e2e8f0")

    fig.suptitle(
        f"NeuroBus João Pessoa v4.2 — MLP Construtora de Linhas Fixas ({rede.n_entradas} → {rede.n_ocultos} → 1)\n"
        f"Frota: {individuo.num_onibus} linhas | Geração: {geracao} | Fitness: {fitness:,.2f}",
        color="#f8fafc",
        fontsize=13.5,
        fontweight="bold",
        y=0.975,
    )

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=[0.0, 0.055, 1.0, 0.92])
    fig.savefig(caminho_saida, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)
    return caminho_saida


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera imagem da MLP Construtora (11 -> 14 -> 1) do NeuroBus v4.2."
    )
    parser.add_argument(
        "--frota",
        type=int,
        default=10,
        help="Tamanho da frota do modelo a carregar (padrão: 10).",
    )
    parser.add_argument(
        "--modelo",
        type=str,
        default=None,
        help="Caminho explícito do arquivo .npz (opcional).",
    )
    parser.add_argument(
        "--saida",
        type=str,
        default=str(config.RESULTADOS_DIR / "rede_neural_conexoes.png"),
        help="Caminho de saída da imagem PNG.",
    )
    args = parser.parse_args()

    caminho_modelo = (
        Path(args.modelo)
        if args.modelo
        else config.RESULTADOS_DIR / f"melhor_neurobus_f{args.frota}.npz"
    )
    salvo = desenhar_rede_neural(
        caminho_modelo=caminho_modelo,
        caminho_saida=Path(args.saida),
    )
    print(f"Diagrama da MLP construtora v4.2 salvo com sucesso em: {salvo}")


if __name__ == "__main__":
    main()
