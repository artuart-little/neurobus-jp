# Guia de Estudo e Defesa Oral — NeuroBus João Pessoa (v4.2)
**Alinhado aos 63 slides de *Introdução à Redes Neurais* — Prof. Lucídio Cabral (DCC/CI/UFPB)**

> **Objetivo deste guia:** transformar toda a teoria da disciplina e o código congelado do projeto (`neurobus-jp/` v4.2 + contraponto de `projeto_elton/`) em um roteiro **claro, direto e fácil de falar em voz alta** na apresentação de amanhã, sem jargões inflados e com rastreabilidade exata para cada slide do professor e cada linha de código.
>
> **Fontes cruzadas (modo somente leitura):**
> - Material de aula: `IA_-_Introduo_a_Redes_Neurais.pdf` (63 slides, Prof. Lucídio Cabral, `2025.2`, adaptado de Prof. Daniel Aloise / Polytechnique Montréal e CS188/CS188x UC Berkeley).
> - Projeto principal congelado: `neurobus-jp/` v4.2 (`src/rede_neural.py`, `src/construtor_rotas.py`, `src/genetico.py`, `src/ambiente.py`, `src/individuo.py`, `src/config.py`, `resultados/melhor_neurobus_f7.npz` e `resultados/rotas_descobertas_f{5,7,8,10}.txt`).
> - Contraste técnico e dados reais: `projeto_elton/` (`rede.py`, `treino.py`, `view/ativacoes.py`, `dados/arquivos/` e `saida/ativ_*.log`), além dos pareceres `ANALISE_PROJETO_ELTON.md`, `COMPARATIVO_EQUIPE.md` e `DECISAO_AMANHA_VS_FUTURO.md`.

---

## Mapa Rápido da Apresentação em Trio (15–20 min)

A divisão final do grupo (após a troca entre Artur e Elton) segue um fluxo natural **Problema → Cérebro (IA) → Resultados e Demo**:

| Bloco | Integrante | Tempo | Foco principal | Frase de passagem para o próximo colega |
| :---: | :--- | :---: | :--- | :--- |
| **1** | **Elton de Assis** | 5–6 min | Formulação TNDP em João Pessoa, ancoragem em dados reais (OSM/SEMOB/garagens), física do simulador, anti-*reward-hacking* (`v1 -> v4.2`) e ponte com o CSP do Trabalho 2. | *"Agora que definimos a cidade, as regras físicas e a ponte com o Trabalho 2, o Artur mostra a rede neural que decide essas rotas parada por parada."* |
| **2** | **Artur Almeida** | 6–7 min | MLP `11 -> 14 (tanh) -> 1 (linear)` (`183` pesos), ativações (`tanh` vs. logística/`ReLU`), Neuroevolução vs. *Backpropagation*, *Parameter Sharing* e conta real passo a passo da Linha B4 no `CI-UFPB`. | *"Com o cérebro da rede aberto número por número, o Lucas mostra o comparativo de frotas, a simulação ao vivo em Pygame e as limitações honestas do modelo."* |
| **3** | **Lucas Oliveira** | 4–5 min | Comparativo multi-frota (`5 vs. 7 vs. 8 vs. 10`), demo ao vivo (`0 ms`) + contingência em PNG, leitura crítica (`7/7` Circulares e *overtraining*) e próximos passos. | *"Encerramos aqui o projeto e ficamos à disposição do professor para perguntas."* |

---

## 1. Tabela de Alinhamento Conceitual e de Notação (Slides do Professor × Código)

Use esta tabela para falar **exatamente a língua dos slides da disciplina** sem perder a precisão do código. O que está fora dos 63 slides está sinalizado explicitamente ao final como **Extensão além do PDF**.

| Conceito e notação no PDF do professor | Slide(s) | Onde está no código (`neurobus-jp/` e `projeto_elton/`) | Como explicar simples na hora da fala |
| :--- | :---: | :--- | :--- |
| **Motivação biológica e plasticidade** (*"Aprendizado = ajuste dessas conexões"*; ~100 bi neurônios, ~10 mil conexões) | 3–7, 9–11 | Vetor de `183` pesos contínuos ajustados na evolução (`neurobus-jp/src/rede_neural.py:49-65`, `src/genetico.py:297-382`) ou via gradiente (`projeto_elton/rede.py:53-64`). | "Em vez de programar regras fixas de `if/else` para desenhar rotas, a IA aprende ajustando os pesos das conexões da rede." |
| **Neurônio artificial — McCulloch & Pitts (1943), Hebb (1949), Rosenblatt (1959)**: soma ponderada $net = \sum_{i=1}^{N} x_i \cdot w_i = W \cdot X = W^T X$ e limiar/bias ($\mu$, $w_0$, $-\theta$, `BIAS`) | 8, 12–16 | Pré-ativação `arr @ self.W1 + self.b1` (`src/rede_neural.py:86,92`). `self.b1` (`14,`) e `self.b2` (`1,`) fazem o papel do limiar deslocado ($-\mu$). | "Cada neurônio faz a soma ponderada dos 11 sensores da parada candidata e soma um viés (`bias`), exatamente como o $net$ visto nos slides 8 e 13." |
| **Limite linear do Perceptron, separabilidade e cota de erros**: $\text{erros} < \frac{\text{atributos}}{(\text{margem})^2}$ | 17, 23 | Justifica sair de `1` camada para a MLP `11 -> 14 -> 1` (`src/rede_neural.py:16-29`), pois os 11 sensores em `src/construtor_rotas.py:311-422` têm interações não lineares. | "Um Perceptron de uma camada só traça uma reta; escolher parada boa exige cruzar condições como 'alta demanda, mas sem excesso de linhas já passando ali'." |
| **Ruído (*pesos "pulando"*) e Sobreajuste (*Overtraining*)**: curvas `training` vs. `test` / `held-out` | 19, 62 | `neurobus-jp/src/ambiente.py:137-189` treina em matriz OD única (`seed=42`, sem conjunto `held-out`). Já `projeto_elton/treino.py:72-95` treina em dias sorteados e avalia em dia fixo (`seed=999`). | "Assumimos com transparência o alerta do slide 19: otimizar numa única matriz OD fixa lembra avaliar só na curva `training`, por isso validação em vários dias fica nos trabalhos futuros." |
| **5 Funções de Ativação do PDF**: (1) BSB/Limiar Lógico, (2) Linear Limites Rígidos, (3) **Logística** $f(s)=\frac{1}{1+e^{-s}} \in [0,1]$, (4) **Hiperbólica** $f(s)=\frac{1-e^{-2s}}{1+e^{-2s}}=\tanh(s) \in [-1,1]$, (5) Gaussiana (RBF) | 21 | Camada oculta usa `np.tanh(...)` (`src/rede_neural.py:86,92`, `src/construtor_rotas.py:594`). Estudo comparativo de ativações em `projeto_elton/view/ativacoes.py:32-87` (inclui `tanh` e logística/`sigmoid`, mais `ReLU` e `Leaky ReLU` como extensão). | "Entre as cinco funções do slide 21, usamos a hiperbólica (`tanh`) porque varia de `-1` a `+1`: cada neurônio pode tanto incentivar quanto frear uma parada de forma simétrica." |
| **MLP e forma matricial *forward* (vetor-linha)**: $\phi([x_1\ x_2\ x_3] W_{\text{layer } 1}) = [h_1\ h_2]$, ou seja, $\phi(x \times W_{\text{layer } 1}) = h$ e $\phi(h \times W_{\text{layer } 2}) = y$ | 23, 25–32 *(eq. exata no 30)* | Literalmente `oculto = np.tanh(arr @ self.W1 + self.b1)` (`src/rede_neural.py:86,92`), com vetor-linha `x` de tamanho `(11,)` (ou lote `(M, 11)`) multiplicando `W1` de shape `(11, 14)`. | "Nossa propagação *forward* no NumPy segue a mesma convenção de vetor-linha do slide 30: multiplicamos `x` por `W1`, somamos `b1` e aplicamos `tanh`." |
| **Saída linear sem ativação na última camada**: *"Note: Sometimes we don't apply the non-linear function in the last layer."* | 33 | `saida = oculto @ self._w2_1d + self._b2_0` (`src/rede_neural.py:87,93`, `src/construtor_rotas.py:594`); `Dense(1)` linear em `projeto_elton/rede.py:25`. | "Como a rede devolve uma nota contínua para ranquear vizinhos via `argmax`, seguimos a nota do slide 33 e deixamos a saída linear, sem comprimir em `[0, 1]`." |
| **Arranjo *Feedforward* (sem loops) vs. Redes Recorrentes (com loops para sistemas dinâmicos)** | 34–35 | Ambas as MLPs são *feedforward* (`src/rede_neural.py:10-106`, `projeto_elton/rede.py:18-36`). O estado da construção fica fora da rede (`cobertura_anterior`, `S08`, `S10` em `src/construtor_rotas.py:372-419, 707-733`). | "A rede é estritamente *feedforward* — o sinal só anda para frente. Quem guarda a memória do trajeto já construído são os sensores atualizados pelo construtor." |
| ***Backpropagation* (diagramas + pseudocódigo H. Larochelle + exemplo numérico)**: $\delta = z - y$, $\Delta[i] \leftarrow \phi(in_i)(1-\phi(in_i))\sum_j w_{ij}\Delta[j]$, $w_{ij} \leftarrow w_{ij} + \eta \Delta[j] a_i$ (exemplo $\mathbf{x}=(2,-1), y=1, \eta=0,1$ mostra $\Delta: 0,352 \to 0,041 \to 0,029$) | 36–46, 48–61 | **Não usado** em `neurobus-jp/` (não existe gabarito $z$ por esquina nem derivada pela simulação discreta). **Usado** em `projeto_elton/rede.py:53-64` (`tf.GradientTape`, alvo TD como $z$, perda `Huber`, `Adam(1e-3)`), onde a atenuação da logística ($\le 0,25$/camada) derrubou o resultado para `85` ônibus vs. `68` da `ReLU`. | "O *Backpropagation* precisa de uma resposta certa $z$ na saída e de derivada contínua. No NeuroBus, só descobrimos se a malha foi boa após simular 60 passos da cidade inteira, então treinamos por Neuroevolução." |
| **Poder expressivo da MLP (Lippmann, IEEE ASSP, Abr 1987)**: `1 layer` = hiperplano; `2 layer` = regiões convexas (resolve XOR); `3 layer` = regiões gerais | 47, 62 | `11 -> 14 -> 1` tem `1` camada oculta e `2` camadas de pesos ajustáveis (`W1`, `W2`) → coluna **"2 layer"** de Lippmann. O DQN `19 -> 64 -> 64 -> 1` de `projeto_elton/` tem `2` camadas ocultas → **"3 layer"** de Lippmann. | **Atenção de terminologia:** "Lippmann conta camadas de pesos, não de nós. Nossa MLP de 1 camada oculta tem 2 camadas de pesos (`W1` e `W2`), suficiente para combinar regras não lineares como o XOR." |
| **Termo *Momento* (*Momentum*)** no resumo | 62 | Conceito de amortecer oscilações na descida de gradiente; presente no otimizador `Adam(1e-3)` (1º e 2º momentos) em `projeto_elton/rede.py:34`. | "O Momento citado no slide 62 evita que o gradiente oscile; no experimento com gradiente (`projeto_elton`), ele aparece modernizado dentro do otimizador `Adam`." |

### Extensões Além do PDF da Aula (sinalizar com transparência se o professor perguntar)
1. **`ReLU` e `Leaky ReLU`:** não aparecem na tabela clássica do slide 21; entram apenas no experimento comparativo sob gradiente em `projeto_elton/view/ativacoes.py:32-87` para contrastar com a saturação da logística.
2. **Neuroevolução (Algoritmo Genético treinando MLP):** em `neurobus-jp/src/genetico.py`, a busca evolutiva substitui o gradiente usando população `120`, elitismo `10`, `260` gerações, seleção por torneio (`k = 3`), crossover `BLX-0.2`, mutação gaussiana adaptativa (`0,45 -> 0,10`) e imigração de `15%` anti-estagnação.
3. ***Parameter Sharing* construtivo:** a mesma MLP de `183` pesos constrói todas as `N` linhas em sequência (`k = 0 .. N-1`), diferenciando-as pelo DNA estrutural e pela cobertura acumulada `S04` (`src/construtor_rotas.py:707-733`).
4. **Similaridade de Jaccard com *deadzone* (`<= 25%`) e trava anti-clone (`> 65%`):** métrica geométrica para permitir troncos compartilhados sem linhas idênticas (`src/ambiente.py:541-582, 668-680`).
5. **DQN (*Deep Q-Network*), *Experience Replay* e perda `Huber`:** técnicas de Aprendizagem por Reforço aplicadas no estudo paralelo de despacho em `projeto_elton/rede.py`.
6. **Integração TNDP → CSP (Trabalho 2):** exportação de `resultados/rotas_descobertas_f7.json` para alimentar o solver de satisfação de restrições com *backtracking* e heurística **MRV** (*Minimum Remaining Values*).

---

## 2. Resumo Didático por Bloco (Pronto para Apresentação Oral)

### Bloco 1 — Elton de Assis: Problema TNDP, Dados Reais, Física Operacional e Ponte com o CSP

#### O que dizer em 1 minuto (ideia central)
> Resolvemos o **TNDP** (*Transit Network Design Problem*) em João Pessoa: projetar do zero `N` linhas fixas de ônibus (Circulares ou Ida e Volta) conectando **33 macro-nós** da cidade (`5` terminais de integração + `28` paradas de bairros/polos, incluindo o `CI-UFPB`) por **73 corredores viários** (`src/config.py:16-419`). O objetivo não é só "juntar pontos no mapa", mas maximizar entregas de passageiros com espera baixa, pouco tempo dentro do ônibus e sem linhas duplicadas ou longas demais.

#### Ancoragem em dados reais (o que é real vs. o que foi modelado)
Falar com total honestidade técnica evita qualquer pegadinha da banca:
- **Real (levantamento verificado em `projeto_elton/dados/arquivos/`):**
  - Coordenadas geográficas dos bairros e dos 5 terminais reais (`varadouro`, `lagoa`, `term_bessa`, `term_mangabeira`, `term_penha`).
  - **SEMOB-JP (`semob_extraido.json`):** `8` linhas ativas e `703` partidas reais em dia útil.
  - **Garagens reais (`garagens.json`):** `5` garagens identificadas (Unitrans/Navegantes com CNPJ).
  - **OpenStreetMap (`97,8 km` de vias):** a razão real entre distância de rua e distância em linha reta variou de **`1,01` a `2,31`**, dando base empírica ao multiplicador `Haversine × 1,18` (`FATOR_TORTUOSIDADE_VIARIA = 1.18` em `src/config.py:424`) usado nas 73 arestas do `neurobus-jp/`.
  - **Portal NUBUS:** verificado que **não publica horários nem bilhetagem** abertos na web — motivo transparente pelo qual a matriz Origem-Destino (OD) do simulador é modelada.
- **Modelado para o simulador TNDP (`neurobus-jp/`):** grafo macroscópico de 33 nós, matriz OD estacionária determinística (`seed = 42`) calibrada por perfil de geração/atração dos bairros e passo discreto de `1` aresta por ciclo.

#### Física operacional sem "mágica" (Frota 7 — `60` passos ≈ `90 min` de pico)
- **Conservação exata de massa (passageiros inteiros via Hamilton, `src/ambiente.py:25-51, 930-934`):**
  $$\underbrace{2.215}_{\text{entregues}} + \underbrace{350}_{\text{a bordo no fim}} + \underbrace{252}_{\text{na fila final}} = \mathbf{2.817\text{ passageiros gerados}}$$
  *(Dos `2.215` entregues, `2.002` ou `90,4%` foram viagens diretas e `213` usaram 1 baldeação em terminal).*
- **Baldeação realista (buffer físico de 2 passos, `src/ambiente.py:357-360, 428-440`):** quem troca de linha num terminal passa por `buffer_transf_s0 -> buffer_transf_s1 -> fila_integracao`, simulando caminhada na plataforma e espera — sem ganhar "bônus gratuito" só por desembarcar no meio do caminho.
- **Tempo realista de parada e teto de volta (`src/ambiente.py:500-501`, `src/construtor_rotas.py:72-89`):** cada parada segue a fórmula NUBUS `10 s + 2 s × sobem + 1 s × descem`; toda linha respeita o teto simétrico de **`<= 115 min`** e **`<= 38 km`** por volta completa, além da penalidade de tempo a bordo (`W = 0,65`, chegando a `8,11 passos/pax`).

#### Evolução anti-*reward-hacking* (`v1 -> v4.2`) — excelente gancho prático
| Versão | Como a IA "trapaceou" a função de fitness | Correção física aplicada (sem cotas artificiais) |
| :---: | :--- | :--- |
| **v1** | Criou loops curtíssimos só no Centro para inflar entregas fáceis, abandonando bairros distantes. | Exigência de cobertura de paradas, SLA de espera (`<= 18` passos) e penalidade por fila acumulada. |
| **v4** | Penalidade contínua de Jaccard quebrou a cidade em pedacinhos cheios de baldeações forçadas. | Introduzida ***deadzone* de Jaccard `<= 25%`** (permite dividir avenidas-tronco) + trava anti-clone `> 65%` (`src/ambiente.py:668-680`). |
| **v4.1** | Sem teto temporal simétrico, a IA inflou voltas `Ida e Volta` para mais de `200 min`. | Teto simétrico de ciclo completo **`<= 115 min` e `<= 38 km`** (`src/construtor_rotas.py:72-89`). |
| **v4.2** | Estável: penalidade de tempo a bordo (`W = 0,65`) + buffer de 2 passos eliminaram desvios sem impor cota de formato. | Versão congelada usada nos resultados (`28/28` paradas cobertas, `90,4%` entregas diretas). |

#### Ponte direta com o Trabalho 2 (CSP)
- O Trabalho 3 resolve o **desenho estratégico** da malha e exporta `resultados/rotas_descobertas_f7.json` contendo, para cada linha, o itinerário completo, o tempo de ciclo, o `pico_a_bordo` e o `porte_sugerido` (`Micro <= 35`, `Padron <= 80`, `Articulado > 80`, `src/ambiente.py:16-22`).
- Esse JSON entra direto no **CSP do Trabalho 2**: cada viagem vira uma **variável**, os ônibus físicos filtrados por porte/gabarito de rua formam os **domínios**, conflitos de horário são as **restrições**, e o solver resolve por ***backtracking* completo** guiado pela heurística **MRV (*fail-first*)** — que é localmente gulosa ao escolher qual variável atacar primeiro, mas preservando busca sistemática completa.

---

### Bloco 2 — Artur Almeida: Rede Neural (MLP), Ativações, *Backpropagation* vs. Neuroevolução e Conta Real da Linha B4

> **Dica de ouro para o Artur:** esta é a parte que o Prof. Lucídio Cabral mais presta atenção! Mantenha a explicação em **4 degraus simples**: (1) Arquitetura fiel aos slides, (2) Escolha da `tanh` e por que a sigmoide sofreu no gradiente, (3) Por que Neuroevolução em vez de *Backpropagation*, e (4) Conta real da Linha B4 no `CI-UFPB` exatamente no formato dos slides 48–53.

#### Degrau 1 — Do Perceptron à MLP `11 -> 14 (tanh) -> 1 (linear)` (`183` pesos)
- Nos **Slides 13–17**, um Perceptron de 1 camada calcula $net = W^T X$ e só consegue separar casos por um único hiperplano. Para escolher a próxima parada de um ônibus, as decisões se cruzam de forma não linear (ex.: *"quero um bairro com demanda alta `S01`, mas só se ainda não estiver saturado por linhas anteriores `S04`, e sem fazer meia-volta brusca `S10`"*).
- Por isso usamos uma **MLP *feedforward*** (sem loops, **Slide 34**) com `1` camada oculta de `14` neurônios — ou seja, **`2` camadas de pesos ajustáveis** (`W1` e `W2`), equivalendo à linha `"2 layer"` do teorema de Lippmann (**Slide 47**):
  - **Camada 1 (oculta):** $11 \times 14 = 154$ pesos (`W1`) $+$ $14$ biases (`b1`) $= 168$ parâmetros, com ativação `tanh`.
  - **Camada 2 (saída):** $14 \times 1 = 14$ pesos (`W2`) $+$ $1$ bias (`b2`) $= 15$ parâmetros, **linear (sem ativação)**, exatamente conforme a nota do **Slide 33** (*"Sometimes we don't apply the non-linear function in the last layer"*), porque queremos um escore real livre para escolher o maior vizinho (`argmax`), e não uma probabilidade presa entre `0` e `1`.
  - **Total exato (`src/rede_neural.py:25-29`):** $168 + 15 = \mathbf{183\text{ parâmetros}}$.
- **Equação matricial idêntica ao Slide 30 (`src/rede_neural.py:86-94`):**
  $$h = \tanh(x \times W_1 + b_1) \qquad \text{e} \qquad y = h \times W_2 + b_2$$

#### Degrau 2 — Funções de Ativação: `tanh` aqui vs. `ReLU` / Logística sob gradiente
- **No `neurobus-jp/` (Slide 21 — Hiperbólica vs. Logística):** como evoluímos pesos limitados em `[-4, +4]` (`src/rede_neural.py:60-61`) sem usar gradiente, a `tanh` em `[-1, +1]` é mais conveniente que a logística em `[0, 1]` porque é **centrada no zero**: cada neurônio oculto atua de forma equilibrada como sinal positivo (atração) ou negativo (rejeição), sem empurrar a soma toda para cima.
- **No `projeto_elton/` (estudo comparativo sob *Backpropagation*, `100` épocas, `19 -> 64 -> 64 -> 1`, `Adam(1e-3)`, `Huber`):**
  - `ReLU` = **`68` ônibus** (`91,1%` no dia fixo)
  - `Leaky ReLU` = **`70` ônibus** (`87,8%`)
  - `tanh` = **`71` ônibus** (`92,7%`)
  - Logística (`sigmoid`) = **`85` ônibus** (`91,1%`)
  - **Conexão matadora com o Slide 46 e Slides 54–60:** no pseudocódigo do professor, o termo $\Delta[i]$ multiplica o erro pela derivada da logística $\phi(in_i)(1-\phi(in_i))$, que vale **no máximo `0,25`**. No próprio exemplo numérico do professor, o sinal de erro cai de `0,352` na saída para `0,041` na camada 2 e `0,029` na camada 1! Sob gradiente em 2 camadas ocultas, essa atenuação trava o aprendizado — e explica os `85` ônibus da logística contra `68` da `ReLU`.

#### Degrau 3 — Por que Neuroevolução e não *Backpropagation* (Slides 39–46)?
Três razões simples e irrefutáveis:
1. **Não há gabarito $z$ por parada:** o *Backpropagation* precisa calcular $\delta = z - y$ na saída (Slide 39), mas ninguém sabe dizer qual é a "nota exata" de virar à direita no `CI-UFPB` antes de ver a cidade inteira rodando.
2. **Simulação discreta não diferenciável:** a nota da malha só existe depois de rodar `60` passos discretos com embarque inteiro, filas, lotação `80/80` e buffer de baldeação (`src/ambiente.py:614-735`). Não existe derivada analítica $\partial \text{Fitness}/\partial w_{ij}$.
3. **Cromossomo misto (`src/individuo.py:78-146`):** o mesmo indivíduo combina os `183` pesos contínuos da MLP com **`3 × N` genes estruturais** por linha (`terminal_inicio`, `perfil_alcance` de `4` a `13` paradas e `modo_circular`).
- **Como o Algoritmo Genético resolve (`src/genetico.py`):** população de `120` indivíduos, elitismo dos `10` melhores, `260` gerações, seleção por **torneio (`k = 3`)**, crossover **`BLX-0.2`** (mantendo cada linha pareada com seu próprio DNA), **mutação gaussiana adaptativa** (`σ: 0,45 -> 0,10` para explorar cedo e refinar no fim) e **imigração de `15%`** após `25` gerações estagnadas (que destravou o salto final por volta da geração `203`).

#### Degrau 4 — *Parameter Sharing* (Caixa-Branca) + Walkthrough Numérico Real da Linha B4 (`melhor_neurobus_f7.npz`)

- **Como 1 único cérebro de `183` pesos gera `7` linhas diferentes?**
  As linhas nascem **em sequência (`B1` até `B7`)** em `src/construtor_rotas.py:707-733`. Cada linha parte do seu terminal/DNA e enxerga no sensor `S04` quantas linhas anteriores já passaram por cada parada. Inspecionando os pesos salvos, o efeito líquido de **`S04` é `-7,91`** (forte repulsão contra redundância), enquanto **`S05` (vizinhança não coberta)** recebe o maior peso positivo isolado da rede (**`+2,2517`** no neurônio `H13`).

- **Conta passo a passo no espírito dos Slides 48–53 (*Propagation avant*) — Linha B4 (`k = 3`, após B1, B2 e B3 prontas):**
  - **DNA evoluído da Linha B4:** `terminal_inicio = "term_mangabeira"`, `perfil_alcance = 0,7922` (`alvo = round(4 + 9 × 0,7922) = 11` paradas intermediárias), `modo_circular = 0,6229 >= 0,5` (`Circular`).
  - **Cenário do Passo 1 (saindo de `T. Mangabeira`, `0/11` paradas):** a rede avalia os 5 vizinhos candidatos. Para o vencedor **`ci_ufpb`**, o vetor real de `11` sensores $x$ é:

| Sensor | Significado | Valor $x_i$ (`ci_ufpb`) | Peso `W1[i, 12]` (`H13`) | Produto $x_i \cdot w_{i,13}$ |
| :---: | :--- | :---: | :---: | :---: |
| `S01` | Taxa de geração de demanda | `0,3929` | `+1,1111` | `+0,4365` |
| `S02` | Atratividade do nó | `0,4500` | `-0,0905` | `-0,0407` |
| `S03` | Afinidade OD com a rota atual | `0,0767` | `-0,1693` | `-0,0130` |
| `S04` | Cobertura por linhas anteriores *(0/7!)* | **`0,0000`** | `-0,6054` | `0,0000` |
| `S05` | Demanda não coberta na vizinhança | **`0,1250`** | **`+2,2517`** | **`+0,2815`** |
| `S06` | É o terminal de fechamento? | `0,0000` | `-0,4266` | `0,0000` |
| `S07` | É outro terminal hub? | `0,0000` | `-1,2016` | `0,0000` |
| `S08` | Progresso da construção | `0,0217` | `-0,2738` | `-0,0059` |
| `S09` | Distância até o terminal de fechamento | `0,2040` | `-0,6453` | `-0,1316` |
| `S10` | Suavidade direcional ($\cos\theta$) | `0,0000` | `+0,1762` | `0,0000` |
| `S11` | Custo/comprimento da aresta | `0,5265` | `+0,4718` | `+0,2484` |
| `bias` | Limiar deslocado `b1[12]` | `1` | `+0,4680` | `+0,4680` |

  1. **Pré-ativação do Neurônio Oculto `H13`** (índice `12` em Python — "detector de expansão inédita", idêntico ao Slide 48):
     $$in_{13} = 0{,}4365 - 0{,}0407 - 0{,}0130 + 0{,}2815 - 0{,}0059 - 0{,}1316 + 0{,}2484 + 0{,}4680 = \mathbf{+1{,}2430}$$
     *(Nota de precisão: somando os valores arredondados em 4 casas dá `+1,2432`; em `float64` exato no NumPy dá `+1,2430`.)*
  2. **Ativação Hiperbólica (Slide 21):**
     $$h_{13} = \tanh(+1{,}2430) = \frac{1 - e^{-2(1{,}2430)}}{1 + e^{-2(1{,}2430)}} = \mathbf{+0{,}8463}$$
  3. **Contribuição de `H13` na saída (`w2_13 = +0,7198`):**
     $$h_{13} \cdot w^{(2)}_{13} = (+0{,}8463) \times (+0{,}7198) = \mathbf{+0{,}6092}$$

  > **Por que `ci_ufpb` ganhou de `josefa_taveira`, que tem demanda máxima (`S01 = 1,000`)?**
  > Olhe o **Neurônio `H01`**, que funciona como "freio anti-redundância" (`w_{4,1} = +1,0239` em `S04`, mas peso de saída negativo `w2_1 = -0,9187`):
  > - Em `ci_ufpb` (`S04 = 0,000`), `H01` fica quase neutro: $in_1 = +0{,}1442 \implies h_1 = +0{,}1432 \implies \text{parcela } \mathbf{-0{,}1316}$.
  > - Em `josefa_taveira` (já coberta 2× pelas linhas anteriores, `S04 = 0,2857`), `H01` dispara: $in_1 = +1{,}0302 \implies h_1 = +0{,}7740 \implies \text{parcela } \mathbf{-0{,}7110}$. Só esse neurônio aplica **`-0,58` pontos de multa** sobre `josefa_taveira`!

  4. **Fechamento da Saída Linear com todos os `14` neurônios ocultos (Slide 33 — sem ativação final):**

| Neurônio | $in_j$ | $h_j = \tanh(in_j)$ | Peso $w^{(2)}_j$ | Parcela $h_j \cdot w^{(2)}_j$ |
| :---: | :---: | :---: | :---: | :---: |
| `H01` | `+0,1442` | `+0,1432` | `-0,9187` | `-0,1316` |
| `H02` | `-0,4125` | `-0,3906` | `+0,8457` | `-0,3303` |
| `H03` | `+0,3693` | `+0,3534` | `-0,2635` | `-0,0931` |
| `H04` | `+1,0349` | `+0,7759` | `+0,0155` | `+0,0121` |
| `H05` | `+0,5355` | `+0,4896` | `-0,2800` | `-0,1371` |
| `H06` | `+1,1936` | `+0,8317` | `-0,2113` | `-0,1758` |
| `H07` | `+0,2641` | `+0,2581` | `+1,0246` | `+0,2644` |
| `H08` | `-0,4126` | `-0,3907` | `+0,5818` | `-0,2273` |
| `H09` | `-0,5859` | `-0,5269` | `-1,4855` | `+0,7828` |
| `H10` | `-0,7513` | `-0,6359` | `+0,6140` | `-0,3905` |
| `H11` | `+0,1715` | `+0,1699` | `+0,7534` | `+0,1280` |
| `H12` | `-0,0602` | `-0,0602` | `+1,7781` | `-0,1070` |
| **`H13`** | **`+1,2430`** | **`+0,8463`** | **`+0,7198`** | **`+0,6092`** |
| `H14` | `-0,3482` | `-0,3348` | `+0,4537` | `-0,1519` |
| **Soma dos 14 neurônios** | — | — | — | **`+0,0519`** |
| **Bias de saída `b2`** | — | — | — | **`+2,0602`** |

  $$y(\text{CI-UFPB}) = \sum_{j=1}^{14} h_j w^{(2)}_j + b^{(2)} = (+0{,}0519) + (+2{,}0602) = \mathbf{+2{,}1121}$$

  5. **Placar final (`argmax` em `src/construtor_rotas.py:594-595`) e continuação da Linha B4:**
     - **Passo 1 (`T. Mangabeira`, `0/11`):** **`ci_ufpb` (`+2,1121`)** vence `mangabeira_viii` (`+1,9227`), `josefa_taveira` (`+1,5908`, freada por `S04 = 0,286`), `valentina` (`+1,5320`) e `mangabeira_shop` (`+1,1535`).
     - **Passo 2 (`CI-UFPB`, `1/11`):** **`term_penha` (`+2,9440`)** vence ao ativar hub intermediário (`S07 = 1,000`) e vizinhança costeira livre (`S05 = 0,155`), esmagando o retorno para `mangabeira_shop` (`-0,0151`, com `S04 = 0,286` e curva reversa `cos θ = -0,675`).
     - **Passo 12 (`UFPB Reitoria` vindo de `Expedicionários`, `10/11`, `S08 = 0,909`):** **`jd_cidade_univ` (`+1,7221`)** vence juntando parada inédita (`S04 = 0,000`) e corredor quase reto (`cos θ = +0,999`), superando `praca_paz` (`+1,0275`, já coberta 2×) e a curva reversa `hulw` (`+0,0515`, `cos θ = -0,315`).

---

### Bloco 3 — Lucas Oliveira: Comparativo Multi-Frota, Demo ao Vivo (`0 ms`) e Limitações

#### Por que a Frota 7 é o joelho de Pareto (relatórios congelados v4.2)

| Frota | Entregas (diretas %) | Espera máx. (SLA `<= 18p`) | Tempo médio a bordo | Volta máx. (`<= 115 min`) | Distância total | Leitura operacional direta |
| :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`5` linhas** | `2.024` (`82,7%`) | `17,7 p` | `8,73 p` | `112,9 min` | `788,31 km` | **Subdimensionada:** `5/5` ônibus saturados (`80/80`) e `418` pessoas na fila final. |
| **`7` linhas** | **`2.215` (`90,4%`)** | **`14,5 p`** | **`8,11 p`** | **`111,9 min`** | **`1.013,81 km`** | **Ponto ótimo:** `7/7` Padrons equilibrados (`55` a `79/80`), **`28/28` (`100%`)** paradas cobertas, diversidade `76,7%`. |
| **`8` linhas** | `2.226` (`93,6%`) | `14,7 p` | `8,37 p` | `109,4 min` | `1.171,70 km` | **Ganho marginal pequeno:** apenas `+11` entregas para rodar `+157,89 km`. |
| **`10` linhas** | `2.245` (`95,0%`) | `13,0 p` | `7,97 p` | `110,2 min` | `1.449,19 km` | **Retorno decrescente:** só `+30` entregas sobre `7` linhas custando `+435,38 km` e criando linha ociosa (`11/80` na B6). |

#### Roteiro da Demonstração ao Vivo (`0 ms`, zero treino na hora)
1. **Replay da evolução (`Geração 0 -> Geração 260`):**
   ```powershell
   python -m src.treinamento --evolucao --frota 7 --fps 6
   ```
   - Mostrar o salto da **Geração 0** (`7` paradas esquecidas, rede aleatória) para a **Geração 260** (`28/28` cobertas, `2.215` entregas).
2. **Simulação operacional da Frota 7:**
   ```powershell
   python -m src.treinamento --ver --frota 7 --fps 6
   ```
   - Teclas úteis: `ESPAÇO` (pausar), `SETAS` (velocidade), `N` / `B` (próximo/anterior marco), `G` (Início ↔ Campeã), **`4` + `D`** (isola a **Linha B4** no `CI-UFPB` com `94,5 min`, pico `63/80` e *Ghost Diff* comparando com a Geração 0), **`1`** (Linha B1 com pico `79/80`), `R` (animar/reiniciar).
3. **Plano B instantâneo (se o projetor/driver falhar):** abrir as imagens já prontas em `resultados/` (`painel_evolucao_f7.png`, `comparativo_frota.png`, `mapa_frota7_geral.png`) e em `docs/slides_assets/` (`evolucao_f7.gif`, `mapa_frota7_linha_b4.png`, `mapa_frota7_linha_b1.png`).

#### Limitações Honestas (e ponte elegante com o Slide 19)
1. **Por que saíram `7/7` Circulares na Frota 7?** Não foi forçado por código. Com teto simétrico de `115 min` e demanda estacionária distribuída nos dois sentidos, um anel cobre quase o dobro de bairros distintos numa única volta comparado a ir e voltar pela mesma avenida. Com demanda pendular assimétrica (manhã bairro→centro, tarde centro→bairro), linhas radiais `Ida e Volta` tendem a reaparecer.
2. **Risco de *Overtraining* em cenário único (Slide 19):** treinamos sobre uma única matriz OD determinística (`seed = 42`), sem conjunto `held-out` de outros dias ou variações de chuva/feriado.
3. **Simplificações do simulador:** `1` passo equivale a `1` aresta (independentemente dos km), há `1` veículo por linha (sem múltiplos *headways* nem escalas de motorista) e faltam dados reais de bilhetagem privada da NUBUS.
4. **Trabalhos futuros:** unir o motor estratégico do `neurobus-jp/` à camada real OSM/SEMOB/turnos do `projeto_elton/` e ao alocador CSP do Trabalho 2, validando em múltiplos cenários `held-out`.

---

## 3. Banco de 15 Perguntas e Respostas (Arguição do Prof. Lucídio Cabral)

> **Como usar na defesa:** leia em voz alta apenas as **2 frases da Resposta falada curta** — isso resolve 90% das perguntas com segurança e objetividade. Use a **Justificativa técnica** se o professor pedir aprofundamento, equação ou número do código.

---

### Perguntas Prioritárias de Redes Neurais — Foco no Bloco 2 (`Artur`)

#### 1. `[Artur]` Por que vocês precisaram de uma MLP em vez de um Perceptron simples de uma camada para escolher a próxima parada?
- **Resposta falada curta:** Um Perceptron simples só separa decisões com um único hiperplano linear, então não consegue cruzar condições dependentes como "alta demanda, mas sem excesso de linhas já passando ali". Ao adicionar uma camada oculta de 14 neurônios com `tanh`, nossa MLP combina vários hiperplanos e resolve essas decisões não lineares com apenas 183 pesos.
- **Justificativa técnica:** Slides **15, 17, 23 e 47** (limite de separabilidade linear do Perceptron e poder expressivo de Lippmann 1987, onde nossa arquitetura `11 -> 14 -> 1` possui 2 camadas de pesos ajustáveis — coluna `"2 layer"` capaz de resolver XOR e regiões convexas). Código: `neurobus-jp/src/rede_neural.py:16-29` e sensores acoplados em `neurobus-jp/src/construtor_rotas.py:311-422`.

#### 2. `[Artur]` Na última camada vocês não aplicam função de ativação não linear; isso ainda segue a teoria de MLP vista em aula?
- **Resposta falada curta:** Sim, o próprio slide 33 da disciplina destaca explicitamente que às vezes não aplicamos função não linear na última camada. Como nossa saída não é uma probabilidade em `[0, 1]`, mas sim um escore real irrestrito para ranquear vizinhos via `argmax`, deixá-la linear evita compressão artificial das notas.
- **Justificativa técnica:** Slide **33** (*"Note: Sometimes we don't apply the non-linear function in the last layer"*). Código: `neurobus-jp/src/rede_neural.py:86-94` (`saida = oculto @ self._w2_1d + self._b2_0`), `neurobus-jp/src/construtor_rotas.py:594-595` (`np.argmax(scores)`) e também `projeto_elton/rede.py:25` (`Dense(1)` linear para valor $Q$).

#### 3. `[Artur]` No slide de funções de ativação vimos a logística e a hiperbólica (`tanh`). Por que escolheram `tanh` na camada oculta?
- **Resposta falada curta:** Escolhemos a tangente hiperbólica porque ela varia simetricamente de `-1` a `+1`, ao contrário da logística que só produz valores positivos entre `0` e `1`. Na nossa rede evoluída sem gradiente, essa simetria centrada no zero permite que neurônios ocultos atuem tanto como incentivo positivo quanto como freio negativo de forma equilibrada.
- **Justificativa técnica:** Slide **21** (Hiperbólica $f(s)=\frac{1-e^{-2s}}{1+e^{-2s}}$, *"usada muitas vezes no lugar da função logística por variar de -1 a 1 e não de 0 a 1"*). Código: `neurobus-jp/src/rede_neural.py:60-61` (pesos limitados em `[-4, +4]`) e `src/rede_neural.py:86,92` (`np.tanh(...)`).

#### 4. `[Artur]` No experimento paralelo da equipe com gradiente, por que a logística (`sigmoide`) teve desempenho pior do que `ReLU` e `tanh`?
- **Resposta falada curta:** No *Backpropagation* com logística, cada camada multiplica o erro pela derivada $\phi(in)(1-\phi(in))$, que vale no máximo `0,25` e vai encolhendo o gradiente ao voltar para as camadas iniciais. Por isso, no estudo de 100 épocas do `projeto_elton`, a logística precisou de 85 ônibus contra 71 da `tanh` e 68 da `ReLU`, cuja derivada na parte positiva é constante igual a `1`.
- **Justificativa técnica:** Slides **21, 46 e 54–60** (pseudocódigo $\Delta[i] \leftarrow \phi(in_i)(1-\phi(in_i))\sum_j w_{ij}\Delta[j]$ e exemplo numérico do professor onde $\Delta$ cai $0,352 \to 0,041 \to 0,029$). Código e logs: `projeto_elton/view/ativacoes.py:32-87` e `projeto_elton/saida/ativ_*.log` (`ReLU=68`, `Leaky=70`, `tanh=71`, `sigmoid=85`).

#### 5. `[Artur]` Vimos 25 slides de *Backpropagation* em aula. Por que vocês não treinaram a MLP do `neurobus-jp/` com *Backpropagation*?
- **Resposta falada curta:** O *Backpropagation* exige uma saída-alvo $z$ conhecida para calcular o erro $\delta = z - y$ e uma função de perda diferenciável, mas no projeto de rotas não existe um rótulo dizendo qual é a parada correta em cada esquina. Só sabemos se a malha é boa após simular 60 passos discretos com filas e lotação na cidade inteira, então usamos Neuroevolução com Algoritmo Genético para ajustar os pesos diretamente pela nota da simulação.
- **Justificativa técnica:** Slides **39–46 e 48–61** ($\delta = z - y$ e atualização por derivada). Código: avaliação discreta global em `neurobus-jp/src/ambiente.py:614-735` e evolução dos `183` pesos + `3 × N` genes estruturais em `neurobus-jp/src/genetico.py:136-162, 290-382`.

#### 6. `[Artur]` Como a equação matricial $\phi(x \times W_{\text{layer } 1}) = h$ do slide 30 aparece no código e explica a escolha do `CI-UFPB` na Linha B4?
- **Resposta falada curta:** No código fazemos exatamente o produto vetor-linha `np.tanh(arr @ W1 + b1)` seguido da soma linear `oculto @ w2 + b2`, avaliando os 5 vizinhos de Mangabeira de uma só vez. No `CI-UFPB`, o neurônio `H13` é fortemente excitado pela vizinhança inédita (`h13 = +0,8463`, somando `+0,6092`) enquanto `H01` multa `josefa_taveira` em `-0,7110` por já ter 2 linhas, fazendo o `CI-UFPB` vencer com `+2,1121`.
- **Justificativa técnica:** Slides **30, 33 e 48–53** (convenção vetor-linha e *propagation avant*). Código e pesos reais: `neurobus-jp/src/rede_neural.py:86-94`, `neurobus-jp/src/construtor_rotas.py:592-596` e pesos carregados de `neurobus-jp/resultados/melhor_neurobus_f7.npz` (soma dos 14 neurônios `+0,0519` + bias `b2 = +2,0602` = `+2,1121`).

#### 7. `[Artur]` Construir uma rota é uma sequência de escolhas no tempo. Por que usar rede *feedforward* sem loops em vez de uma rede recorrente?
- **Resposta falada curta:** Optamos por uma rede *feedforward* sem ciclos internos porque todo o estado relevante da sequência já é fornecido de forma explícita e limpa nos sensores de entrada, como progresso `S08`, cobertura acumulada `S04` e direção anterior `S10`. Isso mantém a rede minúscula, interpretável e muito mais rápida para evoluir em centenas de gerações do que uma rede recorrente.
- **Justificativa técnica:** Slides **34–35** (arranjos *feedforward* sem loops vs. recorrentes com loops para sistemas dinâmicos). Código: `neurobus-jp/src/rede_neural.py:82-95` (sem estado oculto persistente) e estado externo mantido em `neurobus-jp/src/construtor_rotas.py:372-419, 707-733`.

#### 8. `[Artur]` Se todas as 7 linhas usam exatamente os mesmos 183 pesos da mesma rede neural, por que elas não ficam iguais?
- **Resposta falada curta:** Cada linha recebe seu próprio DNA estrutural — terminal de partida, tamanho-alvo e modo circular ou ida e volta — e é construída em fila, uma depois da outra. Conforme as primeiras linhas ocupam certos bairros, o sensor `S04` muda dinamicamente e a mesma rede empurra as linhas seguintes para regiões ainda descobertas.
- **Justificativa técnica:** Slides **25–30** (mesma função parametrizada $f_W(x)$ produzindo saídas diferentes conforme a entrada $x$ varia). Código: `neurobus-jp/src/individuo.py:88-115` (DNA estrutural), `neurobus-jp/src/construtor_rotas.py:707-733` (atualização sequencial de `cobertura_anterior`) e penalidade anti-clone Jaccard `> 0,65` em `neurobus-jp/src/ambiente.py:541-582, 668-680`.

#### 9. `[Artur]` No slide 19 vimos o problema de sobreajuste (*overtraining*) entre `training` e `held-out`. A rede de vocês corre esse risco?
- **Resposta falada curta:** Sim, e destacamos isso abertamente como uma limitação: embora a rede tenha só 183 parâmetros (o que reduz memorização), ela foi otimizada numa única matriz OD determinística com `seed = 42`. No passo seguinte do projeto, precisamos avaliar a malha em vários dias e matrizes OD de teste (`held-out`), assim como `projeto_elton` já separa dias sorteados de um dia fixo de validação.
- **Justificativa técnica:** Slides **19 e 62** (gráfico `accuracy × iterations` com divergência entre `training` e `test` / `held-out`). Código: `neurobus-jp/src/ambiente.py:137-189` (OD determinística única), `neurobus-jp/src/rede_neural.py:25-29` (`183` pesos compactos) e `projeto_elton/treino.py:72-95` (avaliação em `seed = 999`).

#### 10. `[Artur]` No resumo da aula falamos do termo *Momento* (*Momentum*) para evitar oscilações no treinamento. Existe algo equivalente no projeto de vocês?
- **Resposta falada curta:** Como o `neurobus-jp` não usa descida de gradiente, não há *Momentum* literal, mas cumprimos papel parecido de estabilização usando elitismo dos 10 melhores, crossover `BLX-0.2`, decaimento gradual da mutação (`0,45 -> 0,10`) e imigração de `15%` quando a busca estagna. Já no experimento com gradiente do `projeto_elton`, o conceito de *Momentum* está diretamente incorporado dentro do otimizador `Adam`.
- **Justificativa técnica:** Slides **19 e 62** (oscilação de pesos e *Momento*). Código: `neurobus-jp/src/genetico.py:151-162` (mutação adaptativa), `src/genetico.py:305-320` (`BLX-0.2`), `src/genetico.py:413-436` (imigração `15%` após 25 gerações sem melhora) e `projeto_elton/rede.py:34` (`Adam(learning_rate=1e-3)`).

#### 11. `[Artur / Elton]` Redes neurais costumam ser criticadas como caixa-preta. Vocês conseguem explicar o que os pesos aprendidos realmente fazem?
- **Resposta falada curta:** Conseguimos abrir a rede como caixa-branca porque ela tem apenas 11 sensores com significado físico claro e 14 neurônios ocultos. Ao somar a influência dos pesos salvos na Frota 7, vemos que a rede aprendeu sozinha a repelir paradas já cobertas (`S04` com efeito líquido `-7,91`) e a caçar bairros vizinhos descobertos (`S05` com peso `+2,25` em `H13`).
- **Justificativa técnica:** Slides **8, 16 e 21** (interpretação direta do sinal e magnitude dos pesos como no exemplo `free: 4, money: 2, BIAS: -3` do slide 16). Código e artefato: `neurobus-jp/resultados/melhor_neurobus_f7.npz` e definição semântica dos 11 sensores em `neurobus-jp/src/construtor_rotas.py:311-422`.

---

### Perguntas de Formulação, Física, Dados e Resultados — Blocos 1 (`Elton`) e 3 (`Lucas`)

#### 12. `[Elton]` Qual é a conexão exata entre essa rede neural do Trabalho 3 e o problema de satisfação de restrições (CSP) do Trabalho 2?
- **Resposta falada curta:** Eles funcionam em pipeline complementar: o Trabalho 3 usa a MLP neuroevoluída para projetar o desenho estratégico das linhas e estimar o pico de lotação de cada uma, exportando tudo em JSON. Esse arquivo entra no CSP do Trabalho 2, que aloca os ônibus físicos reais a cada horário por *backtracking* guiado pela heurística MRV (*fail-first*), respeitando porte e conflitos de agenda.
- **Justificativa técnica:** Classificação de porte (`Micro`/`Padron`/`Articulado`) em `neurobus-jp/src/ambiente.py:16-22` e exportação estruturada em `neurobus-jp/src/ambiente.py:816-862`, gerando `neurobus-jp/resultados/rotas_descobertas_f7.json`.

#### 13. `[Elton]` O que no modelo de João Pessoa veio de dados reais da cidade e o que precisou ser modelado?
- **Resposta falada curta:** As coordenadas dos 33 macro-nós e 5 terminais são reais, e ancoramos o projeto no levantamento do `projeto_elton` com 8 linhas e 703 partidas oficiais da SEMOB-JP, 5 garagens reais e 97,8 km de ruas do OpenStreetMap cuja razão rua/reta validou nosso fator viário `1,18`. Já a matriz Origem-Destino foi modelada por perfil dos bairros porque verificamos que o portal da NUBUS não disponibiliza horários nem bilhetagem abertos na web.
- **Justificativa técnica:** Grafo e `FATOR_TORTUOSIDADE_VIARIA = 1.18` em `neurobus-jp/src/config.py:16-425`; dados reais verificados em `projeto_elton/dados/arquivos/semob_extraido.json` e `projeto_elton/dados/arquivos/garagens.json`.

#### 14. `[Elton]` Como vocês resolveram os casos de *reward hacking* sem criar regras artificiais que "engessam" a solução?
- **Resposta falada curta:** Em vez de impor cotas fixas de formato ou rotas prontas, corrigimos a própria física do simulador onde a IA encontrava brechas. Introduzimos buffer real de 2 passos nas baldeações, *deadzone* de Jaccard até 25% para permitir troncos compartilhados, teto simétrico de 115 minutos por volta e custo explícito de tempo sentado a bordo.
- **Justificativa técnica:** Teto simétrico de ciclo (`<= 115 min` / `<= 38 km`) em `neurobus-jp/src/construtor_rotas.py:72-89`; buffer de baldeação `buffer_transf_s0 -> s1` em `neurobus-jp/src/ambiente.py:357-360, 428-440`; tempo a bordo (`W = 0,65`) em `src/ambiente.py:512-514`; *deadzone* e anti-clone Jaccard em `src/ambiente.py:668-680`.

#### 15. `[Lucas]` Por que a Frota 7 foi escolhida como melhor solução em vez de 10 linhas, e por que todas as 7 linhas saíram Circulares?
- **Resposta falada curta:** A Frota 7 é o joelho de Pareto: zera a saturação crítica da Frota 5 (`5/5` lotados em `80/80`) entregando `2.215` passageiros com `100%` das paradas cobertas, enquanto subir para 10 linhas gera só `+30` entregas custando `+435 km` extras e um ônibus ocioso (`11/80`). Já o surgimento de `7/7` Circulares vem da física do teto de `115 min` sob demanda estacionária espalhada: um anel visita quase o dobro de bairros distintos na mesma volta em comparação com ir e voltar pelo mesmo eixo.
- **Justificativa técnica:** Relatórios congelados `neurobus-jp/resultados/rotas_descobertas_f5.txt`, `rotas_descobertas_f7.txt`, `rotas_descobertas_f8.txt` e `rotas_descobertas_f10.txt`, combinados ao teto simétrico de volta completa em `neurobus-jp/src/construtor_rotas.py:72-89`.

---

## Checklist Rápido Pré-Apresentação (Amanhã)

- [ ] **Elton:** dominar a conservação exata (`2.215 + 350 + 252 = 2.817`), os 3 bugs de *reward hacking*, o fator `1,18` embasado pelo OSM e a diferença entre busca completa (*backtracking*) e heurística local (MRV) no CSP.
- [ ] **Artur:** ter na ponta da língua os **Slides 21 (`tanh`), 30 (matriz `x @ W1`), 33 (saída linear), 34 (*feedforward*), 46 (derivada logística `<= 0,25`) e 47 (Lippmann `2 layer`)**, mais o fluxo rápido da Linha B4 (`H13 = +0,8463`, `H01` multando `josefa_taveira`, soma `+0,0519 + 2,0602 = +2,1121`).
- [ ] **Lucas:** testar 1 vez antes da aula `python -m src.treinamento --evolucao --frota 7 --fps 6` e `python -m src.treinamento --ver --frota 7 --fps 6` no notebook da apresentação, com as pastas `resultados/` e `docs/slides_assets/` já abertas como Plano B.
