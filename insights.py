# -*- coding: utf-8 -*-
"""Insights automáticos e sistema de oportunidades de vendas."""
from typing import Any, Dict, List
import pandas as pd
from config import PALAVRAS_BEBIDA, ETAPAS_FUNIL, normalizar_classe, _e_bebida
from metrics import _soma_col, metricas_produtos, metricas_categorias, fmt_moeda, fmt_numero

# ===========================================================================
# Insights existentes (preservados)
# ===========================================================================
def gerar_insights(blocos: Dict[str, pd.DataFrame]) -> List[Dict[str, str]]:
    insights: List[Dict[str, str]] = []
    df_f = blocos.get("funil")
    df_i = blocos.get("itens")
    df_c = blocos.get("complementos")

    # --- 1) Maior gargalo de perda de clientes no funil ---
    if df_f is not None and not df_f.empty:
        etapas = ETAPAS_FUNIL
        atuais = [_soma_col(df_f, c) for c in etapas]
        perdas = []
        for i in range(len(etapas) - 1):
            v_atual = atuais[i]
            v_proximo = atuais[i + 1]
            perda = ((v_atual - v_proximo) / v_atual) if v_atual > 0 else 0.0
            perdas.append((etapas[i], etapas[i + 1], perda))
        if perdas:
            idx = max(range(len(perdas)), key=lambda i: perdas[i][2])
            de, para, perda = perdas[idx]
            insights.append({
                "tipo": "gargalo",
                "titulo": "Maior gargalo de perda no funil",
                "texto": (
                    f"A etapa '{para}' (perdendo de '{de}') é o maior gargalo, com "
                    f"perda de {perda * 100:.1f}% dos clientes da etapa anterior."
                ),
                "acao": (
                    "Revisar o checkout/pagamento e o tempo de confirmação do pedido. "
                    "Teste oferecer frete grátis ou desconto de primeira compra na etapa de revisão."
                ),
            })

    # --- 2) Alertas de margem ---
    if df_i is not None and not df_i.empty and "Nome do item" in df_i.columns:
        df = df_i.copy()
        df["Produto"] = df["Nome do item"].fillna("Não informado").astype(str)
        for produto, g in df.groupby("Produto", dropna=False):
            total_q = _soma_col(g, "Vendas total (quantidade)")
            promo_q = _soma_col(g, "Vendas total com promoção")
            sem_promo = total_q - promo_q
            if total_q > 0 and sem_promo <= 0:
                insights.append({
                    "tipo": "margem",
                    "titulo": f"Produto dependente de desconto: {produto}",
                    "texto": (
                        f"O produto '{produto}' vende 100% das unidades com promoção "
                        "(não há venda sem desconto), comprometendo a margem."
                    ),
                    "acao": (
                        "Avaliar reajuste de preço ou criar combo com margem maior para reduzir a dependência de desconto."
                    ),
                })
            else:
                visita = _soma_col(g, "Visitas")
                pedidos = _soma_col(g, "Pedidos")
                conversao = (pedidos / visita) if visita > 0 else 0.0
                if sem_promo > 0 and conversao >= 0.5:
                    insights.append({
                        "tipo": "margem",
                        "titulo": f"Alta conversão sem desconto: {produto}",
                        "texto": (
                            f"O produto '{produto}' converte {conversao:.0%} sem depender de promoção — produto de margem saudável."
                        ),
                        "acao": "Considere aumentar ligeiramente o preço ou usar como âncora em combos de maior valor.",
                    })

    # --- 3) Oportunidades de cross-sell ---
    if df_i is not None and not df_i.empty and df_c is not None and not df_c.empty:
        nomes_itens = set()
        if "Nome do item" in df_i.columns:
            nomes_itens = set(df_i["Nome do item"].dropna().astype(str))
        opcoes = df_c[df_c["Classificação"] == "Opcional"] if "Classificação" in df_c.columns else df_c.iloc[0:0]
        for nome in opcoes["Nome do complemento"].dropna().unique():
            if str(nome) in nomes_itens:
                insights.append({
                    "tipo": "cross_sell",
                    "titulo": "Oportunidade de cross-sell (complemento = item)",
                    "texto": (
                        f"O complemento opcional '{nome}' também aparece como item vendido. "
                        "Há espaço para venda cruzada em combo."
                    ),
                    "acao": (
                        "Crie um combo 'item + complemento opcional' com preço promocional para aumentar o ticket médio."
                    ),
                })
        if "Nome do item" in df_i.columns:
            bebidas = df_i[df_i["Nome do item"].fillna("").astype(str).map(_e_bebida)]
            for _, r in bebidas.iterrows():
                insights.append({
                    "tipo": "cross_sell",
                    "titulo": "Oportunidade de venda cruzada de bebidas",
                    "texto": (
                        f"O item '{r['Nome do item']}' é uma bebida. "
                        "Bebidas têm alta margem e são ideais para cross-sell com pratos principais."
                    ),
                    "acao": "Sugira bebida automaticamente no carrinho quando houver prato principal (upsell de bebida).",
                })

    return insights


# ===========================================================================
# SISTEMA DE OPORTUNIDADES DE VENDAS (novo)
# ===========================================================================
def identificar_oportunidades(dados: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Identifica oportunidades automáticas de vendas.

    dados: 'pedidos' (cruzado), 'itens', 'blocos', 'comparacao'.
    Retorna lista de dicionários com tipo, titulo, evidencia, acao.
    """
    ops: List[Dict[str, str]] = []
    df_cruzado = dados.get("pedidos")
    df_itens = dados.get("itens")
    blocos = dados.get("blocos") or {}
    comparacao = dados.get("comparacao")

    # Oportunidade 1: horários de baixa demanda.
    if df_cruzado is not None and not df_cruzado.empty and "_hora" in df_cruzado.columns:
        col_id = next((c for c in df_cruzado.columns if normalizar_col(c) == "idcompletodopedido"), None)
        col_valor = next((c for c in df_cruzado.columns if normalizar_col(c) == "totalpagopeloclienter"), None)
        por_hora = df_cruzado.groupby("_hora").agg(pedidos=(col_id, "nunique") if col_id else ("_hora", "size"))
        if col_valor:
            por_hora["faturamento"] = df_cruzado.groupby("_hora")[col_valor].sum()
        else:
            por_hora["faturamento"] = 0.0
        media_pedidos = por_hora["pedidos"].mean()
        baixas = por_hora[por_hora["pedidos"] < media_pedidos * 0.5]
        if not baixas.empty:
            horas = ", ".join(f"{int(h)}h" for h in baixas.index.tolist())
            ops.append({
                "tipo": "horario_baixa",
                "titulo": "Horários com baixa demanda",
                "evidencia": f"Horário(s) {horas} com menos de 50% da média de pedidos por hora.",
                "acao": "Crie promoções relâmpago ou combos exclusivos nesses horários para estimular pedidos.",
            })

    # Oportunidade 2: produtos com bom desempenho merecem destaque.
    if df_itens is not None and not df_itens.empty:
        df_prod = metricas_produtos(df_itens)
        if not df_prod.empty:
            campeao = df_prod.iloc[0]
            ops.append({
                "tipo": "destaque_produto",
                "titulo": f"Destaque o campeão '{campeao['produto']}'",
                "evidencia": f"{fmt_numero(campeao['quantidade'])} unidades, {fmt_moeda(campeao['faturamento'])} ({campeao['participacao_faturamento']:.1f}% do faturamento).",
                "acao": "Mantenha-o visível no topo do cardápio, com boas fotos e descrição completa.",
            })

    # Oportunidade 3: categorias com potencial de crescimento.
    if df_itens is not None and not df_itens.empty:
        df_cat = metricas_categorias(df_itens)
        if not df_cat.empty and len(df_cat) > 1:
            menor = df_cat.iloc[-1]
            ops.append({
                "tipo": "categoria_crescimento",
                "titulo": f"Categoria com potencial: {menor['Categoria']}",
                "evidencia": f"{fmt_moeda(menor['faturamento'])} ({menor['participacao']:.1f}% do faturamento), {menor['produtos']} produto(s).",
                "acao": "Avalie se a baixa participação é por falta de divulgação ou por pouca variedade; considere adicionar itens à categoria.",
            })

    # Oportunidade 4: queda inesperada de vendas.
    if comparacao:
        vf = comparacao.get("variacao_faturamento_pct")
        if vf is not None and vf <= -10:
            ops.append({
                "tipo": "queda_vendas",
                "titulo": "Queda inesperada de vendas",
                "evidencia": f"Faturamento {abs(vf):.1f}% inferior ao período anterior.",
                "acao": "Verifique disponibilidade dos produtos, atrasos de entrega e concorrência nos horários de pico.",
            })

    # Oportunidade 5: aumento do ticket médio via complementos.
    df_c = blocos.get("complementos")
    if df_c is not None and not df_c.empty:
        opcionais = df_c[df_c["Classificação"] == "Opcional"] if "Classificação" in df_c.columns else df_c.iloc[0:0]
        if not opcionais.empty:
            top_opc = opcionais.sort_values("Pedidos", ascending=False).iloc[0]
            ops.append({
                "tipo": "ticket_medio",
                "titulo": "Venda adicional com complementos opcionais",
                "evidencia": f"'{top_opc['Nome do complemento']}' tem {fmt_numero(top_opc['Pedidos'])} pedidos como opcional.",
                "acao": "Sugira esse complemento automaticamente no carrinho dos pratos principais.",
            })

    # Oportunidade 6: produtos que podem formar combo.
    if df_itens is not None and not df_itens.empty:
        df_prod = metricas_produtos(df_itens)
        if not df_prod.empty and len(df_prod) >= 2:
            p1 = df_prod.iloc[0]
            p2 = df_prod.iloc[1]
            nome_col = "produto"
            ops.append({
                "tipo": "combo",
                "titulo": f"Combo sugerido: {p1[nome_col]} + {p2[nome_col]}",
                "evidencia": f"Os 2 produtos mais vendidos: {fmt_moeda(p1['faturamento'])} e {fmt_moeda(p2['faturamento'])}.",
                "acao": "Crie um combo com preço ligeiramente inferior à soma individual, incentivando a compra conjunta sem reduzir margem excessivamente.",
            })

    return ops
