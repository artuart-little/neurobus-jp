# NeuroBus João Pessoa (v4.2) — Projeto de Malha de Ônibus por Neuroevolução

**Disciplina:** Introdução à Inteligência Artificial (2026.2)  
**Instituição:** Universidade Federal da Paraíba (UFPB) — Centro de Informática (CI) · Bacharelado em Ciência de Dados e Inteligência Artificial (CDIA)  
**Professor:** Profº Lucídio Cabral  
**Equipe:** Artur Almeida · Elton de Assis · Lucas Oliveira

---

## 1. Contexto e Conexão com o Ecossistema NUBUS

O **NeuroBus João Pessoa** resolve computacionalmente o **Problema de Projeto de Redes de Transporte Público (*Transit Network Design Problem — TNDP*)** para a capital paraibana utilizando **Neuroevolução** (Redes Neurais Artificiais evoluídas por Algoritmo Genético).

Diferentemente de abordagens baseadas em rotas pré-fixadas ou despacho reativo passo a passo, o sistema evolui uma **Rede Neural Construtora (MLP)** acoplada a um **DNA de Linha** que sintetiza automaticamente uma malha completa de **linhas fixas** (*Circulares* e *Ida e Volta*) sobre a geografia real de João Pessoa:

- **33 nós georreferenciados (`lat`, `lon`):** **5 Terminais de Integração** (`T. Bessa`, `T. Varadouro`, `T. Lagoa`, `T. Penha`, `T. Mangabeira`) e **28 paradas estratégicas** (incluindo o **Centro de Informática — CI-UFPB**, UFPB Campus I, HULW, Manaíra Shopping, Orla de Tambaú/Cabo Branco, Altiplano, Mangabeira, Valentina, Cristo e Bairro das Indústrias).
- **73 conexões viárias reais** ponderadas por distância geodésica (`Haversine × 1.18`), grau mínimo $\ge 3$ em toda a cidade e projeção Web Mercator alinhada pixel a pixel ao mapa escuro de João Pessoa (`assets/mapa_jp.png`).
- **Simulação Origem-Destino (OD) com passageiros estritamente inteiros**, capacidade real de veículo (*Padron*, 80 lugares), integração em terminais com **atrito de transferência (buffer de 2 passos)**, **tempo operacional nas paradas** e **custo físico de tempo em veículo (*In-Vehicle Time*)**.

### Ponte Direta com o Ecossistema NUBUS (Integração com o Trabalho 2)

O projeto compõe um pipeline operacional completo de dois estágios para a operação do transporte coletivo urbano:

1. **Estágio Estratégico — Projeto da Malha (Este Projeto · NeuroBus):** a Neuroevolução descobre as **linhas fixas** (itinerários, terminais, tipo operacional, extensão em km, duração de volta em minutos) e mede o **pico de lotação a bordo (`pico_a_bordo`)** no horizonte de pico matinal, classificando automaticamente o **Porte Sugerido** de cada linha (`Micro <= 40`, `Padron 41–80` ou `Padron Lotado / Avaliar Articulado = 80`).
2. **Estágio Tático — Alocação Física de Frota (Trabalho 2 · CSP):** as linhas fixas e seus respectivos picos de demanda/porte alimentam o solucionador de **Satisfação de Restrições (CSP)** responsável por alocar chassis físicos da garagem a cada linha respeitando capacidade, gabarito viário, quilometragem pós-revisão e escalas operacionais.

---

## 2. Modelagem Matemática Formal

### 2.1. Grafo Geográfico e Projeção Espacial

A cidade é modelada como um grafo não-dirigido e ponderado $G = (V, E, w)$, com $|V| = 33$ nós particionados em $V = T \cup P$ ($|T| = 5$ terminais de integração e $|P| = 28$ paradas comuns) e $|E| = 73$ arestas viárias.

O peso $w(u, v)$ de cada aresta representa a distância viária estimada em quilômetros, obtida pela fórmula de Haversine corrigida pelo fator de tortuosidade urbana ($\tau = 1.18$):

$$w(u, v) = \tau \cdot 2 R_\oplus \arcsin\!\left(\sqrt{\sin^2\!\left(\frac{\Delta \phi}{2}\right) + \cos\phi_u \cos\phi_v \sin^2\!\left(\frac{\Delta \lambda}{2}\right)}\right)$$

onde $R_\oplus = 6371\text{ km}$. Todas as menores distâncias entre pares $d_G(u, v)$ são pré-calculadas via **algoritmo de Dijkstra**, e as coordenadas geográficas $(\phi, \lambda)$ são projetadas em **Web Mercator** para alinhamento exato com os *tiles* do OpenStreetMap (`assets/mapa_jp.png`).

### 2.2. Demanda Origem-Destino (OD) Inteira e Dinâmica Operacional

Cada nó $i \in V$ possui dois parâmetros configuráveis em [`src/config.py`](src/config.py): taxa de geração $g_i > 0$ (passageiros/passo) e peso de atratividade como destino $a_i > 0$. A taxa determinística de fluxo da origem $o$ para o destino $d \neq o$ é:

$$\lambda_{o, d} = g_o \cdot \frac{a_d}{\sum_{j \neq o} a_j}, \qquad \lambda_{o, o} = 0$$

Para evitar artefatos de passageiros fracionados, cada passo $s \in \{0, \dots, 59\}$ (`MAX_PASSOS = 60`, equivalente a ~90 min de pico matinal) acumula as frações reais em um buffer interno $A^{(s)}$ e libera estritamente **passageiros inteiros** na matriz de fila $Q_{\text{OD}} \in \mathbb{Z}_{\ge 0}^{33 \times 33}$:

$$\Delta Q_{\text{OD}}^{(s)} = \lfloor A^{(s-1)} + \Lambda \rfloor, \qquad A^{(s)} = (A^{(s-1)} + \Lambda) - \Delta Q_{\text{OD}}^{(s)}$$

Ao longo dos 60 passos, a cidade gera exatamente **2.817 passageiros inteiros** distribuídos entre todos os pares OD.

Em cada visita de um veículo $k$ (capacidade $C = 80$) ao nó $v$:

1. **Desembarque Direto e Pós-Integração (em qualquer nó $v \in V$):** todos os passageiros a bordo com destino $v$ descem e contabilizam entregas concluídas ($E_{\text{dir}}$ ou $E_{\text{int}}$).
2. **Integração com Atrito Real (exclusivamente nos 5 Terminais $v \in T$):** passageiros diretos a bordo cujo destino $d$ não pertence à linha $k$, mas é atendido por outra linha $m \neq k$ que também passa por $v$, desembarcam para integração e entram em um **buffer de transferência de 2 passos** (`PASSOS_BUFFER_INTEGRACAO = 2`), tornando-se elegíveis para embarque na 2ª linha somente em $s + 2$ (modelando troca de plataforma e espera real).
3. **Embarque Direcional Inteligente:** respeitando as vagas livres $C - \text{lot}_k$, embarcam em ordem de prioridade:
   - (i) fila de integração $Q_{\text{int}}[v, d]$ apenas para destinos $d$ atendidos diretamente pela linha $k$ no sentido atual (impede ciclos infinitos de baldeação);
   - (ii) fila direta $Q_{\text{OD}}[v, d]$ para destinos diretos da linha $k$ no sentido atual;
   - (iii) fila direta $Q_{\text{OD}}[v, d]$ para destinos alcançáveis via 1 baldeação em algum terminal atendido pela linha $k$.
4. **Tempo Operacional nas Paradas (fórmula NUBUS):**

$$t_{\text{parada}}(\text{seg}) = 10 + 2 \cdot \text{sobem} + 1 \cdot \text{descem}$$

5. **Teto Simétrico de Ciclo Completo (Lei Física v4.2):** para qualquer linha — seja *Circular* ($1\times$ percurso fechado) ou *Ida e Volta* ($2\times$ percurso ida) — o construtor garante durante a síntese que o ciclo completo respeite rigorosamente:

$$D_{\text{ciclo}} \le 38.0\text{ km} \qquad \text{e} \qquad T_{\text{ciclo}} = \frac{D_{\text{ciclo}}}{22\text{ km/h}} \cdot 60 + \frac{n_{\text{paradas\_ciclo}} \cdot 30\text{ s}}{60} \le 115.0\text{ min}$$

Além disso, exige-se $n_{\text{interm}} \ge 4$ em linhas *Circulares* e $n_{\text{interm}} \ge 3$ em linhas *Ida e Volta*, proibindo nós repetidos no mesmo sentido e ligações diretas vazias entre terminais.

---

### 2.3. Arquitetura Neuroevolutiva: MLP Compartilhada + DNA de Linha

Para escalar eficientemente de 1 a 10+ linhas sem explosão dimensional do espaço de busca, cada indivíduo (cromossomo) combina **Parameter Sharing** com especialização estrutural via **DNA por linha**:

- **1 MLP Construtora Compartilhada (`11 -> 14 -> 1`):**
  $$y(\mathbf{x}) = \mathbf{w}_2^\top \tanh(\mathbf{W}_1^\top \mathbf{x} + \mathbf{b}_1) + b_2$$
  com $\mathbf{W}_1 \in \mathbb{R}^{11 \times 14}$, $\mathbf{b}_1 \in \mathbb{R}^{14}$, $\mathbf{w}_2 \in \mathbb{R}^{14}$, $b_2 \in \mathbb{R}$, totalizando **$183$ pesos contínuos** limitados ao intervalo $[-4.0, +4.0]$.
- **DNA de 3 Genes por Linha $k \in \{0, \dots, N-1\}$:**
  1. `terminal_inicio` $\in T$: um dos 5 terminais de partida;
  2. `perfil_alcance` $\in [0, 1]$: define o alvo de paradas intermediárias entre $4$ e $13$ via $\text{round}(4 + 9 \cdot \text{perfil\_alcance})$;
  3. `modo_circular` $\in [0, 1]$: $\ge 0.5$ seleciona operação **Circular** (pode cruzar outros terminais como hubs intermediários e retorna a `terminal_inicio`); $< 0.5$ seleciona **Ida e Volta** (fecha em outro terminal $t_{\text{fim}} \neq t_{\text{ini}}$).

As $N$ linhas são construídas **sequencialmente** ($k = 0 \to N-1$). A cada passo, o construtor filtra os vizinhos válidos que ainda admitem fechamento simples dentro do teto de $115\text{ min} / 38\text{ km}$ (verificado via Dijkstra/DFS com *pruning* em microsegundos) e escolhe o candidato $v^* = \arg\max_v y(\mathbf{x}_v)$.

#### Os 11 Sensores Normalizados da MLP Construtora (`src/construtor_rotas.py`)

| # | Sensor | Fórmula / Normalização Exata no Código | Papel na Decisão |
| :-: | :--- | :--- | :--- |
| `01` | **Taxa de Geração em `v`** | $g_v / \max_{i \in V} g_i \in [0, 1]$ | Atrai a linha para polos geradores de demanda. |
| `02` | **Peso de Atratividade de `v`** | $a_v / \max_{i \in V} a_i \in [0, 1]$ | Atrai a linha para grandes destinos (Lagoa, UFPB, Shoppings). |
| `03` | **Afinidade OD com a Rota** | $\min\!\left(1,\; \frac{\sum_{r \in \text{rota}} (\lambda_{v,r} + \lambda_{r,v})}{3.5 \cdot \max_{(i,j)} (\lambda_{i,j}+\lambda_{j,i})}\right)$ | Conecta origens já presentes na rota aos seus destinos reais. |
| `04` | **Cobertura por Outras Linhas** | $\text{cobertura\_anterior}[v] / \max(1, N) \in [0, 1]$ | Sinaliza quantas linhas anteriores já atendem $v$ (`0.0` = descoberto). |
| `05` | **Demanda Não Coberta (Viz.)** | $\frac{1}{|\mathcal{N}(v)|} \sum_{\substack{w \in \mathcal{N}(v) \cap P \\ \text{cob}[w]=0,\; w \notin \text{rota}}} \tilde{g}_w \in [0, 1]$ | Visão de 2 saltos: enxerga bairros ainda sem linha na vizinhança de $v$. |
| `06` | **É Terminal de Fechamento?** | $1.0$ se $v$ encerra validamente a linha atual ($n_{\text{paradas}} \ge n_{\min}$), senão $0.0$ | Indica possibilidade imediata de fechar a linha. |
| `07` | **É Terminal Intermediário (Hub)?** | $1.0$ se `eh_circular` e $v \in T \setminus \{t_{\text{ini}}\}$, senão $0.0$ | Permite a linhas circulares incorporarem hubs de integração no meio do trajeto. |
| `08` | **Progresso de Comprimento** | $\min\!\left(1.5,\; \max\!\left(\frac{n_{\text{paradas}}}{\text{alvo}}, \frac{T_{\text{ciclo\_est}}(u)}{115.0}\right)\right)$ | Sinaliza proximidade do limite de paradas ou do teto simétrico de $115\text{ min}$. |
| `09` | **Distância ao Term. Fechamento** | $d_G(v, t_{\text{ini}})/d_{\max}$ (Circular) ou $\min_{t \neq t_{\text{ini}}} d_G(v, t)/d_{\max}$ (I/V) | Orienta o retorno geográfico ao terminal de encerramento. |
| `10` | **Suavidade Direcional ($\cos\theta$)** | $\hat{\mathbf{u}}_{(\text{ant}\to u)} \cdot \hat{\mathbf{u}}_{(u\to v)} \in [-1, 1]$ (`0.0` no 1º passo) | Favorece corredores contínuos e curvas naturais, evitando zigue-zagues. |
| `11` | **Custo / Distância da Aresta** | $w(u, v) / \max_{e \in E} w(e) \in (0, 1]$ | Penaliza desvios longos desnecessários. |

---

### 2.4. Função de Fitness Anti-Reward-Hacking (v4.2)

O fitness de uma malha é avaliado ao final da simulação integral de $60$ passos. **Não existe nenhum bônus gratuito por desembarque de baldeação** — apenas entregas efetivamente concluídas no destino final pontuam:

$$F = B_{\text{dir}} + B_{\text{int}} + B_{\text{cob}} - C_{\text{fila}} - C_{\text{sla}} - C_{\text{nv}} - C_{\text{jacc}} - C_{\text{clone}} - C_{\text{rem}} - C_{\text{aband}} - C_{\text{ret}} - C_{\text{bordo}} - C_{\text{dist}} - C_{\text{term}}$$

Com os pesos exatos de [`src/config.py`](src/config.py):

| Termo | Fórmula Exata | Peso / Constante | Objetivo Operacional |
| :--- | :--- | :--- | :--- |
| $B_{\text{dir}}$ | $34.0 \cdot E_{\text{dir}}$ | `W_ENTREGA_DIRETA = 34.0` | Prioriza viagens diretas sem baldeação. |
| $B_{\text{int}}$ | $16.0 \cdot E_{\text{pos\_int}}$ | `W_ENTREGA_POS_INTEGRACAO = 16.0` | Recompensa integrações **somente quando a 2ª linha conclui a entrega**. |
| $B_{\text{cob}}$ | $2500 \cdot \text{cob\_frac} + 2500 \cdot \mathbb{I}(N_{\text{nv}} = 0)$ | `W_COBERTURA_PCT = 2500`, `BONUS_COBERTURA_TOTAL = 2500` | Garante cobertura universal das 28 paradas. |
| $C_{\text{nv}}$ | $1500.0 \cdot N_{\text{nv}}$ | `PENALIDADE_NO_NAO_VISITADO = 1500.0` | Punição severa por parada esquecida. |
| $C_{\text{fila}}$ | $0.0014 \cdot \sum_{s, p} Q_p^{(s)} \cdot \tau_p^{(s)}$ | `W_ESPERA_FILA = 0.0014` | Reduz espera ponderada pelo volume de fila. |
| $C_{\text{sla}}$ | $0.006 \sum_{s,p} \psi(\tau_p^{(s)}) + 3.0 \sum_p [\max(0, \tau_p^{\max}-18)]^2 + 220 \max(0, \tau^{\max}-18)$ | `LIMITE_SLA_ESPERA = 18`, `FATOR_SLA_ESPERA = 3.0` | Impõe SLA $\le 18$ passos ($\psi(\tau) = 3\tau^2$ se $\tau > 18$, senão $\tau^2$). |
| $C_{\text{jacc}}$ | $22000.0 \cdot \max(0, \bar{J} - 0.25)$ | **Deadzone $\bar{J} \le 0.25$** | Permite compartilhar avenidas-tronco sem viés de fragmentação. |
| $C_{\text{clone}}$ | $12000.0 \cdot \sum_{i<j} \max(0, J_{ij} - 0.65)$ | `LIMIAR_CLONE_JACCARD_PAR = 0.65` | Bloqueia pares de linhas quase duplicadas. |
| $C_{\text{rem}}$ | $4.0 \cdot Q_{\text{restante}}$ | `W_DEMANDA_RESTANTE = 4.0` | Reduz fila acumulada ao fim do pico. |
| $C_{\text{aband}}$ | $7.0 \cdot Q_{\text{integ\_aband}}$ | `W_ABANDONO_INTEGRACAO = 7.0` | Coíbe despejo de passageiros em terminais sem conexão. |
| $C_{\text{ret}}$ | $6.0 \cdot P_{\text{retidos}}$ | `PENALIDADE_RETIDOS_A_BORDO = 6.0` | Evita coletar passageiros sem entregar a tempo. |
| $C_{\text{bordo}}$ | $0.65 \cdot \sum_{s=1}^{60} P_{\text{a\_bordo}}^{(s)}$ | `W_TEMPO_A_BORDO = 0.65` | **Física v4.2:** penaliza desvios turísticos (*In-Vehicle Time*). |
| $C_{\text{dist}}$ | $5.0 \cdot D_{\text{total\_km}}$ | `W_DISTANCIA = 5.0` | Contém custo operacional de quilometragem rodada. |
| $C_{\text{term}}$ | $1200.0 \cdot (\text{vazios\_evitáveis} + \text{excesso\_quota})$ | `PENALIDADE_TERMINAL_DESEQUILIBRIO = 1200.0` | Distribui partidas entre os 5 terminais. |

---

### 2.5. Operadores do Algoritmo Genético (`src/genetico.py`)

- **População e Elitismo:** `120` indivíduos por geração, `10` elites preservados intactos (`260` gerações padrão, `seed = 42`), com avaliação paralela multi-core via `ProcessPoolExecutor`.
- **Seleção:** torneio estocástico de tamanho $k = 3$.
- **Crossover (`taxa = 0.85`):**
  - *Pesos da MLP (183 genes):* 50% **BLX-0.2** ($\alpha \sim \mathcal{U}(-0.20, 1.20)$, evitando colapso de variância) e 50% crossover uniforme;
  - *DNA de Linha (pareado linha $k \leftrightarrow k$):* BLX-0.15/uniforme em `perfil_alcance`, herança discreta em `modo_circular` (sem diluir em `0.5`) e sorteio binário em `terminal_inicio`.
- **Mutação Gaussiana Adaptativa:** o desvio padrão dos pesos da MLP decai linearmente de $\sigma_{\text{ini}} = 0.45$ até $\sigma_{\text{fim}} = 0.10$ (`taxa` decai de `0.16` até `0.096`), somado a mutação em `perfil_alcance`, *flip* explícito em `modo_circular` (`1.0 - g`) e troca de `terminal_inicio`.
- **Reinjeção Anti-Estagnação:** após `25` gerações sem melhora global, injeta `15%` da população (metade indivíduos novos aleatórios, metade clones da elite com perturbação forte `taxa = 0.38, desvio = 0.65`).

### 2.6. Fluxo Completo do Sistema

```mermaid
flowchart TD
    A["Mapa Georreferenciado de João Pessoa (33 nós · 5 terminais · 73 arestas)"] --> B["Indivíduo (MLP 11→14→1 + DNA 3×N)"]
    B --> C["Construtor Determinístico (src/construtor_rotas.py)"]
    C --> D["Malha Fixa Validada (Circular / Ida e Volta · Teto ≤ 115 min e ≤ 38 km)"]
    D --> E["Simulador OD Inteiro (60 passos · Buffer 2p · Fórmula NUBUS)"]
    E --> F["Função de Fitness v4.2 (Entregas + SLA + Deadzone Jaccard + Tempo a Bordo)"]
    F --> G{"Critério de Parada (260 gerações)?"}
    G -- "Não" --> H["Algoritmo Genético (Elitismo + Torneio + BLX-0.2 + Mutação Adaptativa + Anti-Estagnação)"]
    H --> B
    G -- "Sim" --> I["Artefatos Finais (.npz + JSON/TXT de Linhas + Gráficos + Pygame + Saída p/ CSP Trabalho 2)"]
```

---

## 3. Arquitetura do Código (Módulo por Módulo)

```text
neurobus-jp/
├── assets/
│   └── mapa_jp.png                 # Mapa escuro georreferenciado de João Pessoa (OSM Dark Matter)
├── resultados/
│   ├── melhor_neurobus_f{5,7,8,10}.npz    # Modelos treinados v4.2 (pesos + DNA + histórico completo)
│   ├── rotas_descobertas_f{5,7,8,10}.txt  # Relatórios legíveis prontos para análise e CSP
│   ├── rotas_descobertas_f{5,7,8,10}.json # Exportação estruturada para integração computacional
│   ├── grafico_aprendizado_f{5,7,8,10}.png
│   ├── comparativo_frota.png              # Painel 2x2 comparando 5 vs. 7 vs. 8 vs. 10 linhas
│   ├── mapa_frota7_geral.png              # Visão geral da malha ótima (Frota 7) no passo 60
│   ├── rede_neural_f7.png                 # Diagrama da MLP da Frota 7 (ponto ótimo)
│   └── rede_neural_conexoes.png           # Diagrama da MLP da Frota 10
├── scripts/
│   ├── baixar_mapa_jp.py           # Baixa tiles OSM no bounding box Web Mercator e aplica tema escuro
│   ├── desenhar_rede.py            # Renderiza o diagrama de pesos da MLP 11 -> 14 -> 1
│   └── gerar_assets_slides.py      # Gera snapshots headless da Frota 7 (resultados/ e docs/slides_assets/)
├── src/
│   ├── config.py                   # Hiperparâmetros, coordenadas reais, matriz OD, arestas e pesos de fitness
│   ├── mapa_jp.py                  # Grafo, Haversine, Dijkstra todos-pares, Web Mercator e matriz OD
│   ├── rede_neural.py              # MLP pura em NumPy (11 -> 14 tanh -> 1 linear, 183 pesos)
│   ├── construtor_rotas.py         # Construtor determinístico de linhas fixas sob teto de 115 min / 38 km
│   ├── individuo.py                # Cromossomo (MLP + DNA 3×N), inicialização, avaliação e I/O `.npz`
│   ├── ambiente.py                 # Simulador OD inteiro, buffer de 2p, tempo a bordo, Jaccard e fitness
│   ├── genetico.py                 # AG paralelo com elitismo, BLX-0.2, mutação adaptativa e anti-estagnação
│   ├── treinamento.py              # CLI principal (--treinar, --ver, --evolucao, --comparar-frota) e relatórios
│   └── visualizacao.py             # Interface gráfica Pygame sobre mapa real com isolamento de linhas e HUD
├── .gitignore                      # Ignora .venv, caches e pastas locais internas (docs/, resultados_antigos/)
├── README.md
└── requirements.txt                # numpy, pygame, matplotlib, pillow
```

### Responsabilidades por Módulo

- **[`src/config.py`](src/config.py):** fonte única de verdade contendo `DADOS_NOS` (33 nós com `lat`/`lon` e região), `TAXA_GERACAO`, `PESO_ATRATIVIDADE`, `ARESTAS_VIARIAS` (73 conexões), constantes operacionais (`CAPACIDADE_ONIBUS = 80`, `MAX_PASSOS = 60`, `MAX_TEMPO_VOLTA_MIN = 115.0`, `MAX_KM_VOLTA = 38.0`, `PASSOS_BUFFER_INTEGRACAO = 2`), arquitetura da MLP (`NOMES_SENSORES`) e todos os pesos da função de fitness e do AG.
- **[`src/mapa_jp.py`](src/mapa_jp.py):** define `MapaJoaoPessoa`, funções geodésicas (`haversine_km`, `mercator_x`, `mercator_y`, `calcular_bounds_mercator`), valida conectividade e alcançabilidade, pré-calcula distâncias mínimas via Dijkstra, matriz `fluxo_od_simetrico_np`, vetores unitários direcionais `dir_unit_np` e mapeamento `no_para_pixel`.
- **[`src/rede_neural.py`](src/rede_neural.py):** implementa `RedeNeuralMLP` em NumPy puro (`get_pesos`, `set_pesos` com clip em `[-4, 4]`, `forward` em lote `(K, 11)` e `clonar`).
- **[`src/construtor_rotas.py`](src/construtor_rotas.py):** define a dataclass imutável `LinhaFixa`, `estimar_ciclo_completo`, busca de fechamento simples dentro do teto (`_dijkstra_fechamento_simples`, `_existe_fechamento_dentro_teto`, `_fechar_rota_dentro_teto`), `extrair_sensores_construcao`, `construir_linha_fixa` e `construir_malha_fixa`.
- **[`src/individuo.py`](src/individuo.py):** implementa `Individuo`, `inicializar_dna_frota` (terminais distribuídos + mistura inicial ~45–50% circular), `avaliar_individuo` e serialização segura em `.npz` (`salvar` / `carregar`, `versao = 42`).
- **[`src/ambiente.py`](src/ambiente.py):** implementa `EstadoOnibus`, `AmbienteJoaoPessoa` (`reset`, `executar_passo_ciclo`, `simular_episodio_completo`, `calcular_similaridade_rotas`, `calcular_tempos_volta`, `decompor_fitness`, `obter_metricas`), roteamento direcional inteligente, embarque proporcional inteiro (`_embarcar_inteiros_proporcional`) e `classificar_porte_onibus`.
- **[`src/genetico.py`](src/genetico.py):** implementa `AlgoritmoGenetico` com paralelismo em `ProcessPoolExecutor` (`_inicializar_worker`, `_avaliar_gene_worker`), `selecao_torneio`, `crossover` (BLX-0.2 + DNA pareado), `mutar` (adaptativo) e `evoluir_geracao` (com reinjeção anti-estagnação).
- **[`src/treinamento.py`](src/treinamento.py):** ponto de entrada CLI (`main`), loop de treino (`executar_treinamento`), exportação de relatórios (`exportar_rotas_descobertas`), geração de gráficos (`salvar_grafico_aprendizado`, `salvar_grafico_comparativo_frota`) e comparativo multi-frota (`executar_comparativo_frota`).
- **[`src/visualizacao.py`](src/visualizacao.py):** implementa `VisualizadorNeuroBus`, `executar_visualizacao_modelo` e `executar_evolucao_visual` com animação interpolada suave, offset paralelo por faixa de corredor, resolução anti-colisão de badges (`_resolver_colisoes_badges`), isolamento por linha e HUD de alto contraste.
- **[`scripts/baixar_mapa_jp.py`](scripts/baixar_mapa_jp.py):** baixa os *tiles* OpenStreetMap no bounding box exato de `MapaJoaoPessoa` e aplica estilização *Dark Matter* (com fallback geográfico offline automático).
- **[`scripts/desenhar_rede.py`](scripts/desenhar_rede.py):** lê qualquer `.npz` v4.2 e gera o diagrama visual dos pesos sinápticos da MLP (`11 -> 14 -> 1`).
- **[`scripts/gerar_assets_slides.py`](scripts/gerar_assets_slides.py):** executa o Pygame em modo 100% headless (`SDL_VIDEODRIVER=dummy`) sobre o modelo congelado da Frota 7, salva `resultados/mapa_frota7_geral.png` e `resultados/rede_neural_f7.png` e consolida opcionalmente o pacote visual de apresentação em `docs/slides_assets/` (pasta local ignorada no Git).

---

## 4. Guia Rápido de Execução

### 4.1. Instalação do Ambiente Isolado (`.venv`)

Clone o repositório e crie o ambiente virtual dentro de `neurobus-jp/`:

No PowerShell (Windows):

```powershell
git clone https://github.com/artuart-little/neurobus-jp.git
cd neurobus-jp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

No Linux/macOS (Bash):

```bash
git clone https://github.com/artuart-little/neurobus-jp.git
cd neurobus-jp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4.2. Comandos Principais

| Ação | Comando (dentro de `neurobus-jp/`) |
| :--- | :--- |
| Validar grafo, construtor e simulador OD | `.\.venv\Scripts\python.exe -m src.ambiente` |
| **Visualizar a Frota 7 vencedora no Pygame** | `.\.venv\Scripts\python.exe -m src.treinamento --ver --frota 7 --fps 6` |
| Visualizar outra frota treinada (`5`, `8`, `10`) | `.\.venv\Scripts\python.exe -m src.treinamento --ver --frota 10 --fps 6` |
| Assistir à evolução em tempo real no Pygame | `.\.venv\Scripts\python.exe -m src.treinamento --evolucao --frota 7 --geracoes 60` |
| Treinar uma frota do zero (headless) | `.\.venv\Scripts\python.exe -m src.treinamento --treinar --frota 7 --geracoes 260 --seed 42` |
| Gerar comparativo `5 vs. 7 vs. 8 vs. 10` (usa `.npz` salvos) | `.\.venv\Scripts\python.exe -m src.treinamento --comparar-frota --frotas 5 7 8 10` |
| Forçar retreinamento completo do comparativo | `.\.venv\Scripts\python.exe -m src.treinamento --comparar-frota --frotas 5 7 8 10 --forcar-treino` |
| Gerar diagrama da MLP de uma frota específica | `.\.venv\Scripts\python.exe scripts\desenhar_rede.py --frota 7 --saida resultados\rede_neural_f7.png` |
| Gerar snapshots headless da Frota 7 (`resultados/` e `docs/slides_assets/`) | `.\.venv\Scripts\python.exe scripts\gerar_assets_slides.py` |
| Baixar/regerar fundo cartográfico real de JP | `.\.venv\Scripts\python.exe scripts\baixar_mapa_jp.py` |

### 4.3. Atalhos Interativos no Pygame

| Tecla | Ação |
| :---: | :--- |
| `1` – `9` | Isola (ou alterna) a linha `B1` até `B9` exibindo seu itinerário completo no HUD |
| `TAB` / `→` / `←` | Navega sequencialmente entre todas as linhas (suporta frotas com 10+ linhas) |
| `0` | Retorna à visão geral com todas as linhas da frota |
| `C` | Alterna exibição das distâncias (km) dos corredores e legenda dos terminais |
| `H` | Destaca paradas críticas (alta espera / proximidade do SLA) |
| `ESPAÇO` | Pausa / retoma a simulação animada |
| `↑` / `↓` | Aumenta ou diminui a velocidade da simulação (`passos/s`) |
| `R` | Reinicia o turno de pico matinal (`Passo 0 -> 60`) |
| `ESC` | Fecha a janela com segurança |

---

## 5. Resultados Experimentais (v4.2) e Evolução Científica

### 5.1. Comparativo Multi-Frota: `5 vs. 7 vs. 8 vs. 10` Linhas

Todos os quatro cenários foram evoluídos sob exatamente a mesma física operacional (`260` gerações, população `120`, `seed = 42`, `2.817` passageiros inteiros OD, `60` passos, teto simétrico $\le 115\text{ min} / 38\text{ km}$, buffer de baldeação de $2$ passos e `W_TEMPO_A_BORDO = 0.65`):

| Frota | Fitness | Entregas Totais | Entregas Diretas (%) | Pós-Int. | Retidos | Cobertura | Divers. (1−J) | Circ / I-V | Espera Máx. (SLA ≤ 18p) | Tempo a Bordo | Volta Máx. (≤ 115m) | Distância Total | Eficiência | Ocupação / Porte (Pico) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **5 linhas** | 46.929 | 2.024 | 1.674 (82,7%) | 350 | 375 | 28/28 (100%) | 78,3% | 5 / 0 | 17,7 p | 8,73 p/pax | 112,9 min | 788,3 km | **2,57 / km** | **5/5 Padron Lotado (`80/80`)** |
| **7 linhas ★** | **55.899** | **2.215** | **2.002 (90,4%)** | **213** | **350** | **28/28 (100%)** | **76,7%** | **7 / 0** | **14,5 p** | **8,11 p/pax** | **111,9 min** | **1.013,8 km** | **2,18 / km** | **0/7 Lotados · 7/7 Padron (média 64,6/80)** |
| **8 linhas** | 56.552 | 2.226 | 2.083 (93,6%) | 143 | 336 | 28/28 (100%) | 75,1% | 8 / 0 | 14,7 p | 8,37 p/pax | 109,4 min | 1.171,7 km | 1,90 / km | 8/8 Padron (picos 45–79) |
| **10 linhas** | 56.937 | 2.245 | 2.133 (95,0%) | 112 | 365 | 28/28 (100%) | 75,4% | 9 / 1 | 13,0 p | 7,97 p/pax | 110,2 min | 1.449,2 km | 1,55 / km | 6 Padron · 4 Micro (incl. B6 `11/80`) |

![Comparativo Multi-Frota v4.2](resultados/comparativo_frota.png)

#### Por que **7 Linhas** é o Ponto Ótimo Operacional (Análise de Pareto)?

1. **Salto Estrutural de 5 → 7 Linhas:** adicionar 2 linhas gera **+191 entregas totais** (+9,4%), **+328 entregas diretas** (+19,6%, elevando o atendimento direto de 82,7% para 90,4%), derruba a espera máxima de **17,7p (no limite do SLA)** para **14,5p** (−18,1%), reduz o tempo médio a bordo de **8,73** para **8,11 passos/pax** e **elimina completamente a superlotação** (de `5/5` veículos batendo `80/80` na Frota 5 para `0/7` veículos lotados na Frota 7, com utilização média de pico saudável de **80,7%**).
2. **Retornos Marginais Decrescentes de 7 → 8 e 7 → 10 Linhas:**
   - De 7 para 8 linhas: custo adicional de **+157,9 km (+15,6%)** para ganhar apenas **+11 entregas (+0,5%)** — piorando a eficiência de `2,18` para `1,90 entr./km` e aumentando levemente o tempo a bordo (`8,37 p/pax`).
   - De 7 para 10 linhas: custo adicional de **+435,4 km (+42,9%)** para ganhar apenas **+30 entregas (+1,4%)**, fazendo a eficiência cair 29% (`1,55 entr./km`) e gerando ociosidade evidente (4 veículos rebaixados a Micro, incluindo `B6 [I/V]` com pico de apenas `11/80`).

---

### 5.2. As 7 Linhas Descobertas na Frota 7 (`melhor_neurobus_f7.npz`)

| Linha | Tipo | Partida / Hubs | Paradas | Extensão | Volta | Entregas (Dir / Pós-Int) | Pico | Porte Sugerido | Itinerário Fixo Completo |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **B1** | `CIRC` | T. Bessa *(Lagoa, Varadouro)* | 12 | 37,71 km | 111,9 m | **443** (422 / 21) | 79/80 | Padron | T. Bessa → Manaíra Shop. → Independência → T. Lagoa → T. Varadouro → Cruz Armas → Cristo Mazilli → Geisel → Josefa Tav. → Mang. Shop. → Pç. da Paz → UFPB → Tambaú Int. → Retão Manaíra → Bessa → T. Bessa |
| **B2** | `CIRC` | T. Mangabeira *(Lagoa, Varadouro)* | 11 | 35,71 km | 102,2 m | **310** (279 / 31) | 61/80 | Padron | T. Mangabeira → Josefa Tav. → Mang. Shop. → Pç. da Paz → HULW → Torre → T. Lagoa → T. Varadouro → Cruz Armas → B. Indústrias → Cristo Res. → Cristo Mazilli → Geisel → Valentina → T. Mangabeira |
| **B3** | `CIRC` | T. Varadouro *(Lagoa, Bessa)* | 12 | 32,02 km | 94,5 m | **316** (280 / 36) | 63/80 | Padron | T. Varadouro → T. Lagoa → Independência → Esp. Cultural → Manaíra Shop. → T. Bessa → Bessa → Retão Manaíra → Busto Tambaú → Cabo Branco → Altiplano → UFPB → HULW → Torre → Jaguaribe → T. Varadouro |
| **B4** | `CIRC` | T. Mangabeira *(Penha)* | 13 | 32,04 km | 94,5 m | **318** (291 / 27) | 63/80 | Padron | T. Mangabeira → **CI-UFPB** → T. Penha → Penha → Seixas → Cabo Branco → Busto Tambaú → Retão Manaíra → Manaíra Shop. → Esp. Cultural → Expedic. → UFPB → Jd. Cid. Univ. → Pç. da Paz → Mang. Shop. → T. Mangabeira |
| **B5** | `CIRC` | T. Lagoa *(Varadouro)* | 12 | 35,90 km | 107,1 m | **322** (305 / 17) | 69/80 | Padron | T. Lagoa → T. Varadouro → Cruz Armas → B. Indústrias → Cristo Res. → Cristo Mazilli → HULW → UFPB → Altiplano → Cabo Branco → Busto Tambaú → Retão Manaíra → Manaíra Shop. → Independência → T. Lagoa |
| **B6** | `CIRC` | T. Penha *(Mangabeira, Lagoa)* | 12 | 33,71 km | 98,7 m | **259** (206 / 53) | 62/80 | Padron | T. Penha → Mang. VIII → T. Mangabeira → Valentina → Geisel → Cristo Mazilli → Jaguaribe → T. Lagoa → Independência → Esp. Cultural → Tambaú Int. → Busto Tambaú → Cabo Branco → Seixas → Penha → T. Penha |
| **B7** | `CIRC` | T. Penha *(Lagoa, Varadouro)* | 10 | 36,91 km | 103,3 m | **247** (219 / 28) | 55/80 | Padron | T. Penha → **CI-UFPB** → Jd. Cid. Univ. → UFPB → Expedic. → Torre → T. Lagoa → T. Varadouro → Cruz Armas → B. Indústrias → Geisel → Josefa Tav. → Mang. VIII → T. Penha |

![Visão Geral da Frota 7 no Mapa Real de João Pessoa](resultados/mapa_frota7_geral.png)

#### Interpretabilidade Caixa-Branca da MLP da Frota 7 (`rede_neural_f7.png`)

Inspecionando a sensibilidade linear aproximada ($\mathbf{W}_1 \mathbf{w}_2$) e a magnitude dos pesos evoluídos em `melhor_neurobus_f7.npz` (`máx |w| = 2.252`), observa-se que a rede aprendeu estratégias urbanas transparentes sem nenhuma regra hardcoded:

- **Repelente dominante (`S04 Cobertura por Outras Linhas`, efeito líquido `−7.91`, `‖W1‖₂ = 3.44`):** penaliza fortemente paradas já atendidas por linhas anteriores, garantindo automaticamente 100% de cobertura sem abandonar bairros periféricos.
- **Atrator de 2 saltos (`S05 Demanda Não Coberta na Vizinhança`, maior peso individual da rede `|w| = 2.25`, efeito `+1.36`):** "enxerga" um salto adiante para puxar a rota em direção a regiões descobertas (como `CI-UFPB`, `Penha` e `Seixas`).
- **Atratores de demanda e fluidez (`S01 Geração +1.62`, `S03 Afinidade OD +1.22`, `S10 Suavidade cos θ +1.29`):** conectam origens aos seus destinos reais em corredores contínuos.
- **Freio de custo (`S11 Custo da Aresta −2.81` e `S08 Progresso −3.07`):** controla o tamanho das voltas e evita desvios caros.

![Diagrama da MLP Construtora da Frota 7](resultados/rede_neural_f7.png)

---

### 5.3. Histórico de Evolução Científica (`v1 → v4.2`)

Cada versão do projeto surgiu diretamente da análise empírica de falhas detectadas nos experimentos anteriores:

| Versão | Diagnóstico Empírico | Correção Estrutural Aplicada |
| :---: | :--- | :--- |
| **v1 → v2** | **Reward hacking:** 3 ônibus em loops curtos no Centro abandonavam `CI-UFPB`, `Bessa` e `Mangabeira VIII` (espera > 55p). | Expansão para 4 terminais, espera quadrática com SLA, penalidade por nó esquecido e índice de Jaccard. |
| **v3** | Desembarque restrito a terminais era irreal; 1 MLP por ônibus não escalava para 10+ linhas; "ping-pong" entre nós. | Mapa real OSM de João Pessoa (33 nós, 5 terminais), matriz OD, *No-U-Turn* e **Parameter Sharing** (1 MLP + DNA). |
| **v4** | Despacho passo a passo gerava rotas irregulares ("teia de aranha"); na Frota 10, Jaccard contínuo + baldeação instantânea derrubaram entregas diretas de 1.114 (F5) para 606 (F10). | Mudança para **MLP Construtora de Linhas Fixas**, passageiros estritamente inteiros, `0.0` bônus gratuito por baldeação e remoção da âncora morta. |
| **v4.1** | Deadzone do Jaccard (`≤ 0.25`) + buffer de baldeação (2p) + liberação de circulares quebraram o paradoxo de diretas, mas o teto por nº de paradas deu às linhas *Ida e Volta* voltas irreais de 209–232 min. | **Teto simétrico de ciclo completo** (`≤ 115 min` e `≤ 38 km`) + **custo físico de tempo em veículo (`W_TEMPO_A_BORDO = 0.65`)** na **v4.2** — zero cotas artificiais, voltas limitadas a `≤ 112.9 min` e emergência natural da Frota 7 ótima. |

---

### 5.4. Vantagens, Limitações e Trabalhos Futuros

#### Vantagens
- **Otimização híbrida end-to-end sem gradientes:** evolui simultaneamente a política construtora contínua (183 pesos) e variáveis discretas/mistas da malha (terminais, alcance, topologia circular vs. I/V) sob uma recompensa global não-diferenciável após 60 passos de simulação.
- **Roteamento estruturalmente válido por construção:** 100% das rotas geradas respeitam conectividade viária, ausência de ciclos internos no mesmo sentido, cobertura universal e teto físico de ciclo.
- **Inferência instantânea e interpretável:** após o treino offline, gerar a malha completa leva milissegundos, e os pesos de apenas 11 sensores semânticos permitem auditoria caixa-branca.

#### Limitações Conhecidas
1. **Demanda OD sintética e estacionária:** embora a topologia, as coordenadas e os polos geradores sejam reais de João Pessoa, a matriz OD é sintética e estacionária (sem assimetria pendular extrema das 07h00 bairro → centro), pois dados de bilhetagem eletrônica do Passe Legal são privados.
2. **Emergência de 100% Circulares na Frota 7:** sob demanda OD relativamente simétrica entre polos e teto simétrico de $115\text{ min}$, uma linha *Circular* atende até 13 paradas distintas por volta (custo $1\times$), enquanto uma *Ida e Volta* paga $2\times$ a extensão para percorrer o mesmo corredor (atendendo ~6 paradas distintas no mesmo teto). Sob forte demanda pendular unidirecional ou restrição de frequência (*headway*), linhas radiais *Ida e Volta* e alimentadoras ganhariam vantagem natural (como já começou a emergir na `B6 [I/V]` da Frota 10).
3. **Um veículo por linha:** o modelo aloca 1 veículo por linha fixa sem otimizar conjuntamente a frequência (*headway*) de múltiplos ônibus por linha.
4. **Escala do grafo:** 33 macro-nós representam corredores e polos principais, não os milhares de pontos de parada individuais da rede GTFS completa.

#### Trabalhos Futuros
- **Integração com dados reais GTFS / Semob-JP e matriz OD pendular por faixa horária** (pico manhã, entrepico e pico tarde).
- **Otimização Multiobjetivo Real com NSGA-II** (Deb et al., 2002) para expor diretamente a fronteira de Pareto entre *Entregas Diretas*, *Tempo a Bordo*, *SLA de Espera* e *Custo Operacional (km)* sem agregar tudo em um escalar único.
- **Otimização conjunta de Frequência (*Headway*) + Integração direta com o CSP do Trabalho 2**, passando um JSON de linhas + frota mínima por linha ao alocador de garagem.
- **Escala para redes massivas com GNNs / Pointer Networks** e controle operacional em tempo real com **PPO** (*Proximal Policy Optimization*) para despacho dinâmico diante de congestionamentos.

---

## 6. Referências Bibliográficas

- **CEDER, Avishai.** *Public Transit Planning and Operation: Modeling, Practice and Behavior*. 2nd ed. Boca Raton: CRC Press, 2016.
- **DEB, Kalyanmoy; PRATAP, Amrit; AGARWAL, Sameer; MEYARIVAN, T.** A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation*, v. 6, n. 2, p. 182–197, 2002.
- **GOLDBERG, David E.** *Genetic Algorithms in Search, Optimization, and Machine Learning*. Reading, MA: Addison-Wesley, 1989.
- **GOODFELLOW, Ian; BENGIO, Yoshua; COURVILLE, Aaron.** *Deep Learning*. Cambridge, MA: MIT Press, 2016.
- **GUIHAIRE, Valérie; HAO, Jin-Kao.** Transit network design and scheduling: A global review. *Transportation Research Part A: Policy and Practice*, v. 42, n. 10, p. 1251–1273, 2008.
- **MITCHELL, Melanie.** *An Introduction to Genetic Algorithms*. Cambridge, MA: MIT Press, 1998.
- **RUSSELL, Stuart; NORVIG, Peter.** *Artificial Intelligence: A Modern Approach*. 4th ed. Hoboken: Pearson, 2021.
- **SALIMANS, Tim; HO, Jonathan; CHEN, Xi; SIDOR, Szymon; SUTSKEVER, Ilya.** Evolution Strategies as a Scalable Alternative to Reinforcement Learning. *arXiv preprint arXiv:1703.03864* (OpenAI), 2017.
- **STANLEY, Kenneth O.; CLUNE, Jeff; LEHMAN, Joel; MIIKKULAINEN, Risto.** Designing neural networks through neuroevolution. *Nature Machine Intelligence*, v. 1, n. 1, p. 24–35, 2019.
- **SUTTON, Richard S.; BARTO, Andrew G.** *Reinforcement Learning: An Introduction*. 2nd ed. Cambridge, MA: MIT Press, 2018.
