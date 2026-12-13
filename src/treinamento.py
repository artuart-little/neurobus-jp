"""CLI v4.2: treinamento de MLP construtora sob física realista, comparativo 5/7/8/10 e visualização."""

import argparse
import json
from pathlib import Path
import time
from typing import Dict, List, Optional, Sequence

from src import config
from src.genetico import AlgoritmoGenetico
from src.individuo import Individuo, avaliar_individuo
from src.mapa_jp import MapaJoaoPessoa


def caminho_modelo_padrao(num_onibus: int) -> Path:
    return config.RESULTADOS_DIR / f"melhor_neurobus_f{num_onibus}.npz"


def caminho_grafico_padrao(num_onibus: int) -> Path:
    return config.RESULTADOS_DIR / f"grafico_aprendizado_f{num_onibus}.png"


def caminho_rotas_json_padrao(num_onibus: int) -> Path:
    return config.RESULTADOS_DIR / f"rotas_descobertas_f{num_onibus}.json"


def caminho_rotas_txt_padrao(num_onibus: int) -> Path:
    return config.RESULTADOS_DIR / f"rotas_descobertas_f{num_onibus}.txt"


def formatar_itinerario_curto(rota_ids: Sequence[str]) -> str:
    return " -> ".join(config.NOMES_CURTOS_NOS.get(n, n) for n in rota_ids)


def construir_relatorio_rotas(
    mapa: MapaJoaoPessoa,
    individuo: Individuo,
    metricas: Dict[str, object],
    geracao: int,
) -> Dict[str, object]:
    """Monta estrutura limpa e serializável das linhas fixas descobertas (v4.2)."""
    linhas_fixas = individuo.construir_linhas(mapa)
    num_onibus = individuo.num_onibus

    excl_por_bus = metricas["paradas_exclusivas_por_onibus"]
    sobem_bus = metricas["sobem_por_onibus"]
    ent_dir_bus = metricas["entregues_diretos_por_onibus"]
    ent_int_bus = metricas["entregues_integrados_por_onibus"]
    integ_bus = metricas["integracoes_por_onibus"]
    retidos_bus = metricas["retidos_por_onibus"]
    pico_bus = metricas["pico_a_bordo_por_onibus"]
    portes_bus = metricas["portes_sugeridos_por_onibus"]
    dist_bus = metricas["distancia_por_onibus"]
    t_parada_bus = metricas["tempo_paradas_seg_por_onibus"]
    t_volta_bus = metricas["tempo_volta_min_por_onibus"]
    t_ida_bus = metricas["tempo_viagem_unica_min_por_onibus"]
    voltas_bus = metricas["voltas_completas_por_onibus"]
    passos_bus = metricas["passos_executados_por_onibus"]

    linhas_out: List[Dict[str, object]] = []
    cont_perfis = {"Alimentadora / Micro-ciclo": 0, "Troncal / Circular": 0}
    cont_tipos = {"Circular": 0, "Ida e Volta": 0}

    for k, ln in enumerate(linhas_fixas):
        cont_perfis[ln.perfil_linha] = cont_perfis.get(ln.perfil_linha, 0) + 1
        cont_tipos[ln.tipo_operacao] = cont_tipos.get(ln.tipo_operacao, 0) + 1

        paradas_interm = list(ln.paradas_intermediarias_ids)
        paradas_excl = list(excl_por_bus[k])
        term_interm = list(ln.terminais_intermediarios_ids)
        regioes = sorted({mapa.regiao_no(p) for p in paradas_interm if mapa.regiao_no(p)})

        ent_dir_k = int(ent_dir_bus[k])
        ent_int_k = int(ent_int_bus[k])
        integ_k = int(integ_bus[k])
        sobem_k = int(sobem_bus[k])
        retidos_k = int(retidos_bus[k])
        pico_k = int(pico_bus[k])

        linhas_out.append(
            {
                "id_linha": f"B{k + 1}",
                "indice_onibus": k + 1,
                "tipo_operacao": ln.tipo_operacao,
                "eh_circular": ln.eh_circular,
                "modo_circular_gene": round(ln.modo_circular_gene, 4),
                "perfil_linha": ln.perfil_linha,
                "terminal_inicial": ln.terminal_inicio,
                "terminal_inicial_nome": mapa.nome_no(ln.terminal_inicio),
                "terminal_final": ln.terminal_fim,
                "terminal_final_nome": mapa.nome_no(ln.terminal_fim),
                "terminais_intermediarios": term_interm,
                "terminais_intermediarios_nomes": [
                    config.NOMES_CURTOS_NOS.get(t, t) for t in term_interm
                ],
                "valida_fechada_terminal": ln.eh_valida_fechada,
                "perfil_alcance": round(ln.perfil_alcance, 4),
                "regioes_atendidas": regioes,
                "qtd_paradas_intermediarias": ln.qtd_intermediarias,
                "qtd_paradas_exclusivas": len(paradas_excl),
                "paradas_intermediarias": paradas_interm,
                "paradas_exclusivas": paradas_excl,
                "itinerario_fixo_ids": list(ln.rota_ida_ids),
                "itinerario_fixo_curto": formatar_itinerario_curto(ln.rota_ida_ids),
                "itinerario_fixo_nomes": [mapa.nome_no(n) for n in ln.rota_ida_ids],
                "distancia_viagem_unica_km": round(ln.distancia_viagem_unica_km, 2),
                "distancia_volta_completa_km": round(ln.distancia_ciclo_completo_km, 2),
                "tempo_viagem_unica_min": round(float(t_ida_bus[k]), 1),
                "tempo_volta_min": round(float(t_volta_bus[k]), 1),
                "voltas_completas_turno": int(voltas_bus[k]),
                "passos_executados": int(passos_bus[k]),
                "distancia_turno_km": round(float(dist_bus[k]), 2),
                "tempo_paradas_turno_seg": round(float(t_parada_bus[k]), 1),
                "sobem": sobem_k,
                "entregas_diretas": ent_dir_k,
                "entregas_pos_integracao": ent_int_k,
                "entregas_totais": ent_dir_k + ent_int_k,
                "integracoes_realizadas": integ_k,
                "retidos_final": retidos_k,
                "pico_a_bordo": pico_k,
                "capacidade_onibus": config.CAPACIDADE_ONIBUS,
                "porte_sugerido": str(portes_bus[k]),
            }
        )

    return {
        "resumo_frota": {
            "versao": 42,
            "num_onibus": num_onibus,
            "geracao": int(geracao),
            "max_passos": config.MAX_PASSOS,
            "capacidade_onibus": config.CAPACIDADE_ONIBUS,
            "passos_buffer_integracao": config.PASSOS_BUFFER_INTEGRACAO,
            "max_tempo_volta_limite_min": config.MAX_TEMPO_VOLTA_MIN,
            "max_km_volta_limite": config.MAX_KM_VOLTA,
            "total_nos_mapa": mapa.num_nos,
            "total_terminais": len(mapa.terminais),
            "total_paradas": int(metricas["total_paradas"]),
            "fitness": round(float(metricas["fitness"]), 2),
            "total_gerado_od": int(metricas["total_gerado"]),
            "entregues_totais": int(metricas["entregues"]),
            "entregues_diretos": int(metricas["entregues_diretos"]),
            "entregues_pos_integracao": int(metricas["entregues_pos_integracao"]),
            "pct_entregas_diretas": round(float(metricas["pct_entregas_diretas"]), 2),
            "integracoes_realizadas": int(metricas["integracoes_realizadas"]),
            "abandonados_integracao": int(metricas["abandonados_integracao"]),
            "retidos_a_bordo": int(metricas["retidos_a_bordo"]),
            "demanda_restante": int(metricas["demanda_restante"]),
            "passageiros_passos_a_bordo": int(metricas["passageiros_passos_a_bordo"]),
            "tempo_medio_viagem_passos": round(
                float(metricas["tempo_medio_viagem_passos"]), 2
            ),
            "volta_max_min": round(float(metricas["volta_max_min"]), 1),
            "cobertura_pct": round(float(metricas["cobertura_pct"]), 2),
            "paradas_visitadas": int(metricas["paradas_visitadas_qtd"]),
            "nos_nao_visitados": list(metricas["nos_nao_visitados"]),
            "total_paradas_exclusivas": int(metricas["total_paradas_exclusivas"]),
            "max_espera_passos": round(float(metricas["max_espera"]), 1),
            "sobreposicao_jaccard_pct": round(
                float(metricas["sobreposicao_media"]) * 100.0, 2
            ),
            "diversidade_rotas_pct": round(
                float(metricas["diversidade_rotas"]) * 100.0, 2
            ),
            "distancia_total_km": round(float(metricas["distancia_total"]), 2),
            "linhas_validas_fechadas": int(metricas["linhas_validas_fechadas"]),
            "contagem_perfis": cont_perfis,
            "contagem_tipos": cont_tipos,
        },
        "linhas": linhas_out,
    }


def exportar_rotas_descobertas(
    mapa: MapaJoaoPessoa,
    individuo: Individuo,
    metricas: Dict[str, object],
    geracao: int,
    caminho_json: Optional[Path] = None,
    caminho_txt: Optional[Path] = None,
) -> tuple[Path, Path, Dict[str, object]]:
    """Exporta `rotas_descobertas_f{N}.json` e `.txt` prontos para análise comparativa."""
    relatorio = construir_relatorio_rotas(mapa, individuo, metricas, geracao)
    dest_json = caminho_json or caminho_rotas_json_padrao(individuo.num_onibus)
    dest_txt = caminho_txt or caminho_rotas_txt_padrao(individuo.num_onibus)
    dest_json.parent.mkdir(parents=True, exist_ok=True)
    dest_txt.parent.mkdir(parents=True, exist_ok=True)

    with dest_json.open("w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2)

    rf = relatorio["resumo_frota"]
    cp = rf["contagem_perfis"]
    ct = rf["contagem_tipos"]
    linhas_txt: List[str] = [
        "=" * 116,
        f" NEUROBUS JOÃO PESSOA v4.2 — MALHA FIXA DESCOBERTA (FROTA = {rf['num_onibus']} LINHAS · GERAÇÃO {rf['geracao']})",
        "=" * 116,
        f" Fitness Total        : {rf['fitness']:,.2f}",
        f" Demanda OD Gerada    : {rf['total_gerado_od']} passageiros inteiros ({rf['max_passos']} passos · buffer baldeação = {rf['passos_buffer_integracao']}p)",
        f" Entregas Concluídas  : {rf['entregues_totais']} (Diretas: {rf['entregues_diretos']} [{rf['pct_entregas_diretas']:.1f}%] | Pós-Integração: {rf['entregues_pos_integracao']})",
        f" Tempo Médio a Bordo  : {rf['tempo_medio_viagem_passos']:.2f} passos/pax ({rf['passageiros_passos_a_bordo']} pax-passos · W={config.W_TEMPO_A_BORDO:g})",
        f" Integrações / Retidos: {rf['integracoes_realizadas']} baldeações | Aband. Int.: {rf['abandonados_integracao']} | Retidos a bordo: {rf['retidos_a_bordo']} | Em fila final: {rf['demanda_restante']}",
        f" Cobertura das Paradas: {rf['paradas_visitadas']}/{rf['total_paradas']} ({rf['cobertura_pct']:.1f}%) | Esquecidas: {rf['nos_nao_visitados'] or 'Nenhuma (0)'}",
        f" Especialização Frota : Diversidade = {rf['diversidade_rotas_pct']:.1f}% (Jaccard = {rf['sobreposicao_jaccard_pct']:.1f}% · Deadzone <= {config.LIMIAR_DEADZONE_JACCARD*100:.0f}%) | Paradas Exclusivas: {rf['total_paradas_exclusivas']}",
        f" Espera Máx / Ciclo   : Espera Máx = {rf['max_espera_passos']:.1f} passos (SLA <= {int(config.LIMITE_SLA_ESPERA)}p) | Volta Máxima = {rf['volta_max_min']:.1f} min (teto <= {rf['max_tempo_volta_limite_min']:.0f} min)",
        f" Distância / Fechadas : Distância Total = {rf['distancia_total_km']:.2f} km | Linhas Fechadas: {rf['linhas_validas_fechadas']}/{rf['num_onibus']}",
        f" Composição da Malha  : {cp.get('Alimentadora / Micro-ciclo', 0)} Alimentadora/Micro-ciclo · {cp.get('Troncal / Circular', 0)} Troncal/Circular | {ct.get('Circular', 0)} Circular · {ct.get('Ida e Volta', 0)} Ida e Volta",
        "=" * 116,
        "",
    ]

    for ln in relatorio["linhas"]:
        seta_term = "↻" if ln["tipo_operacao"] == "Circular" else "↔"
        t_ini_curto = config.NOMES_CURTOS_NOS.get(ln["terminal_inicial"], ln["terminal_inicial"])
        t_fim_curto = config.NOMES_CURTOS_NOS.get(ln["terminal_final"], ln["terminal_final"])
        excl_str = (
            ", ".join(config.NOMES_CURTOS_NOS.get(p, p) for p in ln["paradas_exclusivas"])
            if ln["paradas_exclusivas"]
            else "(nenhuma)"
        )
        reg_str = ", ".join(ln["regioes_atendidas"]) or "-"
        hubs_str = (
            f" | Hubs Interm.: {', '.join(ln['terminais_intermediarios_nomes'])}"
            if ln["terminais_intermediarios_nomes"]
            else ""
        )
        tag_op = "[CIRC]" if ln["eh_circular"] else "[I/V]"
        linhas_txt.extend(
            [
                f"[{ln['id_linha']}] {tag_op} {ln['perfil_linha']} | {ln['tipo_operacao']} | {t_ini_curto} {seta_term} {t_fim_curto}{hubs_str}",
                f"  Itinerário Fixo    : {ln['itinerario_fixo_curto']}",
                f"  Itinerário (IDs)   : {' -> '.join(ln['itinerario_fixo_ids'])}",
                f"  Extensão / Ciclo   : Viagem única={ln['distancia_viagem_unica_km']:.2f} km ({ln['tempo_viagem_unica_min']:.1f} min) | "
                f"Volta completa={ln['distancia_volta_completa_km']:.2f} km ({ln['tempo_volta_min']:.1f} min) | "
                f"Voltas no turno={ln['voltas_completas_turno']} ({ln['passos_executados']} passos, {ln['distancia_turno_km']:.1f} km)",
                f"  Movimentação (int) : Sobem={ln['sobem']} | Entr. Diretas={ln['entregas_diretas']} | "
                f"Pós-Integ.={ln['entregas_pos_integracao']} | Integrações={ln['integracoes_realizadas']} | "
                f"Retidos={ln['retidos_final']} | Pico={ln['pico_a_bordo']}/{ln['capacidade_onibus']}",
                f"  Porte Sugerido     : {ln['porte_sugerido']}",
                f"  Cobertura / Zonas  : {ln['qtd_paradas_intermediarias']} paradas interm. | "
                f"{ln['qtd_paradas_exclusivas']} exclusivas ({excl_str}) | Regiões: {reg_str}",
                "-" * 116,
            ]
        )

    dest_txt.write_text("\n".join(linhas_txt) + "\n", encoding="utf-8")
    return dest_json, dest_txt, relatorio


def salvar_grafico_aprendizado(
    historico_melhor: List[float],
    historico_media: List[float],
    historico_entregues: List[int],
    historico_entregues_diretos: List[int],
    historico_entregues_integrados: List[int],
    historico_integracoes: List[int],
    historico_cobertura: List[float],
    historico_diversidade: List[float],
    num_onibus: int,
    destino: Path,
) -> Path:
    """Gera gráfico de 3 painéis v4.2: Fitness, Entregas Diretas vs. Pós-Integração e Cobertura/Diversidade."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    destino.parent.mkdir(parents=True, exist_ok=True)
    geracoes = list(range(len(historico_melhor)))

    fig, (ax1, ax2, ax3) = plt.subplots(
        3,
        1,
        figsize=(11.8, 10.2),
        sharex=True,
        gridspec_kw={"height_ratios": [1.15, 1.05, 1.0]},
    )
    fig.patch.set_facecolor("#ffffff")

    # Painel 1: Fitness
    ax1.plot(
        geracoes, historico_melhor, label="Melhor Fitness", color="#1d4ed8", linewidth=2.2
    )
    ax1.plot(
        geracoes,
        historico_media,
        label="Média da População",
        color="#f97316",
        linewidth=1.6,
        linestyle="--",
        alpha=0.85,
    )
    ax1.set_title(
        f"NeuroBus João Pessoa v4.2 — Evolução da Malha Fixa "
        f"(Frota = {num_onibus} linhas · Teto ≤ {config.MAX_TEMPO_VOLTA_MIN:.0f}m · Tempo a Bordo · {config.MAX_PASSOS} passos)",
        fontsize=12.0,
        fontweight="bold",
        pad=10,
    )
    ax1.set_ylabel("Fitness", fontsize=10.5)
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(loc="lower right", frameon=True)

    # Painel 2: Entregas Diretas vs. Pós-Integração (+ Totais e Baldeações)
    ax2.plot(
        geracoes,
        historico_entregues,
        label="Entregas Totais (Dir + Pós-Int)",
        color="#059669",
        linewidth=2.3,
    )
    ax2.fill_between(geracoes, historico_entregues, color="#10b981", alpha=0.12)
    ax2.plot(
        geracoes,
        historico_entregues_diretos,
        label="Entregas Diretas",
        color="#2563eb",
        linewidth=2.0,
    )
    ax2.plot(
        geracoes,
        historico_entregues_integrados,
        label="Entregas Pós-Integração",
        color="#9333ea",
        linewidth=1.9,
        linestyle="--",
    )
    ax2.plot(
        geracoes,
        historico_integracoes,
        label="Baldeações Realizadas (Terminais)",
        color="#d97706",
        linewidth=1.5,
        linestyle=":",
    )
    ax2.set_ylabel("Passageiros (int)", fontsize=10.5)
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(loc="lower right", ncol=2, fontsize=8.8, frameon=True)

    # Painel 3: Cobertura (%) e Diversidade de Rotas (1 - Jaccard, %)
    ax3.plot(
        geracoes,
        historico_cobertura,
        label="Cobertura das Paradas (%)",
        color="#059669",
        linewidth=2.2,
    )
    ax3.axhline(
        100.0,
        color="#059669",
        linestyle=":",
        linewidth=1.1,
        alpha=0.75,
        label="Meta Cobertura (100%)",
    )
    if num_onibus > 1:
        div_deadzone = (1.0 - config.LIMIAR_DEADZONE_JACCARD) * 100.0
        ax3.plot(
            geracoes,
            historico_diversidade,
            label="Diversidade de Rotas (1 - Jaccard, %)",
            color="#7c3aed",
            linewidth=2.1,
        )
        ax3.axhline(
            div_deadzone,
            color="#7c3aed",
            linestyle="--",
            linewidth=1.2,
            alpha=0.72,
            label=f"Zona Livre Jaccard (Div ≥ {div_deadzone:.0f}% · J ≤ {config.LIMIAR_DEADZONE_JACCARD*100:.0f}%)",
        )
    ax3.set_xlabel("Geração", fontsize=10.5)
    ax3.set_ylabel("Percentual (%)", fontsize=10.5)
    ax3.set_ylim(0, 108)
    ax3.grid(True, linestyle=":", alpha=0.6)
    ax3.legend(loc="lower right", ncol=2, fontsize=8.8, frameon=True)

    fig.tight_layout()
    fig.savefig(destino, dpi=165)
    plt.close(fig)
    return destino


def _imprimir_linha_geracao(
    resumo: Dict[str, object], total_geracoes: int, num_onibus: int
) -> None:
    div_pct = float(resumo["diversidade_rotas"]) * 100.0
    jacc_pct = float(resumo["sobreposicao_media"]) * 100.0
    print(
        f"[Ger {int(resumo['geracao']):03d}/{total_geracoes:03d}] "
        f"Fit: {float(resumo['melhor_fitness']):9.1f} | "
        f"Méd: {float(resumo['media_fitness']):8.1f} | "
        f"Ent: {int(resumo['entregues']):4d} "
        f"(D:{int(resumo['entregues_diretos']):4d}[{float(resumo['pct_entregas_diretas']):4.1f}%] "
        f"I:{int(resumo['entregues_pos_integracao']):4d}) | "
        f"Esp:{float(resumo['max_espera']):4.1f}p | "
        f"Bordo:{float(resumo['tempo_medio_viagem_passos']):4.2f}p | "
        f"VMáx:{float(resumo['volta_max_min']):5.1f}m | "
        f"Cob:{int(resumo['paradas_visitadas_qtd']):2d}/{int(resumo['total_paradas']):2d} | "
        f"Div:{div_pct:4.1f}% | Circ:{int(resumo['qtd_linhas_circulares'])}/{num_onibus}",
        flush=True,
    )


def _imprimir_decomposicao(titulo: str, resumo: Dict[str, object]) -> None:
    print(f"\n  {titulo}:")
    print(
        f"    + Entregas Diretas ({int(resumo['entregues_diretos']):4d} x {config.W_ENTREGA_DIRETA:g} · {float(resumo['pct_entregas_diretas']):4.1f}%) : "
        f"+{float(resumo['bonus_entregas_diretas']):9.1f}"
    )
    print(
        f"    + Entregas Pós-Int. ({int(resumo['entregues_pos_integracao']):4d} x {config.W_ENTREGA_POS_INTEGRACAO:g})          : "
        f"+{float(resumo['bonus_entregas_integradas']):9.1f}"
    )
    print(
        f"    + Cobertura ({float(resumo['cobertura_pct']):5.1f}% + bônus 100%)         : "
        f"+{float(resumo['bonus_cobertura']):9.1f}"
    )
    print(
        f"    - Espera Fila / Quadr. SLA>{int(config.LIMITE_SLA_ESPERA)}            : "
        f"-{float(resumo['custo_espera_fila']) + float(resumo['custo_espera_quadratica']):9.1f}"
    )
    print(
        f"    - Paradas Esquecidas ({int(resumo['qtd_nos_nao_visitados']):2d} x {config.PENALIDADE_NO_NAO_VISITADO:g})        : "
        f"-{float(resumo['custo_nao_visitados']):9.1f}"
    )
    print(
        f"    - Excesso Jaccard >{config.LIMIAR_DEADZONE_JACCARD*100:.0f}% ({float(resumo['sobreposicao_media'])*100:5.1f}%)          : "
        f"-{float(resumo['custo_similaridade_jaccard']):9.1f}"
    )
    print(
        f"    - Trava Anti-Clone Par >65%               : "
        f"-{float(resumo['custo_anti_clone']):9.1f}"
    )
    print(
        f"    - Fila Final ({int(resumo['demanda_restante']):4d} x {config.W_DEMANDA_RESTANTE:g}) + Ab.Int({int(resumo['abandonados_integracao']):3d}) : "
        f"-{float(resumo['custo_demanda_restante']) + float(resumo['custo_abandono_integracao']):9.1f}"
    )
    print(
        f"    - Retidos a Bordo ({int(resumo['retidos_a_bordo']):3d} x {config.PENALIDADE_RETIDOS_A_BORDO:g})               : "
        f"-{float(resumo['custo_retidos_a_bordo']):9.1f}"
    )
    print(
        f"    - Tempo Viagem a Bordo ({int(resumo['passageiros_passos_a_bordo']):5d} x {config.W_TEMPO_A_BORDO:g} · {float(resumo['tempo_medio_viagem_passos']):.2f}p/pax): "
        f"-{float(resumo['custo_tempo_viagem']):9.1f}"
    )
    print(
        f"    - Distância ({float(resumo['distancia_total']):6.1f} km x {config.W_DISTANCIA:g})             : "
        f"-{float(resumo['custo_distancia']):9.1f}"
    )
    print(
        f"    - Desequilíbrio Terminais                 : "
        f"-{float(resumo['custo_desequilibrio_terminais']):9.1f}"
    )
    print(f"    = Fitness Total                           : {float(resumo['melhor_fitness']):10.1f}")
    print(
        f"    Gerados: {int(resumo['total_gerado'])} | Baldeações: {int(resumo['integracoes_realizadas'])} | "
        f"Espera Máx: {float(resumo['max_espera']):.1f}p | Volta Máx: {float(resumo['volta_max_min']):.1f}m | "
        f"Circ: {int(resumo['qtd_linhas_circulares'])} | Esquecidas: {resumo['nos_nao_visitados']}"
    )


def imprimir_perfil_linhas(relatorio: Dict[str, object]) -> None:
    rf = relatorio["resumo_frota"]
    cp = rf["contagem_perfis"]
    ct = rf["contagem_tipos"]
    print("\n" + "=" * 128)
    print(
        f" MALHA FIXA DESCOBERTA (NEUROBUS v4.2 — {rf['num_onibus']} LINHAS | "
        f"{cp.get('Alimentadora / Micro-ciclo', 0)} Alimentadora · {cp.get('Troncal / Circular', 0)} Troncal | "
        f"{ct.get('Circular', 0)} Circular · {ct.get('Ida e Volta', 0)} Ida/Volta | "
        f"Volta Máx: {rf['volta_max_min']:.1f} min | Bordo: {rf['tempo_medio_viagem_passos']:.2f} p/pax)"
    )
    print("=" * 128)
    for ln in relatorio["linhas"]:
        seta = "↻" if ln["tipo_operacao"] == "Circular" else "↔"
        tag = "[CIRC]" if ln["eh_circular"] else "[I/V] "
        hubs_txt = (
            f" | Hubs:{','.join(ln['terminais_intermediarios_nomes'])}"
            if ln["terminais_intermediarios_nomes"]
            else ""
        )
        print(
            f"  {ln['id_linha']:<3s} {tag} | {ln['perfil_linha']:<26s} | "
            f"{ln['terminal_inicial']:<15s} {seta} {ln['terminal_final']:<15s} | "
            f"Ent:{ln['entregas_totais']:3d} (D:{ln['entregas_diretas']:3d} I:{ln['entregas_pos_integracao']:3d}) | "
            f"Bal:{ln['integracoes_realizadas']:3d} | Pico:{ln['pico_a_bordo']:2d}/80 | "
            f"{ln['qtd_paradas_intermediarias']:2d}p({ln['qtd_paradas_exclusivas']}ex) | "
            f"{ln['distancia_viagem_unica_km']:4.1f}km ({ln['tempo_volta_min']:4.1f}m/v) | {ln['porte_sugerido']}{hubs_txt}"
        )
        print(f"         Itinerário: {ln['itinerario_fixo_curto']}")
    print("-" * 128)
    print(
        f"  Cobertura: {rf['paradas_visitadas']}/{rf['total_paradas']} ({rf['cobertura_pct']:.1f}%) | "
        f"Diversidade: {rf['diversidade_rotas_pct']:.1f}% (Jacc={rf['sobreposicao_jaccard_pct']:.1f}%) | "
        f"Entregas: {rf['entregues_totais']}/{rf['total_gerado_od']} (Dir: {rf['entregues_diretos']} [{rf['pct_entregas_diretas']:.1f}%]) | "
        f"Espera Máx: {rf['max_espera_passos']:.1f}p | T.Bordo: {rf['tempo_medio_viagem_passos']:.2f}p/pax | Volta Máx: {rf['volta_max_min']:.1f}m"
    )
    print("=" * 128)


def executar_treinamento(
    num_onibus: int,
    geracoes: int,
    populacao: int,
    semente: Optional[int],
    caminho_modelo: Optional[str] = None,
) -> Dict[str, object]:
    """Executa treino evolutivo v4.2 (MLP 11->14->1 + Circulares/I/V), salva `.npz`, PNGs e TXT/JSON."""
    inicio = time.perf_counter()
    mapa = MapaJoaoPessoa()
    ag = AlgoritmoGenetico(
        mapa=mapa,
        num_onibus=num_onibus,
        tamanho_populacao=populacao,
        tamanho_elite=min(config.TAMANHO_ELITE, max(2, populacao // 12)),
        total_geracoes=geracoes,
        semente=semente,
    )

    print("=" * 128)
    print(
        f" NeuroBus João Pessoa v4.2 — Treinamento de Malha Fixa "
        f"(Frota={num_onibus}, Ger={geracoes}, Pop={populacao}, Seed={semente}, Passos={config.MAX_PASSOS}, Cap={config.CAPACIDADE_ONIBUS})"
    )
    print(
        f" Arquitetura: 1 MLP({config.NUM_SENSORES}->{config.NUM_OCULTOS}->1 = {config.TOTAL_PESOS_MLP}p) + DNA(3x{num_onibus}) | "
        f"Teto Ciclo<={config.MAX_TEMPO_VOLTA_MIN:.0f}m/{config.MAX_KM_VOLTA:.0f}km | W_Bordo={config.W_TEMPO_A_BORDO:g} | "
        f"Buffer={config.PASSOS_BUFFER_INTEGRACAO}p | Deadzone J<={config.LIMIAR_DEADZONE_JACCARD*100:.0f}% | Workers={ag.num_workers}"
    )
    print("=" * 128, flush=True)

    try:
        resumo_inicial = ag.avaliar_populacao()
        _imprimir_linha_geracao(resumo_inicial, geracoes, num_onibus)

        resumo_final = resumo_inicial
        passo_impressao = 1 if geracoes <= 30 else (10 if geracoes <= 150 else 20)
        for _ in range(geracoes):
            resumo_final = ag.evoluir_geracao()
            ger = int(resumo_final["geracao"])
            if ger % passo_impressao == 0 or ger == geracoes or ger == 1:
                _imprimir_linha_geracao(resumo_final, geracoes, num_onibus)
    finally:
        ag.fechar()

    duracao = time.perf_counter() - inicio
    melhor = ag.melhor_global if ag.melhor_global is not None else ag.populacao[0]
    _, metricas_melhor = avaliar_individuo(melhor, mapa, num_onibus=num_onibus)
    max_abs_w = float(abs(melhor.pesos).max())

    destino_modelo = (
        Path(caminho_modelo) if caminho_modelo else caminho_modelo_padrao(num_onibus)
    )
    melhor.salvar(
        destino_modelo,
        geracao=geracoes,
        historico_melhor=ag.historico_melhor_fitness,
        historico_media=ag.historico_media_fitness,
        historico_entregues=ag.historico_entregues_melhor,
        historico_entregues_diretos=ag.historico_entregues_diretos_melhor,
        historico_entregues_integrados=ag.historico_entregues_integrados_melhor,
        historico_integracoes=ag.historico_integracoes_melhor,
        historico_cobertura=ag.historico_cobertura_melhor,
        historico_diversidade=ag.historico_diversidade_melhor,
        historico_max_espera=ag.historico_max_espera_melhor,
        historico_circulares=ag.historico_circulares_melhor,
    )

    destino_grafico = caminho_grafico_padrao(num_onibus)
    salvar_grafico_aprendizado(
        historico_melhor=ag.historico_melhor_fitness,
        historico_media=ag.historico_media_fitness,
        historico_entregues=ag.historico_entregues_melhor,
        historico_entregues_diretos=ag.historico_entregues_diretos_melhor,
        historico_entregues_integrados=ag.historico_entregues_integrados_melhor,
        historico_integracoes=ag.historico_integracoes_melhor,
        historico_cobertura=ag.historico_cobertura_melhor,
        historico_diversidade=ag.historico_diversidade_melhor,
        num_onibus=num_onibus,
        destino=destino_grafico,
    )

    dest_json, dest_txt, relatorio = exportar_rotas_descobertas(
        mapa=mapa,
        individuo=melhor,
        metricas=metricas_melhor,
        geracao=geracoes,
    )

    print("\n" + "=" * 128)
    print(
        f" Resumo do Treinamento v4.2 ({duracao:.2f}s | máx |w| = {max_abs_w:.2f} | "
        f"Intervenções anti-estagnação: {ag.total_intervencoes_estagnacao})"
    )
    print("=" * 128)
    _imprimir_decomposicao("Geração 0 (População Inicial)", resumo_inicial)
    _imprimir_decomposicao(f"Geração {geracoes} (Melhor Evoluído)", resumo_final)
    imprimir_perfil_linhas(relatorio)
    print(f"\nModelo salvo em    : {destino_modelo}")
    print(f"Gráfico salvo em   : {destino_grafico}")
    print(f"Rotas JSON salvo em: {dest_json}")
    print(f"Rotas TXT salvo em : {dest_txt}", flush=True)
    return metricas_melhor


def salvar_grafico_comparativo_frota(
    resultados: List[Dict[str, object]],
    destino: Path,
) -> Path:
    """Gera gráfico comparativo multi-frota v4.2 (5 vs 7 vs 8 vs 10 linhas, 4 painéis)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    destino.parent.mkdir(parents=True, exist_ok=True)

    frotas_lbl = [f"{int(r['frota'])} linhas" for r in resultados]
    ent_dir = [int(r["entregues_diretos"]) for r in resultados]
    ent_int = [int(r["entregues_pos_integracao"]) for r in resultados]
    ent_tot = [int(r["entregues"]) for r in resultados]
    pct_dir = [float(r["pct_entregas_diretas"]) for r in resultados]
    retidos = [int(r["retidos_a_bordo"]) for r in resultados]
    coberturas = [float(r["cobertura_pct"]) for r in resultados]
    esquecidas = [int(r["qtd_nos_nao_visitados"]) for r in resultados]
    diversidades = [float(r["diversidade_rotas"]) * 100.0 for r in resultados]
    jaccards = [float(r["sobreposicao_media"]) * 100.0 for r in resultados]
    esperas_max = [float(r["max_espera"]) for r in resultados]
    tempos_bordo = [float(r["tempo_medio_viagem_passos"]) for r in resultados]
    voltas_max = [float(r["volta_max_min"]) for r in resultados]
    distancias = [float(r["distancia_total"]) for r in resultados]
    eficiencias = [float(r["eficiencia"]) for r in resultados]

    paleta = ["#2563eb", "#0891b2", "#059669", "#9333ea", "#f97316", "#dc2626"]
    cores = [paleta[i % len(paleta)] for i in range(len(resultados))]
    x = np.arange(len(resultados))
    frotas_titulo = " vs. ".join(str(int(r["frota"])) for r in resultados)

    fig, axes = plt.subplots(2, 2, figsize=(15.0, 9.0))
    fig.patch.set_facecolor("#ffffff")
    fig.suptitle(
        f"NeuroBus João Pessoa v4.2 — Comparativo {frotas_titulo} Linhas (Teto Ciclo ≤ {config.MAX_TEMPO_VOLTA_MIN:.0f} min · Tempo a Bordo · Buffer 2p)",
        fontsize=13.4,
        fontweight="bold",
        y=0.97,
        color="#0f172a",
    )

    # Painel 1: Entregas Diretas + Pós-Integração vs. Retidos a Bordo
    ax1 = axes[0, 0]
    w_bar = 0.44
    ax1.bar(
        x - w_bar * 0.28,
        ent_dir,
        width=w_bar * 0.56,
        color="#2563eb",
        edgecolor="#1e293b",
        label="Entregas Diretas",
    )
    ax1.bar(
        x - w_bar * 0.28,
        ent_int,
        bottom=ent_dir,
        width=w_bar * 0.56,
        color="#9333ea",
        edgecolor="#1e293b",
        label="Entregas Pós-Integração",
    )
    ax1.bar(
        x + w_bar * 0.32,
        retidos,
        width=w_bar * 0.44,
        color="#94a3b8",
        edgecolor="#1e293b",
        label="Retidos a Bordo (t=60)",
    )
    ax1.set_title("Entregas Concluídas (Diretas + Pós-Int.) vs. Retidos", fontsize=11.4, fontweight="bold", pad=10)
    ax1.set_xticks(x)
    ax1.set_xticklabels(frotas_lbl, fontsize=10.2, fontweight="bold")
    ax1.set_ylabel("Passageiros (int)", fontsize=10.4)
    topo_p1 = max(max(ent_tot), max(retidos), 1)
    ax1.set_ylim(0, topo_p1 * 1.50)
    ax1.grid(axis="y", linestyle=":", alpha=0.6)
    ax1.legend(loc="upper center", ncol=3, fontsize=7.9, frameon=True)
    for idx in range(len(resultados)):
        ax1.text(
            x[idx] - w_bar * 0.28,
            ent_tot[idx] + topo_p1 * 0.025,
            f"{ent_tot[idx]}\nD:{ent_dir[idx]} ({pct_dir[idx]:.0f}%)\nI:{ent_int[idx]}",
            ha="center",
            va="bottom",
            fontsize=7.8,
            fontweight="bold",
            color="#0f172a",
        )
        ax1.text(
            x[idx] + w_bar * 0.32,
            retidos[idx] + topo_p1 * 0.025,
            f"{retidos[idx]}",
            ha="center",
            va="bottom",
            fontsize=8.2,
            fontweight="bold",
            color="#475569",
        )

    # Painel 2: Cobertura (%) e Diversidade (1 - Jaccard, %)
    ax2 = axes[0, 1]
    div_deadzone = (1.0 - config.LIMIAR_DEADZONE_JACCARD) * 100.0
    b_cob = ax2.bar(
        x - 0.19, coberturas, width=0.35, color="#10b981", edgecolor="#064e3b", label="Cobertura (%)"
    )
    b_div = ax2.bar(
        x + 0.19, diversidades, width=0.35, color="#7c3aed", edgecolor="#3b0764", label="Diversidade (1-Jacc, %)"
    )
    ax2.axhline(100.0, color="#059669", linestyle=":", linewidth=1.2, alpha=0.7)
    ax2.axhline(
        div_deadzone,
        color="#7c3aed",
        linestyle="--",
        linewidth=1.1,
        alpha=0.65,
        label=f"Deadzone (Div≥{div_deadzone:.0f}%)",
    )
    ax2.set_title("Cobertura das 28 Paradas e Diversidade da Malha", fontsize=11.4, fontweight="bold", pad=10)
    ax2.set_xticks(x)
    ax2.set_xticklabels(frotas_lbl, fontsize=10.2, fontweight="bold")
    ax2.set_ylabel("Percentual (%)", fontsize=10.4)
    ax2.set_ylim(0, 138)
    ax2.grid(axis="y", linestyle=":", alpha=0.6)
    ax2.legend(loc="upper center", ncol=3, fontsize=7.9, frameon=True)
    for idx, bar in enumerate(b_cob):
        ax2.text(
            bar.get_x() + bar.get_width() / 2.0,
            coberturas[idx] + 2.2,
            f"{coberturas[idx]:.0f}%\n({esquecidas[idx]} esq.)",
            ha="center",
            va="bottom",
            fontsize=8.0,
            fontweight="bold",
            color="#065f46",
        )
    for idx, bar in enumerate(b_div):
        ax2.text(
            bar.get_x() + bar.get_width() / 2.0,
            diversidades[idx] + 2.2,
            f"{diversidades[idx]:.1f}%\n(J:{jaccards[idx]:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=8.0,
            fontweight="bold",
            color="#4c1d95",
        )

    # Painel 3: Maior Espera no Turno (SLA <= 18p) + Tempo Médio a Bordo e Volta Máx
    ax3 = axes[1, 0]
    barras3 = ax3.bar(
        x,
        esperas_max,
        color=cores,
        width=0.50,
        edgecolor="#1e293b",
        linewidth=1.0,
        zorder=2,
    )
    ax3.axhline(
        config.LIMITE_SLA_ESPERA,
        color="#dc2626",
        linestyle="--",
        linewidth=1.6,
        zorder=3,
        label=f"Limite SLA ({int(config.LIMITE_SLA_ESPERA)} passos)",
    )
    ax3.set_title("Maior Espera (SLA ≤ 18p), Tempo a Bordo e Volta Máx.", fontsize=11.4, fontweight="bold", pad=10)
    ax3.set_xticks(x)
    ax3.set_xticklabels(frotas_lbl, fontsize=10.2, fontweight="bold")
    ax3.set_ylabel("Passos sem atendimento (máx.)", fontsize=10.4)
    ax3.set_ylim(0, max(max(esperas_max), config.LIMITE_SLA_ESPERA + 5.5, 25.0) * 1.12)
    ax3.grid(axis="y", linestyle=":", alpha=0.6, zorder=1)
    ax3.legend(loc="upper right", fontsize=8.6, frameon=True, facecolor="#ffffff", framealpha=0.92)
    for idx, bar in enumerate(barras3):
        val = esperas_max[idx]
        cx = bar.get_x() + bar.get_width() / 2.0
        # Bloco interno limpo (Bordo + Volta Máx) sem cruzar a linha do SLA
        ax3.text(
            cx,
            val * 0.45,
            f"Bordo: {tempos_bordo[idx]:.1f}p\nVmáx: {voltas_max[idx]:.0f}m",
            ha="center",
            va="center",
            fontsize=7.9,
            fontweight="bold",
            color="#ffffff",
            zorder=5,
            bbox=dict(
                boxstyle="round,pad=0.26",
                facecolor="#0f172a",
                alpha=0.72,
                edgecolor="none",
            ),
        )
        # Rótulo principal de maior espera sem colidir com a linha vermelha do SLA
        if config.LIMITE_SLA_ESPERA - 1.8 < val <= config.LIMITE_SLA_ESPERA + 0.3:
            y_topo = max(val + 0.45, config.LIMITE_SLA_ESPERA + 0.55)
            bbox_topo = dict(
                boxstyle="round,pad=0.18",
                facecolor="#ffffff",
                edgecolor="#cbd5e1",
                alpha=0.95,
            )
        else:
            y_topo = val + 0.45
            bbox_topo = None
        ax3.text(
            cx,
            y_topo,
            f"{val:.1f} passos",
            ha="center",
            va="bottom",
            fontsize=8.4,
            fontweight="bold",
            color="#0f172a",
            zorder=6,
            bbox=bbox_topo,
        )

    # Painel 4: Distância Total (km) vs. Eficiência (Entregas / km)
    ax4 = axes[1, 1]
    barras4 = ax4.bar(
        x, distancias, color=cores, width=0.46, alpha=0.82, edgecolor="#1e293b", label="Distância Total (km)"
    )
    ax4.set_title("Distância Percorrida (km) e Eficiência (Entregas / km)", fontsize=11.4, fontweight="bold", pad=10)
    ax4.set_xticks(x)
    ax4.set_xticklabels(frotas_lbl, fontsize=10.2, fontweight="bold")
    ax4.set_ylabel("Distância Total (km)", fontsize=10.4, color="#334155")
    ax4.set_ylim(0, max(distancias) * 1.32)
    ax4.grid(axis="y", linestyle=":", alpha=0.6)
    for idx, bar in enumerate(barras4):
        ax4.text(
            bar.get_x() + bar.get_width() / 2.0,
            distancias[idx] * 0.28,
            f"{distancias[idx]:.0f} km",
            ha="center",
            va="center",
            fontsize=8.6,
            fontweight="bold",
            color="#ffffff",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#0f172a", alpha=0.60, edgecolor="none"),
        )
    ax4_t = ax4.twinx()
    ax4_t.plot(
        x,
        eficiencias,
        color="#059669",
        marker="o",
        markersize=8,
        linewidth=2.5,
        label="Eficiência (Entr./km)",
        zorder=5,
    )
    ax4_t.set_ylabel("Eficiência (entregas / km)", fontsize=10.4, color="#059669")
    ax4_t.set_ylim(0, max(eficiencias) * 1.48)
    for idx, ef in enumerate(eficiencias):
        ax4_t.text(
            x[idx],
            ef + max(eficiencias) * 0.08,
            f"{ef:.2f} p/km",
            ha="center",
            va="bottom",
            fontsize=8.6,
            fontweight="bold",
            color="#047857",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#ecfdf5", edgecolor="#10b981", alpha=0.95),
            zorder=6,
        )
    l1, r1 = ax4.get_legend_handles_labels()
    l2, r2 = ax4_t.get_legend_handles_labels()
    ax4.legend(l1 + l2, r1 + r2, loc="upper right", fontsize=8.4, frameon=True)

    fig.tight_layout(rect=[0, 0.02, 1, 0.93])
    fig.savefig(destino, dpi=180)
    plt.close(fig)
    return destino


def _imprimir_tabela_comparativa(resultados: List[Dict[str, object]]) -> None:
    print("\n" + "=" * 158)
    print(
        f" COMPARATIVO MULTI-ÔNIBUS — NEUROBUS JOÃO PESSOA v4.2 "
        f"(TETO CICLO <= {config.MAX_TEMPO_VOLTA_MIN:.0f} min · W_BORDO={config.W_TEMPO_A_BORDO:g} · BUFFER 2p)"
    )
    print("=" * 158)
    cabecalho = (
        f"{'Frota':<9} | {'Entr.Tot':>8} | {'Diretas':>13} | {'Pós-Int':>7} | "
        f"{'Retidos':>7} | {'Cobertura':>13} | {'Divers.':>7} | "
        f"{'Circ/IV':>7} | {'Esp.Máx':>7} | {'T.Bordo':>8} | {'VoltaMáx':>8} | {'Dist.km':>7} | {'Efic.':>9}"
    )
    print(cabecalho)
    print("-" * 158)
    for r in resultados:
        cob_str = f"{int(r['paradas_visitadas_qtd']):2d}/{int(r['total_paradas'])} ({float(r['cobertura_pct']):4.0f}%)"
        dir_str = f"{int(r['entregues_diretos']):4d} ({float(r['pct_entregas_diretas']):4.1f}%)"
        comp_str = f"{int(r['qtd_linhas_circulares'])}/{int(r['qtd_linhas_ida_volta'])}"
        print(
            f"{int(r['frota']):<2d} linh.  | {int(r['entregues']):>8d} | "
            f"{dir_str:>13} | {int(r['entregues_pos_integracao']):>7d} | "
            f"{int(r['retidos_a_bordo']):>7d} | {cob_str:>13} | "
            f"{float(r['diversidade_rotas']) * 100:>6.1f}% | "
            f"{comp_str:>7} | {float(r['max_espera']):>5.1f} p | "
            f"{float(r['tempo_medio_viagem_passos']):>6.2f} p | "
            f"{float(r['volta_max_min']):>6.1f} m | "
            f"{float(r['distancia_total']):>7.1f} | {float(r['eficiencia']):>6.2f}/km"
        )
    print("=" * 158)


def executar_comparativo_frota(
    frotas: Sequence[int],
    geracoes: int,
    populacao: int,
    semente: Optional[int],
    forcar_treino: bool = False,
) -> List[Dict[str, object]]:
    mapa = MapaJoaoPessoa()
    resultados: List[Dict[str, object]] = []

    for frota in frotas:
        caminho_modelo = caminho_modelo_padrao(frota)
        precisa_treinar = forcar_treino or not caminho_modelo.exists()
        if not precisa_treinar:
            try:
                ind_check, meta_check = Individuo.carregar(caminho_modelo, num_onibus=frota)
                if (
                    ind_check.rede.num_pesos != config.TOTAL_PESOS_MLP
                    or meta_check.get("versao", 0) != 42
                ):
                    print(
                        f"[Frota {frota}] Modelo antigo incompatível com v4.2. Retreinando..."
                    )
                    precisa_treinar = True
            except Exception:
                precisa_treinar = True

        if not precisa_treinar:
            print(f"[Frota {frota}] Carregando modelo v4.2 salvo em: {caminho_modelo}")
        else:
            print(f"\n[Frota {frota}] Treinando modelo v4.2 ({geracoes} gerações, pop={populacao}, seed={semente})...")
            executar_treinamento(
                num_onibus=frota,
                geracoes=geracoes,
                populacao=populacao,
                semente=semente,
            )

        individuo, metadados = Individuo.carregar(caminho_modelo, num_onibus=frota)
        fitness, metricas = avaliar_individuo(individuo, mapa, num_onibus=frota)
        dist = float(metricas["distancia_total"])
        entregues = int(metricas["entregues"])
        eficiencia = entregues / max(dist, 1e-6)

        resultados.append(
            {
                "frota": frota,
                "geracao": int(metadados.get("geracao", geracoes)),
                "entregues": entregues,
                "entregues_diretos": int(metricas["entregues_diretos"]),
                "entregues_pos_integracao": int(metricas["entregues_pos_integracao"]),
                "pct_entregas_diretas": float(metricas["pct_entregas_diretas"]),
                "integracoes_realizadas": int(metricas["integracoes_realizadas"]),
                "abandonados_integracao": int(metricas["abandonados_integracao"]),
                "retidos_a_bordo": int(metricas["retidos_a_bordo"]),
                "passageiros_passos_a_bordo": int(metricas["passageiros_passos_a_bordo"]),
                "tempo_medio_viagem_passos": float(metricas["tempo_medio_viagem_passos"]),
                "volta_max_min": float(metricas["volta_max_min"]),
                "cobertura_pct": float(metricas["cobertura_pct"]),
                "paradas_visitadas_qtd": int(metricas["paradas_visitadas_qtd"]),
                "total_paradas": int(metricas["total_paradas"]),
                "qtd_nos_nao_visitados": int(metricas["qtd_nos_nao_visitados"]),
                "total_paradas_exclusivas": int(metricas["total_paradas_exclusivas"]),
                "qtd_linhas_circulares": int(metricas["qtd_linhas_circulares"]),
                "qtd_linhas_ida_volta": int(metricas["qtd_linhas_ida_volta"]),
                "max_espera": float(metricas["max_espera"]),
                "sobreposicao_media": float(metricas["sobreposicao_media"]),
                "diversidade_rotas": float(metricas["diversidade_rotas"]),
                "distancia_total": dist,
                "eficiencia": eficiencia,
                "linhas_validas_fechadas": int(metricas["linhas_validas_fechadas"]),
                "max_abs_peso": float(abs(individuo.pesos).max()),
                "fitness": fitness,
            }
        )

    _imprimir_tabela_comparativa(resultados)
    destino_comp = config.RESULTADOS_DIR / "comparativo_frota.png"
    salvar_grafico_comparativo_frota(resultados, destino_comp)
    print(f"Gráfico comparativo salvo em: {destino_comp}")
    return resultados


def executar_modo_ver(
    num_onibus: int,
    fps: int,
    caminho_modelo: Optional[str] = None,
) -> None:
    destino_modelo = (
        Path(caminho_modelo) if caminho_modelo else caminho_modelo_padrao(num_onibus)
    )
    if not destino_modelo.exists():
        raise FileNotFoundError(
            f"Modelo '{destino_modelo}' não encontrado. "
            f"Execute primeiro: python -m src.treinamento --treinar --frota {num_onibus}"
        )

    mapa = MapaJoaoPessoa()
    individuo, metadados = Individuo.carregar(destino_modelo, num_onibus=num_onibus)

    from src.visualizacao import executar_visualizacao_modelo

    executar_visualizacao_modelo(
        mapa=mapa,
        individuo=individuo,
        fps=fps,
        geracao=int(metadados.get("geracao", 0)),
    )


def executar_modo_evolucao(
    num_onibus: int,
    geracoes: int,
    populacao: int,
    fps: int,
    intervalo: int,
    semente: Optional[int],
    ao_vivo: bool = False,
) -> None:
    mapa = MapaJoaoPessoa()
    caminho_marcos = config.RESULTADOS_DIR / f"marcos_evolucao_f{num_onibus}.npz"
    if not ao_vivo and caminho_marcos.exists():
        from src.visualizacao import executar_replay_evolucao

        print(
            f"[Replay Instantâneo] Carregando marcos da evolução salvos em: {caminho_marcos}"
        )
        executar_replay_evolucao(
            mapa=mapa,
            caminho_marcos=caminho_marcos,
            fps=fps,
        )
        return

    ag = AlgoritmoGenetico(
        mapa=mapa,
        num_onibus=num_onibus,
        tamanho_populacao=populacao,
        tamanho_elite=min(config.TAMANHO_ELITE, max(2, populacao // 12)),
        total_geracoes=geracoes,
        semente=semente,
    )

    from src.visualizacao import executar_visualizacao_evolucao

    try:
        executar_visualizacao_evolucao(
            mapa=mapa,
            ag=ag,
            total_geracoes=geracoes,
            fps=fps,
            intervalo_exibicao=max(1, intervalo),
        )
    finally:
        ag.fechar()


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="NeuroBus João Pessoa v4.2 — Física Operacional Realista (Teto Ciclo ≤ 115m + Tempo a Bordo)"
    )
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument(
        "--treinar",
        action="store_true",
        help="Treina em modo headless, salva .npz, gráfico 3 painéis e rotas_descobertas (.json/.txt).",
    )
    grupo.add_argument(
        "--ver",
        action="store_true",
        help="Carrega o modelo salvo (.npz) e exibe a malha fixa sobre o mapa real no Pygame.",
    )
    grupo.add_argument(
        "--evolucao",
        action="store_true",
        help="Mostra ao vivo no Pygame a melhor malha fixa a cada N gerações.",
    )
    grupo.add_argument(
        "--comparar-frota",
        action="store_true",
        help="Compara frotas v4.2 (padrão: 5, 7, 8 e 10 linhas) e salva comparativo_frota.png.",
    )

    parser.add_argument(
        "--frota",
        type=int,
        default=config.NUM_ONIBUS,
        help=f"Número de linhas/ônibus na frota (padrão: {config.NUM_ONIBUS}).",
    )
    parser.add_argument(
        "--frotas",
        type=int,
        nargs="+",
        default=[5, 7, 8, 10],
        help="Lista de frotas para --comparar-frota (padrão: 5 7 8 10).",
    )
    parser.add_argument(
        "--forcar-treino",
        action="store_true",
        help="Com --comparar-frota, retreina mesmo se os modelos v4.2 já existirem.",
    )
    parser.add_argument(
        "--geracoes",
        type=int,
        default=config.GERACOES_PADRAO,
        help=f"Quantidade de gerações do Algoritmo Genético (padrão: {config.GERACOES_PADRAO}).",
    )
    parser.add_argument(
        "--populacao",
        type=int,
        default=config.TAMANHO_POPULACAO,
        help=f"Tamanho da população do Algoritmo Genético (padrão: {config.TAMANHO_POPULACAO}).",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=config.FPS_PADRAO,
        help=f"Passos de simulação por segundo na visualização Pygame (padrão: {config.FPS_PADRAO}).",
    )
    parser.add_argument(
        "--intervalo",
        type=int,
        default=5,
        help="Intervalo de gerações exibidas no modo --evolucao (padrão: 5).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=config.SEMENTE_PADRAO,
        help=f"Semente aleatória para reprodutibilidade (padrão: {config.SEMENTE_PADRAO}).",
    )
    parser.add_argument(
        "--ao-vivo",
        action="store_true",
        help="Com --evolucao, força treino em tempo real no Pygame em vez do replay instantâneo de marcos.",
    )
    parser.add_argument(
        "--modelo",
        type=str,
        default=None,
        help="Caminho alternativo de arquivo .npz para salvar/carregar.",
    )
    return parser


def main() -> None:
    parser = criar_parser()
    args = parser.parse_args()

    if args.frota < 1:
        parser.error("--frota deve ser >= 1.")

    if args.treinar:
        executar_treinamento(
            num_onibus=args.frota,
            geracoes=args.geracoes,
            populacao=args.populacao,
            semente=args.seed,
            caminho_modelo=args.modelo,
        )
    elif args.ver:
        executar_modo_ver(
            num_onibus=args.frota,
            fps=args.fps,
            caminho_modelo=args.modelo,
        )
    elif args.evolucao:
        executar_modo_evolucao(
            num_onibus=args.frota,
            geracoes=args.geracoes,
            populacao=args.populacao,
            fps=args.fps,
            intervalo=args.intervalo,
            semente=args.seed,
            ao_vivo=args.ao_vivo,
        )
    elif args.comparar_frota:
        executar_comparativo_frota(
            frotas=args.frotas,
            geracoes=args.geracoes,
            populacao=args.populacao,
            semente=args.seed,
            forcar_treino=args.forcar_treino,
        )


if __name__ == "__main__":
    main()
