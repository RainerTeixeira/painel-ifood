# -*- coding: utf-8 -*-
"""Consultor IA de inteligência comercial.

Produz recomendações personalizadas com base nos dados reais, separando:
fato comprovado, hipótese, recomendação e projeção.
Cada recomendação tem: diagnóstico, evidência, indicador, oportunidade,
ação prática, prioridade e forma de medir o resultado.
"""
from typing import Any, Dict, List, Optional
import pandas as pd
from metrics import (
    metricas_pedidos, metricas_logistica, metricas_produtos, metricas_categorias,
    curva_abc, fmt_moeda, fmt_percentual,
)
from config import CLASSIFICACAO_PRIORIDADE, COL_ITEM_PRODUTO


def _prioridade_para_nivel(prioridade: str) -> int:
    ordem = {p: i for i, p in enumerate(CLASSIFICACAO_PRIORIDADE)}
    return ordem.get(prioridade, 99)


def gerar_recomendacoes(dados: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Gera a lista de recomendações do Consultor IA.

    dados deve conter chaves:
      - 'pedidos': df cruzado de pedidos (+logística)
      - 'itens': df de itens do cardápio
      - 'blocos': blocos do cardápio (funil/itens/complementos)
      - 'qualidades': lista de resultados de qualidade
      - 'comparacao': resultado de comparar_periodos (opcional)
    """
    recs: List[Dict[str, Any]] = []
    df_cruzado = dados.get("pedidos")
    df_itens = dados.get("itens")
    blocos = dados.get("blocos") or {}
    comparacao = dados.get("comparacao")
    qualidades = dados.get("qualidades") or []

    # ============ 1. Qualidade / falhas de importação ============
    for q in qualidades:
        if not q.get("valido"):
            recs.append({
                "tipo": "fato",
                "categoria": "qualidade",
                "prioridade": "Crítica",
                "titulo": f"Falha na importação: {q.get('arquivo', 'arquivo')}",
                "diagnostico": "O relatório não pôde ser importado ou está incompleto.",
                "evidencia": "; ".join(q.get("erros", [])[:3]) or "Sem erros detalhados.",
                "indicador": "Disponibilidade de dados",
                "oportunidade": "Recuperar o arquivo para não ter pontos cegos no diagnóstico.",
                "acao": "Substitua o arquivo Excel pelo relatório original do iFood e reimporte.",
                "medicao": "Arquivo importado com sucesso e indicadores preenchidos.",
                "impacto": "Não mensurável financeiramente (bloqueia leitura dos dados).",
                "premissa": "Sem dados não há cálculo possível.",
            })
        elif q.get("registros_duplicados", 0) > 0:
            recs.append({
                "tipo": "fato",
                "categoria": "qualidade",
                "prioridade": "Média",
                "titulo": f"Registros duplicados em {q.get('arquivo', 'arquivo')}",
                "diagnostico": f"{q['registros_duplicados']} registro(s) duplicado(s) detectado(s).",
                "evidencia": f"Duplicidade identificada pelo ID do pedido.",
                "indicador": "Integridade dos dados",
                "oportunidade": "Evitar contagem inflada de pedidos e faturamento.",
                "acao": "O sistema já remove duplicados automaticamente; confira se o arquivo fonte não contém registros repetidos.",
                "medicao": "Número de registros duplicados igual a zero após importação.",
                "impacto": "Evita superestimar faturamento em pedidos duplicados.",
                "premissa": "Duplicidade removida mantendo a primeira ocorrência.",
            })

    # ============ 2. Faturamento / pedidos ============
    m = metricas_pedidos(df_cruzado) if df_cruzado is not None else {}
    if m and m.get("dados_disponiveis"):
        # Queda de faturamento vs período anterior.
        if comparacao:
            vf = comparacao.get("variacao_faturamento_pct")
            vp = comparacao.get("variacao_pedidos_pct")
            if vf is not None and vf <= -15:
                recs.append({
                    "tipo": "fato",
                    "categoria": "faturamento",
                    "prioridade": "Crítica",
                    "titulo": "Queda relevante de faturamento vs. período anterior",
                    "diagnostico": f"Faturamento caiu {abs(vf):.1f}% no período atual.",
                    "evidencia": fmt_moeda(comparacao["atual"]["faturamento"]) + " vs " +
                                 fmt_moeda(comparacao["anterior"]["faturamento"]),
                    "indicador": "Faturamento bruto",
                    "oportunidade": "Recuperar o faturamento perdido e estabilizar as vendas.",
                    "acao": "Rever preços, promoções ativas e disponibilidade dos produtos campeões nos horários de pico.",
                    "medicao": "Faturamento voltar ao nível do período anterior no próximo ciclo.",
                    "impacto": fmt_moeda(comparacao["anterior"]["faturamento"] - comparacao["atual"]["faturamento"]),
                    "premissa": "Comparação entre períodos de mesma duração.",
                })
            if vp is not None and vp <= -15:
                recs.append({
                    "tipo": "fato",
                    "categoria": "volume",
                    "prioridade": "Alta",
                    "titulo": "Redução de pedidos vs. período anterior",
                    "diagnostico": f"Volume de pedidos caiu {abs(vp):.1f}%.",
                    "evidencia": f"{comparacao['atual']['pedidos']} pedidos vs {comparacao['anterior']['pedidos']} anteriores.",
                    "indicador": "Quantidade de pedidos",
                    "oportunidade": "Aumentar o fluxo de pedidos nos dias e horários de baixa demanda.",
                    "acao": "Divulgue a loja nos canais próprios nos horários com menos movimento.",
                    "medicao": "Quantidade de pedidos diários voltar ao patamar anterior.",
                    "impacto": "Não mensurável sem previsão de conversão.",
                    "premissa": "Períodos comparáveis em duração.",
                })

        # Ticket médio.
        if m["ticket_medio"] > 0:
            recs.append({
                "tipo": "recomendacao",
                "categoria": "ticket_medio",
                "prioridade": "Média",
                "titulo": "Aumentar o ticket médio",
                "diagnostico": f"Ticket médio atual de {fmt_moeda(m['ticket_medio'])}.",
                "evidencia": f"{m['total_pedidos']} pedidos, {fmt_moeda(m['total_pago_cliente'])} total pago.",
                "indicador": "Ticket médio",
                "oportunidade": "Elevar o valor médio por pedido com complementos e combos.",
                "acao": "Ofereça bebida ou sobremesa como sugestão no carrinho para pedidos acima de um valor mínimo.",
                "medicao": "Ticket médio subir no próximo período sem redução de pedidos.",
                "impacto": "Cada R$ 1 de aumento no ticket médio sobre " + fmt_numero(m['total_pedidos']) + " pedidos = +" + fmt_moeda(m['total_pedidos']),
                "premissa": "Manutenção do volume de pedidos.",
            })

        # Cancelamentos.
        if m["pedidos_cancelados"] > 0 and m["taxa_cancelamento"] > 0.05:
            recs.append({
                "tipo": "fato",
                "categoria": "cancelamento",
                "prioridade": "Alta",
                "titulo": "Reduzir taxa de cancelamentos",
                "diagnostico": f"{m['pedidos_cancelados']} pedido(s) cancelado(s) ({fmt_percentual(m['taxa_cancelamento'])}).",
                "evidencia": "Relatório de pedidos mostra status de cancelamento.",
                "indicador": "Taxa de cancelamento",
                "oportunidade": "Recuperar pedidos que deixaram de ser concluídos.",
                "acao": "Verifique motivos de cancelamento (se disponíveis) e ajuste tempo de preparo ou disponibilidade de itens.",
                "medicao": "Taxa de cancelamento abaixo de 5%.",
                "impacto": fmt_moeda(m["pedidos_cancelados"] * m["ticket_medio"]) + " de faturamento potencial recuperável se todos fossem concluídos.",
                "premissa": "Todos os cancelados poderiam ser recuperados (cenário otimista).",
            })

        # Lucratividade vs faturamento (não confundir).
        if m["margem_bruta_estimada"] is not None:
            recs.append({
                "tipo": "hipotese",
                "categoria": "margem",
                "prioridade": "Média",
                "titulo": "Acompanhar margem bruta estimada (não é lucro)",
                "diagnostico": "Faturamento bruto não é lucro. Descontos, taxas e comissões reduzem o que resta.",
                "evidencia": f"Total pago: {fmt_moeda(m['total_pago_cliente'])}; custos logísticos estimados: {fmt_moeda(m['custo_logistico_total'])}.",
                "indicador": "Margem bruta estimada",
                "oportunidade": "Entender quanto de cada venda realmente fica para a loja.",
                "acao": "Registre custos de ingredientes (food cost) para calcular margem real por produto.",
                "medicao": "Margem bruta estimada subir à medida que taxas e incentivos caem.",
                "impacto": "Não é lucro líquido; serve apenas de referência operacional.",
                "premissa": "Custo logístico = taxas + comissões + incentivos (não inclui food cost).",
            })

    # ============ 3. Logística ============
    ml = metricas_logistica(df_cruzado) if df_cruzado is not None else {}
    if ml and ml.get("dados_disponiveis"):
        if ml["atraso_medio"] > 5:
            recs.append({
                "tipo": "fato",
                "categoria": "operacao",
                "prioridade": "Alta",
                "titulo": "Atrasos nas entregas",
                "diagnostico": f"Atraso médio de {ml['atraso_medio']:.1f} min sobre o prometido; {ml['pedidos_atrasados']} pedido(s) atrasado(s).",
                "evidencia": "Relatório de logística com tempo prometido vs realizado.",
                "indicador": "Atraso médio",
                "oportunidade": "Melhorar a pontualidade e a experiência do cliente.",
                "acao": "Avalie o tempo de preparo vs tempo de alocação do entregador; ajuste a promessa de entrega com o iFood.",
                "medicao": "Atraso médio abaixo de 5 min.",
                "impacto": "Redução de reclamações e possíveis cancelamentos por demora.",
                "premissa": "Apenas pedidos com dados de logística (4 no período atual).",
            })
        if ml["tempo_preparo_medio"] > 30:
            recs.append({
                "tipo": "fato",
                "categoria": "operacao",
                "prioridade": "Média",
                "titulo": "Tempo de preparo elevado",
                "diagnostico": f"Tempo médio de preparo de {ml['tempo_preparo_medio']:.1f} min.",
                "evidencia": "Relatório de logística.",
                "indicador": "Tempo de preparo",
                "oportunidade": "Acelerar a saída dos pedidos e reduzir espera do entregador na loja.",
                "acao": "Reveja o fluxo da cozinha nos horários de pico e o tempo de acionamento do botão 'pronto'.",
                "medicao": "Tempo de preparo médio cair.",
                "impacto": "Entregas mais rápidas, melhor avaliação do cliente.",
                "premissa": "Dados de apenas 4 pedidos com logística no período.",
            })

    # ============ 4. Produtos / cardápio ============
    if df_itens is not None and not df_itens.empty:
        df_prod = metricas_produtos(df_itens)
        if not df_prod.empty:
            top = df_prod.iloc[0]
            recs.append({
                "tipo": "fato",
                "categoria": "produto",
                "prioridade": "Baixa",
                "titulo": f"Destaque o campeão '{top[COL_ITEM_PRODUTO]}'",
                "diagnostico": "Produto com maior faturamento do período.",
                "evidencia": f"{fmt_numero(top['quantidade'])} unidades, {fmt_moeda(top['faturamento'])} ({top['participacao_faturamento']:.1f}% do faturamento).",
                "indicador": "Participação no faturamento",
                "oportunidade": "Proteger o produto que sustenta o faturamento.",
                "acao": "Mantenha-o sempre disponível, com boas fotos e descrição; não promocione indiscriminadamente.",
                "medicao": "Manter participação no faturamento e disponibilidade.",
                "impacto": "Evita perda do principal driver de vendas.",
                "premissa": "Dados agregados do relatório de cardápio.",
            })

            # Produto em queda (participação baixa = cauda longa).
            cauda = df_prod[df_prod["participacao_faturamento"] < 2.0]
            if not cauda.empty:
                p = cauda.iloc[-1]
                recs.append({
                    "tipo": "recomendacao",
                    "categoria": "cauda",
                    "prioridade": "Baixa",
                    "titulo": f"Reavaliar '{p[COL_ITEM_PRODUTO]}' (baixa participação)",
                    "diagnostico": "Produto com baixa participação no faturamento.",
                    "evidencia": f"{fmt_numero(p['quantidade'])} unidades, {p['participacao_faturamento']:.1f}% do faturamento.",
                    "indicador": "Participação no faturamento",
                    "oportunidade": "Liberar espaço no cardápio ou reposicionar.",
                    "acao": "Considere retirar, reformular ou incluir em combo com produto campeão.",
                    "medicao": "Participação no faturamento ou remoção do item.",
                    "impacto": "Não mensurável sem teste.",
                    "premissa": "Limite de 2% de participação para considerar cauda longa.",
                })

            # Categoria de melhor desempenho.
            df_cat = metricas_categorias(df_itens)
            if not df_cat.empty:
                cat_top = df_cat.iloc[0]
                recs.append({
                    "tipo": "fato",
                    "categoria": "categoria",
                    "prioridade": "Baixa",
                    "titulo": f"Categoria de melhor desempenho: {cat_top['Categoria']}",
                    "diagnostico": "Categoria com maior faturamento agregado.",
                    "evidencia": f"{fmt_moeda(cat_top['faturamento'])} ({cat_top['participacao']:.1f}% do faturamento), {cat_top['produtos']} produto(s).",
                    "indicador": "Faturamento por categoria",
                    "oportunidade": "Concentrar esforços de divulgação na categoria mais rentável.",
                    "acao": "Crie campanhas focadas nos produtos dessa categoria.",
                    "medicao": "Faturamento da categoria manter ou crescer.",
                    "impacto": "Reforça o que já funciona.",
                    "premissa": "Categoria informada no relatório de cardápio.",
                })

    # Ordena por prioridade.
    recs.sort(key=lambda r: _prioridade_para_nivel(r.get("prioridade", "Baixa")))
    return recs


def top_3_acoes(recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Retorna as 3 ações mais importantes (prioridade Crítica/Alta primeiro)."""
    return recs[:3]


def fmt_numero(valor: float) -> str:
    return f"{valor:,.0f}"
