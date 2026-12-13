"""Gera o mapa de fundo georreferenciado de João Pessoa em assets/mapa_jp.png.

Baixa tiles reais do OpenStreetMap no bounding box Web Mercator exato dos 33 nós
e aplica estilização escura limpa (estilo Dark Matter) para alto contraste no Pygame.
Em caso de falha de rede ou modo offline, gera fallback geográfico realista de João Pessoa.
"""

import argparse
from io import BytesIO
import math
from pathlib import Path
import sys
import urllib.request

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

from src import config
from src.mapa_jp import MapaJoaoPessoa

TILE_SIZE = 256
ZOOM_PADRAO = 13


def _aplicar_estilo_dark_matter(img_osm: Image.Image) -> Image.Image:
    """Converte tiles claros do OpenStreetMap para um tema escuro elegante (Dark Matter)."""
    arr = np.asarray(img_osm.convert("RGB"), dtype=np.float32) / 255.0
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    # Detecta corpos d'água (azul dominante no estilo padrão OSM: b > r + 0.08 e b > g)
    eh_agua = (b - r > 0.07) & (b > 0.55)
    # Detecta áreas verdes / reservas (Mata do Buraquinho, UFPB, parques)
    eh_verde = (g - r > 0.03) & (g - b > 0.03) & (~eh_agua)

    # Luminância invertida para destacar malha viária clara sobre fundo escuro
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    inv = 1.0 - lum

    # Base urbana escura (azul-ardósia) com ruas suaves e legíveis
    out_r = np.clip(0.065 + 0.23 * (inv ** 0.85), 0.0, 1.0)
    out_g = np.clip(0.095 + 0.27 * (inv ** 0.85), 0.0, 1.0)
    out_b = np.clip(0.155 + 0.34 * (inv ** 0.85), 0.0, 1.0)

    # Oceano Atlântico e estuário em azul-marinho profundo uniforme
    out_r = np.where(eh_agua, 0.045, out_r)
    out_g = np.where(eh_agua, 0.115, out_g)
    out_b = np.where(eh_agua, 0.205, out_b)

    # Reservas ecológicas (Mata do Buraquinho / parques) em verde-escuro discreto
    out_r = np.where(eh_verde, 0.065, out_r)
    out_g = np.where(eh_verde, 0.155, out_g)
    out_b = np.where(eh_verde, 0.135, out_b)

    dark_arr = np.stack([out_r, out_g, out_b], axis=-1)
    img_dark = Image.fromarray((dark_arr * 255.0).astype(np.uint8), mode="RGB")
    return ImageEnhance.Contrast(img_dark).enhance(1.12)


def baixar_mapa_tiles(
    mapa: MapaJoaoPessoa,
    largura: int = config.LARGURA_AREA_MAPA,
    altura: int = config.JANELA_ALTURA,
    zoom: int = ZOOM_PADRAO,
) -> Image.Image:
    """Baixa tiles OSM reais, valida conteúdo, recorta no bounding box e aplica tema escuro."""
    mx0, my0, mx1, my1 = mapa.merc_bounds
    n_tiles = 2**zoom

    gx0 = mx0 * n_tiles * TILE_SIZE
    gy0 = my0 * n_tiles * TILE_SIZE
    gx1 = mx1 * n_tiles * TILE_SIZE
    gy1 = my1 * n_tiles * TILE_SIZE

    tx_min = int(math.floor(gx0 / TILE_SIZE))
    ty_min = int(math.floor(gy0 / TILE_SIZE))
    tx_max = int(math.floor(gx1 / TILE_SIZE))
    ty_max = int(math.floor(gy1 / TILE_SIZE))

    mosaic_w = (tx_max - tx_min + 1) * TILE_SIZE
    mosaic_h = (ty_max - ty_min + 1) * TILE_SIZE
    mosaico = Image.new("RGB", (mosaic_w, mosaic_h), (242, 239, 233))

    headers = {
        "User-Agent": "NeuroBusJP-UFPB-AcademicSim/3.0 (+https://openstreetmap.org)"
    }
    hashes_tiles = set()

    for ty in range(ty_min, ty_max + 1):
        for tx in range(tx_min, tx_max + 1):
            url = f"https://tile.openstreetmap.org/{zoom}/{tx}/{ty}.png"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                dados = resp.read()
            hashes_tiles.add(hash(dados))
            tile_img = Image.open(BytesIO(dados)).convert("RGB")
            mosaico.paste(tile_img, ((tx - tx_min) * TILE_SIZE, (ty - ty_min) * TILE_SIZE))

    # Rejeita respostas repetidas/placeholder (ex.: "API KEY REQUIRED")
    if len(hashes_tiles) < 3:
        raise RuntimeError("Tiles retornados parecem ser placeholders repetidos.")

    crop_box = (
        gx0 - tx_min * TILE_SIZE,
        gy0 - ty_min * TILE_SIZE,
        gx1 - tx_min * TILE_SIZE,
        gy1 - ty_min * TILE_SIZE,
    )
    recorte = mosaico.crop(crop_box).resize((largura, altura), Image.Resampling.LANCZOS)
    return _aplicar_estilo_dark_matter(recorte)


def gerar_mapa_fallback(
    mapa: MapaJoaoPessoa,
    largura: int = config.LARGURA_AREA_MAPA,
    altura: int = config.JANELA_ALTURA,
) -> Image.Image:
    """Fallback offline: gera mapa estilizado escuro com contorno costeiro real de João Pessoa."""
    img = Image.new("RGB", (largura, altura), (16, 24, 38))
    draw = ImageDraw.Draw(img, "RGBA")

    def pt(lat: float, lon: float) -> tuple[int, int]:
        return mapa.latlon_para_pixel(lat, lon, largura, altura)

    for step_lon in range(-3494, -3476, 2):
        x, _ = pt(-7.12, step_lon / 100.0)
        draw.line([(x, 0), (x, altura)], fill=(30, 44, 66, 120), width=1)
    for step_lat in range(-722, -704, 2):
        _, y = pt(step_lat / 100.0, -34.85)
        draw.line([(0, y), (largura, y)], fill=(30, 44, 66, 120), width=1)

    costa_latlon = [
        (-7.040, -34.842),
        (-7.065, -34.835),
        (-7.080, -34.830),
        (-7.098, -34.828),
        (-7.115, -34.821),
        (-7.123, -34.821),
        (-7.136, -34.815),
        (-7.148, -34.793),
        (-7.163, -34.794),
        (-7.185, -34.798),
        (-7.220, -34.802),
    ]
    costa_px = [pt(la, lo) for la, lo in costa_latlon]
    poligono_mar = costa_px + [(largura + 20, altura + 20), (largura + 20, -20)]
    draw.polygon(poligono_mar, fill=(13, 36, 62, 255))
    draw.line(costa_px, fill=(48, 108, 160, 220), width=3)

    rio_latlon = [
        (-7.040, -34.868),
        (-7.065, -34.875),
        (-7.088, -34.882),
        (-7.108, -34.895),
        (-7.120, -34.908),
        (-7.132, -34.935),
        (-7.040, -34.945),
    ]
    draw.polygon([pt(la, lo) for la, lo in rio_latlon], fill=(15, 38, 66, 225))
    draw.line([pt(la, lo) for la, lo in rio_latlon[:-1]], fill=(44, 96, 146, 180), width=2)

    mata_latlon = [
        (-7.133, -34.862),
        (-7.134, -34.851),
        (-7.146, -34.849),
        (-7.152, -34.860),
        (-7.145, -34.867),
    ]
    draw.polygon([pt(la, lo) for la, lo in mata_latlon], fill=(18, 48, 42, 165))

    vias_reais = [
        [(-7.065, -34.845), (-7.097, -34.847), (-7.129, -34.850), (-7.156, -34.874), (-7.169, -34.918)],
        [(-7.121, -34.878), (-7.120, -34.864), (-7.119, -34.849), (-7.118, -34.823)],
        [(-7.121, -34.878), (-7.138, -34.843), (-7.155, -34.844), (-7.174, -34.843), (-7.197, -34.850)],
        [(-7.118, -34.889), (-7.145, -34.892), (-7.168, -34.918)],
        [(-7.165, -34.838), (-7.162, -34.817), (-7.171, -34.805)],
    ]
    for via in vias_reais:
        draw.line([pt(la, lo) for la, lo in via], fill=(38, 54, 78, 170), width=3)

    return img


def gerar_mapa_jp(
    caminho_saida: Path = config.CAMINHO_MAPA_PNG,
    forcar_fallback: bool = False,
) -> tuple[Path, str]:
    """Gera `assets/mapa_jp.png` usando tiles OSM reais estilizados ou fallback offline."""
    mapa = MapaJoaoPessoa()
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    origem = "fallback"
    if not forcar_fallback:
        try:
            img = baixar_mapa_tiles(mapa)
            origem = "osm_dark_styled"
        except Exception as exc:
            print(f"[Aviso] Download de tiles indisponível ({exc}). Usando fallback geográfico local.")
            img = gerar_mapa_fallback(mapa)
            origem = "fallback"
    else:
        img = gerar_mapa_fallback(mapa)

    img.save(caminho_saida, format="PNG")
    return caminho_saida, origem


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Baixa ou gera o mapa de fundo georreferenciado de João Pessoa."
    )
    parser.add_argument(
        "--saida",
        type=str,
        default=str(config.CAMINHO_MAPA_PNG),
        help="Caminho de saída do PNG (padrão: assets/mapa_jp.png).",
    )
    parser.add_argument(
        "--fallback",
        action="store_true",
        help="Força geração offline estilizada sem tentar download de tiles.",
    )
    args = parser.parse_args()

    salvo, modo = gerar_mapa_jp(Path(args.saida), forcar_fallback=args.fallback)
    with Image.open(salvo) as im:
        larg, alt = im.size
    print(f"Mapa de João Pessoa salvo em: {salvo} (modo={modo}, dim={larg}x{alt})")


if __name__ == "__main__":
    main()
