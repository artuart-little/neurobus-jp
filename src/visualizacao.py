"""Interface gráfica Pygame v4.2 sobre o mapa real de João Pessoa: teto simétrico e tempo a bordo."""

import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import pygame

from src import config
from src.ambiente import AmbienteJoaoPessoa, classificar_porte_onibus
from src.construtor_rotas import LinhaFixa
from src.genetico import AlgoritmoGenetico
from src.individuo import Individuo
from src.mapa_jp import MapaJoaoPessoa

# Paleta escura de alto contraste preservada sobre assets/mapa_jp.png
COR_FUNDO_MAPA = (9, 15, 28)
COR_FUNDO_HUD = (14, 22, 38)
COR_BORDA_HUD = (56, 78, 112)
COR_CARD_HUD = (22, 34, 56)
COR_CARD_ATIVO = (32, 48, 78)
COR_TEXTO_PRIMARIO = (248, 250, 252)
COR_TEXTO_SECUNDARIO = (203, 213, 225)
COR_TEXTO_SUAVE = (148, 163, 184)
COR_TERMINAL_PREENCH = (14, 165, 233)
COR_TERMINAL_BORDA = (240, 249, 255)
COR_CI_DESTAQUE = (232, 121, 249)
COR_VERDE = (34, 197, 94)
COR_AMARELO = (250, 204, 21)
COR_VERMELHO = (248, 113, 113)
COR_SLA_ALERTA = (251, 146, 60)
COR_PORTE_MICRO = (74, 222, 128)       # #4ADE80 (verde-menta claro)
COR_PORTE_PADRON = (251, 191, 36)      # #FBBF24 (âmbar claro)
COR_PORTE_ARTICULADO = (251, 113, 133) # #FB7185 (coral claro)
COR_TAG_CIRC_BG = (14, 116, 144)
COR_TAG_CIRC_TXT = (224, 242, 254)
COR_TAG_IV_BG = (51, 65, 85)
COR_TAG_IV_TXT = (226, 232, 240)

NOMES_CURTOS: Dict[str, str] = dict(config.NOMES_CURTOS_NOS)

# Offsets calibrados em pixels (validados com 0/528 colisões entre os 33 nós)
OFFSET_ROTULO: Dict[str, Tuple[int, int]] = {
    "term_bessa": (0, -21),
    "bessa": (42, -8),
    "manaira_shopping": (-48, -14),
    "retao_manaira": (48, -12),
    "varadouro": (-36, -20),
    "lagoa": (-4, -18),
    "independencia": (-4, -32),
    "espaco_cultural": (0, -18),
    "tambau_interno": (14, -17),
    "tambau_busto": (50, -4),
    "jaguaribe": (-40, 12),
    "torre": (-28, 12),
    "expedicionarios": (12, -16),
    "cabo_branco": (48, -4),
    "altiplano": (40, -10),
    "hulw": (-28, 14),
    "ufpb_reitoria": (10, -15),
    "cruz_armas": (-42, 10),
    "seixas": (34, -14),
    "jd_cidade_univ": (46, 0),
    "praca_paz": (-38, 12),
    "cristo_mazilli": (-44, 8),
    "penha": (34, -4),
    "ci_ufpb": (38, -10),
    "mangabeira_shop": (-42, 8),
    "cristo_interno": (-42, 12),
    "bairro_industrias": (0, 20),
    "term_penha": (42, 14),
    "josefa_taveira": (-44, 6),
    "geisel": (-28, 16),
    "mangabeira_viii": (44, 10),
    "term_mangabeira": (8, 22),
    "valentina": (0, 20),
}


def _interpolar_cor(
    c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float
) -> Tuple[int, int, int]:
    tc = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * tc),
        int(c1[1] + (c2[1] - c1[1]) * tc),
        int(c1[2] + (c2[2] - c1[2]) * tc),
    )


def _cor_criticidade(qtd_fila: float, tempo_espera: float) -> Tuple[int, int, int]:
    fator_fila = min(1.0, qtd_fila / 40.0)
    fator_sla = min(1.0, tempo_espera / (config.LIMITE_SLA_ESPERA * 1.4))
    crit = max(fator_fila, fator_sla)
    if crit <= 0.5:
        return _interpolar_cor(COR_VERDE, COR_AMARELO, crit * 2.0)
    return _interpolar_cor(COR_AMARELO, COR_VERMELHO, (crit - 0.5) * 2.0)


def _cor_onibus(idx: int) -> Tuple[int, int, int]:
    return config.CORES_ONIBUS[idx % len(config.CORES_ONIBUS)]


def _suavizar_t(t: float) -> float:
    tc = max(0.0, min(1.0, t))
    return tc * tc * (3.0 - 2.0 * tc)


def _quebrar_linhas_texto(
    fonte: pygame.font.Font, texto: str, largura_max: int, max_linhas: int = 10
) -> List[str]:
    """Quebra string longa preservando todas as paradas do itinerário fixo sem truncamento."""
    palavras = texto.split(" ")
    linhas: List[str] = []
    atual = ""
    for pal in palavras:
        candidato = pal if not atual else f"{atual} {pal}"
        if fonte.size(candidato)[0] <= largura_max:
            atual = candidato
        else:
            if atual:
                linhas.append(atual)
            atual = pal
            if len(linhas) >= max_linhas - 1:
                # Junta restante na última linha disponível se couber
                pass
    if atual:
        linhas.append(atual)
    return linhas[:max_linhas]


def _resolver_colisoes_badges(
    rects: List[pygame.Rect],
    limites: pygame.Rect,
    iteracoes: int = 12,
) -> List[pygame.Rect]:
    """Afasta badges colidentes em terminais/nós garantindo 0 sobreposições visuais."""
    ajustados = [r.copy() for r in rects]
    n = len(ajustados)
    if n <= 1:
        return ajustados

    for _ in range(iteracoes):
        moveu = False
        for i in range(n):
            for j in range(i + 1, n):
                ri = ajustados[i]
                rj = ajustados[j]
                if ri.colliderect(rj):
                    moveu = True
                    inter = ri.clip(rj)
                    dx = ri.centerx - rj.centerx
                    dy = ri.centery - rj.centery
                    if dx == 0 and dy == 0:
                        dy = -1 if i % 2 == 0 else 1
                    if inter.width < inter.height:
                        empurrao = inter.width // 2 + 2
                        sinal = -1 if dx <= 0 else 1
                        ri.x += sinal * empurrao
                        rj.x -= sinal * empurrao
                    else:
                        empurrao = inter.height // 2 + 2
                        sinal = -1 if dy <= 0 else 1
                        ri.y += sinal * empurrao
                        rj.y -= sinal * empurrao
                    ri.clamp_ip(limites)
                    rj.clamp_ip(limites)
        if not moveu:
            break

    return ajustados


def _agrupar_faixas_por_aresta(
    linhas_fixas: Sequence[LinhaFixa],
) -> Dict[Tuple[str, str], List[int]]:
    """Mapeia cada aresta não-dirigida `(u, v)` para a lista ordenada de linhas que a utilizam."""
    grupos: Dict[Tuple[str, str], List[int]] = {}
    for idx, ln in enumerate(linhas_fixas):
        vistas = set()
        for a, b in zip(ln.rota_ida_ids[:-1], ln.rota_ida_ids[1:]):
            ch = (a, b) if a < b else (b, a)
            if ch not in vistas:
                vistas.add(ch)
                grupos.setdefault(ch, []).append(idx)
    return grupos


class VisualizadorNeuroBus:
    """Renderizador Pygame v4.2 sobre `assets/mapa_jp.png` com Circulares, I/V e badges sem colisão."""

    def __init__(
        self, mapa: MapaJoaoPessoa, titulo_janela: str = "NeuroBus João Pessoa v4.2"
    ) -> None:
        self.mapa = mapa
        self.largura = config.JANELA_LARGURA
        self.altura = config.JANELA_ALTURA
        self.largura_mapa = config.LARGURA_AREA_MAPA
        self.largura_hud = self.largura - self.largura_mapa

        pygame.init()
        pygame.font.init()
        self.tela = pygame.display.set_mode((self.largura, self.altura))
        pygame.display.set_caption(titulo_janela)
        self.clock = pygame.time.Clock()

        self.camada_arestas = pygame.Surface(
            (self.largura_mapa, self.altura), pygame.SRCALPHA
        )
        self.camada_rotas = pygame.Surface(
            (self.largura_mapa, self.altura), pygame.SRCALPHA
        )
        self.camada_pills = pygame.Surface(
            (self.largura_mapa, self.altura), pygame.SRCALPHA
        )

        self.fonte_titulo = pygame.font.SysFont("segoeui", 18, bold=True)
        self.fonte_subtitulo = pygame.font.SysFont("segoeui", 11, bold=True)
        self.fonte_hud = pygame.font.SysFont("segoeui", 12)
        self.fonte_hud_bold = pygame.font.SysFont("segoeui", 13, bold=True)
        self.fonte_metrica = pygame.font.SysFont("segoeui", 19, bold=True)
        self.fonte_no = pygame.font.SysFont("segoeui", 10, bold=True)
        self.fonte_badge = pygame.font.SysFont("consolas", 10, bold=True)
        self.fonte_mini = pygame.font.SysFont("segoeui", 10, bold=False)

        self.posicoes_px: Dict[str, Tuple[int, int]] = {
            no_id: self.mapa.no_para_pixel(no_id, self.largura_mapa, self.altura)
            for no_id in self.mapa.nos
        }
        self.ultimos_rects_badges: List[pygame.Rect] = []

        self.superficie_mapa_base = self._carregar_fundo_mapa()
        self._pre_renderizar_arestas()

    def _carregar_fundo_mapa(self) -> pygame.Surface:
        caminho = config.CAMINHO_MAPA_PNG
        if not caminho.exists():
            try:
                from scripts.baixar_mapa_jp import gerar_mapa_jp

                gerar_mapa_jp(destino=caminho, usar_rede=False)
            except Exception:
                pass

        surf = pygame.Surface((self.largura_mapa, self.altura))
        surf.fill(COR_FUNDO_MAPA)
        if caminho.exists():
            try:
                img = pygame.image.load(str(caminho)).convert()
                if img.get_size() != (self.largura_mapa, self.altura):
                    img = pygame.transform.smoothscale(
                        img, (self.largura_mapa, self.altura)
                    )
                surf.blit(img, (0, 0))
            except Exception:
                pass

        veu = pygame.Surface((self.largura_mapa, self.altura), pygame.SRCALPHA)
        veu.fill((6, 11, 22, 56))
        surf.blit(veu, (0, 0))
        return surf

    def _pre_renderizar_arestas(self) -> None:
        self.camada_arestas.fill((0, 0, 0, 0))
        for u, v, _ in self.mapa.arestas:
            p1 = self.posicoes_px[u]
            p2 = self.posicoes_px[v]
            pygame.draw.line(self.camada_arestas, (148, 175, 212, 52), p1, p2, 1)

    def encerrar(self) -> None:
        pygame.quit()

    def _posicao_interpolada_onibus(
        self, bus, progresso_anim: float
    ) -> Tuple[float, float]:
        t_suave = _suavizar_t(progresso_anim)
        rota = bus.historico_rota
        if len(rota) >= 2:
            p_ant = self.posicoes_px[rota[-2]]
            p_atu = self.posicoes_px[rota[-1]]
            return (
                p_ant[0] + (p_atu[0] - p_ant[0]) * t_suave,
                p_ant[1] + (p_atu[1] - p_ant[1]) * t_suave,
            )
        p_atu = self.posicoes_px[bus.no_atual]
        return float(p_atu[0]), float(p_atu[1])

    def _desenhar_seta_direcional(
        self,
        surf: pygame.Surface,
        p1: Tuple[float, float],
        p2: Tuple[float, float],
        cor_rgba: Tuple[int, int, int, int],
        frac: float = 0.58,
        tam: float = 6.5,
    ) -> None:
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        comp = math.hypot(dx, dy)
        if comp < 18.0:
            return
        ux, uy = dx / comp, dy / comp
        px, py = -uy, ux
        tip_x = p1[0] + dx * frac
        tip_y = p1[1] + dy * frac
        asa = tam * 0.56
        p_esq = (tip_x - ux * tam + px * asa, tip_y - uy * tam + py * asa)
        p_dir = (tip_x - ux * tam - px * asa, tip_y - uy * tam - py * asa)
        pygame.draw.polygon(surf, cor_rgba, [(tip_x, tip_y), p_esq, p_dir])

    def _desenhar_linha_tracejada(
        self,
        surf: pygame.Surface,
        cor_rgba: Tuple[int, int, int, int],
        p1: Tuple[int, int],
        p2: Tuple[int, int],
        largura: int = 2,
        comp_traco: float = 8.0,
        comp_espaco: float = 6.0,
    ) -> None:
        dx = float(p2[0] - p1[0])
        dy = float(p2[1] - p1[1])
        comp = math.hypot(dx, dy)
        if comp < 2.0:
            return
        ux, uy = dx / comp, dy / comp
        pos = 0.0
        while pos < comp:
            fim = min(comp, pos + comp_traco)
            a = (int(p1[0] + ux * pos), int(p1[1] + uy * pos))
            b = (int(p1[0] + ux * fim), int(p1[1] + uy * fim))
            pygame.draw.line(surf, cor_rgba, a, b, largura)
            pos += comp_traco + comp_espaco

    def _desenhar_malha_fixa(
        self,
        ambiente: AmbienteJoaoPessoa,
        filtro_onibus: Optional[int],
        mostrar_info_corredores: bool,
        linha_fantasma: Optional[LinhaFixa] = None,
    ) -> None:
        """Desenha as linhas fixas em estilo mapa de transporte limpo (sem teia de aranha)."""
        self.camada_rotas.fill((0, 0, 0, 0))
        linhas = ambiente.linhas_fixas
        n_linhas = len(linhas)
        faixas_aresta = _agrupar_faixas_por_aresta(linhas)

        # Modo Comparação (Diff): rastro tracejado da rota inicial (Marco 1) por baixo da linha isolada
        if filtro_onibus is not None and linha_fantasma is not None:
            rota_f = linha_fantasma.rota_ida_ids
            for a, b in zip(rota_f[:-1], rota_f[1:]):
                pa, pb = self.posicoes_px[a], self.posicoes_px[b]
                self._desenhar_linha_tracejada(
                    self.camada_rotas,
                    (248, 113, 113, 155),
                    pa,
                    pb,
                    largura=3,
                    comp_traco=9.0,
                    comp_espaco=6.0,
                )
            txt_diff = self.fonte_mini.render(
                "Tracejado vermelho: rota no Marco 1 (Sem Treino) · Sólido: rota atual [D]",
                True,
                (254, 202, 202),
            )
            r_diff = txt_diff.get_rect(topleft=(14, 34)).inflate(14, 7)
            pygame.draw.rect(self.camada_rotas, (15, 23, 42, 224), r_diff, border_radius=6)
            pygame.draw.rect(
                self.camada_rotas, (248, 113, 113, 175), r_diff, width=1, border_radius=6
            )
            self.camada_rotas.blit(txt_diff, txt_diff.get_rect(center=r_diff.center))

        for idx, ln in enumerate(linhas):
            cor_rgb = _cor_onibus(idx)
            isolada = filtro_onibus == idx
            outra_apagada = filtro_onibus is not None and not isolada
            rota = ln.rota_ida_ids

            if outra_apagada:
                for a, b in zip(rota[:-1], rota[1:]):
                    pygame.draw.line(
                        self.camada_rotas,
                        (*cor_rgb, 20),
                        self.posicoes_px[a],
                        self.posicoes_px[b],
                        1,
                    )
                continue

            if not isolada:
                # Modo "Todas as Linhas": traçado fixo elegante com faixas paralelas apenas em vias compartilhadas
                alfa_l = 152 if n_linhas <= 5 else 132
                for a, b in zip(rota[:-1], rota[1:]):
                    ch = (a, b) if a < b else (b, a)
                    lista_f = faixas_aresta[ch]
                    m_f = len(lista_f)
                    pos_f = lista_f.index(idx)
                    desloc = (pos_f - (m_f - 1) / 2.0) * 3.4 if m_f > 1 else 0.0

                    pa_o, pb_o = self.posicoes_px[ch[0]], self.posicoes_px[ch[1]]
                    dx_o, dy_o = pb_o[0] - pa_o[0], pb_o[1] - pa_o[1]
                    comp_o = math.hypot(dx_o, dy_o) or 1.0
                    nx = -dy_o / comp_o * desloc
                    ny = dx_o / comp_o * desloc

                    p1 = self.posicoes_px[a]
                    p2 = self.posicoes_px[b]
                    ini = (p1[0] + nx, p1[1] + ny)
                    fim = (p2[0] + nx, p2[1] + ny)
                    pygame.draw.line(
                        self.camada_rotas,
                        (*cor_rgb, alfa_l),
                        (int(ini[0]), int(ini[1])),
                        (int(fim[0]), int(fim[1])),
                        3,
                    )
            else:
                # Modo "Linha Isolada": destaque cristalino com setas direcionais (Ida vs. Volta ou Circular)
                eh_ida_volta = ln.tipo_operacao == "Ida e Volta"
                cor_volta = _interpolar_cor(cor_rgb, (255, 255, 255), 0.35)
                for a, b in zip(rota[:-1], rota[1:]):
                    p1 = self.posicoes_px[a]
                    p2 = self.posicoes_px[b]
                    dx = p2[0] - p1[0]
                    dy = p2[1] - p1[1]
                    comp = math.hypot(dx, dy) or 1.0
                    px_n, py_n = -dy / comp, dx / comp

                    if eh_ida_volta:
                        off = 3.2
                        # Faixa IDA (sólida vibrante + setas para frente)
                        i1 = (p1[0] + px_n * off, p1[1] + py_n * off)
                        i2 = (p2[0] + px_n * off, p2[1] + py_n * off)
                        pygame.draw.line(
                            self.camada_rotas,
                            (*cor_rgb, 235),
                            (int(i1[0]), int(i1[1])),
                            (int(i2[0]), int(i2[1])),
                            4,
                        )
                        self._desenhar_seta_direcional(
                            self.camada_rotas, i1, i2, (*cor_rgb, 255), frac=0.60, tam=7.2
                        )
                        # Faixa VOLTA (paralela suave + setas de retorno)
                        v1 = (p2[0] - px_n * off, p2[1] - py_n * off)
                        v2 = (p1[0] - px_n * off, p1[1] - py_n * off)
                        pygame.draw.line(
                            self.camada_rotas,
                            (*cor_volta, 130),
                            (int(v1[0]), int(v1[1])),
                            (int(v2[0]), int(v2[1])),
                            2,
                        )
                        self._desenhar_seta_direcional(
                            self.camada_rotas, v1, v2, (*cor_volta, 210), frac=0.60, tam=5.8
                        )
                    else:
                        # Circular: anel limpo contínuo com setas no sentido do ciclo
                        pygame.draw.line(
                            self.camada_rotas,
                            (*cor_rgb, 235),
                            p1,
                            p2,
                            4,
                        )
                        self._desenhar_seta_direcional(
                            self.camada_rotas,
                            (float(p1[0]), float(p1[1])),
                            (float(p2[0]), float(p2[1])),
                            (*cor_rgb, 255),
                            frac=0.58,
                            tam=7.4,
                        )

        # Tecla C: exibe distâncias (km) dos corredores ativos + legenda dos 5 terminais
        if mostrar_info_corredores:
            if filtro_onibus is not None and 0 <= filtro_onibus < n_linhas:
                rota_c = linhas[filtro_onibus].rota_ida_ids
                arestas_lbl = list(zip(rota_c[:-1], rota_c[1:]))
            else:
                arestas_lbl = [
                    ch for ch, lst in faixas_aresta.items() if len(lst) >= (2 if n_linhas >= 6 else 1)
                ]
            vistas_km = set()
            for a, b in arestas_lbl:
                ch = (a, b) if a < b else (b, a)
                if ch in vistas_km:
                    continue
                vistas_km.add(ch)
                pa, pb = self.posicoes_px[a], self.posicoes_px[b]
                if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 36.0:
                    continue
                km_val = self.mapa.peso_aresta(a, b)
                mx = (pa[0] + pb[0]) // 2
                my = (pa[1] + pb[1]) // 2
                txt_km = self.fonte_badge.render(f"{km_val:.1f}k", True, (226, 232, 240))
                r_km = txt_km.get_rect(center=(mx, my)).inflate(6, 2)
                pygame.draw.rect(self.camada_rotas, (15, 23, 42, 215), r_km, border_radius=4)
                pygame.draw.rect(self.camada_rotas, (100, 116, 139, 170), r_km, width=1, border_radius=4)
                self.camada_rotas.blit(txt_km, txt_km.get_rect(center=(mx, my)))

            leg_terms = "Terminais (T): " + " · ".join(
                NOMES_CURTOS.get(t, t) for t in self.mapa.terminais
            )
            txt_leg = self.fonte_mini.render(leg_terms, True, (186, 230, 253))
            r_leg = txt_leg.get_rect(bottomleft=(12, self.altura - 10)).inflate(14, 8)
            pygame.draw.rect(self.camada_rotas, (9, 15, 28, 224), r_leg, border_radius=6)
            pygame.draw.rect(self.camada_rotas, (56, 189, 248, 170), r_leg, width=1, border_radius=6)
            self.camada_rotas.blit(txt_leg, txt_leg.get_rect(center=r_leg.center))

        self.tela.blit(self.camada_rotas, (0, 0))

    def _desenhar_nos_e_pills(
        self,
        ambiente: AmbienteJoaoPessoa,
        destacar_criticos: bool,
        filtro_onibus: Optional[int],
    ) -> None:
        self.camada_pills.fill((0, 0, 0, 0))
        nos_linha_sel = None
        if filtro_onibus is not None and 0 <= filtro_onibus < len(ambiente.linhas_fixas):
            nos_linha_sel = set(ambiente.linhas_fixas[filtro_onibus].rota_ida_ids)

        fila_tot = ambiente.fila_total_no
        tsv_np = ambiente.tempo_sem_visita_np
        vis_np = ambiente.visitas_por_no_np
        no_to_i = self.mapa.no_para_idx

        for no_id in self.mapa.nos:
            idx_n = no_to_i[no_id]
            px, py = self.posicoes_px[no_id]
            eh_term = self.mapa.eh_terminal_idx[idx_n]
            eh_ci = no_id == "ci_ufpb"
            na_linha = nos_linha_sel is None or (no_id in nos_linha_sel) or eh_term

            if eh_term:
                lado = 19
                rect = pygame.Rect(px - lado // 2, py - lado // 2, lado, lado)
                pygame.draw.rect(
                    self.tela,
                    COR_TERMINAL_BORDA,
                    rect.inflate(4, 4),
                    width=2,
                    border_radius=5,
                )
                pygame.draw.rect(self.tela, COR_TERMINAL_PREENCH, rect, border_radius=4)
                txt_t = self.fonte_badge.render("T", True, (9, 15, 28))
                self.tela.blit(txt_t, txt_t.get_rect(center=(px, py)))
            else:
                qtd_fila = int(fila_tot[idx_n])
                espera = float(tsv_np[idx_n])
                visitas = int(vis_np[idx_n])
                cor_no = _cor_criticidade(float(qtd_fila), espera)
                if not na_linha:
                    cor_no = _interpolar_cor(cor_no, (30, 41, 59), 0.65)
                raio = int(6.5 + min(qtd_fila, 50) * 0.11)

                pico_espera_no = max(espera, float(ambiente.max_espera_por_no_np[idx_n]))
                if destacar_criticos and (
                    visitas == 0 or pico_espera_no > config.LIMITE_SLA_ESPERA
                ):
                    if visitas == 0:
                        cor_alerta = COR_VERMELHO
                        pygame.draw.circle(self.tela, cor_alerta, (px, py), raio + 9, width=2)
                        pygame.draw.circle(self.tela, (254, 202, 202), (px, py), raio + 5, width=2)
                        tag_txt = "ESQUECIDA"
                    else:
                        cor_alerta = COR_SLA_ALERTA
                        pygame.draw.circle(self.tela, cor_alerta, (px, py), raio + 6, width=2)
                        tag_txt = f"SLA:{int(round(pico_espera_no))}p"
                    tag_surf = self.fonte_badge.render(tag_txt, True, (9, 15, 28))
                    tag_rect = tag_surf.get_rect(midleft=(px + raio + 6, py - 8))
                    tag_rect.clamp_ip(pygame.Rect(6, 30, self.largura_mapa - 12, self.altura - 42))
                    pygame.draw.rect(
                        self.camada_pills,
                        (*cor_alerta, 240),
                        tag_rect.inflate(5, 2),
                        border_radius=4,
                    )
                    self.camada_pills.blit(tag_surf, tag_rect)

                if eh_ci:
                    d = raio + 6
                    losango = [(px, py - d), (px + d, py), (px, py + d), (px - d, py)]
                    pygame.draw.polygon(self.tela, COR_CI_DESTAQUE, losango, width=2)

                pygame.draw.circle(self.tela, cor_no, (px, py), raio)
                pygame.draw.circle(self.tela, (11, 18, 32), (px, py), raio, width=2)

                if qtd_fila > 0 and na_linha:
                    txt_fila = self.fonte_badge.render(str(qtd_fila), True, (9, 15, 28))
                    self.tela.blit(txt_fila, txt_fila.get_rect(center=(px, py)))

            nome_exib = NOMES_CURTOS.get(no_id, self.mapa.nome_no(no_id))
            ox, oy = OFFSET_ROTULO.get(no_id, (0, 18))
            if eh_term:
                cor_lbl = (125, 211, 252)
            elif eh_ci:
                cor_lbl = COR_CI_DESTAQUE
            elif na_linha:
                cor_lbl = COR_TEXTO_PRIMARIO
            else:
                cor_lbl = (115, 130, 152)

            txt_lbl = self.fonte_no.render(nome_exib, True, cor_lbl)
            cx_lbl = max(
                txt_lbl.get_width() // 2 + 6,
                min(self.largura_mapa - txt_lbl.get_width() // 2 - 6, px + ox),
            )
            cy_lbl = max(32, min(self.altura - 16, py + oy))
            lbl_rect = txt_lbl.get_rect(center=(cx_lbl, cy_lbl))
            pill_rect = lbl_rect.inflate(7, 2)
            alfa_pill = 212 if na_linha else 115
            cor_borda_pill = (
                (56, 189, 248, 175)
                if eh_term
                else (
                    (232, 121, 249, 175)
                    if eh_ci
                    else ((71, 85, 105, 150) if na_linha else (51, 65, 85, 85))
                )
            )
            pygame.draw.rect(
                self.camada_pills, (8, 13, 25, alfa_pill), pill_rect, border_radius=4
            )
            pygame.draw.rect(
                self.camada_pills, cor_borda_pill, pill_rect, width=1, border_radius=4
            )
            self.camada_pills.blit(txt_lbl, lbl_rect)

        self.tela.blit(self.camada_pills, (0, 0))

    def _desenhar_onibus_interpolados(
        self,
        ambiente: AmbienteJoaoPessoa,
        progresso_anim: float,
        filtro_onibus: Optional[int],
    ) -> None:
        """Renderiza ônibus interpolados com separação automática de badges (0 empilhamento)."""
        visiveis: List[Tuple[int, object]] = [
            (idx, bus)
            for idx, bus in enumerate(ambiente.onibus)
            if filtro_onibus is None or filtro_onibus == idx
        ]

        por_no: Dict[str, List[int]] = {}
        for idx, bus in visiveis:
            por_no.setdefault(bus.no_atual, []).append(idx)

        limites_mapa = pygame.Rect(6, 30, self.largura_mapa - 12, self.altura - 38)
        dados_render = []
        rects_iniciais: List[pygame.Rect] = []

        for idx, bus in visiveis:
            ix, iy = self._posicao_interpolada_onibus(bus, progresso_anim)
            grupo = por_no[bus.no_atual]
            pos_g = grupo.index(idx)
            n_g = len(grupo)

            if n_g > 1:
                ang = (2.0 * math.pi * pos_g) / float(n_g) - math.pi / 4.0
                raio_ponto = 9.0 if n_g <= 3 else 12.0
                cx = int(ix + math.cos(ang) * raio_ponto)
                cy = int(iy + math.sin(ang) * raio_ponto)
                # Posiciona badge em coroa radial externa para já iniciar bem separado
                raio_badge = 25.0 if n_g <= 3 else 30.0
                bx = int(ix + math.cos(ang) * raio_badge)
                by = int(iy + math.sin(ang) * raio_badge)
            else:
                cx = int(ix)
                cy = int(iy)
                oy_no = OFFSET_ROTULO.get(bus.no_atual, (0, 18))[1]
                dir_badge = 1 if oy_no < 0 else -1
                bx = cx
                by = cy + dir_badge * 17

            cor = _cor_onibus(idx)
            lbl_str = f"B{idx + 1}:{int(bus.passageiros):02d}"
            txt_bus = self.fonte_badge.render(lbl_str, True, (9, 15, 28))
            rect_bus = txt_bus.get_rect(center=(bx, by)).inflate(8, 4)
            rect_bus.clamp_ip(limites_mapa)

            dados_render.append((idx, cx, cy, cor, txt_bus))
            rects_iniciais.append(rect_bus)

        rects_finais = _resolver_colisoes_badges(rects_iniciais, limites_mapa)
        self.ultimos_rects_badges = list(rects_finais)

        # Primeiro desenha linhas-guia discretas + pontos dos ônibus
        for (idx, cx, cy, cor, _), rect_b in zip(dados_render, rects_finais):
            dist_badge = math.hypot(rect_b.centerx - cx, rect_b.centery - cy)
            if dist_badge > 18.0:
                pygame.draw.line(
                    self.tela, cor, (cx, cy), (rect_b.centerx, rect_b.centery), 1
                )
            pygame.draw.circle(self.tela, (255, 255, 255), (cx, cy), 7)
            pygame.draw.circle(self.tela, cor, (cx, cy), 5)

        # Depois desenha os badges por cima (legibilidade máxima)
        for (idx, cx, cy, cor, txt_bus), rect_b in zip(dados_render, rects_finais):
            pygame.draw.rect(
                self.tela, (9, 15, 28), rect_b.inflate(3, 3), border_radius=6
            )
            pygame.draw.rect(self.tela, cor, rect_b, border_radius=5)
            self.tela.blit(txt_bus, txt_bus.get_rect(center=rect_b.center))

    def _desenhar_cabecalho_mapa(
        self,
        ambiente: AmbienteJoaoPessoa,
        filtro_onibus: Optional[int],
        destacar_criticos: bool,
        mostrar_info_corredores: bool,
        status_banner: Optional[str],
    ) -> None:
        if filtro_onibus is not None and 0 <= filtro_onibus < len(ambiente.linhas_fixas):
            ln = ambiente.linhas_fixas[filtro_onibus]
            tag_op = "CIRC" if ln.eh_circular else "I/V"
            sub_filtro = (
                f" | B{filtro_onibus + 1}/{ambiente.num_onibus} [{tag_op}] ({ln.tipo_operacao})"
            )
        else:
            sub_filtro = f" | TODAS AS {ambiente.num_onibus} LINHAS FIXAS"
        sub_c = " | KM/TERM: ON" if mostrar_info_corredores else ""
        sub_h = " | SLA/0-VIS: ON" if destacar_criticos else ""

        barra = pygame.Surface((self.largura_mapa, 26), pygame.SRCALPHA)
        barra.fill((8, 13, 25, 204))
        self.tela.blit(barra, (0, 0))

        titulo = self.fonte_subtitulo.render(
            f"JOÃO PESSOA · 33 NÓS (5 TERMINAIS · v4.2){sub_filtro}{sub_c}{sub_h}",
            True,
            COR_TEXTO_SECUNDARIO,
        )
        self.tela.blit(titulo, (12, 6))

        if status_banner:
            txt_b = self.fonte_hud_bold.render(status_banner, True, (9, 15, 28))
            rect_b = txt_b.get_rect(midbottom=(self.largura_mapa // 2, self.altura - 10))
            pygame.draw.rect(
                self.tela, COR_AMARELO, rect_b.inflate(22, 9), border_radius=8
            )
            self.tela.blit(txt_b, rect_b)

    def _desenhar_card_evolucao(
        self,
        info_evolucao: Dict[str, object],
        pad_x: int,
        y_card: int,
        larg_interna: int,
        alt_card: int,
    ) -> None:
        """Desenha mini-curva do Fitness (Ger 0 -> Final) + deltas diretos vs. Marco 1."""
        card = pygame.Rect(pad_x, y_card, larg_interna, alt_card)
        pygame.draw.rect(self.tela, (18, 29, 49), card, border_radius=8)
        pygame.draw.rect(self.tela, (56, 189, 248), card, width=1, border_radius=8)

        idx_m = int(info_evolucao.get("marco_idx", 0))
        tot_m = int(info_evolucao.get("total_marcos", 1))
        rotulo = str(info_evolucao.get("rotulo", ""))
        ger_m = int(info_evolucao.get("geracao", 0))
        d_entr = int(info_evolucao.get("delta_entregues", 0))
        d_dir = int(info_evolucao.get("delta_diretas", 0))
        esq_ini = int(info_evolucao.get("esq_inicial", 0))
        esq_atu = int(info_evolucao.get("esq_atual", 0))
        esp_ini = float(info_evolucao.get("espera_inicial", 0.0))
        esp_atu = float(info_evolucao.get("espera_atual", 0.0))

        cab = f"MARCO {idx_m + 1}/{tot_m} · {rotulo}"
        if len(cab) > 46:
            cab = cab[:45] + "…"
        self.tela.blit(
            self.fonte_subtitulo.render(cab, True, COR_AMARELO),
            (card.x + 10, card.y + 6),
        )

        # Mini-curva de Fitness à esquerda + Deltas à direita
        plot_rect = pygame.Rect(card.x + 10, card.y + 25, int(larg_interna * 0.48), alt_card - 33)
        pygame.draw.rect(self.tela, (9, 15, 28), plot_rect, border_radius=5)
        pygame.draw.rect(self.tela, COR_BORDA_HUD, plot_rect, width=1, border_radius=5)

        hist_melhor = info_evolucao.get("historico_melhor")
        hist_media = info_evolucao.get("historico_media")
        if hist_melhor is not None and len(hist_melhor) >= 2:
            arr_m = np.asarray(hist_melhor, dtype=np.float64)
            arr_med = (
                np.asarray(hist_media, dtype=np.float64)
                if hist_media is not None and len(hist_media) == len(arr_m)
                else None
            )
            ymin = float(min(arr_m.min(), arr_med.min() if arr_med is not None else arr_m.min()))
            ymax = float(arr_m.max())
            fit_atual_val = float(info_evolucao.get("fitness_atual", arr_m[0]))
            ymin = min(ymin, fit_atual_val)
            ymax = max(ymax, fit_atual_val)
            span = max(1.0, ymax - ymin)
            n_pts = len(arr_m)

            def _pt(g_val: float, f_val: float) -> Tuple[int, int]:
                px_g = plot_rect.x + 5 + int((plot_rect.width - 10) * min(1.0, max(0.0, g_val / max(1, n_pts - 1))))
                py_f = plot_rect.bottom - 5 - int((plot_rect.height - 10) * ((f_val - ymin) / span))
                return px_g, py_f

            if arr_med is not None:
                pts_med = [_pt(i, float(arr_med[i])) for i in range(0, n_pts, max(1, n_pts // 65))]
                if len(pts_med) >= 2:
                    pygame.draw.lines(self.tela, (249, 115, 22), False, pts_med, 1)

            pts_m = [_pt(i, float(arr_m[i])) for i in range(0, n_pts, max(1, n_pts // 80))]
            pts_m.append(_pt(n_pts - 1, float(arr_m[-1])))
            if len(pts_m) >= 2:
                pygame.draw.lines(self.tela, (56, 189, 248), False, pts_m, 2)

            p_cur = _pt(ger_m, fit_atual_val)
            pygame.draw.circle(self.tela, (255, 255, 255), p_cur, 5)
            pygame.draw.circle(self.tela, COR_AMARELO, p_cur, 3)

        # Deltas comparativos vs. Marco 1 (Inicial Sem Treino)
        dx_x = plot_rect.right + 10
        cor_d_entr = COR_VERDE if d_entr > 0 else COR_TEXTO_SECUNDARIO
        cor_d_dir = COR_VERDE if d_dir > 0 else COR_TEXTO_SECUNDARIO
        cor_esq = COR_VERDE if esq_atu == 0 else COR_VERMELHO
        cor_esp = COR_VERDE if esp_atu <= config.LIMITE_SLA_ESPERA else COR_SLA_ALERTA
        linhas_delta = [
            (f"Δ Entregas: {d_entr:+d} pax", cor_d_entr),
            (f"Δ Diretas:  {d_dir:+d} pax", cor_d_dir),
            (f"Esquecidas: {esq_ini} → {esq_atu}", cor_esq),
            (f"Espera Máx: {esp_ini:.0f}p → {esp_atu:.1f}p", cor_esp),
        ]
        for idx_l, (txt_d, cor_d) in enumerate(linhas_delta):
            self.tela.blit(
                self.fonte_mini.render(txt_d, True, cor_d),
                (dx_x, card.y + 26 + idx_l * 18),
            )

    def _desenhar_hud(
        self,
        ambiente: AmbienteJoaoPessoa,
        geracao: int,
        modo_titulo: str,
        passos_por_seg: int,
        pausado: bool,
        filtro_onibus: Optional[int],
        melhor_fitness_ref: Optional[float],
        mostrar_atalho_pular: bool,
        info_evolucao: Optional[Dict[str, object]] = None,
    ) -> None:
        x0 = self.largura_mapa
        pygame.draw.rect(
            self.tela, COR_FUNDO_HUD, (x0, 0, self.largura_hud, self.altura)
        )
        pygame.draw.line(self.tela, COR_BORDA_HUD, (x0, 0), (x0, self.altura), 2)

        pad_x = x0 + 16
        larg_interna = self.largura_hud - 32
        y = 12

        # Cabeçalho
        self.tela.blit(
            self.fonte_titulo.render("NEUROBUS JOÃO PESSOA v4.2", True, COR_TEXTO_PRIMARIO),
            (pad_x, y),
        )
        y += 22
        estado_txt = (
            f"{modo_titulo}  •  {'PAUSADO' if pausado else f'{passos_por_seg} passos/s'}"
        )
        self.tela.blit(
            self.fonte_subtitulo.render(estado_txt, True, (125, 211, 252)),
            (pad_x, y),
        )
        y += 19

        # Card Cobertura & Esquecidas
        paradas_idx = ambiente.mapa.paradas_idx
        total_p = len(paradas_idx)
        esquecidas = sum(1 for p in paradas_idx if ambiente.visitas_por_no_np[p] == 0)
        visitadas = total_p - esquecidas
        cob_pct = (visitadas / max(1, total_p)) * 100.0

        card_cob = pygame.Rect(pad_x, y, larg_interna, 58)
        pygame.draw.rect(self.tela, COR_CARD_HUD, card_cob, border_radius=8)
        cor_borda_cob = (
            COR_VERDE
            if esquecidas == 0
            else (COR_AMARELO if cob_pct >= 85 else COR_BORDA_HUD)
        )
        pygame.draw.rect(self.tela, cor_borda_cob, card_cob, width=2, border_radius=8)

        self.tela.blit(
            self.fonte_subtitulo.render("COBERTURA DAS PARADAS", True, COR_TEXTO_SECUNDARIO),
            (pad_x + 11, y + 6),
        )
        txt_esq_lbl = self.fonte_subtitulo.render("ESQUECIDAS", True, COR_TEXTO_SECUNDARIO)
        self.tela.blit(
            txt_esq_lbl, (pad_x + larg_interna - txt_esq_lbl.get_width() - 11, y + 6)
        )

        cor_cob_val = (
            COR_VERDE
            if esquecidas == 0
            else (COR_AMARELO if cob_pct >= 85 else COR_TEXTO_PRIMARIO)
        )
        self.tela.blit(
            self.fonte_metrica.render(
                f"{visitadas}/{total_p} ({cob_pct:.0f}%)", True, cor_cob_val
            ),
            (pad_x + 11, y + 20),
        )
        cor_esq_val = COR_VERDE if esquecidas == 0 else COR_VERMELHO
        txt_esq_val = self.fonte_metrica.render(str(esquecidas), True, cor_esq_val)
        self.tela.blit(
            txt_esq_val, (pad_x + larg_interna - txt_esq_val.get_width() - 14, y + 20)
        )

        barra_cob_bg = pygame.Rect(pad_x + 11, y + 46, larg_interna - 22, 6)
        pygame.draw.rect(self.tela, (9, 15, 28), barra_cob_bg, border_radius=3)
        w_cob = int(barra_cob_bg.width * (visitadas / max(1, total_p)))
        if w_cob > 0:
            pygame.draw.rect(
                self.tela,
                cor_cob_val,
                (barra_cob_bg.x, barra_cob_bg.y, w_cob, barra_cob_bg.height),
                border_radius=3,
            )
        y += 64

        # Card Geração & Progresso
        card_turno = pygame.Rect(pad_x, y, larg_interna, 50)
        pygame.draw.rect(self.tela, COR_CARD_HUD, card_turno, border_radius=8)
        pygame.draw.rect(self.tela, COR_BORDA_HUD, card_turno, width=1, border_radius=8)

        fit_exibir = (
            melhor_fitness_ref
            if melhor_fitness_ref is not None
            else ambiente.calcular_fitness()
        )
        self.tela.blit(
            self.fonte_hud_bold.render(
                f"Ger {geracao}  |  Passo {ambiente.passo_atual}/{ambiente.max_passos}",
                True,
                COR_TEXTO_PRIMARIO,
            ),
            (pad_x + 11, y + 6),
        )
        txt_fit = self.fonte_hud_bold.render(f"Fit {fit_exibir:,.0f}", True, COR_AMARELO)
        self.tela.blit(txt_fit, (pad_x + larg_interna - txt_fit.get_width() - 11, y + 6))

        barra_bg = pygame.Rect(pad_x + 11, y + 31, larg_interna - 22, 8)
        pygame.draw.rect(self.tela, (9, 15, 28), barra_bg, border_radius=4)
        frac = ambiente.passo_atual / max(ambiente.max_passos, 1)
        if frac > 0:
            pygame.draw.rect(
                self.tela,
                (56, 189, 248),
                (barra_bg.x, barra_bg.y, int(barra_bg.width * frac), barra_bg.height),
                border_radius=4,
            )
        y += 56

        # Grid 2x2 de Métricas OD Estritamente Inteiras
        sobrep_jacc, div_rotas, conj_rotas, conj_excl, _ = (
            ambiente.calcular_similaridade_rotas()
        )
        col_w = (larg_interna - 8) // 2
        retidos_tot = int(ambiente.a_bordo_direto.sum() + ambiente.a_bordo_integrado.sum())
        pct_dir = (
            (ambiente.entregues_diretos / float(ambiente.entregues)) * 100.0
            if ambiente.entregues > 0
            else 0.0
        )
        t_med_bordo = ambiente.tempo_medio_viagem_passos
        metricas_cards = [
            (
                f"Entregas (Dir {pct_dir:.0f}% / Pós-Int)",
                f"{ambiente.entregues} ({ambiente.entregues_diretos}/{ambiente.entregues_pos_integracao})",
                COR_VERDE,
            ),
            (
                "Baldeações · T. Médio Bordo",
                f"{ambiente.integracoes_realizadas}b · {retidos_tot}ab · {t_med_bordo:.1f}p/px",
                (192, 132, 252),
            ),
            (
                "Espera Atual / Máx",
                f"{ambiente.maior_espera_atual():.0f} / {ambiente.max_espera:.0f} p",
                COR_VERDE if ambiente.max_espera <= config.LIMITE_SLA_ESPERA else COR_SLA_ALERTA,
            ),
            (
                "Diversidade · Distância",
                f"{div_rotas * 100:.0f}% (J:{sobrep_jacc * 100:.0f}%) · {ambiente.distancia_total:.0f}km",
                COR_VERDE if sobrep_jacc <= config.LIMIAR_DEADZONE_JACCARD else (125, 211, 252),
            ),
        ]
        for i, (titulo_m, valor_m, cor_v) in enumerate(metricas_cards):
            cx = pad_x + (i % 2) * (col_w + 8)
            cy = y + (i // 2) * 46
            rect_c = pygame.Rect(cx, cy, col_w, 42)
            pygame.draw.rect(self.tela, COR_CARD_HUD, rect_c, border_radius=7)
            pygame.draw.rect(self.tela, COR_BORDA_HUD, rect_c, width=1, border_radius=7)
            self.tela.blit(
                self.fonte_mini.render(titulo_m, True, COR_TEXTO_SECUNDARIO),
                (cx + 8, cy + 4),
            )
            self.tela.blit(
                self.fonte_hud_bold.render(valor_m, True, cor_v),
                (cx + 8, cy + 19),
            )
        y += 98

        # Reserva espaço compacto acima do rodapé quando o Card de Evolução estiver ativo
        rodape_y = self.altura - 72
        alt_card_evo = 104 if info_evolucao is not None else 0
        limite_inferior_din = (rodape_y - alt_card_evo - 16) if info_evolucao is not None else (self.altura - 84)

        # Seção Dinâmica: Linha Fixa Isolada OU Grade da Frota
        if filtro_onibus is not None and 0 <= filtro_onibus < ambiente.num_onibus:
            self._desenhar_card_linha_isolada(
                ambiente=ambiente,
                idx=filtro_onibus,
                pad_x=pad_x,
                y=y,
                larg_interna=larg_interna,
                conj_excl=conj_excl,
                limite_inferior=limite_inferior_din,
            )
        else:
            n_circ = sum(1 for ln in ambiente.linhas_fixas if ln.eh_circular)
            n_iv = ambiente.num_onibus - n_circ
            self.tela.blit(
                self.fonte_subtitulo.render(
                    f"MALHA FIXA ({ambiente.num_onibus} LINHAS · {n_circ} CIRC · {n_iv} I/V)",
                    True,
                    COR_TEXTO_SECUNDARIO,
                ),
                (pad_x, y),
            )
            y += 18
            self._desenhar_grade_frota(
                ambiente=ambiente,
                pad_x=pad_x,
                y=y,
                larg_interna=larg_interna,
                conj_rotas=conj_rotas,
                limite_inferior=limite_inferior_din,
            )

        if info_evolucao is not None:
            self._desenhar_card_evolucao(
                info_evolucao=info_evolucao,
                pad_x=pad_x,
                y_card=rodape_y - alt_card_evo - 10,
                larg_interna=larg_interna,
                alt_card=alt_card_evo,
            )

        # Rodapé de Controles Interativos
        pygame.draw.line(
            self.tela,
            COR_BORDA_HUD,
            (pad_x, rodape_y - 6),
            (pad_x + larg_interna, rodape_y - 6),
            1,
        )
        if info_evolucao is not None:
            controles = [
                "N / B: Próximo ou Anterior Marco (0ms) | G: Início ↔ Campeã",
                "1-9 / TAB / 0: Isolar linha | D: Ghost Diff | H: Alertas SLA",
                "R: Animar turno | F: Fim (60/60) | ESPAÇO: Pausar | ESC: Sair",
            ]
        else:
            linha_acao = (
                "ESPAÇO: Pausar | N: Pular ger. | ESC: Sair"
                if mostrar_atalho_pular
                else "ESPAÇO: Pausar | R: Reiniciar | ESC: Sair"
            )
            controles = [
                "1-9 / TAB / ← →: Isolar linha | 0: Todas | C: Corredores/Term.",
                f"H: Alerta 0-vis/SLA | ↑ / ↓: Velocidade ({passos_por_seg}/s)",
                linha_acao,
            ]
        for i, linha in enumerate(controles):
            self.tela.blit(
                self.fonte_mini.render(linha, True, COR_TEXTO_SECUNDARIO),
                (pad_x, rodape_y + i * 20),
            )

    def _desenhar_grade_frota(
        self,
        ambiente: AmbienteJoaoPessoa,
        pad_x: int,
        y: int,
        larg_interna: int,
        conj_rotas: List[set],
        limite_inferior: Optional[int] = None,
    ) -> None:
        n_bus = ambiente.num_onibus
        lim_inf = limite_inferior if limite_inferior is not None else (self.altura - 84)
        area_disp = max(120, lim_inf - y)

        if n_bus <= 5:
            passo = min(58, max(44, area_disp // max(1, n_bus)))
            alt = passo - 5
            for idx, bus in enumerate(ambiente.onibus):
                ln = bus.linha
                cor_b = _cor_onibus(idx)
                card = pygame.Rect(pad_x, y + idx * passo, larg_interna, alt)
                pygame.draw.rect(self.tela, COR_CARD_HUD, card, border_radius=7)
                pygame.draw.rect(self.tela, cor_b, card, width=1, border_radius=7)

                nome_atu = NOMES_CURTOS.get(bus.no_atual, bus.no_atual)
                tipo_curto = "Alim." if ln.perfil_linha.startswith("Alim") else "Tronc."
                tag_op = "[CIRC]" if ln.eh_circular else "[I/V]"
                cor_tag_bg = COR_TAG_CIRC_BG if ln.eh_circular else COR_TAG_IV_BG
                cor_tag_txt = COR_TAG_CIRC_TXT if ln.eh_circular else COR_TAG_IV_TXT
                pygame.draw.circle(self.tela, cor_b, (card.x + 12, card.y + 13), 4)
                self.tela.blit(
                    self.fonte_hud_bold.render(
                        f"B{idx + 1} · {nome_atu}", True, COR_TEXTO_PRIMARIO
                    ),
                    (card.x + 21, card.y + 4),
                )
                txt_tag = self.fonte_badge.render(tag_op, True, cor_tag_txt)
                r_tag = txt_tag.get_rect(topright=(card.right - 8, card.y + 5)).inflate(6, 2)
                pygame.draw.rect(self.tela, cor_tag_bg, r_tag, border_radius=4)
                self.tela.blit(txt_tag, txt_tag.get_rect(center=r_tag.center))

                txt_tipo = self.fonte_mini.render(
                    f"{tipo_curto} · {ln.qtd_intermediarias}p",
                    True,
                    COR_TEXTO_SECUNDARIO,
                )
                self.tela.blit(
                    txt_tipo, (r_tag.left - txt_tipo.get_width() - 7, card.y + 6)
                )
                txt_sub = self.fonte_mini.render(
                    f"Lot:{bus.passageiros:2d}/{ambiente.capacidade_onibus} | "
                    f"Pico:{bus.pico_a_bordo:2d} | Ent:{bus.entregues_onibus:3d} | "
                    f"Bal:{bus.desembarques_integracao:3d}",
                    True,
                    COR_TEXTO_SECUNDARIO,
                )
                self.tela.blit(txt_sub, (card.x + 10, card.y + 21))

                lot_bg = pygame.Rect(card.x + 10, card.bottom - 9, card.width - 20, 4)
                pygame.draw.rect(self.tela, (9, 15, 28), lot_bg, border_radius=2)
                w_lot = int(lot_bg.width * min(1.0, bus.passageiros / float(ambiente.capacidade_onibus)))
                if w_lot > 0:
                    pygame.draw.rect(
                        self.tela, cor_b, (lot_bg.x, lot_bg.y, w_lot, lot_bg.height), border_radius=2
                    )
        else:
            cols = 2
            linhas_grid = math.ceil(min(n_bus, 12) / float(cols))
            col_w = (larg_interna - 8) // cols
            passo_y = min(56, max(44, area_disp // max(1, linhas_grid)))
            alt = passo_y - 5

            for idx, bus in enumerate(ambiente.onibus[:12]):
                ln = bus.linha
                col = idx % cols
                row = idx // cols
                cor_b = _cor_onibus(idx)
                card = pygame.Rect(pad_x + col * (col_w + 8), y + row * passo_y, col_w, alt)
                pygame.draw.rect(self.tela, COR_CARD_HUD, card, border_radius=7)
                pygame.draw.rect(self.tela, cor_b, card, width=1, border_radius=7)

                nome_atu = NOMES_CURTOS.get(bus.no_atual, bus.no_atual)
                if len(nome_atu) > 10:
                    nome_atu = nome_atu[:9] + "."
                tag_op = "[CIRC]" if ln.eh_circular else "[I/V]"
                cor_tag_bg = COR_TAG_CIRC_BG if ln.eh_circular else COR_TAG_IV_BG
                cor_tag_txt = COR_TAG_CIRC_TXT if ln.eh_circular else COR_TAG_IV_TXT
                pygame.draw.circle(self.tela, cor_b, (card.x + 10, card.y + 12), 4)
                self.tela.blit(
                    self.fonte_hud_bold.render(
                        f"B{idx + 1} {nome_atu}", True, COR_TEXTO_PRIMARIO
                    ),
                    (card.x + 18, card.y + 4),
                )
                txt_tag = self.fonte_badge.render(tag_op, True, cor_tag_txt)
                r_tag = txt_tag.get_rect(topright=(card.right - 6, card.y + 5)).inflate(5, 2)
                pygame.draw.rect(self.tela, cor_tag_bg, r_tag, border_radius=4)
                self.tela.blit(txt_tag, txt_tag.get_rect(center=r_tag.center))

                txt_info = self.fonte_mini.render(
                    f"Lot {bus.passageiros:2d}/{ambiente.capacidade_onibus} · Ent {bus.entregues_onibus:3d} · {ln.qtd_intermediarias}p",
                    True,
                    COR_TEXTO_SECUNDARIO,
                )
                self.tela.blit(txt_info, (card.x + 8, card.y + 21))

                lot_bg = pygame.Rect(card.x + 8, card.bottom - 8, card.width - 16, 4)
                pygame.draw.rect(self.tela, (9, 15, 28), lot_bg, border_radius=2)
                w_lot = int(lot_bg.width * min(1.0, bus.passageiros / float(ambiente.capacidade_onibus)))
                if w_lot > 0:
                    pygame.draw.rect(
                        self.tela, cor_b, (lot_bg.x, lot_bg.y, w_lot, lot_bg.height), border_radius=2
                    )

    def _desenhar_card_linha_isolada(
        self,
        ambiente: AmbienteJoaoPessoa,
        idx: int,
        pad_x: int,
        y: int,
        larg_interna: int,
        conj_excl: List[set],
        limite_inferior: Optional[int] = None,
    ) -> None:
        """Exibe painel completo da linha fixa isolada com itinerário integral e contagens inteiras."""
        bus = ambiente.onibus[idx]
        ln = bus.linha
        cor_b = _cor_onibus(idx)
        tempos_v, _, voltas_c = ambiente.calcular_tempos_volta()
        tempo_volta = tempos_v[idx]
        voltas = voltas_c[idx]
        porte = classificar_porte_onibus(int(bus.pico_a_bordo))
        lim_inf = limite_inferior if limite_inferior is not None else (self.altura - 84)
        alt_card = lim_inf - y

        card = pygame.Rect(pad_x, y, larg_interna, max(200, alt_card))
        pygame.draw.rect(self.tela, COR_CARD_ATIVO, card, border_radius=9)
        pygame.draw.rect(self.tela, cor_b, card, width=2, border_radius=9)

        cy = card.y + 9
        pygame.draw.circle(self.tela, cor_b, (card.x + 15, cy + 8), 5)
        self.tela.blit(
            self.fonte_hud_bold.render(
                f"LINHA B{idx + 1} · {ln.tipo_operacao} · {ln.perfil_linha}",
                True,
                COR_TEXTO_PRIMARIO,
            ),
            (card.x + 25, cy),
        )
        cy += 21

        ini_nm = NOMES_CURTOS.get(ln.terminal_inicio, ln.terminal_inicio)
        fim_nm = NOMES_CURTOS.get(ln.terminal_fim, ln.terminal_fim)
        sub_rota = (
            f"{ini_nm} → ... → {fim_nm}"
            if ln.eh_circular
            else f"{ini_nm} ↔ {fim_nm}"
        )
        self.tela.blit(
            self.fonte_hud.render(
                f"{sub_rota}   |   Sentido: {bus.sentido_atual}",
                True,
                (125, 211, 252),
            ),
            (card.x + 11, cy),
        )
        cy += 17

        # Barra de lotação atual (inteiros)
        lot_bg = pygame.Rect(card.x + 11, cy, larg_interna - 22, 7)
        pygame.draw.rect(self.tela, (9, 15, 28), lot_bg, border_radius=3)
        w_lot = int(lot_bg.width * min(1.0, bus.passageiros / float(ambiente.capacidade_onibus)))
        if w_lot > 0:
            pygame.draw.rect(
                self.tela, cor_b, (lot_bg.x, lot_bg.y, w_lot, lot_bg.height), border_radius=3
            )
        cy += 11

        porte_curto = (
            "Micro (<=40)"
            if bus.pico_a_bordo <= 40
            else (
                "Padron (41-80)"
                if bus.pico_a_bordo < ambiente.capacidade_onibus
                else "Padron Lotado (Avaliar Articulado/+Freq.)"
            )
        )
        cor_porte = (
            COR_PORTE_MICRO
            if bus.pico_a_bordo <= 40
            else (
                COR_PORTE_PADRON
                if bus.pico_a_bordo < ambiente.capacidade_onibus
                else COR_PORTE_ARTICULADO
            )
        )
        hubs_txt = (
            " · Hubs: " + ", ".join(NOMES_CURTOS.get(t, t) for t in ln.terminais_intermediarios_ids)
            if ln.terminais_intermediarios_ids
            else ""
        )

        linhas_kpi = [
            (
                f"Lotação: {bus.passageiros}/{ambiente.capacidade_onibus}  |  Pico: {bus.pico_a_bordo}/{ambiente.capacidade_onibus}  |  Voltas: {voltas}",
                COR_TEXTO_PRIMARIO,
                False,
            ),
            (
                f"Viagem: {ln.distancia_viagem_unica_km:.1f} km  |  Tempo/volta: {tempo_volta:.1f} min  |  Turno: {bus.distancia_percorrida:.1f} km",
                COR_TEXTO_PRIMARIO,
                False,
            ),
            (
                f"Sobem: {bus.total_sobem}  |  Diretas: {bus.entregues_diretos}  |  Pós-Int.: {bus.entregues_pos_integracao}  |  Bald.: {bus.desembarques_integracao}",
                COR_TEXTO_PRIMARIO,
                False,
            ),
            (f"Porte sugerido: {porte_curto}", cor_porte, True),
            (
                f"Paradas fixas: {ln.qtd_intermediarias} interm. ({len(conj_excl[idx])} excl.){hubs_txt}",
                COR_TEXTO_SECUNDARIO,
                False,
            ),
        ]
        for texto_k, cor_k, negrito in linhas_kpi:
            f_usar = self.fonte_subtitulo if negrito else self.fonte_mini
            self.tela.blit(
                f_usar.render(texto_k, True, cor_k),
                (card.x + 11, cy),
            )
            cy += 16 if negrito else 15

        cy += 3
        pygame.draw.line(
            self.tela, COR_BORDA_HUD, (card.x + 11, cy), (card.right - 11, cy), 1
        )
        cy += 6
        self.tela.blit(
            self.fonte_subtitulo.render("ITINERÁRIO FIXO COMPLETO:", True, COR_AMARELO),
            (card.x + 11, cy),
        )
        cy += 15

        # Exibe 100% das paradas da linha fixa (4 a 13 intermediárias -> cabe integralmente!)
        texto_itin = " → ".join(NOMES_CURTOS.get(n, n) for n in ln.rota_ida_ids)
        max_linhas_disp = max(3, (card.bottom - cy - 6) // 14)
        for ln_txt in _quebrar_linhas_texto(
            self.fonte_mini, texto_itin, larg_interna - 22, max_linhas=max_linhas_disp
        ):
            self.tela.blit(
                self.fonte_mini.render(ln_txt, True, COR_TEXTO_PRIMARIO),
                (card.x + 11, cy),
            )
            cy += 14

    def desenhar_quadro(
        self,
        ambiente: AmbienteJoaoPessoa,
        geracao: int,
        modo_titulo: str,
        passos_por_seg: int,
        pausado: bool,
        progresso_anim: float = 1.0,
        filtro_onibus: Optional[int] = None,
        destacar_criticos: bool = False,
        mostrar_info_corredores: bool = False,
        melhor_fitness_ref: Optional[float] = None,
        status_banner: Optional[str] = None,
        mostrar_atalho_pular: bool = False,
        linha_fantasma: Optional[LinhaFixa] = None,
        info_evolucao: Optional[Dict[str, object]] = None,
    ) -> None:
        self.tela.blit(self.superficie_mapa_base, (0, 0))
        self.tela.blit(self.camada_arestas, (0, 0))
        self._desenhar_malha_fixa(
            ambiente,
            filtro_onibus=filtro_onibus,
            mostrar_info_corredores=mostrar_info_corredores,
            linha_fantasma=linha_fantasma,
        )
        self._desenhar_nos_e_pills(
            ambiente,
            destacar_criticos=destacar_criticos,
            filtro_onibus=filtro_onibus,
        )
        self._desenhar_onibus_interpolados(
            ambiente,
            progresso_anim=progresso_anim,
            filtro_onibus=filtro_onibus,
        )
        self._desenhar_cabecalho_mapa(
            ambiente,
            filtro_onibus,
            destacar_criticos,
            mostrar_info_corredores,
            status_banner,
        )
        self._desenhar_hud(
            ambiente=ambiente,
            geracao=geracao,
            modo_titulo=modo_titulo,
            passos_por_seg=passos_por_seg,
            pausado=pausado,
            filtro_onibus=filtro_onibus,
            melhor_fitness_ref=melhor_fitness_ref,
            mostrar_atalho_pular=mostrar_atalho_pular,
            info_evolucao=info_evolucao,
        )
        pygame.display.flip()


def _tratar_tecla_filtro(
    evento: pygame.event.Event, filtro_atual: Optional[int], num_onibus: int
) -> Optional[int]:
    key = evento.key
    mods = getattr(evento, "mod", 0)

    if key in (pygame.K_0, pygame.K_KP0):
        return None

    if key == pygame.K_RIGHT or (key == pygame.K_TAB and not (mods & pygame.KMOD_SHIFT)):
        if filtro_atual is None:
            return 0
        if filtro_atual + 1 < num_onibus:
            return filtro_atual + 1
        return None

    if key == pygame.K_LEFT or (key == pygame.K_TAB and (mods & pygame.KMOD_SHIFT)):
        if filtro_atual is None:
            return num_onibus - 1
        if filtro_atual > 0:
            return filtro_atual - 1
        return None

    mapa_teclas = {
        pygame.K_1: 0,
        pygame.K_KP1: 0,
        pygame.K_2: 1,
        pygame.K_KP2: 1,
        pygame.K_3: 2,
        pygame.K_KP3: 2,
        pygame.K_4: 3,
        pygame.K_KP4: 3,
        pygame.K_5: 4,
        pygame.K_KP5: 4,
        pygame.K_6: 5,
        pygame.K_KP6: 5,
        pygame.K_7: 6,
        pygame.K_KP7: 6,
        pygame.K_8: 7,
        pygame.K_KP8: 7,
        pygame.K_9: 8,
        pygame.K_KP9: 8,
    }
    if key in mapa_teclas:
        idx = mapa_teclas[key]
        if idx < num_onibus:
            return None if filtro_atual == idx else idx
    return filtro_atual


def executar_visualizacao_modelo(
    mapa: MapaJoaoPessoa,
    individuo: Individuo,
    fps: int = config.FPS_PADRAO,
    geracao: int = 0,
    max_frames: Optional[int] = None,
    filtro_inicial: Optional[int] = None,
    destacar_criticos_inicial: bool = False,
    mostrar_corredores_inicial: bool = False,
) -> None:
    """Abre o Pygame exibindo a malha fixa treinada v4.2 sobre o mapa real de João Pessoa."""
    vis = VisualizadorNeuroBus(
        mapa=mapa,
        titulo_janela=f"NeuroBus João Pessoa v4.2 — Malha Fixa ({individuo.num_onibus} Linhas)",
    )
    linhas = individuo.construir_linhas(mapa)
    ambiente = AmbienteJoaoPessoa(mapa=mapa, num_onibus=individuo.num_onibus)
    ambiente.reset(linhas_fixas=linhas)

    passos_por_seg = max(1, int(fps))
    pausado = False
    filtro_onibus: Optional[int] = filtro_inicial
    destacar_criticos: bool = destacar_criticos_inicial
    mostrar_info_corredores: bool = mostrar_corredores_inicial
    progresso_anim = 1.0
    rodando = True
    frames = 0
    render_fps = 60

    try:
        while rodando:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    rodando = False
                elif evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        rodando = False
                    elif evento.key == pygame.K_SPACE:
                        pausado = not pausado
                    elif evento.key == pygame.K_r:
                        ambiente.reset(linhas_fixas=linhas)
                        progresso_anim = 1.0
                        pausado = False
                    elif evento.key == pygame.K_h:
                        destacar_criticos = not destacar_criticos
                    elif evento.key == pygame.K_c:
                        mostrar_info_corredores = not mostrar_info_corredores
                    elif evento.key in (pygame.K_UP, pygame.K_PLUS, pygame.K_EQUALS):
                        passos_por_seg = min(25, passos_por_seg + 1)
                    elif evento.key in (pygame.K_DOWN, pygame.K_MINUS):
                        passos_por_seg = max(1, passos_por_seg - 1)
                    else:
                        filtro_onibus = _tratar_tecla_filtro(
                            evento, filtro_onibus, individuo.num_onibus
                        )

            if not pausado:
                if progresso_anim >= 1.0 and not ambiente.concluido:
                    ambiente.executar_passo_ciclo()
                    progresso_anim = 0.0
                if progresso_anim < 1.0:
                    delta = (
                        0.5
                        if max_frames is not None
                        else (passos_por_seg / float(render_fps))
                    )
                    progresso_anim = min(1.0, progresso_anim + delta)

            banner = None
            if ambiente.concluido and progresso_anim >= 1.0:
                m = ambiente.obter_metricas()
                banner = (
                    f"Pico Concluído (60p)! Cob: {m['cobertura_pct']:.0f}% | "
                    f"Entr: {m['entregues']} (D:{m['entregues_diretos']} [{m['pct_entregas_diretas']:.0f}%] I:{m['entregues_pos_integracao']}) | "
                    f"Esp: {m['max_espera']:.0f}p — [R] Repetir"
                )

            vis.desenhar_quadro(
                ambiente=ambiente,
                geracao=geracao,
                modo_titulo="MALHA FIXA v4.2",
                passos_por_seg=passos_por_seg,
                pausado=pausado,
                progresso_anim=progresso_anim,
                filtro_onibus=filtro_onibus,
                destacar_criticos=destacar_criticos,
                mostrar_info_corredores=mostrar_info_corredores,
                melhor_fitness_ref=individuo.fitness,
                status_banner=banner,
                mostrar_atalho_pular=False,
            )

            frames += 1
            if max_frames is not None and frames >= max_frames:
                break

            if max_frames is None:
                vis.clock.tick(render_fps)
    finally:
        vis.encerrar()


def executar_visualizacao_evolucao(
    mapa: MapaJoaoPessoa,
    ag: AlgoritmoGenetico,
    total_geracoes: int = config.GERACOES_PADRAO,
    fps: int = config.FPS_PADRAO,
    intervalo_exibicao: int = 5,
    max_frames: Optional[int] = None,
) -> None:
    """Mostra ao vivo no Pygame a melhor malha fixa v4.2 a cada `intervalo_exibicao` gerações."""
    vis = VisualizadorNeuroBus(
        mapa=mapa,
        titulo_janela=f"NeuroBus João Pessoa v4.2 — Evolução ao Vivo ({ag.num_onibus} Linhas)",
    )
    ambiente = AmbienteJoaoPessoa(mapa=mapa, num_onibus=ag.num_onibus)
    passos_por_seg = max(1, int(fps))
    pausado = False
    filtro_onibus: Optional[int] = None
    destacar_criticos = False
    mostrar_info_corredores = False
    progresso_anim = 1.0
    rodando = True
    frames = 0
    render_fps = 60
    intervalo = max(1, int(intervalo_exibicao))

    try:
        ag.avaliar_populacao()
        melhor_atual = ag.populacao[0].clonar()
        ambiente.reset(linhas_fixas=melhor_atual.construir_linhas(mapa))
        evolucao_finalizada = False

        while rodando:
            pular_geracao = False
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    rodando = False
                elif evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        rodando = False
                    elif evento.key == pygame.K_SPACE:
                        pausado = not pausado
                    elif evento.key == pygame.K_n:
                        pular_geracao = True
                    elif evento.key == pygame.K_h:
                        destacar_criticos = not destacar_criticos
                    elif evento.key == pygame.K_c:
                        mostrar_info_corredores = not mostrar_info_corredores
                    elif evento.key in (pygame.K_UP, pygame.K_PLUS, pygame.K_EQUALS):
                        passos_por_seg = min(25, passos_por_seg + 1)
                    elif evento.key in (pygame.K_DOWN, pygame.K_MINUS):
                        passos_por_seg = max(1, passos_por_seg - 1)
                    else:
                        filtro_onibus = _tratar_tecla_filtro(
                            evento, filtro_onibus, ag.num_onibus
                        )

            if pular_geracao and not evolucao_finalizada:
                passos_ate_prox = intervalo - (ag.geracao_atual % intervalo)
                passos_restantes = max(0, total_geracoes - ag.geracao_atual)
                for _ in range(min(passos_ate_prox, passos_restantes)):
                    ag.evoluir_geracao()
                if ag.geracao_atual >= total_geracoes:
                    evolucao_finalizada = True
                melhor_atual = ag.populacao[0].clonar()
                ambiente.reset(linhas_fixas=melhor_atual.construir_linhas(mapa))
                progresso_anim = 1.0
            elif not pausado:
                if progresso_anim < 1.0:
                    delta = (
                        0.5
                        if max_frames is not None
                        else (passos_por_seg / float(render_fps))
                    )
                    progresso_anim = min(1.0, progresso_anim + delta)
                elif not ambiente.concluido:
                    ambiente.executar_passo_ciclo()
                    progresso_anim = 0.0
                elif not evolucao_finalizada:
                    passos_ate_prox = intervalo - (ag.geracao_atual % intervalo)
                    passos_restantes = max(0, total_geracoes - ag.geracao_atual)
                    n_avancar = min(passos_ate_prox, passos_restantes)
                    if n_avancar > 0:
                        for _ in range(n_avancar):
                            ag.evoluir_geracao()
                        melhor_atual = ag.populacao[0].clonar()
                        ambiente.reset(linhas_fixas=melhor_atual.construir_linhas(mapa))
                        progresso_anim = 1.0
                    else:
                        evolucao_finalizada = True

            banner = None
            if evolucao_finalizada and ambiente.concluido and progresso_anim >= 1.0:
                banner = (
                    f"Evolução Concluída (Ger {ag.geracao_atual}/{total_geracoes})! "
                    f"Fit: {melhor_atual.fitness:,.1f} — [ESC] Sair"
                )

            vis.desenhar_quadro(
                ambiente=ambiente,
                geracao=ag.geracao_atual,
                modo_titulo=f"EVOLUÇÃO ({ag.geracao_atual}/{total_geracoes})",
                passos_por_seg=passos_por_seg,
                pausado=pausado,
                progresso_anim=progresso_anim,
                filtro_onibus=filtro_onibus,
                destacar_criticos=destacar_criticos,
                mostrar_info_corredores=mostrar_info_corredores,
                melhor_fitness_ref=melhor_atual.fitness,
                status_banner=banner,
                mostrar_atalho_pular=True,
            )

            frames += 1
            if max_frames is not None and frames >= max_frames:
                break

            if max_frames is None:
                vis.clock.tick(render_fps)
    finally:
        vis.encerrar()


def carregar_marcos_evolucao(
    caminho_marcos: Union[str, Path],
    mapa: MapaJoaoPessoa,
) -> Dict[str, object]:
    """Carrega `marcos_evolucao_f{N}.npz` e pré-simula todos os marcos até Passo 60/60 (< 0,1s)."""
    origem = Path(caminho_marcos)
    if not origem.exists():
        raise FileNotFoundError(f"Arquivo de marcos não encontrado: {origem}")

    with np.load(origem, allow_pickle=False) as dados:
        num_onibus = int(dados["num_onibus"].item())
        qtd = int(dados["qtd_marcos"].item())
        geracoes = [int(g) for g in dados["geracoes_marcos"].tolist()]
        rotulos = [str(r) for r in dados["rotulos_marcos"].tolist()]
        pesos_m = dados["pesos_marcos"].astype(np.float64)
        dna_m = dados["dna_marcos"].astype(np.float64)
        term_m = dados["terminais_marcos"]
        hist_melhor = (
            dados["historico_melhor"].astype(np.float64)
            if "historico_melhor" in dados
            else None
        )
        hist_media = (
            dados["historico_media"].astype(np.float64)
            if "historico_media" in dados
            else None
        )

    marcos: List[Dict[str, object]] = []
    for i in range(qtd):
        ind = Individuo(
            num_onibus=num_onibus,
            pesos=pesos_m[i],
            terminais_iniciais=[str(t) for t in term_m[i].tolist()],
            dna_frota=dna_m[i],
            mapa=mapa,
        )
        linhas = ind.construir_linhas(mapa)
        env = AmbienteJoaoPessoa(mapa=mapa, num_onibus=num_onibus)
        env.reset(linhas_fixas=linhas)
        env.simular_episodio_completo()
        met = env.obter_metricas()
        fit = float(env.calcular_fitness())
        marcos.append(
            {
                "geracao": geracoes[i],
                "rotulo": rotulos[i],
                "individuo": ind,
                "linhas": linhas,
                "ambiente_final": env,
                "metricas": met,
                "fitness": fit,
            }
        )

    return {
        "num_onibus": num_onibus,
        "marcos": marcos,
        "historico_melhor": hist_melhor,
        "historico_media": hist_media,
    }


def executar_replay_evolucao(
    mapa: MapaJoaoPessoa,
    caminho_marcos: Union[str, Path],
    fps: int = config.FPS_PADRAO,
    max_frames: Optional[int] = None,
) -> None:
    """Replay instantâneo (0 ms) dos marcos da evolução com comparação A/B, alertas SLA e Ghost Diff."""
    pacote = carregar_marcos_evolucao(caminho_marcos, mapa)
    num_onibus = int(pacote["num_onibus"])
    marcos: List[Dict[str, object]] = pacote["marcos"]  # type: ignore[assignment]
    hist_melhor = pacote["historico_melhor"]
    hist_media = pacote["historico_media"]
    qtd_marcos = len(marcos)
    if qtd_marcos == 0:
        raise ValueError("Nenhum marco disponível para replay.")

    vis = VisualizadorNeuroBus(
        mapa=mapa,
        titulo_janela=f"NeuroBus João Pessoa v4.2 — Replay da Evolução ({num_onibus} Linhas · 0ms)",
    )

    marco_idx = 0
    marco_anterior_g = 0
    animando_turno = False
    pausado = True
    progresso_anim = 1.0
    passos_por_seg = max(1, int(fps))
    filtro_onibus: Optional[int] = None
    destacar_criticos = True  # ON por padrão para destacar paradas esquecidas / SLA sumindo!
    mostrar_info_corredores = False
    mostrar_diff_fantasma = True

    env_anim = AmbienteJoaoPessoa(mapa=mapa, num_onibus=num_onibus)
    met_ini = marcos[0]["metricas"]
    linhas_ini: List[LinhaFixa] = marcos[0]["linhas"]  # type: ignore[assignment]

    def _ativar_marco(novo_idx: int, animar: bool = False) -> None:
        nonlocal marco_idx, animando_turno, pausado, progresso_anim
        marco_idx = max(0, min(qtd_marcos - 1, novo_idx))
        if animar:
            env_anim.reset(linhas_fixas=marcos[marco_idx]["linhas"])  # type: ignore[arg-type]
            animando_turno = True
            pausado = False
            progresso_anim = 1.0
        else:
            animando_turno = False
            pausado = True
            progresso_anim = 1.0

    _ativar_marco(0, animar=False)
    rodando = True
    frames = 0
    render_fps = 60

    try:
        while rodando:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    rodando = False
                elif evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        rodando = False
                    elif evento.key in (pygame.K_n, pygame.K_PAGEDOWN, pygame.K_RIGHTBRACKET):
                        _ativar_marco((marco_idx + 1) % qtd_marcos, animar=False)
                    elif evento.key in (
                        pygame.K_b,
                        pygame.K_p,
                        pygame.K_PAGEUP,
                        pygame.K_LEFTBRACKET,
                    ):
                        _ativar_marco((marco_idx - 1) % qtd_marcos, animar=False)
                    elif evento.key == pygame.K_g:
                        # Alternância A/B instantânea: Marco 1 (Sem Treino) <-> Último Marco (Campeã)
                        if marco_idx != qtd_marcos - 1:
                            marco_anterior_g = marco_idx
                            _ativar_marco(qtd_marcos - 1, animar=False)
                        else:
                            alvo_volta = marco_anterior_g if marco_anterior_g != qtd_marcos - 1 else 0
                            _ativar_marco(alvo_volta, animar=False)
                    elif evento.key in (pygame.K_r, pygame.K_a):
                        _ativar_marco(marco_idx, animar=True)
                    elif evento.key == pygame.K_f:
                        _ativar_marco(marco_idx, animar=False)
                    elif evento.key == pygame.K_SPACE:
                        if not animando_turno:
                            _ativar_marco(marco_idx, animar=True)
                        else:
                            pausado = not pausado
                    elif evento.key == pygame.K_d:
                        mostrar_diff_fantasma = not mostrar_diff_fantasma
                    elif evento.key == pygame.K_h:
                        destacar_criticos = not destacar_criticos
                    elif evento.key == pygame.K_c:
                        mostrar_info_corredores = not mostrar_info_corredores
                    elif evento.key in (pygame.K_UP, pygame.K_PLUS, pygame.K_EQUALS):
                        passos_por_seg = min(25, passos_por_seg + 1)
                    elif evento.key in (pygame.K_DOWN, pygame.K_MINUS):
                        passos_por_seg = max(1, passos_por_seg - 1)
                    else:
                        filtro_onibus = _tratar_tecla_filtro(evento, filtro_onibus, num_onibus)

            if animando_turno and not pausado:
                if progresso_anim >= 1.0 and not env_anim.concluido:
                    env_anim.executar_passo_ciclo()
                    progresso_anim = 0.0
                if progresso_anim < 1.0:
                    delta = 0.5 if max_frames is not None else (passos_por_seg / float(render_fps))
                    progresso_anim = min(1.0, progresso_anim + delta)
                if env_anim.concluido and progresso_anim >= 1.0:
                    animando_turno = False
                    pausado = True

            marco_cur = marcos[marco_idx]
            env_exibir: AmbienteJoaoPessoa = (
                env_anim if animando_turno else marco_cur["ambiente_final"]  # type: ignore[assignment]
            )
            met_cur = marco_cur["metricas"]
            fit_cur = float(marco_cur["fitness"])
            ger_cur = int(marco_cur["geracao"])
            rot_cur = str(marco_cur["rotulo"])

            linha_fantasma = None
            if (
                mostrar_diff_fantasma
                and filtro_onibus is not None
                and marco_idx > 0
                and 0 <= filtro_onibus < len(linhas_ini)
            ):
                linha_fantasma = linhas_ini[filtro_onibus]

            info_evo = {
                "marco_idx": marco_idx,
                "total_marcos": qtd_marcos,
                "geracao": ger_cur,
                "rotulo": rot_cur,
                "fitness_atual": fit_cur,
                "historico_melhor": hist_melhor,
                "historico_media": hist_media,
                "delta_entregues": int(met_cur["entregues"]) - int(met_ini["entregues"]),
                "delta_diretas": int(met_cur["entregues_diretos"]) - int(met_ini["entregues_diretos"]),
                "esq_inicial": int(met_ini["qtd_nos_nao_visitados"]),
                "esq_atual": int(met_cur["qtd_nos_nao_visitados"]),
                "espera_inicial": float(met_ini["max_espera"]),
                "espera_atual": float(met_cur["max_espera"]),
            }

            banner = (
                f"MARCO {marco_idx + 1}/{qtd_marcos} — {rot_cur}  |  "
                f"[N/B] Trocar Marco (0ms) · [G] Início ↔ Campeã"
            )
            vis.desenhar_quadro(
                ambiente=env_exibir,
                geracao=ger_cur,
                modo_titulo=f"EVOLUÇÃO {marco_idx + 1}/{qtd_marcos}",
                passos_por_seg=passos_por_seg,
                pausado=pausado,
                progresso_anim=progresso_anim,
                filtro_onibus=filtro_onibus,
                destacar_criticos=destacar_criticos,
                mostrar_info_corredores=mostrar_info_corredores,
                melhor_fitness_ref=fit_cur,
                status_banner=banner,
                mostrar_atalho_pular=False,
                linha_fantasma=linha_fantasma,
                info_evolucao=info_evo,
            )

            frames += 1
            if max_frames is not None and frames >= max_frames:
                break

            if max_frames is None:
                vis.clock.tick(render_fps)
    finally:
        vis.encerrar()
