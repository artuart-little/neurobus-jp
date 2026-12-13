# Guia Completo de Apresentação, Código e Defesa — NeuroBus João Pessoa (v4.2)

**Disciplina:** Introdução à Inteligência Artificial (2026.2) — UFPB / CI / CDIA  
**Professor:** Profº Lucídio Cabral  
**Equipe:** **Artur Almeida** · **Elton de Assis** · **Lucas Oliveira**  
**Duração Total Alvo:** 15 a 18 minutos (12 slides + 2–3 min de Demo ao Vivo no Pygame) + arguição da banca  
**Pastas de Imagens Prontas para Google Slides:** [`../resultados/`](../resultados/) (mapas gerais e gráficos) e [`slides_assets/`](slides_assets/) (GIF animado e linhas isoladas B1/B4)

> **Nota sobre este documento:** este guia interno centraliza **todo** o material de apoio da equipe — roteiro dos 12 slides, walkthrough numérico real, demo ao vivo, banco de 14 Q&As da banca e a **Referência Técnica Completa do Código e da Modelagem v4.2 (Seção 5)** — mantendo o [`../README.md`](../README.md) enxuto e limpo para o GitHub.

---

## 0. Divisão Equilibrada da Equipe e Dicas Rápidas de Google Slides

| Bloco | Slides | Apresentador Sugerido | Tempo | Foco Principal |
| :--- | :---: | :--- | :---: | :--- |
| **Bloco 1 — Problema, Física e Ciência** | Slides 1 a 4 | **Elton de Assis** | ~4,5 min | Problema em JP, conexão com Trabalho 2 (CSP), física OD v4.2 e evolução v1→v4.2 |
| **Bloco 2 — Neuroevolução por Dentro** | Slides 5 a 8 | **Artur Almeida** | ~5,5 min | MLP + DNA, caixa-branca dos pesos, walkthrough numérico real (B4) e AG |
| **Bloco 3 — Resultados, Demo e Fechamento** | Slides 9 a 12 + Demo | **Lucas Oliveira** *(fechamento conjunto)* | ~6,5 min | Comparativo 5/7/8/10 (Pareto), Frota 7, Demo Pygame ao vivo, limitações e futuro |

> **Dicas visuais para montar no Google Slides em 15 minutos:**
> - Use fundo escuro (`#0F172A`) nos slides que exibem os mapas do Pygame e `rede_neural_f7.png` (eles já têm fundo `#0F172A`, então se fundem sem bordas brancas).
> - Use fundo branco limpo nos slides com `comparativo_frota.png` e `grafico_aprendizado_f7.png`.
> - Regra de ouro: **máximo 4 bullets curtos por slide** (nunca leia o slide; deixe a explicação rica no roteiro de fala abaixo).

### Mapa Rápido de Imagens para os Slides (Sem Duplicatas)

| Arquivo (caminho a partir da raiz do repo) | Onde Colar |
| :--- | :--- |
| `resultados/mapa_frota7_geral.png` | Slide 1 (capa/mini preview) e Slide 10 (Malha Vencedora) + Plano B da Demo |
| `resultados/rede_neural_f7.png` | Slide 6 (Interpretabilidade Caixa-Branca da MLP da Frota 7) |
| `resultados/grafico_aprendizado_f7.png` | Slide 8 (Evolução do AG + evento anti-estagnação na ger. ~203) |
| `resultados/painel_evolucao_f7.png` | Slide 8 ou Slide 11 (Painel 2×2: Ger. 0 Sem Treino → Ger. 260 Campeã) |
| `docs/slides_assets/evolucao_f7.gif` | Slide 8 ou Slide 11 (GIF animado automático dos 6 marcos — arraste no Google Slides!) |
| `resultados/comparativo_frota.png` | Slide 9 (Comparativo 5 vs. 7 vs. 8 vs. 10 — Prova de Pareto) |
| `docs/slides_assets/mapa_frota7_linha_b1.png` | Slide 10 (Linha Troncal B1 — 443 entregas) + Plano B da Demo |
| `docs/slides_assets/mapa_frota7_linha_b4.png` | Slide 7 (contexto visual do walkthrough) e Slide 10 (Linha B4 — CI-UFPB/Orla/UFPB) |
| `resultados/grafico_aprendizado_f10.png` | Slide reserva / Q&A (caso a banca pergunte sobre escalabilidade para 10 linhas) |
| `resultados/rede_neural_conexoes.png` | Slide reserva / Q&A (MLP da Frota 10 com `máx |w| = 2,29`) |

---

## 1. Roteiro Slide a Slide (12 Slides)

---

### Slide 1 — Capa: NeuroBus João Pessoa (v4.2)
- **Objetivo:** Posicionar o projeto como aplicação rigorosa de Neuroevolução a um problema real de mobilidade urbana em João Pessoa.
- **Quem fala:** Elton de Assis · **Tempo:** 30 s
- **Imagem (`resultados/`):** `mapa_frota7_geral.png` (recorte limpo da área do mapa à direita, fundo `#0F172A`)
- **Bullets na tela:**
  - **Projeto de Malha de Ônibus por Neuroevolução** (*Transit Network Design*)
  - Mapa real de João Pessoa: **33 nós · 5 terminais · 73 corredores viários**
  - Disciplina: Introdução à IA (2026.2) — Profº Lucídio Cabral · CI / UFPB
  - Artur Almeida · Elton de Assis · Lucas Oliveira
- **Roteiro de fala:**
  > "Boa tarde, professor e colegas. Hoje apresentamos o **NeuroBus João Pessoa v4.2**, onde aplicamos **Neuroevolução** — redes neurais evoluídas por algoritmo genético — para projetar automaticamente uma malha completa de linhas fixas de ônibus sobre o mapa real de João Pessoa, integrando diretamente o que fizemos no ecossistema NUBUS."

---

### Slide 2 — O Problema e a Ponte com o Ecossistema NUBUS (Trabalho 2)
- **Objetivo:** Mostrar o caráter NP-difícil do *Transit Network Design* e a continuidade arquitetural direta com o Trabalho 2 (CSP).
- **Quem fala:** Elton de Assis · **Tempo:** 1 min
- **Visual sugerido:** Diagrama horizontal de 2 caixas no Google Slides (`[Trabalho 3: NeuroBus — Projeto da Malha]` → *itinerários fixos + `pico_a_bordo` + Porte Sugerido* → `[Trabalho 2: CSP — Alocação de Frota na Garagem]`).
- **Bullets na tela:**
  - **Problema (TNDP):** desenhar `N` linhas fixas equilibrando cobertura, entregas diretas, espera (SLA), tempo a bordo e km rodado
  - Espaço combinatório explosivo e recompensa **global atrasada** (não-diferenciável)
  - **Pipeline NUBUS:**
    - **NeuroBus (T3):** descobre linhas fixas e estima `pico_a_bordo` (Micro / Padron / Articulado)
    - **CSP (T2):** recebe as linhas e aloca chassis físicos respeitando capacidade, gabarito e manutenção
- **Roteiro de fala:**
  > "No Trabalho 2, nós resolvemos o problema tático da garagem: dadas as linhas e sua demanda, um solver de Satisfação de Restrições alocava qual ônibus físico ia para qual linha. A pergunta natural para o Trabalho 3 foi: **como projetar essas linhas do zero com IA?** Esse é o *Transit Network Design Problem*, um problema NP-difícil de otimização combinatória em grafos (Guihaire & Hao, 2008). Nosso NeuroBus fecha o pipeline: ele descobre os itinerários fixos sobre João Pessoa e já exporta o pico de passageiros e o porte sugerido — Micro, Padron ou Articulado — pronto para alimentar o CSP."

---

### Slide 3 — Modelagem do Ambiente: Grafo Real e Física Operacional v4.2
- **Objetivo:** Demonstrar rigor operacional (zero "brinquedo"): passageiros inteiros, matriz OD, atrito de baldeação e leis físicas reais.
- **Quem fala:** Elton de Assis · **Tempo:** 1,5 min
- **Visual sugerido:** 4 cards limpos de métricas/fórmulas + miniatura de `mapa_frota7_geral.png`.
- **Bullets na tela:**
  - **Grafo georreferenciado:** 33 nós (`lat`/`lon`, 5 terminais + 28 paradas incl. **CI-UFPB**), 73 arestas (`Haversine × 1,18`), Dijkstra e Web Mercator
  - **Demanda OD estritamente inteira:** **2.817 passageiros** no pico matinal (`60 passos` ≈ 90 min, capacidade Padron = **80**)
  - **Atrito real de baldeação:** **buffer de 2 passos** nos terminais + **zero bônus gratuito** por desembarcar para integrar
  - **Leis físicas v4.2:**
    - Tempo nas paradas (NUBUS): `t = 10 + 2*sobem + 1*descem` (segundos)
    - **Teto simétrico de ciclo:** `≤ 115 min` e `≤ 38 km` (tanto Circular `1×` quanto I/V `2×`)
    - **Custo de Tempo a Bordo** (*In-Vehicle Time*, `W_TEMPO_A_BORDO = 0,65`)
- **Roteiro de fala:**
  > "Para evitar uma simulação artificial, modelamos a física real de operação. Nosso grafo tem 33 polos reais de João Pessoa — incluindo o **CI-UFPB** aqui em Mangabeira — e 5 terminais de integração: Varadouro, Lagoa, Bessa, Mangabeira e Penha. Geramos exatamente **2.817 passageiros inteiros** em uma matriz Origem-Destino durante 60 passos de pico matinal. Dois detalhes são cruciais: primeiro, baldeação tem custo real — o passageiro espera 2 passos no terminal antes de poder pegar a segunda linha e só gera pontuação quando chega ao destino final; segundo, aplicamos o tempo operacional real nas paradas, um **teto simétrico de 115 minutos por volta** para qualquer linha e um custo físico de **tempo a bordo**, penalizando rotas que passeiam com passageiros dentro do ônibus."

---

### Slide 4 — Evolução Científica: Do *Reward Hacking* (v1) à Física Realista (v4.2)
- **Objetivo:** Provar maturidade científica mostrando como diagnosticamos e corrigimos falhas reais sem "forçar cotas".
- **Quem fala:** Elton de Assis · **Tempo:** 1,5 min
- **Visual sugerido:** Linha do tempo horizontal de 4 blocos (`v1–v2` → `v3` → `v4` → `v4.1–v4.2`).
- **Bullets na tela:**
  - **v1 → v2 (Reward Hacking):** ônibus em loops no Centro abandonavam CI-UFPB e Bessa ⇒ penalidade SLA + cobertura 100%
  - **v3 (Teia de Aranha):** despacho passo a passo sem linhas fixas ⇒ mudança para **MLP Construtora de Linhas Fixas**
  - **v4 (Paradoxo das Diretas):** Jaccard contínuo fragmentou Frota 10 (`606` diretas vs. `1.114` na F5) ⇒ **Deadzone Jaccard (`≤ 25%`)** + buffer 2p
  - **v4.1 → v4.2 (Voltas de 230 min):** limite por paradas dava `2×` mais tempo a I/V ⇒ **teto simétrico `≤ 115 min` + Tempo a Bordo** (sem cotas artificiais!)
- **Roteiro de fala:**
  > "Uma das lições mais valiosas de IA neste projeto foi lidar com **reward hacking**. Na v1, a IA descobriu que ficar rodando no Centro dava mais pontos do que ir até o CI-UFPB ou o Bessa. Na v4, quando introduzimos penalidade contínua de Jaccard para evitar sobreposição, a Frota 10 fragmentou tanto a cidade que as entregas diretas caíram pela metade! Na v4.1, substituímos isso por uma **zona livre de Jaccard até 25%** — liberando corredores compartilhados como a Epitácio e a UFPB — e buffer de 2 passos. Por fim, na **v4.2**, corrigimos voltas irreais de 230 minutos aplicando apenas duas leis físicas sem nenhuma cota artificial: teto simétrico de 115 minutos e custo de tempo a bordo."

---

### Slide 5 — Arquitetura Neuroevolutiva: MLP Compartilhada + DNA de Linha
- **Objetivo:** Explicar claramente a representação do cromossomo e como *Parameter Sharing* permite escalar para `N` linhas.
- **Quem fala:** Artur Almeida · **Tempo:** 1,5 min
- **Visual sugerido:** Esquema limpo mostrando o **Cromossomo** = `[MLP Compartilhada: 183 pesos]` + `[DNA × N linhas: terminal_inicio, perfil_alcance, modo_circular]` alimentando o **Construtor Sequencial (`k = 0 → N-1`)**.
- **Bullets na tela:**
  - **Cromossomo compacto (escala para 10+ linhas):**
    - **1 MLP Compartilhada** (`11 → 14 tanh → 1 linear`): **183 pesos** em `[-4, +4]`
    - **DNA por linha (3 genes):** `terminal_inicio` ∈ 5 terminais, `perfil_alcance` ∈ `[0, 1]`, `modo_circular` ∈ `[0, 1]`
  - **Construção determinística sequencial (`k = 0 .. N-1`):**
    - Cada nova linha "enxerga" onde as linhas anteriores já passaram (`S04`, `S05`)
    - Filtro de validade por **Dijkstra/DFS em µs** garante fechamento simples `≤ 115 min` e `≤ 38 km`
- **Roteiro de fala:**
  > "Agora entrando no coração da IA: em vez de treinar uma rede neural gigante por ônibus — o que explode o número de parâmetros em frotas maiores — usamos **Parameter Sharing**. O cromossomo tem uma **única MLP construtora de 183 pesos** (`11 entradas → 14 neurônios tanh → 1 score linear`) compartilhada por toda a frota, somada a apenas **3 genes de DNA por linha**: terminal de saída, alcance desejado e modo circular ou ida e volta. A mágica acontece na construção sequencial: quando a MLP desenha a linha 4, ela já enxerga exatamente quais bairros as linhas 1, 2 e 3 cobriram — e um verificador em microsegundos garante que todo candidato respeite o teto físico de 115 minutos."

---

### Slide 6 — Interpretabilidade Caixa-Branca: O que a MLP Aprendeu?
- **Objetivo:** Derrubar o mito da "caixa-preta" mostrando os pesos reais da MLP da Frota 7 (`rede_neural_f7.png`).
- **Quem fala:** Artur Almeida · **Tempo:** 1,5 min
- **Imagem (`resultados/`):** `rede_neural_f7.png` (ocupando ~70% da tela à esquerda/centro, fundo `#0F172A`)
- **Bullets na tela (coluna compacta à direita):**
  - **Top Repelente (`S04`, efeito `-7,91`):** rejeita paradas já saturadas por outras linhas ⇒ **100% de cobertura emergente**
  - **Maior Peso Único (`S05`, `|w| = 2,25`):** visão de 2 saltos busca bairros ainda descobertos
  - **Atratores Urbanos:** `S01` Geração (`+1,62`), `S03` Afinidade OD (`+1,22`), `S10` Suavidade `cos θ` (`+1,29`)
  - **Freio Econômico:** `S11` Custo da Aresta (`-2,81`) e `S08` Progresso (`-3,07`)
- **Roteiro de fala:**
  > "Frequentemente se diz que redes neurais são caixas-pretas. Como projetamos 11 sensores com significado urbano claro, conseguimos abrir essa rede! Esta é a imagem real dos 183 pesos evoluídos da nossa **Frota 7**. Olhem para duas conexões grossas que saltam aos olhos: a linha vermelha saindo do **Sensor 04 (Cobertura por Outras Linhas)** tem o maior efeito repelente da rede (`-7,91`), ensinando cada linha a não copiar a anterior; e a linha verde brilhante saindo do **Sensor 05 (Demanda Não Coberta na Vizinhança)** carrega o maior peso individual (`2,25`), funcionando como um radar de dois saltos que puxa novas linhas para bairros esquecidos."

---

### Slide 7 — Walkthrough Real no Código: Como a MLP Decide a Linha B4
- **Objetivo:** Repetir o alto impacto didático do Trabalho 2 mostrando **código real + contas reais** de duas decisões da Linha B4 (`melhor_neurobus_f7.npz`).
- **Quem fala:** Artur Almeida · **Tempo:** 1,5 min
- **Visual sugerido:** À esquerda, bloco de 8 linhas de código real (`forward` + `scores.argmax()`); à direita, tabela compacta com os números reais da Decisão 1 (`T. Mangabeira → CI-UFPB`) e Decisão 12 (`UFPB → Jd. Cid. Univ.`), ou miniatura de `mapa_frota7_linha_b4.png`.
- **Bullets / Tabela na tela (valores 100% reais da Frota 7):**
  - **Passo 1 em `T. Mangabeira` (DNA B4: Circular, alvo 11p):**
    - **`CI-UFPB`** (`S4=0,00` · `S5=0,125`) ⇒ **Score `+2,11`** ★ *Vencedor*
    - `Josefa Tav.` (`S1=1,00`, mas `S4=0,29` já coberta por B1/B2) ⇒ Score `+1,59`
    - `Mang. Shop.` (`S4=0,29`) ⇒ Score `+1,15`
  - **Passo 12 em `UFPB` (vindo de `Expedic.`, `S8=0,91`):**
    - **`Jd. Cid. Univ.`** (`S4=0,00` · `cos θ = +0,999`) ⇒ **Score `+1,72`** ★ *Vencedor*
    - `Pç. da Paz` (`S4=0,29` · `cos θ = +0,78`) ⇒ Score `+1,03`
    - `HULW` (`S4=0,29` · curva reversa `cos θ = -0,32`) ⇒ Score `+0,05`
- **Roteiro de fala:**
  > "Vamos ver a MLP tomando decisões reais na **Linha B4** da Frota 7 — a linha que passa aqui no **CI-UFPB**. Quando B4 sai do Terminal Mangabeira, `Josefa Taveira` tem demanda máxima (`S1=1,0`), mas já foi coberta pelas linhas B1 e B2 (`S4=0,29`). A MLP penaliza essa redundância (`+1,59`) e elege o **CI-UFPB** (`+2,11`), que ainda estava descoberto (`S4=0`) e dá acesso à zona leste descoberta (`S5=0,125`). Lá no Passo 12, saindo de Expedicionários pela UFPB, ela escolhe **Jd. Cidade Universitária** (`+1,72`) combinando cobertura inédita com alinhamento retilíneo perfeito (`cos θ = +0,999`), rejeitando o retorno agudo para o HULW (`+0,05`)."

---

### Slide 8 — Algoritmo Genético e Curva de Aprendizado (Frota 7)
- **Objetivo:** Explicar os operadores evolutivos reais e mostrar a convergência comprovada (sem estagnação precoce) em 260 gerações.
- **Quem fala:** Artur Almeida · **Tempo:** 1 min
- **Imagem (`resultados/`):** `grafico_aprendizado_f7.png` (lado direito, ~60% da largura)
- **Bullets na tela (lado esquerdo):**
  - **População `120` · Elite `10` · `260` gerações · Paralelo (`ProcessPoolExecutor`)**
  - **Seleção:** Torneio `k = 3`
  - **Crossover (`85%`):** **BLX-0.2** nos 183 pesos + **pareado linha `k ↔ k`** no DNA (herança discreta em `modo_circular`)
  - **Mutação Adaptativa:** `σ` decai de `0,45 → 0,10` + *flip* de modo circular
  - **Anti-Estagnação:** após `25` gerações sem melhora, injeta `15%` de imigrantes/perturbação ⇒ **salto real após geração 203!**
- **Roteiro de fala:**
  > "Como treinamos esses 183 pesos e o DNA sem usar Backpropagation? Com um Algoritmo Genético paralelo de 120 indivíduos por 260 gerações. Usamos seleção por torneio, crossover **BLX-0.2** — que preserva a variância dos pesos — e crossover pareado linha a linha no DNA para não destruir especializações. A mutação gaussiana começa exploratória (`σ = 0,45`) e refina até `0,10`. Olhem o gráfico da direita perto da geração 203: a linha laranja cai bruscamente por causa da nossa **reinjeção anti-estagnação de 15%**, e logo depois a linha azul rompe o platô e atinge o recorde de **55.899** com 100% de cobertura e 76,7% de diversidade."

---

### Slide 9 — Resultados Comparativos: Por que **7 Linhas** é o Ponto Ótimo?
- **Objetivo:** Apresentar os números reais de `5 vs. 7 vs. 8 vs. 10` linhas e provar matematicamente a escolha da **Frota 7** por Pareto.
- **Quem fala:** Lucas Oliveira · **Tempo:** 1,5 min
- **Imagem (`resultados/`):** `comparativo_frota.png` (em destaque ocupando ~68% da tela)
- **Bullets na tela (faixa inferior ou coluna curta):**
  - **5 linhas:** alta eficiência (`2,57/km`), mas **5/5 ônibus superlotados (`80/80`)** e espera no limite (`17,7p`)
  - **7 linhas ★ (Pareto):** **+191 entregas**, **+328 diretas (90,4%)**, **0/7 lotados** (pico médio `64,6/80`), espera `14,5p`, volta máx. `111,9 min`
  - **8 e 10 linhas:** retornos decrescentes (**+158 km** para apenas **+11 entregas** na F8; **+435 km** para **+30 entregas** na F10, com linha de pico `11/80`)
- **Roteiro de fala:**
  > "Avaliamos 4 tamanhos de frota sob exatamente a mesma física: 5, 7, 8 e 10 linhas. Todos atingiram **100% de cobertura** e respeitaram o teto de 115 minutos. Mas olhem o ponto de inflexão: com 5 linhas, todos os 5 ônibus batem no teto de lotação **80 de 80** e a espera fica em 17,7 passos, quase estourando o SLA de 18. Ao subir para **7 linhas**, ganhamos **191 entregas** e **328 viagens diretas**, derrubamos a espera para **14,5 passos** e zeramos a superlotação. Já de 7 para 8 ou 10 linhas, entramos em retornos fortemente decrescentes: rodamos até 435 km extras para entregar apenas 30 passageiros a mais, gerando ônibus ociosos. Matematicamente, **7 linhas é o ponto ótimo de Pareto**."

---

### Slide 10 — A Malha Vencedora de João Pessoa (Frota 7)
- **Objetivo:** Mostrar o resultado urbano concreto sobre o mapa real de João Pessoa destacando B1 (troncal campeã) e B4 (CI-UFPB / Orla / UFPB).
- **Quem fala:** Lucas Oliveira · **Tempo:** 1,5 min
- **Imagens:** Grid limpo com `resultados/mapa_frota7_geral.png` (topo/esquerda) + `docs/slides_assets/mapa_frota7_linha_b1.png` e `docs/slides_assets/mapa_frota7_linha_b4.png` (direita)
- **Bullets na tela:**
  - **2.215 entregas** (`2.002` diretas `[90,4%]` + `213` pós-integração) · **100% das 28 paradas** · **0 esquecidas**
  - **B1 (`T. Bessa ↻ T. Bessa`):** 443 entregas (95% diretas), 37,7 km, 111,9 min, pico `79/80` (**Padron**)
  - **B4 (`T. Mangabeira ↻ T. Mangabeira`):** conecta **CI-UFPB → T. Penha → Seixas → Orla → UFPB → Mangabeira** (318 entregas, 94,5 min, pico `63/80`, **Padron**)
  - **Saída pronta para o Trabalho 2 (CSP):** 7/7 linhas recomendam veículo **Padron (41–80)**
- **Roteiro de fala:**
  > "Aqui vemos a malha descoberta sobre o mapa real de João Pessoa. Todas as 7 linhas emergiram com voltas entre 94 e 112 minutos e porte **Padron** equilibrado. Destaco duas linhas: a **B1**, que parte do Terminal Bessa e integra Lagoa, Varadouro, Cruz das Armas, Mangabeira, UFPB e Orla entregando 443 passageiros; e a **B4**, que conecta o **CI-UFPB** ao Terminal da Penha, Seixas, toda a Orla de Cabo Branco/Tambaú/Manaíra, UFPB Campus I e retorna a Mangabeira em 94 minutos e meio."

---

### Slide 11 — Demonstração ao Vivo (Pygame)
- **Objetivo:** Transição visual limpa para a demonstração interativa de 2 a 3 minutos.
- **Quem fala:** Lucas Oliveira (com comentários de Artur e Elton se quiserem) · **Tempo:** 2–3 min
- **Visual sugerido:** Tela minimalista com comando de execução + 4 atalhos-chave (`0`, `1–7`, `C`, `H`) e link mental para o Plano B.
- **Bullets na tela:**
  - Execução do modelo congelado `melhor_neurobus_f7.npz`
  - Visão geral da malha → Isolamento das linhas **B1** e **B4 (CI-UFPB)** → Conferência do **Porte Sugerido** e **SLA**
- **Roteiro de fala:**
  > *(Siga exatamente o roteiro da Seção 3 abaixo.)*

---

### Slide 12 — Vantagens, Limitações, Trabalhos Futuros e Referências
- **Objetivo:** Encerrar com senso crítico científico, explicando limitações honestas e caminhos de pesquisa.
- **Quem fala:** Lucas Oliveira + fechamento rápido da equipe · **Tempo:** 1,5 min
- **Visual sugerido:** 2 colunas (`Limitações Conhecidas` vs. `Trabalhos Futuros`) + rodapé compacto de referências.
- **Bullets na tela:**
  - **Limitações honestas:**
    - Matriz OD sintética e estacionária (bilhetagem Passe Legal é privada) ⇒ explica emergência de 100% Circulares na F7 sob teto simétrico
    - 1 veículo por linha (sem otimização conjunta de *headway*) e grafo agregado em 33 macro-nós
  - **Trabalhos futuros:**
    - Dados reais **GTFS / Semob-JP** + demanda pendular por faixa horária (07h / 12h / 18h)
    - **NSGA-II** (fronteira de Pareto multiobjetivo real), **GNNs / Pointer Networks** e **PPO** para despacho dinâmico
    - Integração direta em pipeline com o **CSP do Trabalho 2**
  - **Referências-chave:** Stanley et al. (*Nature MI*, 2019) · Salimans et al. (OpenAI, 2017) · Russell & Norvig (2021) · Deb et al. (2002) · Ceder (2016) · Guihaire & Hao (2008)
- **Roteiro de fala:**
  > "Para concluir com honestidade científica: a nossa matriz OD é estacionária porque a bilhetagem do Passe Legal é privada — e é justamente essa simetria de demanda, somada ao teto de 115 minutos, que explica por que o algoritmo preferiu linhas circulares na Frota 7, onde cada volta cobre o dobro de paradas distintas de uma Ida e Volta. Como próximos passos, o mesmo motor desacoplado pode receber dados reais GTFS da Semob-JP com picos pendulares das 7 da manhã, evoluir para multiobjetivo real com **NSGA-II** e exportar diretamente o JSON de linhas e picos para o solver CSP do Trabalho 2. Obrigado, estamos abertos às perguntas da banca!"

---

## 2. Walkthrough Técnico e Numérico Real (Para Slides 7 e 8)

Todos os trechos de código e números abaixo foram extraídos **diretamente do código-fonte congelado e do modelo `resultados/melhor_neurobus_f7.npz`** (Frota 7, Geração 260, Fitness `55.899,06`).

### 2.1. Código Real Enxuto — Propagação da MLP e Decisão da Rota

**1) Propagação da MLP em NumPy puro (`src/rede_neural.py`, linhas 82–95):**

```python
def forward(self, x: np.ndarray) -> Union[float, np.ndarray]:
    """Propaga 1 vetor (11,) ou lote (K, 11) e retorna score(s) linear(es)."""
    arr = np.asarray(x, dtype=np.float64)
    oculto = np.tanh(arr @ self.W1 + self.b1)   # (K, 11) @ (11, 14) -> tanh
    return oculto @ self._w2_1d + self._b2_0    # saída linear escalar por candidato
```

**2) Escolha determinística do próximo nó (`src/construtor_rotas.py`, linhas 594–605):**

```python
# mat possui forma (n_candidatos_validos, 11) — todos já validados no teto <= 115 min
scores = np.tanh(mat @ W1 + b1) @ w2_1d + b2_0
esc = cands[int(scores.argmax())]      # escolhe o vizinho de maior score neural
dist_acum_km += float(custo_mat[u, esc])
rota.append(esc)
```

---

### 2.2. Walkthrough Numérico 100% Real — Linha B4 da Frota 7

**DNA evoluído da Linha B4 (`k = 3` em `melhor_neurobus_f7.npz`):**
- `terminal_inicio = "term_mangabeira"`
- `perfil_alcance = 0.7922` ⇒ `alvo = round(4 + 9 * 0.7922) = 11` paradas intermediárias
- `modo_circular = 0.6229 >= 0.5` ⇒ **Circular** (pode cruzar outros terminais como hubs; fecha em `term_mangabeira`)
- *Contexto sequencial:* antes de B4 ser construída, as linhas **B1, B2 e B3** já passaram por `josefa_taveira` (2×), `mangabeira_shop` (2×), `valentina` (1×), `ufpb_reitoria` (2×) e `praca_paz` (2×), deixando **`ci_ufpb`, `term_penha`, `penha`, `seixas`, `mangabeira_viii` e `jd_cidade_univ` com `0` linhas (`S04 = 0,000`)**.

#### Decisão A — Passo 1 em `T. Mangabeira` (`rota = [term_mangabeira]`, `n_paradas = 0/11`)

| Candidato `v` | `S01` Ger. | `S02` Atrat. | `S03` OD | **`S04` Cob. Ant.** | **`S05` Viz. N.Cob.** | `S08` Prog. | `S09` Dist.T | `S10` cos θ | `S11` Aresta | **Score MLP** | Decisão |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ci_ufpb`** | 0,393 | 0,450 | 0,077 | **0,000** | **0,125** | 0,022 | 0,204 | 0,000 | 0,526 | **`+2,1121`** | **★ ESCOLHIDO** |
| `mangabeira_viii` | 0,250 | 0,150 | 0,039 | 0,000 | 0,065 | 0,022 | 0,213 | 0,000 | 0,550 | `+1,9227` | 2º lugar |
| `josefa_taveira` | **1,000** | **0,800** | 0,159 | **0,286** | 0,042 | 0,022 | 0,141 | 0,000 | 0,365 | `+1,5908` | Rejeitado (já coberto 2×) |
| `valentina` | 0,857 | 0,250 | 0,109 | 0,143 | 0,063 | 0,022 | 0,104 | 0,000 | 0,270 | `+1,5320` | Rejeitado (já coberto 1×) |
| `mangabeira_shop` | 0,786 | 0,800 | 0,136 | **0,286** | 0,129 | 0,022 | 0,143 | 0,000 | 0,369 | `+1,1535` | Rejeitado (já coberto 2×) |

> **Leitura didática para a banca:** mesmo `josefa_taveira` tendo demanda máxima (`S01 = 1,000`, `S02 = 0,800`), a MLP aplica o peso negativo aprendido em `S04` (`-7,91` líquido) porque B1 e B2 já passam lá, elegendo o **CI-UFPB** (`+2,1121`) para abrir cobertura na zona leste.

#### Decisão B — Passo 2 em `CI-UFPB` (`rota = [term_mangabeira, ci_ufpb]`, `n_paradas = 1/11`)

| Candidato `v` | `S01` Ger. | `S04` Cob. | **`S05` Viz. N.Cob.** | **`S07` Hub?** | `S10` cos θ | `S11` Aresta | **Score MLP** | Decisão |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`term_penha`** | 0,250 | 0,000 | **0,155** | **1,000** | -0,119 | 0,273 | **`+2,9440`** | **★ ESCOLHIDO** |
| `penha` | 0,214 | 0,000 | 0,071 | 0,000 | +0,597 | 0,350 | `+2,6207` | 2º lugar |
| `jd_cidade_univ` | 0,286 | 0,000 | 0,000 | 0,000 | +0,575 | 0,432 | `+2,0087` | 3º lugar |
| `mangabeira_viii` | 0,250 | 0,000 | 0,000 | 0,000 | -0,803 | 0,285 | `+0,8522` | Curva aguda |
| `mangabeira_shop` | 0,786 | **0,286** | 0,000 | 0,000 | **-0,675** | 0,407 | **`-0,0151`** | Score negativo! |

> **Leitura didática:** ativar o sensor de hub intermediário (`S07 = 1,000`) + vizinhança costeira descoberta (`S05 = 0,155`) leva a linha B4 a incorporar o **Terminal da Penha** como ponto de integração sem encerrar a viagem circular.

#### Decisão C — Passo 12 em `UFPB Reitoria` vindo de `Expedicionários` (`n_paradas = 10/11`, `S08 = 0,909`)

| Candidato `v` | `S01` Ger. | `S03` OD | **`S04` Cob.** | `S08` Prog. | `S09` Dist.T | **`S10` cos θ** | `S11` Aresta | **Score MLP** | Decisão |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`jd_cidade_univ`** | 0,286 | 0,495 | **0,000** | 0,909 | 0,316 | **`+0,999`** | 0,240 | **`+1,7221`** | **★ ESCOLHIDO** |
| `praca_paz` | 0,714 | 1,000 | 0,286 | 0,909 | 0,281 | +0,778 | 0,312 | `+1,0275` | Já coberta 2× |
| `altiplano` | 0,321 | 0,595 | 0,143 | 0,909 | 0,431 | +0,256 | 0,203 | `+0,7743` | Desvio lateral |
| `hulw` | 0,679 | 0,928 | 0,286 | 0,909 | 0,401 | **-0,315** | 0,213 | **`+0,0515`** | Curva reversa |

> **Leitura didática:** próximo do fechamento (`S08 = 0,909`), a MLP une **cobertura inédita (`S04 = 0`)** + **alinhamento retilíneo quase perfeito (`cos θ = +0,999`)** para descer por `Jd. Cid. Univ. → Pç. da Paz → Mang. Shop. → T. Mangabeira`, fechando a circular em exatos **32,04 km e 94,5 min**.

---

### 2.3. Exemplo Concreto de 1 Passo do Algoritmo Genético (`src/genetico.py`)

Trecho real de `crossover` e `mutar` (`src/genetico.py`, linhas 302–381):

```python
# 1) Crossover BLX-0.2 nos 183 pesos da MLP (evita encolhimento de variância)
alfa = self.rng.uniform(-0.20, 1.20, size=w1.shape)
pesos_filho = alfa * w1 + (1.0 - alfa) * w2

# 2) DNA pareado linha k <-> k (modo_circular herdado discretamente)
dna_filho[k, 1] = d1[1] if self.rng.random() < 0.5 else d2[1]

# 3) Mutação gaussiana adaptativa (desvio decai de 0.45 -> 0.10 ao longo de 260 ger.)
individuo.rede.set_pesos(pesos + ruido_w * mascara_w)
dna[masc_flip, 1] = 1.0 - dna[masc_flip, 1]  # flip explícito Circular <-> Ida/Volta
```

**Ilustração numérica de 1 ciclo evolutivo (ex. Geração 130, progresso = 50%):**
1. **Torneio (`k = 3`):** sorteia 3 indivíduos da população (`Fit = 48.120`, `53.410`, `41.900`) → vence `Pai 1` (`53.410`). Repete para `Pai 2` (`52.890`).
2. **Crossover BLX-0.2:** para um peso sináptico com `w1 = -1,40` e `w2 = -0,90`, sorteando `α = 1,12 ∈ [-0,20, 1,20]`, o filho explora além do intervalo dos pais: `w_filho = 1,12 * (-1,40) - 0,12 * (-0,90) = -1,46`. No DNA da linha `k = 3`, `modo_circular` não faz média (que geraria `0,50` ambíguo), mas herda inteiro de um dos pais.
3. **Mutação Adaptativa (ger. 130/260):** `σ_w = 0,45 + (0,10 - 0,45) * 0,50 = 0,275`. Apenas ~12,8% dos pesos recebem ruído gaussiano `N(0, 0,275²)`, refinando decisões sem destruir a malha inteira.
4. **Anti-Estagnação (evento real visível em `grafico_aprendizado_f7.png`):** na geração ~203, após 25 gerações estacionado perto de `53.900`, o AG substitui 15% da população (9 indivíduos aleatórios + 9 elites fortemente perturbados com `σ = 0,65`), derrubando temporariamente a média populacional (linha laranja) e desbloqueando a subida final até **55.899,06**!

---

## 3. Roteiro de Demo ao Vivo no Pygame (2 a 3 min — À Prova de Falhas)

### Preparação Antes de Começar a Apresentação
Você tem **dois modos ultra-rápidos** para a demonstração ao vivo (ou pode mostrar apenas o `--evolucao`, que já termina exatamente na Frota 7 Campeã!):

**Opção A — Mostrar a Evolução Instantânea (`0 ms`, Sem Travar!) + Linhas Finais (Recomendado!):**
```powershell
cd "c:\Users\Artur\cdia\2026.2\IIA\Otimization_NUBUS\Trabalho 3\neurobus-jp"
.\.venv\Scripts\python.exe -m src.treinamento --evolucao --frota 7 --fps 6
```
- **Sequência de 20 segundos para mostrar o aprendizado na hora:**
  1. Abre no **Marco 1/6 (Ger 0 · Inicial Bruto — Sem Treino)** com **7 anéis vermelhos `[ESQUECIDA]`** piscando no mapa e espera `60p` estourada.
  2. Aperte **`N`** 2–3 vezes (troca em **0 ms**!): a banca vê os anéis vermelhos sumirem (`7 → 3 → 2 → 0 esquecidas`) e a mini-curva amarela no HUD subir até a **Geração 260 (`Fit 55.899`, `0` alertas de SLA!)**.
  3. Aperte **`G`** duas vezes para fazer o **Antes ↔ Depois em 1 clique** (`Sem Treino ↔ Campeã Final`), ou aperte **`4`** (isolando Linha B4) + **`D`** para exibir em **tracejado vermelho a rota antiga da Geração 0** comparada à rota verde final passando no **CI-UFPB**!
  4. Aperte **`R`** no Marco 6 para animar os ônibus da Campeã rodando ao vivo.

**Opção B — Abrir Diretamente a Frota 7 Final Animada (`--ver`):**
```powershell
cd "c:\Users\Artur\cdia\2026.2\IIA\Otimization_NUBUS\Trabalho 3\neurobus-jp"
.\.venv\Scripts\python.exe -m src.treinamento --ver --frota 7 --fps 6
```

### Sequência Exata de Teclas e Fala (2,5 min)

| Passo | Tecla | O que aparece na tela | O que dizer ao vivo |
| :---: | :---: | :--- | :--- |
| **1** | *(já rodando)* | Visão geral das **7 linhas** animadas sobre o mapa real escuro de João Pessoa | *"Aqui temos o modelo congelado da Frota 7 rodando o pico matinal de 60 passos em tempo real sobre João Pessoa. Vejam no HUD: **28 de 28 paradas (100%)**, zero esquecidas, espera máxima abaixo do SLA de 18 passos."* |
| **2** | `ESPAÇO` | Pausa a animação | *"Vou pausar um instante para inspecionarmos duas linhas individualmente."* |
| **3** | `4` | Isola a **Linha B4** (verde) com itinerário completo no HUD | *"Apertando a tecla 4 isolamos exatamente a **Linha B4** que analisamos no Slide 7: ela sai do Terminal Mangabeira, passa aqui pelo **CI-UFPB** destacado em magenta, integra no Terminal da Penha, sobe toda a Orla até Manaíra, desce pela UFPB e fecha em 94,5 minutos, com pico de 63 passageiros — **Porte sugerido: Padron**, pronto para o CSP do Trabalho 2."* |
| **4** | `C` | Ativa distâncias (`km`) nos trechos e legenda dos terminais | *"Com a tecla C conseguimos auditar as distâncias geodésicas reais de cada trecho viário."* |
| **5** | `C` depois `1` | Desliga `km` e isola a **Linha B1** (azul) | *"E apertando 1 vemos a nossa troncal campeã, a **B1**: 443 entregas com 95% de viagens diretas, pico de 79 de 80 lugares, integrando Bessa, Lagoa, Varadouro, Mangabeira e UFPB em 111,9 minutos."* |
| **6** | `0` depois `ESPAÇO` | Volta para todas as 7 linhas rodando | *"Voltando para 0 vemos toda a malha operando em sincronia — sem nenhum ônibus abandonando bairros periféricos."* |
| **7** | `ESC` | Fecha limpo e volta para o Slide 12 | *"Agora vamos encerrar com nossas limitações e trabalhos futuros."* |

### Plano B (Se o Projetor / HDMI ou Pygame Travar)
- Não perca tempo depurando na frente da banca! Avance imediatamente para os **3 slides de backup** (ou abra [`../resultados/`](../resultados/) e [`slides_assets/`](slides_assets/)) contendo:
  1. `resultados/mapa_frota7_geral.png` (mesmo estado final exato da demo geral),
  2. `docs/slides_assets/mapa_frota7_linha_b4.png` (Linha B4 isolada com CI-UFPB e HUD completo),
  3. `docs/slides_assets/mapa_frota7_linha_b1.png` (Linha B1 isolada com 443 entregas e HUD completo).

---

## 4. Banco de Perguntas Difíceis da Banca (14 Q&As Prontas)

### Q1. *"Isso é Redes Neurais ou Algoritmo Genético? Por que não usaram Backpropagation?"*
- **Resposta direta:** É **Neuroevolução** — a arquitetura de decisão é uma **Rede Neural (MLP)**, e o algoritmo de otimização que encontra seus pesos (e o DNA da frota) é um **Algoritmo Genético**.
- **Por que não Backpropagation:** (1) não existe um conjunto rotulado de "próxima parada ótima" (*supervised learning* não se aplica); (2) a função de avaliação só nasce após rodar uma simulação discreta inteira de 60 passos com filas, capacidades, `argmax` e operações inteiras — ou seja, **o gradiente do fitness em relação aos pesos não existe / não é diferenciável**; (3) precisamos otimizar simultaneamente pesos contínuos da MLP e variáveis estruturais discretas/mistas (`terminal_inicio`, `modo_circular`). Em problemas assim, a Neuroevolução é a escolha clássica (Stanley et al., 2019; Goodfellow et al., 2016; Goldberg, 1989).

### Q2. *"Por que Neuroevolução em vez de Aprendizagem por Reforço (Q-Learning / DQN / PPO)?"*
- **Resposta direta:** Porque o nosso problema é **otimização de episódio completo com recompensa global atrasada e decisão híbrida (pesos + DNA estrutural)**, cenário onde Neuroevolução / Estratégias Evolutivas competem diretamente com RL com muito mais simplicidade e estabilidade.
- **Fundamentação:** Em RL clássico (Sutton & Barto, 2018), atribuir crédito passo a passo (*credit assignment*) durante a construção sequencial de 7 linhas cujo retorno só é conhecido após 60 passos de simulação OD exige *value functions* ruidosas e muitos hiperparâmetros instáveis. Além disso, **Salimans et al. (2017 — OpenAI)** e **Stanley et al. (2019 — *Nature Machine Intelligence*)** demonstraram que métodos evolutivos são naturalmente paralelizáveis, invariantes ao horizonte de recompensa atrasada e ideais para políticas compactas. Já **PPO** faz muito sentido como *trabalho futuro* para controle operacional dinâmico em tempo real (congestionamentos), onde há recompensas passo a passo.

### Q3. *"Como vocês evitam que a MLP vire uma caixa-preta?"*
- **Resposta direta:** Usando uma rede propositalmente enxuta (`11 → 14 → 1`, 183 pesos) alimentada exclusivamente por **sensores com semântica urbana explícita** e auditando tanto os pesos globais (`rede_neural_f7.png`) quanto decisões passo a passo.
- **Evidência real:** Calculando o efeito líquido `W1 @ w2` na Frota 7, provamos que a MLP aprendeu regras urbanas interpretáveis: forte repulsão à redundância (`S04 = -7,91`), atração de 2 saltos a bairros descobertos (`S05`, maior peso `|w| = 2,25`), atração a demanda/OD (`S01 = +1,62`, `S03 = +1,22`), suavidade de corredor (`S10 = +1,29`) e freio de distância (`S11 = -2,81`).

### Q4. *"Por que o algoritmo escolheu 100% de linhas Circulares na Frota 7? Vocês enviesaram o código?"*
- **Resposta direta:** Não há nenhum viés ou cota no código — pelo contrário, inicializamos a população com ~45–50% de linhas *Ida e Volta* e mantemos *flip* explícito na mutação (tanto que na Frota 10 emergiu naturalmente `B6 [I/V]`). O resultado é uma consequência matemática limpa da **física simétrica + demanda OD distribuída**.
- **Explicação matemática:** Sob o teto simétrico de `115 min` e `38 km`, uma linha **Circular** percorre seu trajeto `1×`, cobrindo até **12–13 paradas distintas** e múltiplos pares OD em uma única volta. Já uma linha **Ida e Volta** percorre o mesmo eixo `2×` (ida + retorno), consumindo o mesmo orçamento de `115 min` com apenas **5–6 paradas distintas**. Como nossa matriz OD distribui viagens entre vários polos sem um pico pendular 90/10 unidirecional, as circulares dominam em cobertura direta por km. Sob demanda fortemente pendular às 07h (bairro → centro), radiais *Ida e Volta* naturalmente ganhariam espaço.

### Q5. *"Como vocês sabem que 7 linhas é melhor do que 5, 8 ou 10?"*
- **Resposta direta:** Por **análise de Pareto (custo-benefício marginal)** somada à restrição física de capacidade.
- **Números reais v4.2:**
  - `5 → 7 linhas`: **+191 entregas** (+9,4%), **+328 diretas** (82,7% → 90,4%), espera cai `17,7p → 14,5p` e **superlotação cai de 5/5 ônibus no teto `80/80` para 0/7** (pico médio `64,6/80`).
  - `7 → 8 linhas`: custo sobe **+158 km (+15,6%)** para apenas **+11 entregas (+0,5%)** e eficiência cai `2,18 → 1,90 entr./km`.
  - `7 → 10 linhas`: custo sobe **+435 km (+42,9%)** para apenas **+30 entregas (+1,4%)**, eficiência cai para `1,55 entr./km` e surgem 4 veículos subutilizados (incluindo um com pico de apenas `11/80`).

### Q6. *"O que foi o reward hacking que vocês encontraram e como provaram que ele acabou?"*
- **Resposta direta:** Encontramos **três** manifestações reais ao longo do projeto e fechamos cada uma com evidência quantitativa nos gráficos de 3 painéis e nos relatórios:
  1. **v1 (Abandono de periferias):** ônibus ficavam em loops curtos no Centro abandonando CI-UFPB e Bessa ⇒ resolvido com penalidade de nó esquecido (`-1500`) e SLA quadrático (`100%` cobertura em todas as frotas).
  2. **v4 (Fábrica de baldeações e fragmentação):** bônus gratuito na baldeação e Jaccard contínuo levaram a Frota 10 a derrubar entregas diretas pela metade (`606`) ⇒ resolvido zerando o bônus gratuito, criando buffer de 2 passos e Deadzone no Jaccard (`≤ 25%`), elevando diretas na Frota 10 para **2.133 (95,0%)**.
  3. **v4.1 (Voltas absurdas de 230 min):** teto apenas por nº de paradas criou linhas I/V de quase 4 horas ⇒ resolvido na v4.2 com **teto simétrico `≤ 115 min`** e **custo de tempo a bordo**, reduzindo a volta máxima de toda a frota para **109–113 min**.

### Q7. *"Os dados de demanda são reais da NUBUS?"*
- **Resposta direta:** A **geografia, a malha viária, os 5 terminais, os 28 polos geradores (incluindo o CI-UFPB) e a capacidade Padron (80)** são estruturalmente baseados em João Pessoa / Semob-JP; já a **matriz OD numérica é sintética e calibrada**, pois os microdados de bilhetagem eletrônica do Passe Legal (Sintur-JP) não são públicos.
- **Ponto forte arquitetural:** Os vetores `TAXA_GERACAO` e `PESO_ATRATIVIDADE` (ou uma matriz OD direta `N × N`) ficam totalmente desacoplados em `src/config.py`. Se a Semob-JP ou a NUBUS fornecerem a matriz OD real amanhã, basta substituir esses parâmetros e reexecutar o treino sem mudar uma linha do algoritmo.

### Q8. *"O que aconteceria se escalassem para 50 linhas ou todos os cruzamentos de João Pessoa?"*
- **Resposta direta:** O **Parameter Sharing** mantém o cromossomo compacto mesmo com 50 linhas (`183 + 150 = 333` genes), mas existem dois gargalos reais em escala metropolitana completa (milhares de paradas GTFS):
  1. O custo computacional de simular 60 passos OD (`O(N_nos²)`) multiplicado por 120 indivíduos × 260 gerações cresceria muito — exigindo representação esparsa de pares OD, aceleração em C++/CUDA ou simulação baseada em eventos.
  2. A MLP atual avalia apenas vizinhança local (1–2 saltos). Em grafos de milhares de nós, a evolução natural seria trocar a MLP por **Graph Neural Networks (GNNs)** ou **Pointer Networks**, combinadas a **NSGA-II** para busca multiobjetivo (Deb et al., 2002) e **PPO** para operação em tempo real.

### Q9. *"Como esse projeto se integra ao Trabalho 2 de Satisfação de Restrições (CSP)?"*
- **Resposta direta:** É uma **arquitetura hierárquica de planejamento de transportes** clássica na literatura (Ceder, 2016):
  - **Nível 1 — Estratégico (Trabalho 3 · NeuroBus):** projeta a malha de linhas fixas e exporta `rotas_descobertas_f7.json` contendo, para cada linha, o itinerário completo, extensão (km), tempo de volta (min), **pico de lotação a bordo (`pico_a_bordo`)** e o **Porte Sugerido** (`Micro`, `Padron` ou `Articulado`).
  - **Nível 2 — Tático/Operacional (Trabalho 2 · CSP):** lê essas especificações como domínio de linhas a atender e resolve a alocação física dos ônibus reais da garagem respeitando capacidade de chassi, gabarito das ruas do itinerário, quilometragem pós-revisão (`km_pos_revisao`) e restrições de turno.

### Q10. *"Qual a complexidade computacional do treinamento e da inferência?"*
- **Resposta direta:** O **treinamento é offline** e leva poucos segundos/minutos em CPU paralela; a **inferência (construir toda a malha)** roda em **milissegundos**.
- **Análise:**
  - *Construção de 1 malha (inferência):* `N` linhas × até `L ≈ 13` passos × grau médio `d ≈ 4,4` avaliações da MLP (`11 × 14` operações) + verificação de fechamento por Dijkstra em 33 nós (`~10 µs`). Total: **< 2 ms por indivíduo**.
  - *Simulação de 1 episódio:* `T = 60` passos × `N` veículos em operações vetorizadas NumPy (`33 × 33`).
  - *Treinamento completo:* `G = 260` gerações × `(120 - 10) = 110` novos indivíduos avaliados em paralelo via `ProcessPoolExecutor` (`≈ 28.720` simulações completas por frota).

### Q11. *"Qual a diferença entre o tempo de simulação (60 passos) e a duração real das voltas (~94–112 min)?"*
- **Resposta direta:** Os **60 passos** representam a **janela discreta de avaliação do pico matinal** (cada passo equivale a um salto de trecho entre dois macro-nós, ~1,5 min médios, totalizando ~90 min de demanda observada), enquanto a **duração real da volta (`94–112 min`)** é a **métrica física contínua** calculada sobre a quilometragem real do trajeto a `22 km/h` somada ao tempo exato de embarque/desembarque nas paradas (`10s + 2s*sobem + 1s*descem`).
- **Por que isso é importante:** Separar o relógio de passo discreto do relógio físico de ciclo garante que todos os `N` ônibus executem exatamente 60 trechos no turno (comparação justa entre linhas) enquanto o construtor restringe fisicamente a extensão real em km e minutos (`≤ 38 km` e `≤ 115 min`).

### Q12. *"Se a rede usa Parameter Sharing (1 MLP compartilhada), como os 7 ônibus conseguem gerar rotas diferentes?"*
- **Resposta direta:** Por **três mecanismos combinados** que mudam o vetor de entrada `x_v` para cada linha mesmo com pesos idênticos:
  1. **DNA próprio por linha:** cada linha `k` parte de um `terminal_inicio` diferente (distribuído pelos 5 terminais) e carrega seus próprios genes `perfil_alcance` e `modo_circular`.
  2. **Construção sequencial com memória de cobertura:** a linha `k` recebe nos sensores `S04` (*Cobertura por Outras Linhas*) e `S05` (*Demanda Não Coberta na Vizinhança*) o mapa atualizado do que as linhas `0 .. k-1` já cobriram.
  3. **Estado dinâmico da rota parcial:** `S03` (*Afinidade OD com a Rota*), `S09` (*Distância ao Terminal de Fechamento*) e `S10` (*Suavidade Direcional*) dependem do trajeto já percorrido pela própria linha `k`.

### Q13. *(Extra)* *"Por que na Frota 7 foram entregues 2.215 de 2.817 passageiros gerados — para onde vão os outros 602?"*
- **Resposta direta:** Contabilidade exata de conservação de massa (passageiros inteiros, zero perda misteriosa):
  - **`2.215` entregues** (`2.002` diretos + `213` pós-integração) = **78,6%** de toda a demanda gerada já chegou ao destino final dentro dos 60 passos;
  - **`350` retidos a bordo em trânsito** no instante exato `t = 60` (passageiros que embarcaram nos últimos passos do pico e ainda estão a caminho do seu destino);
  - **`252` em fila restante** nas paradas/terminais em `t = 60` (dos quais `46` aguardando conexão na integração/buffer de 2 passos e `206` recém-gerados nos últimos passos).
  - **Prova de conservação:** `2.215 + 350 + 252 = 2.817` (100,0% contabilizado, zero erro de arredondamento!).

### Q14. *(Extra)* *"Como vocês garantem reprodutibilidade científica se o Algoritmo Genético é estocástico?"*
- **Resposta direta:** Controlando integralmente a semente aleatória (`--seed 42` via `np.random.default_rng(semente)`), mantendo a geração de demanda OD **100% determinística** (sem ruído estocástico na simulação de fitness) e salvando o estado completo de cada experimento (pesos, DNA, terminais e séries históricas de 260 gerações) em arquivos `.npz` versionados (`versao = 42`). Além disso, a CLI aceita `--seed INT` para rodar facilmente testes com múltiplas sementes e avaliar variância estatística entre execuções.

---

## 5. Referência Técnica Completa do Código e da Modelagem v4.2 (Consulta Rápida para a Banca)

Esta seção concentra **todos os detalhes matemáticos, constantes exatas de `src/config.py` e responsabilidades de cada módulo/função** para consulta rápida da equipe durante o estudo e a arguição.

### 5.1. Formulação Operacional e Física Exata

```text
Grafo viário:
  V = T ∪ P  (|T| = 5 terminais, |P| = 28 paradas, |V| = 33 nós, |E| = 73 arestas)
  w(u, v) = 1.18 * haversine_km(lat_u, lon_u, lat_v, lon_v)    # FATOR_TORTUOSIDADE_VIARIA = 1.18

Demanda Origem-Destino (OD) Inteira (60 passos -> 2.817 passageiros exatos):
  lambda[o, d] = TAXA_GERACAO[o] * (PESO_ATRATIVIDADE[d] / sum_{j != o} PESO_ATRATIVIDADE[j])
  acumulador += lambda
  novos = floor(acumulador).astype(int64)                      # estritamente inteiros
  acumulador -= novos

Dinâmica em cada parada v visitada pelo ônibus k (CAPACIDADE_ONIBUS = 80):
  1. Desembarque Direto / Pós-Integração em QUALQUER nó v:
       descem_direto = a_bordo_direto[k, v] + a_bordo_integrado[k, v]
  2. Integração (exclusivamente nos 5 terminais v ∈ T):
       passageiros em a_bordo_direto[k, d] com d fora da linha k, mas atendido por outra
       linha m que passa por v, descem para buffer_transf_s0[v, d] (elegíveis só em s + 2).
  3. Embarque Direcional Inteligente (respeitando vagas livres = 80 - lot_pre):
       (i) fila_integracao[v, d] apenas para d atendido diretamente pela linha k no sentido atual
       (ii) fila_od[v, d] para destinos diretos da linha k no sentido atual
       (iii) fila_od[v, d] para destinos alcançáveis via 1 integração em terminal da linha k
  4. Tempo nas paradas (fórmula NUBUS):
       tempo_parada_seg = 10 + 2 * sobem + 1 * descem

Teto Simétrico de Ciclo Completo (Circular = 1x, Ida e Volta = 2x):
  dist_ciclo_km <= 38.0 km
  tempo_ciclo_min = (dist_ciclo_km / 22.0) * 60 + (passos_ciclo * 30.0) / 60 <= 115.0 min
  mínimo de paradas intermediárias: >= 4 (Circular) e >= 3 (Ida e Volta)
```

---

### 5.2. Os 11 Sensores da MLP (`src/construtor_rotas.py`) + Pesos Aprendidos na Frota 7

A MLP compartilhada tem topologia `11 → 14 (tanh) → 1 (linear)` (**183 pesos** = `11×14 + 14 + 14×1 + 1`, limitados a `[-4.0, +4.0]`):

```text
y(x) = tanh(x @ W1 + b1) @ w2 + b2
```

| # | Sensor (`NOMES_SENSORES`) | Expressão Exata no Código (`src/construtor_rotas.py`) | Efeito `W1 @ w2` (F7) | Norma `‖W1[i]‖₂` (F7) | `máx |W1[i]|` (F7) |
| :-: | :--- | :--- | :---: | :---: | :---: |
| `01` | Taxa de Geração em `v` | `taxa_geracao[v] / max(taxa_geracao)` | `+1,624` | `2,330` | `1,239` |
| `02` | Peso de Atratividade de `v` | `atratividade[v] / max(atratividade)` | `+0,608` | `1,650` | `0,791` |
| `03` | Afinidade OD com a Rota | `min(1.0, sum(fluxo_od_sim[v, rota]) / (3.5 * max_fluxo_od_par))` | `+1,217` | `2,050` | `1,189` |
| `04` | **Cobertura por Outras Linhas** | `cobertura_anterior[v] / max(1, num_onibus)` | **`-7,910`** | **`3,436`** | `1,779` |
| `05` | **Demanda Não Coberta (Viz.)** | média de `taxa_norm[w]` nos vizinhos `w` de `v` que são paradas com `cob[w] == 0` e fora da rota | `+1,364` | `2,701` | **`2,252`** |
| `06` | É Terminal de Fechamento? | `1.0` se `v` fecha validamente a linha (`n_paradas >= min_req`), senão `0.0` | `-2,524` | `1,906` | `0,988` |
| `07` | É Terminal Intermediário (Hub)? | `1.0` se `eh_circular` e `v ∈ T \ {t_ini}`, senão `0.0` | `+0,879` | `3,224` | `1,659` |
| `08` | Progresso de Comprimento | `min(1.5, max(n_paradas / max_interm, tempo_ciclo_atual / 115.0))` | `-3,069` | `1,482` | `0,706` |
| `09` | Distância ao Term. Fechamento | `dist_norm[v, t_ini]` (Circular) ou `dist_outro_terminal_norm[t_ini, v]` (I/V) | `+3,204` | `2,236` | `1,386` |
| `10` | Suavidade Direcional (`cos θ`) | `dot(dir_unit[ant, u], dir_unit[u, v])` ∈ `[-1, 1]` (`0.0` no 1º passo) | `+1,293` | `1,805` | `1,117` |
| `11` | Custo / Distância da Aresta | `custo_aresta[u, v] / max_custo_aresta` | `-2,810` | `2,008` | `0,981` |

---

### 5.3. Decomposição Completa da Função de Fitness (`src/ambiente.py` + `src/config.py`)

```text
Fitness =
  + bonus_entregas_diretas      + bonus_entregas_integradas   + bonus_cobertura
  - custo_espera_fila           - custo_espera_quadratica     - custo_nao_visitados
  - custo_similaridade_jaccard  - custo_anti_clone            - custo_demanda_restante
  - custo_abandono_integracao   - custo_retidos_a_bordo       - custo_tempo_viagem
  - custo_distancia             - custo_desequilibrio_terminais
```

| Termo | Constante em `src/config.py` | Valor | Fórmula Exata (`decompor_fitness`) |
| :--- | :--- | :---: | :--- |
| Entregas Diretas (+) | `W_ENTREGA_DIRETA` | `34.0` | `34.0 * entregues_diretos` |
| Entregas Pós-Integração (+) | `W_ENTREGA_POS_INTEGRACAO` | `16.0` | `16.0 * entregues_pos_integracao` (zero bônus no desembarque de baldeação!) |
| Cobertura das Paradas (+) | `W_COBERTURA_PCT`, `BONUS_COBERTURA_TOTAL` | `2500.0`, `2500.0` | `2500 * cobertura_frac + (2500 se nao_visitadas == 0)` |
| Paradas Nunca Visitadas (−) | `PENALIDADE_NO_NAO_VISITADO` | `1500.0` | `1500.0 * qtd_nos_nao_visitados` |
| Espera × Fila (−) | `W_ESPERA_FILA` | `0.0014` | `0.0014 * sum_{s, p} (fila[p] * tempo_sem_visita[p])` |
| Espera Quadrática + SLA (−) | `W_ESPERA_QUADRATICA`, `W_SLA_PICO_NO`, `W_MAX_ESPERA_GLOBAL`, `LIMITE_SLA_ESPERA`, `FATOR_SLA_ESPERA` | `0.006`, `3.0`, `220.0`, `18.0`, `3.0` | `0.006 * sum(t² ou 3*t² se t>18) + 3.0 * sum(max(0, max_t[p]-18)²) + 220 * max(0, max_espera - 18)` |
| Deadzone Jaccard (−) | `LIMIAR_DEADZONE_JACCARD`, `W_EXCESSO_JACCARD` | `0.25`, `22000.0` | `22000.0 * max(0.0, sobreposicao_media - 0.25)` (terminais excluídos!) |
| Trava Anti-Clone por Par (−) | `LIMIAR_CLONE_JACCARD_PAR`, `W_ANTI_CLONE_PAR` | `0.65`, `12000.0` | `12000.0 * sum_{i<j} max(0.0, jaccard(i, j) - 0.65)` |
| Demanda Restante em Fila (−) | `W_DEMANDA_RESTANTE` | `4.0` | `4.0 * (fila_od_final + abandonados_integracao)` |
| Abandono em Integração (−) | `W_ABANDONO_INTEGRACAO` | `7.0` | `7.0 * (fila_integracao + buffer_s0 + buffer_s1)` |
| Retidos a Bordo em `t=60` (−) | `PENALIDADE_RETIDOS_A_BORDO` | `6.0` | `6.0 * (a_bordo_direto + a_bordo_integrado)` |
| **Tempo a Bordo v4.2 (−)** | `W_TEMPO_A_BORDO` | `0.65` | `0.65 * sum_{s=1..60} total_a_bordo_no_passo` |
| Distância Rodada (−) | `W_DISTANCIA` | `5.0` | `5.0 * distancia_total_km` |
| Desequilíbrio Terminais (−) | `PENALIDADE_TERMINAL_DESEQUILIBRIO` | `1200.0` | `1200.0 * (vazios_evitaveis + excesso_sobre_quota)` |

---

### 5.4. Hiperparâmetros do Algoritmo Genético (`src/config.py` + `src/genetico.py`)

- `TAMANHO_POPULACAO = 120` · `TAMANHO_ELITE = 10` · `K_TORNEIO = 3` · `GERACOES_PADRAO = 260` · `SEMENTE_PADRAO = 42`
- `TAXA_CROSSOVER = 0.85`: 50% **BLX-0.2** (`α ∈ [-0.20, 1.20]`) / 50% uniforme nos 183 pesos; DNA pareado linha `k ↔ k` (`perfil_alcance` BLX-0.15/uniforme, `modo_circular` discreto sem diluição, `terminal_inicio` sorteio 50/50).
- Mutação adaptativa ao longo do progresso `p ∈ [0, 1]`:
  - `TAXA_MUTACAO_PESO = 0.16` (decai 40% até `0.096`) · `DESVIO_MUTACAO_PESO`: `0.45 → 0.10`
  - `TAXA_MUTACAO_DNA = 0.18` (decai 35%) · `DESVIO_MUTACAO_DNA = 0.18` (decai 50%)
  - `TAXA_FLIP_MODO_CIRCULAR = 0.10` (decai 35%) · `TAXA_MUTACAO_TERMINAL = 0.12` (decai 30%)
- Anti-estagnação: `GERACOES_ESTAGNACAO = 25`, `FRACAO_IMIGRANTES = 0.15` (metade novos aleatórios + metade elites mutadas com `taxa_override = 0.38`, `desvio_override = 0.65`).
- Paralelismo: `ProcessPoolExecutor` persistente com `_inicializar_worker` + `_avaliar_gene_worker` (1 mapa e 1 ambiente pré-alocados por núcleo de CPU).

---

### 5.5. Guia Detalhado do Código Módulo por Módulo

| Arquivo | Classes / Funções Principais | Responsabilidade Exata |
| :--- | :--- | :--- |
| `src/config.py` | `DADOS_NOS`, `TAXA_GERACAO`, `PESO_ATRATIVIDADE`, `ARESTAS_VIARIAS`, `NOMES_SENSORES`, constantes operacionais/fitness/AG | Fonte única de verdade para geografia, demanda OD, arquitetura neural e calibração. |
| `src/mapa_jp.py` | `MapaJoaoPessoa`, `haversine_km`, `mercator_x`, `mercator_y`, `calcular_bounds_mercator` | Constrói o grafo (33 nós, 73 arestas), valida conectividade, roda Dijkstra todos-pares, pré-calcula matriz OD simétrica, vetores unitários `dir_unit_np` e conversão `no_para_pixel`. |
| `src/rede_neural.py` | `RedeNeuralMLP` (`get_pesos`, `set_pesos`, `forward`, `clonar`) | MLP `11 → 14 tanh → 1 linear` em NumPy puro (183 pesos, clip `[-4, 4]`) com inferência vetorizada em lote `(K, 11)`. |
| `src/construtor_rotas.py` | `LinhaFixa`, `estimar_ciclo_completo`, `_dijkstra_fechamento_simples`, `_existe_fechamento_dentro_teto`, `_fechar_rota_dentro_teto`, `extrair_sensores_construcao`, `construir_linha_fixa`, `construir_malha_fixa` | Constrói sequencialmente as `N` linhas fixas válidas (sem repetição no mesmo sentido, `≥ 4` paradas em Circular / `≥ 3` em I/V, teto `≤ 115 min` e `≤ 38 km`). |
| `src/individuo.py` | `Individuo` (`construir_linhas`, `clonar`, `salvar`, `carregar`), `inicializar_dna_frota`, `avaliar_individuo` | Representa o cromossomo (MLP + DNA `3×N`), gera população inicial equilibrada (~45–50% circular, 5 terminais distribuídos) e salva/carrega `.npz` (`versao = 42`). |
| `src/ambiente.py` | `EstadoOnibus`, `AmbienteJoaoPessoa` (`reset`, `executar_passo_ciclo`, `simular_episodio_completo`, `calcular_similaridade_rotas`, `calcular_tempos_volta`, `decompor_fitness`, `obter_metricas`), `_embarcar_inteiros_proporcional`, `classificar_porte_onibus` | Simulador OD estritamente inteiro de 60 passos, buffer de transferência de 2 passos, tempo operacional NUBUS, acumulador de tempo a bordo, índice de Jaccard e decomposição de fitness. |
| `src/genetico.py` | `AlgoritmoGenetico` (`avaliar_populacao`, `selecao_torneio`, `crossover`, `mutar`, `evoluir_geracao`), `_inicializar_worker`, `_avaliar_gene_worker` | Loop evolutivo paralelo com elitismo, BLX-0.2, crossover pareado de DNA, mutação adaptativa e reinjeção anti-estagnação. |
| `src/treinamento.py` | `main`, `executar_treinamento`, `exportar_rotas_descobertas`, `salvar_grafico_aprendizado`, `salvar_grafico_comparativo_frota`, `executar_comparativo_frota` | CLI (`--treinar`, `--ver`, `--evolucao`, `--comparar-frota`), exportação de relatórios `.txt`/`.json` e plotagem dos gráficos Matplotlib. |
| `src/visualizacao.py` | `VisualizadorNeuroBus`, `executar_visualizacao_modelo`, `executar_evolucao_visual`, `_resolver_colisoes_badges`, `_agrupar_faixas_por_aresta` | Interface Pygame sobre `assets/mapa_jp.png` com interpolação suave, offset paralelo por corredor, badges sem colisão, isolamento por linha e HUD de alto contraste. |
| `scripts/baixar_mapa_jp.py` | `baixar_mapa_tiles`, `_aplicar_estilo_dark_matter`, `gerar_mapa_jp` | Baixa *tiles* OSM no bounding box Web Mercator exato e gera `assets/mapa_jp.png` em tema escuro (com fallback offline). |
| `scripts/desenhar_rede.py` | `desenhar_rede_neural` | Lê um `.npz` v4.2 e plota a arquitetura `11 → 14 → 1` colorida por sinal e magnitude dos pesos. |
| `scripts/gerar_assets_slides.py` | `gerar_snapshots_frota7`, `gerar_e_copiar_graficos` | Captura em modo headless (`SDL_VIDEODRIVER=dummy`) `resultados/mapa_frota7_geral.png`, `resultados/rede_neural_f7.png` e os snapshots isolados B1/B4 em `docs/slides_assets/`. |
| `scripts/gerar_marcos_evolucao.py` | `gerar_arquivo_marcos`, `gerar_painel_e_gif` | Grava 6 marcos reais em `resultados/marcos_evolucao_f7.npz` (para replay `0 ms`), gera o painel 2×2 `resultados/painel_evolucao_f7.png` e o GIF animado `docs/slides_assets/evolucao_f7.gif`. |

---

### 5.6. Tabelas Completas de Consulta Rápida na Arguição

#### Comparativo Completo v4.2 (`260 ger.`, `pop = 120`, `seed = 42`, `2.817` pax OD)

| Frota | Fitness | Entr. Totais | Diretas (%) | Pós-Int. | Baldeações (Aband.) | Retidos | Fila Final | Cobertura | Divers. (1−J) | Circ / I-V | Esp. Máx. | T. Bordo | Volta Máx. | Dist. (km) | Efic. | Picos por Ônibus |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **5** | 46.929 | 2.024 | 1.674 (82,7%) | 350 | 502 (83) | 375 | 418 | 28/28 | 78,3% | 5 / 0 | 17,7 p | 8,73 p | 112,9 m | 788,3 | 2,57/km | `80, 80, 80, 80, 80` (**5/5 lotados**) |
| **7 ★** | **55.899** | **2.215** | **2.002 (90,4%)** | **213** | **293 (46)** | **350** | **252** | **28/28** | **76,7%** | **7 / 0** | **14,5 p** | **8,11 p** | **111,9 m** | **1.013,8** | **2,18/km** | `79, 61, 63, 63, 69, 62, 55` (**0/7 lotados**) |
| **8** | 56.552 | 2.226 | 2.083 (93,6%) | 143 | 199 (24) | 336 | 255 | 28/28 | 75,1% | 8 / 0 | 14,7 p | 8,37 p | 109,4 m | 1.171,7 | 1,90/km | `59, 73, 61, 59, 46, 79, 64, 45` |
| **10** | 56.937 | 2.245 | 2.133 (95,0%) | 112 | 160 (25) | 365 | 207 | 28/28 | 75,4% | 9 / 1 | 13,0 p | 7,97 p | 110,2 m | 1.449,2 | 1,55/km | `69, 54, 53, 71, 40, 11, 48, 42, 39, 39` |

#### Itinerários Completos das 7 Linhas da Frota 7 (`melhor_neurobus_f7.npz`)

1. **B1 `[CIRC]`** (`T. Bessa ↻ T. Bessa` · Hubs: `Lagoa, Varadouro` · 12p · 37,71 km · 111,9 m · Entr: 443 `[422D/21I]` · Pico `79/80` · Padron):  
   `T. Bessa → Manaíra Shop. → Independência → T. Lagoa → T. Varadouro → Cruz Armas → Cristo Mazilli → Geisel → Josefa Tav. → Mang. Shop. → Pç. da Paz → UFPB → Tambaú Int. → Retão Manaíra → Bessa → T. Bessa`
2. **B2 `[CIRC]`** (`T. Mangabeira ↻ T. Mangabeira` · Hubs: `Lagoa, Varadouro` · 11p · 35,71 km · 102,2 m · Entr: 310 `[279D/31I]` · Pico `61/80` · Padron):  
   `T. Mangabeira → Josefa Tav. → Mang. Shop. → Pç. da Paz → HULW → Torre → T. Lagoa → T. Varadouro → Cruz Armas → B. Indústrias → Cristo Res. → Cristo Mazilli → Geisel → Valentina → T. Mangabeira`
3. **B3 `[CIRC]`** (`T. Varadouro ↻ T. Varadouro` · Hubs: `Lagoa, Bessa` · 12p · 32,02 km · 94,5 m · Entr: 316 `[280D/36I]` · Pico `63/80` · Padron):  
   `T. Varadouro → T. Lagoa → Independência → Esp. Cultural → Manaíra Shop. → T. Bessa → Bessa → Retão Manaíra → Busto Tambaú → Cabo Branco → Altiplano → UFPB → HULW → Torre → Jaguaribe → T. Varadouro`
4. **B4 `[CIRC]`** (`T. Mangabeira ↻ T. Mangabeira` · Hub: `Penha` · 13p · 32,04 km · 94,5 m · Entr: 318 `[291D/27I]` · Pico `63/80` · Padron):  
   `T. Mangabeira → CI-UFPB → T. Penha → Penha → Seixas → Cabo Branco → Busto Tambaú → Retão Manaíra → Manaíra Shop. → Esp. Cultural → Expedic. → UFPB → Jd. Cid. Univ. → Pç. da Paz → Mang. Shop. → T. Mangabeira`
5. **B5 `[CIRC]`** (`T. Lagoa ↻ T. Lagoa` · Hub: `Varadouro` · 12p · 35,90 km · 107,1 m · Entr: 322 `[305D/17I]` · Pico `69/80` · Padron):  
   `T. Lagoa → T. Varadouro → Cruz Armas → B. Indústrias → Cristo Res. → Cristo Mazilli → HULW → UFPB → Altiplano → Cabo Branco → Busto Tambaú → Retão Manaíra → Manaíra Shop. → Independência → T. Lagoa`
6. **B6 `[CIRC]`** (`T. Penha ↻ T. Penha` · Hubs: `Mangabeira, Lagoa` · 12p · 33,71 km · 98,7 m · Entr: 259 `[206D/53I]` · Pico `62/80` · Padron):  
   `T. Penha → Mang. VIII → T. Mangabeira → Valentina → Geisel → Cristo Mazilli → Jaguaribe → T. Lagoa → Independência → Esp. Cultural → Tambaú Int. → Busto Tambaú → Cabo Branco → Seixas → Penha → T. Penha`
7. **B7 `[CIRC]`** (`T. Penha ↻ T. Penha` · Hubs: `Lagoa, Varadouro` · 10p · 36,91 km · 103,3 m · Entr: 247 `[219D/28I]` · Pico `55/80` · Padron):  
   `T. Penha → CI-UFPB → Jd. Cid. Univ. → UFPB → Expedic. → Torre → T. Lagoa → T. Varadouro → Cruz Armas → B. Indústrias → Geisel → Josefa Tav. → Mang. VIII → T. Penha`

#### Histórico Completo de Evolução Científica (`v1 → v4.2`)

| Versão | Problema Empírico Detectado | Solução Arquitetural |
| :---: | :--- | :--- |
| **v1 → v2** | Loops curtos no Centro abandonavam `CI-UFPB`, `Bessa` e `Mang. VIII` (espera > 55p). | 4 terminais, SLA quadrático, penalidade por nó esquecido e Jaccard. |
| **v3** | Desembarque apenas em terminais irreal; 1 MLP/ônibus não escalava; *ping-pong* viário. | 33 nós OSM reais, 5 terminais, matriz OD, *No-U-Turn* e *Parameter Sharing*. |
| **v4** | Despacho passo a passo gerava "teia de aranha"; Jaccard contínuo + baldeação instantânea derrubaram diretas da F10 para `606`. | **MLP Construtora de Linhas Fixas**, passageiros inteiros, `0.0` bônus gratuito por baldeação. |
| **v4.1** | Deadzone do Jaccard (`≤ 0.25`) + buffer 2p + liberação de circulares resolveram diretas, mas I/V atingia 209–232 min/volta. | **Teto simétrico de ciclo (`≤ 115 min` / `38 km`)** + **custo de tempo a bordo (`0.65`)** na **v4.2**. |
