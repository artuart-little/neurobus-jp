# NeuroBus João Pessoa (v4.2)

**Projeto automático de malha de linhas fixas de ônibus em João Pessoa por Neuroevolução (MLP + Algoritmo Genético).**

Desenvolvido na disciplina de **Introdução à Inteligência Artificial (2026.2)** — **UFPB / Centro de Informática (CI) · CDIA**  
**Professor:** Profº Lucídio Cabral · **Equipe:** Artur Almeida, Elton de Assis e Lucas Oliveira

![Visão Geral da Frota 7 no Mapa Real de João Pessoa](resultados/mapa_frota7_geral.png)

---

## 1. Visão Geral

O **NeuroBus João Pessoa** aborda o *Transit Network Design Problem (TNDP)* sobre a geografia real da capital paraibana. Em vez de usar rotas manuais ou despacho aleatório passo a passo, o sistema evolui uma **Rede Neural Construtora (MLP)** combinada a um **DNA de Linha** que sintetiza automaticamente uma malha de **linhas fixas** (*Circulares* e *Ida e Volta*) e a avalia em uma simulação Origem-Destino (OD) de pico matinal.

- **Mapa real georreferenciado:** **33 nós** (`lat`, `lon`) — **5 Terminais de Integração** (`T. Bessa`, `T. Varadouro`, `T. Lagoa`, `T. Penha`, `T. Mangabeira`) e **28 paradas estratégicas** (incluindo **CI-UFPB**, UFPB Campus I, HULW, Manaíra Shopping, Orla, Altiplano, Mangabeira, Valentina, Cristo e Bairro das Indústrias), conectados por **73 corredores viários** sobre mapa escuro do OpenStreetMap.
- **Física operacional realista (v4.2):** passageiros estritamente inteiros (`2.817` no pico de `60` passos), capacidade *Padron* (`80` lugares), baldeação em terminais com **buffer de 2 passos**, tempo nas paradas (`10 + 2*sobem + 1*descem` segundos), **teto simétrico de ciclo (`≤ 115 min` e `≤ 38 km`)** e custo de **tempo em veículo (*In-Vehicle Time*)**.
- **Integração com o Ecossistema NUBUS (Trabalho 2 — CSP):** cada linha descoberta é exportada em `.json` e `.txt` com itinerário fixo, extensão, duração de volta, `pico_a_bordo` e **Porte Sugerido** (`Micro ≤ 40`, `Padron 41–80` ou `Padron Lotado / Avaliar Articulado`), alimentando diretamente o alocador físico de garagem baseado em Satisfação de Restrições (CSP).

---

## 2. Como o Sistema Funciona

```mermaid
flowchart TD
    A["Mapa Real de João Pessoa (33 nós · 5 terminais · 73 arestas)"] --> B["Indivíduo (MLP 11→14→1 + DNA 3×N)"]
    B --> C["Construtor Determinístico de Linhas Fixas"]
    C --> D["Malha Validada (Circular / Ida e Volta · Teto ≤ 115 min e ≤ 38 km)"]
    D --> E["Simulador OD Inteiro (60 passos · Buffer 2p · Fórmula NUBUS)"]
    E --> F["Função de Fitness v4.2 (Entregas + SLA + Deadzone Jaccard + Tempo a Bordo)"]
    F --> G{"Fim das 260 gerações?"}
    G -- "Não" --> H["Algoritmo Genético (Elitismo + Torneio + BLX-0.2 + Mutação Adaptativa)"]
    H --> B
    G -- "Sim" --> I["Modelos .npz + Relatórios JSON/TXT + Gráficos + Visualizador Pygame"]
```

### Arquitetura em 4 Pilares

1. **Grafo Georreferenciado e Demanda OD Inteira:** as arestas usam distância geodésica (`Haversine × 1,18`) com menores caminhos pré-calculados por **Dijkstra** e projeção **Web Mercator** alinhada a `assets/mapa_jp.png`. A matriz OD gera `2.817` passageiros inteiros em `60` passos, com embarque direcional inteligente e zero bônus gratuito por baldeação (só pontua quando o passageiro chega ao destino final).
2. **MLP Construtora Compartilhada + DNA de Linha:** uma única rede neural `11 → 14 (tanh) → 1 (linear)` (**183 pesos** em `[-4, +4]`) é compartilhada entre todas as linhas (*Parameter Sharing*), enquanto cada linha `k` possui um DNA enxuto de **3 genes**:
   - `terminal_inicio`: um dos 5 terminais de integração;
   - `perfil_alcance` (`0.0` a `1.0`): define o alvo entre `4` e `13` paradas intermediárias via `round(4 + 9 * perfil_alcance)`;
   - `modo_circular` (`0.0` a `1.0`): `≥ 0.5` gera linha **Circular** (pode cruzar outros terminais como hubs); `< 0.5` gera **Ida e Volta**.
   - As `N` linhas são construídas sequencialmente (`k = 0 .. N-1`) usando **11 sensores normalizados**: geração (`S01`), atratividade (`S02`), afinidade OD com a rota (`S03`), cobertura por linhas anteriores (`S04`), demanda não coberta na vizinhança (`S05`), terminal de fechamento (`S06`), terminal hub intermediário (`S07`), progresso de comprimento/tempo (`S08`), distância ao terminal de fechamento (`S09`), suavidade direcional `cos θ` (`S10`) e distância da aresta (`S11`).
3. **Função de Fitness Anti-Reward-Hacking:** premia **entregas diretas** (`+34`), **entregas pós-integração** (`+16`) e **cobertura 100% das 28 paradas**; penaliza paradas esquecidas, violação do **SLA de espera (`≤ 18 passos`)**, fila restante/abandono de integração, retidos a bordo, **tempo médio a bordo**, distância rodada (`km`), clones entre pares (`Jaccard > 0,65`) e excesso de sobreposição média apenas acima da **zona livre (`Jaccard ≤ 0,25`)**.
4. **Algoritmo Genético Paralelo:** população `120`, elite `10`, `260` gerações, seleção por torneio (`k = 3`), crossover **BLX-0.2** nos pesos + pareado linha a linha no DNA, mutação gaussiana adaptativa (`σ: 0,45 → 0,10`) e reinjeção anti-estagnação de `15%` após `25` gerações sem melhora.

---

## 3. Resultados Principais (5 vs. 7 vs. 8 vs. 10 Linhas)

Todos os cenários foram treinados sob a mesma física v4.2 (`260` gerações, população `120`, `seed = 42`, `2.817` passageiros inteiros):

| Frota | Fitness | Entregas | Diretas (%) | Pós-Int. | Cobertura | Divers. (1−J) | Espera Máx. (SLA ≤ 18p) | Tempo a Bordo | Volta Máx. | Distância | Eficiência | Porte / Pico |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **5 linhas** | 46.929 | 2.024 | 1.674 (82,7%) | 350 | 100% | 78,3% | 17,7 p | 8,73 p/pax | 112,9 m | 788 km | **2,57 / km** | **5/5 Lotados (`80/80`)** |
| **7 linhas ★** | **55.899** | **2.215** | **2.002 (90,4%)** | **213** | **100%** | **76,7%** | **14,5 p** | **8,11 p/pax** | **111,9 m** | **1.014 km** | **2,18 / km** | **0/7 Lotados · 7/7 Padron** |
| **8 linhas** | 56.552 | 2.226 | 2.083 (93,6%) | 143 | 100% | 75,1% | 14,7 p | 8,37 p/pax | 109,4 m | 1.172 km | 1,90 / km | 8/8 Padron (45–79) |
| **10 linhas** | 56.937 | 2.245 | 2.133 (95,0%) | 112 | 100% | 75,4% | 13,0 p | 7,97 p/pax | 110,2 m | 1.449 km | 1,55 / km | 6 Padron · 4 Micro (`11–71`) |

![Comparativo Multi-Frota v4.2](resultados/comparativo_frota.png)

### Por que **7 Linhas** é o Ponto Ótimo Operacional?
- **Salto de 5 → 7 linhas:** ganha **+191 entregas** (+9,4%) e **+328 viagens diretas** (+19,6%), derruba a espera máxima de `17,7p` (no limite do SLA) para `14,5p` e **elimina totalmente a superlotação** (de `5/5` veículos travados em `80/80` para `0/7` lotados, com pico médio saudável de `64,6/80`).
- **Retornos decrescentes em 8 e 10 linhas:** subir para `8` linhas custa `+158 km` (+15,6%) para entregar apenas `+11` passageiros; subir para `10` linhas custa `+435 km` (+42,9%) para apenas `+30` entregas, derrubando a eficiência em 29% e gerando veículos subutilizados (como uma linha com pico de `11/80`).

### Resumo das 7 Linhas Descobertas (Frota 7)

| Linha | Tipo | Partida *(Hubs)* | Paradas | Volta | Entregas (Dir/Int) | Pico | Porte | Principais Polos Atendidos |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **B1** | `CIRC` | T. Bessa *(Lagoa, Varadouro)* | 12 | 111,9 m | **443** (422/21) | 79/80 | Padron | Bessa, Manaíra, Lagoa, Varadouro, Cruz Armas, Geisel, Mangabeira, UFPB |
| **B2** | `CIRC` | T. Mangabeira *(Lagoa, Varadouro)* | 11 | 102,2 m | **310** (279/31) | 61/80 | Padron | Mangabeira, Bancários, HULW, Lagoa, Varadouro, B. Indústrias, Cristo, Valentina |
| **B3** | `CIRC` | T. Varadouro *(Lagoa, Bessa)* | 12 | 94,5 m | **316** (280/36) | 63/80 | Padron | Varadouro, Lagoa, Esp. Cultural, Manaíra, Bessa, Orla, Altiplano, UFPB, HULW |
| **B4** | `CIRC` | T. Mangabeira *(Penha)* | 13 | 94,5 m | **318** (291/27) | 63/80 | Padron | Mangabeira, **CI-UFPB**, Penha, Seixas, Cabo Branco, Tambaú, Manaíra, UFPB |
| **B5** | `CIRC` | T. Lagoa *(Varadouro)* | 12 | 107,1 m | **322** (305/17) | 69/80 | Padron | Lagoa, Varadouro, Cruz Armas, B. Indústrias, Cristo, HULW, UFPB, Altiplano, Orla |
| **B6** | `CIRC` | T. Penha *(Mangabeira, Lagoa)* | 12 | 98,7 m | **259** (206/53) | 62/80 | Padron | Penha, Mang. VIII, Mangabeira, Valentina, Geisel, Jaguaribe, Lagoa, Orla, Seixas |
| **B7** | `CIRC` | T. Penha *(Lagoa, Varadouro)* | 10 | 103,3 m | **247** (219/28) | 55/80 | Padron | Penha, **CI-UFPB**, Jd. Cid. Univ., UFPB, Torre, Lagoa, Varadouro, B. Indústrias, Geisel |

*Os itinerários completos parada por parada e as métricas detalhadas estão em [`resultados/rotas_descobertas_f7.txt`](resultados/rotas_descobertas_f7.txt) e [`resultados/rotas_descobertas_f7.json`](resultados/rotas_descobertas_f7.json).*

### Interpretabilidade da Rede Neural (Frota 7)

![Diagrama da MLP Construtora da Frota 7](resultados/rede_neural_f7.png)

- **Repelente dominante (`S04 Cobertura por Outras Linhas`):** aprendeu o maior efeito negativo da rede (`-7,91`), afastando novas linhas de paradas já saturadas e garantindo 100% de cobertura sem regras fixas.
- **Radar de 2 saltos (`S05 Demanda Não Coberta na Vizinhança`):** detém o maior peso individual da MLP (`|w| = 2,25`), puxando rotas para regiões ainda descobertas como `CI-UFPB`, `Penha` e `Seixas`.
- **Equilíbrio entre demanda e custo:** `S01` (geração), `S03` (afinidade OD) e `S10` (suavidade `cos θ`) atuam como atratores positivos, contrabalanceados por `S11` (distância da aresta) e `S08` (progresso do ciclo).

---

## 4. Como Executar

### Instalação (`.venv`)

```powershell
# Windows (PowerShell)
git clone https://github.com/artuart-little/neurobus-jp.git
cd neurobus-jp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

```bash
# Linux / macOS
git clone https://github.com/artuart-little/neurobus-jp.git
cd neurobus-jp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Comandos Principais

| Ação | Comando (dentro de `neurobus-jp/`) |
| :--- | :--- |
| **Visualizar a Frota 7 vencedora no Pygame** | `python -m src.treinamento --ver --frota 7 --fps 6` |
| Visualizar outra frota treinada (`5`, `8` ou `10`) | `python -m src.treinamento --ver --frota 10 --fps 6` |
| **Visualizar evolução instantânea (`0 ms`) da Frota 7** | `python -m src.treinamento --evolucao --frota 7` |
| Treinar e visualizar evolução ao vivo (em tempo real) | `python -m src.treinamento --evolucao --frota 7 --ao-vivo --geracoes 60` |
| Treinar uma frota do zero (headless) | `python -m src.treinamento --treinar --frota 7 --geracoes 260 --seed 42` |
| Gerar comparativo `5 vs. 7 vs. 8 vs. 10` (usa `.npz` salvos) | `python -m src.treinamento --comparar-frota --frotas 5 7 8 10` |
| Validar grafo, construtor e simulador OD | `python -m src.ambiente` |
| Gerar diagrama de pesos da MLP | `python scripts/desenhar_rede.py --frota 7 --saida resultados/rede_neural_f7.png` |
| Regerar o fundo cartográfico real de JP | `python scripts/baixar_mapa_jp.py` |

### Atalhos Interativos no Pygame

| Tecla | Ação |
| :---: | :--- |
| `1` – `9` / `TAB` / `←` `→` | Isola e navega entre linhas individuais (exibindo o itinerário completo no HUD) |
| `0` | Volta para a visão geral com todas as linhas |
| `C` | Mostra/oculta distâncias (`km`) nos corredores e legenda de terminais |
| `H` | Destaca paradas críticas (alta espera / SLA) |
| `ESPAÇO` / `↑` `↓` / `R` / `ESC` | Pausar · ajustar velocidade (`passos/s`) · animar/reiniciar turno · sair |
| `N` / `B` / `G` / `D` *(no `--evolucao`)* | Próximo/anterior marco (`0 ms`) · alternar Início ↔ Campeã · rastro fantasma inicial |

---

## 5. Estrutura do Repositório

```text
neurobus-jp/
├── assets/
│   └── mapa_jp.png                      # Fundo georreferenciado de João Pessoa (OSM Dark Matter)
├── docs/
│   ├── GUIA_APRESENTACAO.md             # Roteiro dos 12 slides, demo Pygame e referência técnica v4.2
│   ├── GUIA_ESTUDO_FIEL_AULA.md         # Alinhamento com os slides da disciplina, conta da MLP e 15 Q&As
│   └── slides_assets/                   # Ativos exclusivos de slides (GIF da evolução e mapas B1/B4)
├── resultados/
│   ├── melhor_neurobus_f{5,7,8,10}.npz  # Modelos v4.2 congelados (pesos + DNA + histórico)
│   ├── rotas_descobertas_f{5,7,8,10}.{txt,json}
│   ├── grafico_aprendizado_f{5,7,8,10}.png
│   ├── comparativo_frota.png            # Comparativo 5 vs. 7 vs. 8 vs. 10 linhas
│   ├── mapa_frota7_geral.png            # Snapshot da Frota 7 vencedora
│   ├── painel_evolucao_f7.png           # Painel 2x2: Geração 0 Sem Treino -> Geração 260 Campeã
│   ├── marcos_evolucao_f7.npz           # 6 marcos pré-gravados para replay instantâneo (0 ms)
│   ├── rede_neural_f7.png               # Pesos da MLP (Frota 7)
│   └── rede_neural_conexoes.png         # Pesos da MLP (Frota 10)
├── scripts/
│   ├── baixar_mapa_jp.py                # Baixa tiles OSM no bounding box Web Mercator
│   ├── desenhar_rede.py                 # Gera imagem da MLP (11 -> 14 -> 1)
│   ├── gerar_assets_slides.py           # Gera snapshots headless da Frota 7
│   └── gerar_marcos_evolucao.py         # Gera marcos (0 ms), painel 2x2 e GIF da evolução
├── src/
│   ├── config.py                        # Nós reais, matriz OD, arestas, hiperparâmetros e pesos
│   ├── mapa_jp.py                       # Grafo, Haversine, Dijkstra e projeção Web Mercator
│   ├── rede_neural.py                   # MLP compartilhada em NumPy puro
│   ├── construtor_rotas.py              # Construtor determinístico sob teto de 115 min / 38 km
│   ├── individuo.py                     # Cromossomo (MLP + DNA 3×N) e serialização .npz
│   ├── ambiente.py                      # Simulador OD inteiro, buffer 2p, Jaccard e fitness
│   ├── genetico.py                      # Algoritmo Genético paralelo (BLX-0.2, adaptativo)
│   ├── treinamento.py                   # CLI principal, gráficos e relatórios
│   └── visualizacao.py                  # Interface gráfica Pygame com HUD interativo
├── .gitignore
├── README.md
└── requirements.txt
```

---

## 6. Evolução do Modelo, Limitações e Referências

### Histórico de Evolução (`v1 → v4.2`)
- **v1 → v2:** correção de *reward hacking* (loops no Centro abandonando periferias) com cobertura universal e SLA de espera.
- **v3:** migração para mapa real OSM de João Pessoa (33 nós, 5 terminais), matriz OD e *Parameter Sharing* (1 MLP + DNA).
- **v4 → v4.1:** troca do despacho passo a passo para **MLP Construtora de Linhas Fixas**, passageiros inteiros, remoção de bônus gratuito de baldeação, buffer de 2 passos e **Deadzone do Jaccard (`≤ 25%`)**.
- **v4.2 (atual):** inclusão de **teto simétrico de ciclo (`≤ 115 min` / `≤ 38 km`)** e **custo de tempo em veículo**, eliminando voltas irreais de 200+ min sem impor cotas artificiais.

### Limitações Conhecidas e Trabalhos Futuros
- **Demanda OD sintética e estacionária:** a bilhetagem real do Passe Legal é privada; sob demanda distribuída e teto simétrico de `115 min`, linhas circulares tendem a predominar (cobrem até 13 paradas distintas com custo `1×`, contra `2×` de ida e volta). A arquitetura está desacoplada para receber dados reais **GTFS / Semob-JP** e picos pendulares por faixa horária.
- **Próximos passos:** otimização multiobjetivo real com **NSGA-II**, dimensionamento conjunto de frequência (*headway*) por linha, integração direta com o **CSP do Trabalho 2**, além de **GNNs / Pointer Networks** e **PPO** para operação dinâmica em grafos massivos.

### Referências
- **CEDER, A.** *Public Transit Planning and Operation: Modeling, Practice and Behavior*. 2nd ed. CRC Press, 2016.
- **DEB, K. et al.** A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Trans. Evolutionary Computation*, 6(2), 182–197, 2002.
- **GOLDBERG, D. E.** *Genetic Algorithms in Search, Optimization, and Machine Learning*. Addison-Wesley, 1989.
- **GOODFELLOW, I.; BENGIO, Y.; COURVILLE, A.** *Deep Learning*. MIT Press, 2016.
- **GUIHAIRE, V.; HAO, J.-K.** Transit network design and scheduling: A global review. *Transportation Research Part A*, 42(10), 1251–1273, 2008.
- **MITCHELL, M.** *An Introduction to Genetic Algorithms*. MIT Press, 1998.
- **RUSSELL, S.; NORVIG, P.** *Artificial Intelligence: A Modern Approach*. 4th ed. Pearson, 2021.
- **SALIMANS, T. et al.** Evolution Strategies as a Scalable Alternative to Reinforcement Learning. *arXiv:1703.03864* (OpenAI), 2017.
- **STANLEY, K. O. et al.** Designing neural networks through neuroevolution. *Nature Machine Intelligence*, 1(1), 24–35, 2019.
- **SUTTON, R. S.; BARTO, A. G.** *Reinforcement Learning: An Introduction*. 2nd ed. MIT Press, 2018.
