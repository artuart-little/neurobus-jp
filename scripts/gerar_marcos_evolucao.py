"""Gera marcos reais da evolução (0ms no Pygame), painel 2x2 comparativo e GIF animado para slides."""

import argparse
import os
from pathlib import Path
import sys
from typing import Dict, List, Tuple

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pygame

from src import config
from src.genetico import AlgoritmoGenetico
from src.individuo import Individuo
from src.mapa_jp import MapaJoaoPessoa
from src.visualizacao import VisualizadorNeuroBus, carregar_marcos_evolucao

DOCS_SLIDES_DIR = ROOT_DIR / "docs" / "slides_assets"


def _carregar_fonte_pil(tamanho: int, negrito: bool = True) -> ImageFont.FreeTypeFont:
    candidatas = (
        [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
        ]
        if negrito
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/calibri.ttf",
        ]
    )
    for caminho in candidatas:
        if Path(caminho).exists():
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def gerar_arquivo_marcos(
    frota: int = 7,
    geracoes_totais: int = config.GERACOES_PADRAO,
    populacao: int = config.TAMANHO_POPULACAO,
    semente: int = config.SEMENTE_PADRAO,
) -> Path:
    """Reproduz os estágios iniciais reais e combina com o campeão congelado `.npz` sem alterá-lo."""
    caminho_campeao = config.RESULTADOS_DIR / f"melhor_neurobus_f{frota}.npz"
    if not caminho_campeao.exists():
        raise FileNotFoundError(f"Modelo congelado não encontrado: {caminho_campeao}")

    campeao, meta_camp = Individuo.carregar(caminho_campeao, num_onibus=frota)
    with np.load(caminho_campeao, allow_pickle=False) as dados_camp:
        hist_melhor = dados_camp["historico_melhor"].astype(np.float64)
        hist_media = dados_camp["historico_media"].astype(np.float64)
        ger_final = int(dados_camp["geracao"].item())

    mapa = MapaJoaoPessoa()
    marcos_capturados: List[Tuple[int, str, Individuo]] = []

    with AlgoritmoGenetico(
        mapa=mapa,
        num_onibus=frota,
        tamanho_populacao=populacao,
        total_geracoes=geracoes_totais,
        semente=semente,
    ) as ag:
        ag.avaliar_populacao()
        idx_bruto = min(len(ag.populacao) - 1, int(round(len(ag.populacao) * 0.75)))
        idx_mediana = len(ag.populacao) // 2

        marcos_capturados.append(
            (0, "Ger 0 · Inicial Bruto (Sem Treino)", ag.populacao[idx_bruto].clonar())
        )
        marcos_capturados.append(
            (0, "Ger 0 · Mediana da População", ag.populacao[idx_mediana].clonar())
        )
        marcos_capturados.append(
            (0, "Ger 0 · Melhor Sorteio (Top 1/120)", ag.populacao[0].clonar())
        )

        # Evolui apenas até a geração 18 (mesma trajetória determinística de seed=42)
        alvo_interm = min(18, geracoes_totais)
        for g in range(1, alvo_interm + 1):
            ag.evoluir_geracao()
            if g == 1:
                marcos_capturados.append(
                    (1, "Ger 1 · 1ª Seleção (100% Cobertura)", ag.populacao[0].clonar())
                )
            elif g == alvo_interm:
                marcos_capturados.append(
                    (g, f"Ger {g} · Corredores Diretos & SLA", ag.populacao[0].clonar())
                )

    marcos_capturados.append(
        (ger_final, f"Ger {ger_final} · Malha Ótima Final (v4.2)", campeao)
    )

    destino = config.RESULTADOS_DIR / f"marcos_evolucao_f{frota}.npz"
    pesos_arr = np.stack([ind.rede.get_pesos() for _, _, ind in marcos_capturados], axis=0)
    dna_arr = np.stack([ind.dna_frota for _, _, ind in marcos_capturados], axis=0)
    term_arr = np.array(
        [list(ind.terminais_iniciais) for _, _, ind in marcos_capturados],
        dtype="<U32",
    )
    ger_arr = np.array([g for g, _, _ in marcos_capturados], dtype=np.int64)
    rot_arr = np.array([r for _, r, _ in marcos_capturados], dtype="<U64")

    np.savez(
        destino,
        versao=np.array(42, dtype=np.int64),
        num_onibus=np.array(frota, dtype=np.int64),
        qtd_marcos=np.array(len(marcos_capturados), dtype=np.int64),
        geracoes_marcos=ger_arr,
        rotulos_marcos=rot_arr,
        pesos_marcos=pesos_arr,
        dna_marcos=dna_arr,
        terminais_marcos=term_arr,
        historico_melhor=hist_melhor,
        historico_media=hist_media,
    )
    print(f"[OK] Marcos salvos em: {destino} ({destino.stat().st_size / 1024:.1f} KB)")
    return destino


def gerar_painel_e_gif(caminho_marcos: Path, frota: int = 7) -> Tuple[Path, Path]:
    """Renderiza headlessly o painel comparativo 2x2 e o GIF animado da evolução."""
    mapa = MapaJoaoPessoa()
    pacote = carregar_marcos_evolucao(caminho_marcos, mapa)
    marcos: List[Dict[str, object]] = pacote["marcos"]  # type: ignore[assignment]
    hist_melhor = pacote["historico_melhor"]
    hist_media = pacote["historico_media"]
    met_ini = marcos[0]["metricas"]
    qtd = len(marcos)

    vis = VisualizadorNeuroBus(
        mapa=mapa,
        titulo_janela=f"NeuroBus João Pessoa v4.2 — Evolução ({frota} Linhas)",
    )
    frames_completos: List[Image.Image] = []
    mapas_puros: List[Image.Image] = []

    try:
        for i, m in enumerate(marcos):
            env = m["ambiente_final"]
            met = m["metricas"]
            fit = float(m["fitness"])
            ger = int(m["geracao"])
            rot = str(m["rotulo"])

            info_evo = {
                "marco_idx": i,
                "total_marcos": qtd,
                "geracao": ger,
                "rotulo": rot,
                "fitness_atual": fit,
                "historico_melhor": hist_melhor,
                "historico_media": hist_media,
                "delta_entregues": int(met["entregues"]) - int(met_ini["entregues"]),
                "delta_diretas": int(met["entregues_diretos"]) - int(met_ini["entregues_diretos"]),
                "esq_inicial": int(met_ini["qtd_nos_nao_visitados"]),
                "esq_atual": int(met["qtd_nos_nao_visitados"]),
                "espera_inicial": float(met_ini["max_espera"]),
                "espera_atual": float(met["max_espera"]),
            }
            banner = f"MARCO {i + 1}/{qtd} — {rot}  |  Cob: {met['cobertura_pct']:.0f}% · Entr: {met['entregues']} (Dir: {met['entregues_diretos']}) · Esp: {met['max_espera']:.1f}p"
            vis.desenhar_quadro(
                ambiente=env,  # type: ignore[arg-type]
                geracao=ger,
                modo_titulo=f"EVOLUÇÃO {i + 1}/{qtd}",
                passos_por_seg=config.FPS_PADRAO,
                pausado=True,
                progresso_anim=1.0,
                filtro_onibus=None,
                destacar_criticos=True,
                mostrar_info_corredores=False,
                melhor_fitness_ref=fit,
                status_banner=banner,
                mostrar_atalho_pular=False,
                info_evolucao=info_evo,
            )
            raw_full = pygame.image.tostring(vis.tela, "RGB")
            img_full = Image.frombytes("RGB", (vis.largura, vis.altura), raw_full)
            frames_completos.append(img_full)

            # Também captura versão sem banner inferior para compor o painel 2x2 com cabeçalho próprio limpo
            vis.desenhar_quadro(
                ambiente=env,  # type: ignore[arg-type]
                geracao=ger,
                modo_titulo=f"EVOLUÇÃO {i + 1}/{qtd}",
                passos_por_seg=config.FPS_PADRAO,
                pausado=True,
                progresso_anim=1.0,
                filtro_onibus=None,
                destacar_criticos=True,
                mostrar_info_corredores=False,
                melhor_fitness_ref=fit,
                status_banner=None,
                mostrar_atalho_pular=False,
                info_evolucao=None,
            )
            raw_mapa = pygame.image.tostring(vis.tela, "RGB")
            img_mapa = Image.frombytes("RGB", (vis.largura, vis.altura), raw_mapa).crop(
                (0, 26, vis.largura_mapa, vis.altura)
            )
            mapas_puros.append(img_mapa)
            print(
                f"  Marco {i + 1}/{qtd} ({rot}): Fit={fit:9.2f} | "
                f"Cob={met['paradas_visitadas_qtd']}/28 ({met['qtd_nos_nao_visitados']} esq.) | "
                f"Entr={met['entregues']} (Dir={met['entregues_diretos']}) | EspMáx={met['max_espera']:.1f}p"
            )
    finally:
        pygame.quit()

    # 1) Painel 2x2 comparativo de alta legibilidade (4 marcos mais contrastantes: 0, 2, 4, 5)
    indices_2x2 = [0, 2, 4, qtd - 1] if qtd >= 6 else list(range(min(4, qtd)))
    mw, mh = mapas_puros[0].size
    escala = 0.85
    cw, ch = int(mw * escala), int(mh * escala)
    hdr_h = 62
    gap = 18
    marg = 24
    topo_h = 68

    larg_painel = marg * 2 + cw * 2 + gap
    alt_painel = topo_h + marg + (ch + hdr_h) * 2 + gap + 22
    painel = Image.new("RGB", (larg_painel, alt_painel), (9, 15, 28))
    draw = ImageDraw.Draw(painel)

    f_titulo = _carregar_fonte_pil(26, negrito=True)
    f_sub = _carregar_fonte_pil(15, negrito=False)
    f_card_t = _carregar_fonte_pil(17, negrito=True)
    f_card_m = _carregar_fonte_pil(14, negrito=True)

    draw.text(
        (marg, 14),
        f"NeuroBus João Pessoa v4.2 — Evolução Visual da Malha (Frota {frota} Linhas)",
        fill=(248, 250, 252),
        font=f_titulo,
    )
    draw.text(
        (marg, 46),
        "Anéis vermelhos = Paradas Esquecidas (0 visitas)  ·  Anéis laranja = Estouro de SLA (> 18 passos)  ·  Mesma semente (seed=42)",
        fill=(148, 163, 184),
        font=f_sub,
    )

    titulos_curtos = [
        "1. INÍCIO SEM TREINO (Geração 0 — Típico)",
        "2. MELHOR SORTEIO INICIAL (Geração 0 — Top 1/120)",
        "3. MEIO DA EVOLUÇÃO (Geração 18 — Corredores & SLA)",
        "4. MALHA ÓTIMA FINAL (Geração 260 — Campeã v4.2)",
    ]

    for pos, idx_m in enumerate(indices_2x2):
        col = pos % 2
        row = pos // 2
        x0 = marg + col * (cw + gap)
        y0 = topo_h + row * (ch + hdr_h + gap)

        m = marcos[idx_m]
        met = m["metricas"]
        fit = float(m["fitness"])
        esq = int(met["qtd_nos_nao_visitados"])
        esp = float(met["max_espera"])
        borda = (34, 197, 94) if (esq == 0 and esp <= config.LIMITE_SLA_ESPERA) else (
            (250, 204, 21) if esq == 0 else (248, 113, 113)
        )

        # Cabeçalho do quadrante
        draw.rounded_rectangle(
            [x0, y0, x0 + cw, y0 + hdr_h + ch],
            radius=10,
            fill=(17, 27, 46),
            outline=borda,
            width=2,
        )
        draw.text((x0 + 14, y0 + 8), titulos_curtos[pos], fill=borda, font=f_card_t)
        kpi_txt = (
            f"Fit: {fit:,.0f}  |  Cob: {met['paradas_visitadas_qtd']}/28 ({esq} esq.)  |  "
            f"Entr: {met['entregues']} (Dir: {met['entregues_diretos']})  |  Esp.Máx: {esp:.1f}p"
        )
        draw.text((x0 + 14, y0 + 34), kpi_txt, fill=(226, 232, 240), font=f_card_m)

        img_red = mapas_puros[idx_m].resize((cw - 4, ch - 2), Image.Resampling.LANCZOS)
        painel.paste(img_red, (x0 + 2, y0 + hdr_h))

    caminho_painel_res = config.RESULTADOS_DIR / f"painel_evolucao_f{frota}.png"
    painel.save(caminho_painel_res, optimize=True)
    DOCS_SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    print(
        f"[OK] Painel 2x2 salvo em: {caminho_painel_res} "
        f"({painel.size[0]}x{painel.size[1]}px, {caminho_painel_res.stat().st_size / 1024:.1f} KB)"
    )

    # 2) GIF animado leve dos 6 marcos (pronto para arrastar no Google Slides!)
    frames_gif = [
        im.resize((960, 570), Image.Resampling.LANCZOS).quantize(
            colors=256, method=Image.Quantize.MEDIANCUT
        )
        for im in frames_completos
    ]
    duracoes_ms = [2200] * (len(frames_gif) - 1) + [4000]
    caminho_gif = DOCS_SLIDES_DIR / f"evolucao_f{frota}.gif"
    frames_gif[0].save(
        caminho_gif,
        save_all=True,
        append_images=frames_gif[1:],
        duration=duracoes_ms,
        loop=0,
        optimize=True,
    )
    print(
        f"[OK] GIF animado salvo em: {caminho_gif} "
        f"(960x570px, {len(frames_gif)} quadros, {caminho_gif.stat().st_size / 1024:.1f} KB)"
    )
    return caminho_painel_res, caminho_gif


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera marcos da evolução (0ms no Pygame), painel 2x2 e GIF animado."
    )
    parser.add_argument("--frota", type=int, default=7)
    parser.add_argument("--geracoes", type=int, default=config.GERACOES_PADRAO)
    parser.add_argument("--populacao", type=int, default=config.TAMANHO_POPULACAO)
    parser.add_argument("--seed", type=int, default=config.SEMENTE_PADRAO)
    args = parser.parse_args()

    caminho_marcos = gerar_arquivo_marcos(
        frota=args.frota,
        geracoes_totais=args.geracoes,
        populacao=args.populacao,
        semente=args.seed,
    )
    gerar_painel_e_gif(caminho_marcos, frota=args.frota)


if __name__ == "__main__":
    main()
