# -*- coding: utf-8 -*-
from typing import Any, Dict, List
import pandas as pd
from config import (PALAVRAS_BEBIDA, ETAPAS_FUNIL, normalizar_classe, _e_bebida)
from metrics import _soma_col
def gerar_insights(blocos: Dict[str, pd.DataFrame]) -> List[Dict[str, str]]:
    """
    Gera insights automáticos em linguagem executiva com recomendações de ação.
    Retorna uma lista de dicionários: {"tipo": ..., "titulo": ..., "texto": ..., "acao": ...}
    """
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


