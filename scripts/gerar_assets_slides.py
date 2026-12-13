"""Gera os snapshots headless da Frota 7 em resultados/ e consolida os PNGs de slides em docs/slides_assets/."""

import os
from pathlib import Path
import shutil
import sys

# Garante execução 100% headless no Pygame (sem abrir janela nem travar o terminal)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pygame

from scripts.desenhar_rede import desenhar_rede_neural
from src import config
from src.ambiente import AmbienteJoaoPessoa
from src.individuo import Individuo
from src.mapa_jp import MapaJoaoPessoa
from src.visualizacao import VisualizadorNeuroBus


SLIDES_ASSETS_DIR = ROOT_DIR / "docs" / "slides_assets"


def gerar_snapshots_frota7(destino: Path) -> None:
    """Renderiza em modo headless o mapa geral e as linhas B1 e B4 da Frota 7 (modelo congelado)."""
    caminho_f7 = config.RESULTADOS_DIR / "melhor_neurobus_f7.npz"
    if not caminho_f7.exists():
        raise FileNotFoundError(f"Modelo congelado não encontrado: {caminho_f7}")

    individuo, metadados = Individuo.carregar(caminho_f7)
    mapa = MapaJoaoPessoa()
    linhas = individuo.construir_linhas(mapa)

    ambiente = AmbienteJoaoPessoa(mapa=mapa, num_onibus=individuo.num_onibus)
    ambiente.reset(linhas_fixas=linhas)
    while not ambiente.concluido:
        ambiente.executar_passo_ciclo()

    geracao = int(metadados.get("geracao", config.GERACOES_PADRAO))
    fitness_ref = float(metadados.get("fitness", ambiente.calcular_fitness()))

    vis = VisualizadorNeuroBus(
        mapa=mapa,
        titulo_janela="NeuroBus João Pessoa v4.2 — Malha Fixa (Frota 7)",
    )
    try:
        capturas = [
            (
                destino / "mapa_frota7_geral.png",
                None,
                False,
                "Frota 7 · Malha Completa",
            ),
            (
                destino / "mapa_frota7_linha_b1.png",
                0,
                False,
                "Frota 7 · Linha B1 Isolada",
            ),
            (
                destino / "mapa_frota7_linha_b4.png",
                3,
                False,
                "Frota 7 · Linha B4 Isolada",
            ),
        ]
        for caminho_png, filtro, mostrar_corr, titulo_modo in capturas:
            vis.desenhar_quadro(
                ambiente=ambiente,
                geracao=geracao,
                modo_titulo=titulo_modo,
                passos_por_seg=config.FPS_PADRAO,
                pausado=False,
                progresso_anim=1.0,
                filtro_onibus=filtro,
                destacar_criticos=False,
                mostrar_info_corredores=mostrar_corr,
                melhor_fitness_ref=fitness_ref,
                status_banner=None,
                mostrar_atalho_pular=False,
            )
            pygame.image.save(vis.tela, str(caminho_png))
            if caminho_png.name == "mapa_frota7_geral.png":
                shutil.copy2(caminho_png, config.RESULTADOS_DIR / "mapa_frota7_geral.png")
            tam_kb = caminho_png.stat().st_size / 1024.0
            print(
                f"[OK] Snapshot salvo: {caminho_png.name} "
                f"({vis.largura}x{vis.altura}px, {tam_kb:.1f} KB)"
            )
    finally:
        pygame.quit()


def gerar_e_copiar_graficos(destino: Path) -> None:
    """Gera rede_neural_f7.png a partir do .npz congelado e copia os gráficos finais para docs/slides_assets/."""
    caminho_f7 = config.RESULTADOS_DIR / "melhor_neurobus_f7.npz"

    # Gera diagrama oficial da MLP da Frota 7 (ponto ótimo)
    saida_rede_f7_res = config.RESULTADOS_DIR / "rede_neural_f7.png"
    desenhar_rede_neural(caminho_modelo=caminho_f7, caminho_saida=saida_rede_f7_res)
    shutil.copy2(saida_rede_f7_res, destino / "rede_neural_f7.png")
    print(f"[OK] Diagrama MLP Frota 7 salvo em: {destino / 'rede_neural_f7.png'}")

    # Copia gráficos finais já existentes em resultados/ (sem alterar .npz)
    arquivos_para_copiar = [
        "comparativo_frota.png",
        "grafico_aprendizado_f7.png",
        "grafico_aprendizado_f10.png",
        "rede_neural_conexoes.png",
    ]
    for nome in arquivos_para_copiar:
        origem = config.RESULTADOS_DIR / nome
        if not origem.exists():
            raise FileNotFoundError(f"Gráfico esperado ausente em resultados/: {origem}")
        alvo = destino / nome
        shutil.copy2(origem, alvo)
        tam_kb = alvo.stat().st_size / 1024.0
        print(f"[OK] Copiado para docs/slides_assets/: {nome} ({tam_kb:.1f} KB)")


def main() -> None:
    SLIDES_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    gerar_snapshots_frota7(SLIDES_ASSETS_DIR)
    gerar_e_copiar_graficos(SLIDES_ASSETS_DIR)
    print(f"\nPacote visual de slides pronto em: {SLIDES_ASSETS_DIR}")


if __name__ == "__main__":
    main()
