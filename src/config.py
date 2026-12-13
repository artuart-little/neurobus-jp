"""Configurações centrais do simulador NeuroBus João Pessoa v4.2 (Física Operacional Realista)."""

from pathlib import Path

# =============================================================================
# Diretórios e Arquivos do Projeto
# =============================================================================
BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
CAMINHO_MAPA_PNG = ASSETS_DIR / "mapa_jp.png"
RESULTADOS_DIR = BASE_DIR / "resultados"

# =============================================================================
# 5 Terminais de Integração / Fim de Linha
# =============================================================================
TERMINAIS = ("term_bessa", "varadouro", "lagoa", "term_penha", "term_mangabeira")
TERMINAIS_SET = frozenset(TERMINAIS)

# =============================================================================
# 33 Pontos Reais de João Pessoa (5 Terminais + 28 Paradas) com Coordenadas (lat, lon)
# =============================================================================
DADOS_NOS = {
    # 5 Terminais de Integração / Fim de Linha
    "term_bessa": {
        "nome": "Terminal Bessa",
        "tipo": "Terminal",
        "lat": -7.0685,
        "lon": -34.8430,
        "regiao": "Orla Norte",
    },
    "varadouro": {
        "nome": "Terminal Varadouro",
        "tipo": "Terminal",
        "lat": -7.1180,
        "lon": -34.8895,
        "regiao": "Centro",
    },
    "lagoa": {
        "nome": "Parque da Lagoa",
        "tipo": "Terminal",
        "lat": -7.1215,
        "lon": -34.8780,
        "regiao": "Centro",
    },
    "term_penha": {
        "nome": "Terminal da Penha",
        "tipo": "Terminal",
        "lat": -7.1715,
        "lon": -34.8055,
        "regiao": "Extremo Leste",
    },
    "term_mangabeira": {
        "nome": "Terminal Mangabeira",
        "tipo": "Terminal",
        "lat": -7.1845,
        "lon": -34.8345,
        "regiao": "Sul / Mangabeira",
    },
    # Orla Norte / Leste / Extremo Leste
    "bessa": {
        "nome": "Parque Parahyba (Bessa)",
        "tipo": "Parada",
        "lat": -7.0785,
        "lon": -34.8355,
        "regiao": "Orla Norte",
    },
    "manaira_shopping": {
        "nome": "Manaíra Shopping",
        "tipo": "Parada",
        "lat": -7.0970,
        "lon": -34.8475,
        "regiao": "Orla Norte",
    },
    "retao_manaira": {
        "nome": "Retão de Manaíra",
        "tipo": "Parada",
        "lat": -7.1015,
        "lon": -34.8325,
        "regiao": "Orla Norte",
    },
    "tambau_interno": {
        "nome": "Tambaú (Interno)",
        "tipo": "Parada",
        "lat": -7.1145,
        "lon": -34.8365,
        "regiao": "Orla Norte",
    },
    "tambau_busto": {
        "nome": "Busto de Tamandaré",
        "tipo": "Parada",
        "lat": -7.1190,
        "lon": -34.8235,
        "regiao": "Orla Leste",
    },
    "cabo_branco": {
        "nome": "Orla Cabo Branco",
        "tipo": "Parada",
        "lat": -7.1325,
        "lon": -34.8195,
        "regiao": "Orla Leste",
    },
    "altiplano": {
        "nome": "Altiplano Cabo Branco",
        "tipo": "Parada",
        "lat": -7.1355,
        "lon": -34.8320,
        "regiao": "Orla Leste",
    },
    "seixas": {
        "nome": "Estação Cabo Branco / Seixas",
        "tipo": "Parada",
        "lat": -7.1488,
        "lon": -34.7975,
        "regiao": "Extremo Leste",
    },
    "penha": {
        "nome": "Praia / Santuário da Penha",
        "tipo": "Parada",
        "lat": -7.1620,
        "lon": -34.7985,
        "regiao": "Extremo Leste",
    },
    # Centro / Torre / Miramar / Jaguaribe
    "independencia": {
        "nome": "Praça da Independência",
        "tipo": "Parada",
        "lat": -7.1205,
        "lon": -34.8645,
        "regiao": "Centro",
    },
    "espaco_cultural": {
        "nome": "Espaço Cultural / Miramar",
        "tipo": "Parada",
        "lat": -7.1195,
        "lon": -34.8495,
        "regiao": "Centro",
    },
    "jaguaribe": {
        "nome": "Jaguaribe",
        "tipo": "Parada",
        "lat": -7.1335,
        "lon": -34.8765,
        "regiao": "Centro",
    },
    "torre": {
        "nome": "Av. Rui Barbosa (Torre)",
        "tipo": "Parada",
        "lat": -7.1310,
        "lon": -34.8615,
        "regiao": "Centro",
    },
    "expedicionarios": {
        "nome": "Expedicionários",
        "tipo": "Parada",
        "lat": -7.1290,
        "lon": -34.8495,
        "regiao": "Centro",
    },
    # Oeste / Cruz das Armas / Cristo / Bairro das Indústrias / Geisel
    "cruz_armas": {
        "nome": "Av. Cruz das Armas",
        "tipo": "Parada",
        "lat": -7.1455,
        "lon": -34.8920,
        "regiao": "Oeste / Cristo",
    },
    "bairro_industrias": {
        "nome": "Bairro das Indústrias",
        "tipo": "Parada",
        "lat": -7.1680,
        "lon": -34.9185,
        "regiao": "Oeste / Cristo",
    },
    "cristo_mazilli": {
        "nome": "Cristo (Av. R. Mazilli)",
        "tipo": "Parada",
        "lat": -7.1575,
        "lon": -34.8735,
        "regiao": "Oeste / Cristo",
    },
    "cristo_interno": {
        "nome": "Cristo (Residencial)",
        "tipo": "Parada",
        "lat": -7.1665,
        "lon": -34.8885,
        "regiao": "Oeste / Cristo",
    },
    "geisel": {
        "nome": "Ernesto Geisel",
        "tipo": "Parada",
        "lat": -7.1765,
        "lon": -34.8655,
        "regiao": "Oeste / Cristo",
    },
    # UFPB / Bancários / Sul / Mangabeira / Valentina
    "hulw": {
        "nome": "Hospital Univ. (HULW)",
        "tipo": "Parada",
        "lat": -7.1410,
        "lon": -34.8535,
        "regiao": "UFPB / Bancários",
    },
    "ufpb_reitoria": {
        "nome": "UFPB Campus I (Reitoria)",
        "tipo": "Parada",
        "lat": -7.1385,
        "lon": -34.8425,
        "regiao": "UFPB / Bancários",
    },
    "jd_cidade_univ": {
        "nome": "Jd. Cidade Universitária",
        "tipo": "Parada",
        "lat": -7.1485,
        "lon": -34.8345,
        "regiao": "UFPB / Bancários",
    },
    "praca_paz": {
        "nome": "Praça da Paz (Bancários)",
        "tipo": "Parada",
        "lat": -7.1550,
        "lon": -34.8445,
        "regiao": "UFPB / Bancários",
    },
    "mangabeira_shop": {
        "nome": "Mangabeira Shopping",
        "tipo": "Parada",
        "lat": -7.1650,
        "lon": -34.8385,
        "regiao": "Sul / Mangabeira",
    },
    "ci_ufpb": {
        "nome": "Centro de Informática (CI-UFPB)",
        "tipo": "Parada",
        "lat": -7.1625,
        "lon": -34.8170,
        "regiao": "Sul / Mangabeira",
    },
    "josefa_taveira": {
        "nome": "Av. Josefa Taveira",
        "tipo": "Parada",
        "lat": -7.1735,
        "lon": -34.8435,
        "regiao": "Sul / Mangabeira",
    },
    "mangabeira_viii": {
        "nome": "Mangabeira VIII",
        "tipo": "Parada",
        "lat": -7.1775,
        "lon": -34.8165,
        "regiao": "Sul / Mangabeira",
    },
    "valentina": {
        "nome": "Valentina Figueiredo",
        "tipo": "Parada",
        "lat": -7.1975,
        "lon": -34.8505,
        "regiao": "Sul / Mangabeira",
    },
}

# =============================================================================
# Modelo Origem-Destino (OD) Editável: Geração por Passo e Atratividade
# =============================================================================
TAXA_GERACAO = {
    "term_bessa": 1.1,
    "varadouro": 1.9,
    "lagoa": 2.0,
    "term_penha": 0.7,
    "term_mangabeira": 1.6,
    "bessa": 1.2,
    "manaira_shopping": 2.2,
    "retao_manaira": 1.4,
    "tambau_interno": 0.6,
    "tambau_busto": 1.5,
    "cabo_branco": 1.2,
    "altiplano": 0.9,
    "seixas": 0.6,
    "penha": 0.6,
    "independencia": 1.7,
    "espaco_cultural": 1.4,
    "jaguaribe": 1.1,
    "torre": 1.3,
    "expedicionarios": 0.8,
    "cruz_armas": 2.3,
    "bairro_industrias": 1.6,
    "cristo_mazilli": 1.7,
    "cristo_interno": 0.7,
    "geisel": 1.8,
    "hulw": 1.3,
    "ufpb_reitoria": 2.1,
    "jd_cidade_univ": 0.8,
    "praca_paz": 2.0,
    "mangabeira_shop": 2.2,
    "ci_ufpb": 1.1,
    "josefa_taveira": 2.8,
    "mangabeira_viii": 0.7,
    "valentina": 2.4,
}

PESO_ATRATIVIDADE = {
    # Polos de alta atratividade (Centro, UFPB, Shoppings, Comércio, Orla, Hospital)
    "lagoa": 10.0,
    "ufpb_reitoria": 9.5,
    "varadouro": 9.0,
    "manaira_shopping": 9.0,
    "mangabeira_shop": 8.0,
    "josefa_taveira": 8.0,
    "tambau_busto": 7.5,
    "hulw": 7.5,
    "independencia": 7.0,
    # Atratividade moderada
    "espaco_cultural": 5.5,
    "cruz_armas": 5.5,
    "praca_paz": 5.5,
    "torre": 5.0,
    "retao_manaira": 4.5,
    "ci_ufpb": 4.5,
    "cabo_branco": 4.5,
    "term_mangabeira": 4.5,
    "term_bessa": 4.0,
    "bessa": 4.0,
    "bairro_industrias": 4.0,
    "cristo_mazilli": 4.0,
    "geisel": 3.5,
    "seixas": 3.5,
    "penha": 3.5,
    # Pontos predominantemente residenciais / internos (> 0)
    "valentina": 2.5,
    "altiplano": 2.5,
    "jaguaribe": 2.5,
    "expedicionarios": 2.0,
    "jd_cidade_univ": 2.0,
    "term_penha": 2.0,
    "tambau_interno": 1.5,
    "cristo_interno": 1.5,
    "mangabeira_viii": 1.5,
}

# =============================================================================
# Conexões Viárias Reais de João Pessoa (73 arestas, grau >= 3 em todo o mapa)
# Distância real estimada em km = Haversine * FATOR_TORTUOSIDADE_VIARIA
# =============================================================================
FATOR_TORTUOSIDADE_VIARIA = 1.18

ARESTAS_VIARIAS = [
    ("term_bessa", "bessa"),
    ("term_bessa", "manaira_shopping"),
    ("term_bessa", "retao_manaira"),
    ("bessa", "manaira_shopping"),
    ("bessa", "retao_manaira"),
    ("manaira_shopping", "retao_manaira"),
    ("manaira_shopping", "espaco_cultural"),
    ("manaira_shopping", "independencia"),
    ("retao_manaira", "tambau_busto"),
    ("retao_manaira", "tambau_interno"),
    ("tambau_busto", "tambau_interno"),
    ("tambau_busto", "cabo_branco"),
    ("tambau_interno", "espaco_cultural"),
    ("tambau_interno", "cabo_branco"),
    ("tambau_interno", "ufpb_reitoria"),
    ("cabo_branco", "altiplano"),
    ("cabo_branco", "seixas"),
    ("altiplano", "seixas"),
    ("altiplano", "ufpb_reitoria"),
    ("altiplano", "jd_cidade_univ"),
    ("altiplano", "expedicionarios"),
    ("seixas", "penha"),
    ("penha", "term_penha"),
    ("penha", "ci_ufpb"),
    ("term_penha", "ci_ufpb"),
    ("term_penha", "mangabeira_viii"),
    ("varadouro", "lagoa"),
    ("varadouro", "jaguaribe"),
    ("varadouro", "cruz_armas"),
    ("lagoa", "independencia"),
    ("lagoa", "torre"),
    ("lagoa", "jaguaribe"),
    ("independencia", "torre"),
    ("independencia", "espaco_cultural"),
    ("espaco_cultural", "expedicionarios"),
    ("torre", "jaguaribe"),
    ("torre", "hulw"),
    ("torre", "expedicionarios"),
    ("expedicionarios", "hulw"),
    ("expedicionarios", "ufpb_reitoria"),
    ("jaguaribe", "cruz_armas"),
    ("jaguaribe", "cristo_mazilli"),
    ("cruz_armas", "cristo_mazilli"),
    ("cruz_armas", "cristo_interno"),
    ("cruz_armas", "bairro_industrias"),
    ("bairro_industrias", "cristo_interno"),
    ("bairro_industrias", "geisel"),
    ("cristo_interno", "cristo_mazilli"),
    ("cristo_mazilli", "geisel"),
    ("cristo_mazilli", "hulw"),
    ("geisel", "josefa_taveira"),
    ("geisel", "praca_paz"),
    ("geisel", "valentina"),
    ("hulw", "ufpb_reitoria"),
    ("hulw", "praca_paz"),
    ("ufpb_reitoria", "praca_paz"),
    ("ufpb_reitoria", "jd_cidade_univ"),
    ("jd_cidade_univ", "praca_paz"),
    ("jd_cidade_univ", "ci_ufpb"),
    ("praca_paz", "mangabeira_shop"),
    ("praca_paz", "josefa_taveira"),
    ("mangabeira_shop", "ci_ufpb"),
    ("mangabeira_shop", "josefa_taveira"),
    ("mangabeira_shop", "mangabeira_viii"),
    ("mangabeira_shop", "term_mangabeira"),
    ("ci_ufpb", "mangabeira_viii"),
    ("ci_ufpb", "term_mangabeira"),
    ("josefa_taveira", "mangabeira_viii"),
    ("josefa_taveira", "term_mangabeira"),
    ("josefa_taveira", "valentina"),
    ("mangabeira_viii", "term_mangabeira"),
    ("mangabeira_viii", "valentina"),
    ("term_mangabeira", "valentina"),
]

# =============================================================================
# Parâmetros Operacionais da Simulação (Pico Matinal ~90 min · Padron 80 lugares)
# =============================================================================
CAPACIDADE_ONIBUS = 80
MAX_PASSOS = 60
NUM_ONIBUS = 5
MIN_PARADAS_IDA_VOLTA = 3
MIN_PARADAS_CIRCULAR = 4
MIN_PARADAS_INTERMEDIARIAS = MIN_PARADAS_IDA_VOLTA
MIN_ALVO_INTERMEDIARIAS = 4
MAX_ALVO_INTERMEDIARIAS = 13
MAX_TEMPO_VOLTA_MIN = 115.0
MAX_KM_VOLTA = 38.0
TEMPO_MEDIO_PARADA_EST_SEG = 30.0
LIMIAR_ALIMENTADORA_MAX_PARADAS = 6
PASSOS_BUFFER_INTEGRACAO = 2
VELOCIDADE_MEDIA_KMH = 22.0
TEMPO_BASE_PARADA_SEG = 10.0
TEMPO_POR_EMBARQUE_SEG = 2.0
TEMPO_POR_DESEMBARQUE_SEG = 1.0
LIMITE_SLA_ESPERA = 18.0
FATOR_SLA_ESPERA = 3.0

# =============================================================================
# Arquitetura v4.2: 1 MLP Construtora Compartilhada (11 -> 14 -> 1) + DNA 3 genes/linha
# =============================================================================
NUM_SENSORES = 11
NUM_OCULTOS = 14
NUM_SAIDAS = 1
TOTAL_PESOS_MLP = (
    NUM_SENSORES * NUM_OCULTOS
    + NUM_OCULTOS
    + NUM_OCULTOS * NUM_SAIDAS
    + NUM_SAIDAS
)
GENES_DNA_CONTINUOS = 2  # perfil_alcance, modo_circular
LIMITE_CLIP_PESOS_MLP = 4.0
DESVIO_INIT_PESOS_MLP = 0.75

NOMES_SENSORES = [
    "Taxa de Geração em v",
    "Peso de Atratividade de v",
    "Afinidade OD com a Rota",
    "Cobertura por Outras Linhas",
    "Demanda Não Coberta (Viz.)",
    "É Terminal de Fechamento?",
    "É Terminal Intermediário (Hub)?",
    "Progresso de Comprimento",
    "Distância ao Term. Fechamento",
    "Suavidade Direcional (cos θ)",
    "Custo / Distância da Aresta",
]

# =============================================================================
# Hiperparâmetros do Algoritmo Genético (v4.2 — Exploração Ampla, 260 gerações)
# =============================================================================
TAMANHO_POPULACAO = 120
TAMANHO_ELITE = 10
K_TORNEIO = 3
TAXA_CROSSOVER = 0.85
TAXA_MUTACAO_PESO = 0.16
DESVIO_MUTACAO_PESO_INICIAL = 0.45
DESVIO_MUTACAO_PESO_FINAL = 0.10
DESVIO_MUTACAO_PESO = DESVIO_MUTACAO_PESO_INICIAL
TAXA_MUTACAO_DNA = 0.18
DESVIO_MUTACAO_DNA = 0.18
TAXA_FLIP_MODO_CIRCULAR = 0.10
TAXA_MUTACAO_TERMINAL = 0.12
GERACOES_ESTAGNACAO = 25
FRACAO_IMIGRANTES = 0.15
GERACOES_PADRAO = 260
SEMENTE_PADRAO = 42

# =============================================================================
# Pesos da Função de Fitness (v4.2 — Desenviesado, Tempo a Bordo e Deadzone Jaccard)
# =============================================================================
W_ENTREGA_DIRETA = 34.0
W_ENTREGA_POS_INTEGRACAO = 16.0
W_ENTREGA_INTEGRADA = W_ENTREGA_POS_INTEGRACAO
W_COBERTURA_PCT = 2500.0
BONUS_COBERTURA_TOTAL = 2500.0
PENALIDADE_NO_NAO_VISITADO = 1500.0
LIMIAR_DEADZONE_JACCARD = 0.25
W_EXCESSO_JACCARD = 22000.0
LIMIAR_CLONE_JACCARD_PAR = 0.65
W_ANTI_CLONE_PAR = 12000.0
PENALIDADE_TERMINAL_DESEQUILIBRIO = 1200.0
W_ESPERA_FILA = 0.0014
W_ESPERA_QUADRATICA = 0.006
W_SLA_PICO_NO = 3.0
W_MAX_ESPERA_GLOBAL = 220.0
W_DEMANDA_RESTANTE = 4.0
W_ABANDONO_INTEGRACAO = 7.0
PENALIDADE_RETIDOS_A_BORDO = 6.0
W_TEMPO_A_BORDO = 0.65
W_TEMPO_VIAGEM_A_BORDO = W_TEMPO_A_BORDO
W_DISTANCIA = 5.0

# Nomes curtos padronizados para relatórios de itinerários e HUD do Pygame
NOMES_CURTOS_NOS = {
    "term_bessa": "T. Bessa",
    "varadouro": "T. Varadouro",
    "lagoa": "T. Lagoa",
    "term_penha": "T. Penha",
    "term_mangabeira": "T. Mangabeira",
    "bessa": "Bessa",
    "manaira_shopping": "Manaíra Shop.",
    "retao_manaira": "Retão Manaíra",
    "tambau_interno": "Tambaú Int.",
    "tambau_busto": "Busto Tambaú",
    "cabo_branco": "Cabo Branco",
    "altiplano": "Altiplano",
    "seixas": "Seixas",
    "penha": "Penha",
    "independencia": "Independência",
    "espaco_cultural": "Esp. Cultural",
    "jaguaribe": "Jaguaribe",
    "torre": "Torre",
    "expedicionarios": "Expedic.",
    "cruz_armas": "Cruz Armas",
    "bairro_industrias": "B. Indústrias",
    "cristo_mazilli": "Cristo Mazilli",
    "cristo_interno": "Cristo Res.",
    "geisel": "Geisel",
    "hulw": "HULW",
    "ufpb_reitoria": "UFPB",
    "jd_cidade_univ": "Jd. Cid. Univ.",
    "praca_paz": "Pç. da Paz",
    "mangabeira_shop": "Mang. Shop.",
    "ci_ufpb": "CI-UFPB",
    "josefa_taveira": "Josefa Tav.",
    "mangabeira_viii": "Mang. VIII",
    "valentina": "Valentina",
}

# =============================================================================
# Parâmetros de Visualização (Pygame 1280x760 sobre Mapa Real de João Pessoa)
# =============================================================================
JANELA_LARGURA = 1280
JANELA_ALTURA = 760
LARGURA_AREA_MAPA = 860
FPS_PADRAO = 6
TAMANHO_CAUDA_ANIMADA = 6

# 12 cores distintas de alto contraste para frotas de 1 a 12+ ônibus
CORES_ONIBUS = [
    (56, 189, 248),   # B1: Azul-ciano
    (251, 146, 60),   # B2: Laranja
    (192, 132, 252),  # B3: Roxo-lilás
    (52, 211, 153),   # B4: Esmeralda
    (250, 204, 21),   # B5: Amarelo ouro
    (244, 114, 182),  # B6: Rosa vibrante
    (96, 165, 250),   # B7: Azul royal
    (163, 230, 53),   # B8: Lima
    (248, 113, 113),  # B9: Coral
    (45, 212, 191),   # B10: Turquesa
    (251, 191, 36),   # B11: Âmbar
    (167, 139, 250),  # B12: Violeta
]
