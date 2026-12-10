# -*- coding: utf-8 -*-
"""Engenharia de cardápio: classificação de produtos (estrela, cavalo de batalha,
quebra-cabeça, abacaxi) com base em popularidade e margem de contribuição."""
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import streamlit as st
from metrics import metricas_produtos, _soma_col
from config import MENUS_ENGINEERING_LIMITES, COL_ITEM_PRODUTO, COL_ITEM_VALOR, COL_ITEM_QUANTIDADE

# ---------------------------------------------------------------------------
# Classificação
# ---------------------------------------------------------------------------
@st.cache_data(max_entries=20)
def classificar_cardapio(df_itens: Optional[pd.DataFrame],
                         custos_por_produto: Optional[Dict[str, float]] = None) -> pd.DataFrame:
    """
    Classifica cada produto em:
      - Estrela: alta popularidade e alta margem.
      - Cavalo de batalha: alta popularidade, baixa margem.
      - Quebra-cabeça: baixa popularidade, alta margem.
      - Abacaxi: baixa popularidade, baixa margem.

    A margem só é calculada quando custos_por_produto é fornecido (dados reais).
    Caso contrário, usa proxy de popularidade e indica 'margem não disponível'.
    """
    df = metricas_produtos(df_itens)
    if df.empty:
        return df

    custos = custos_por_produto or {}
    linhas: List[Dict[str, Any]] = []
    for _, r in df.iterrows():
        produto = r[COL_ITEM_PRODUTO]
        quantidade = float(r["quantidade"])
        faturamento = float(r["faturamento"])
        participacao = float(r["participacao_faturamento"])
        preco_medio = float(r["preco_medio"])

        custo = custos.get(produto)
        if custo is not None and preco_medio > 0:
            margem_unit = preco_medio - custo
            margem_pct = (margem_unit / preco_medio) * 100.0
            margem_disponivel = True
        else:
            margem_unit = None
            margem_pct = None
            margem_disponivel = False

        linhas.append({
            "produto": produto,
            "quantidade": quantidade,
            "faturamento": faturamento,
            "participacao": participacao,
            "preco_medio": preco_medio,
            "custo_unitario": custo,
            "margem_unitario": margem_unit,
            "margem_percentual": margem_pct,
            "margem_disponivel": margem_disponivel,
        })

    df_class = pd.DataFrame(linhas)

    # Limites por percentil (sobre os produtos com margem disponível).
    pop_limite = df_class["quantidade"].quantile(MENUS_ENGINEERING_LIMITES["popularidade_alta_percentil"]) if len(df_class) > 1 else 0
    margens_disponiveis = df_class[df_class["margem_disponivel"]]["margem_percentual"]
    marg_limite = margens_disponiveis.quantile(MENUS_ENGINEERING_LIMITES["margem_alta_percentil"]) if not margens_disponiveis.empty else 0

    def classificar(linha) -> str:
        alta_pop = linha["quantidade"] >= pop_limite
        if linha["margem_disponivel"]:
            alta_marg = linha["margem_percentual"] >= marg_limite
        else:
            alta_marg = False
        if alta_pop and alta_marg:
            return "Estrela"
        if alta_pop and not alta_marg:
            return "Cavalo de batalha"
        if not alta_pop and alta_marg:
            return "Quebra-cabeça"
        return "Abacaxi"

    df_class["classificacao"] = df_class.apply(classificar, axis=1)
    df_class = df_class.sort_values("faturamento", ascending=False).reset_index(drop=True)
    df_class.insert(0, "ranking", range(1, len(df_class) + 1))
    return df_class


def recomendacao_produto(linha: pd.Series) -> str:
    """Recomendação comercial por classificação."""
    cls = linha["classificacao"]
    margem_disponivel = bool(linha.get("margem_disponivel", False))
    if cls == "Estrela":
        return ("Mantenha destaque no cardápio, proteja o preço e use como âncora "
                "de combos. Não reduza a margem.")
    if cls == "Cavalo de batalha":
        if margem_disponivel:
            return ("Produto volume com margem baixa: avalie reajuste de preço ou "
                    "substitua ingredientes por alternativas de menor custo sem alterar a percepção.")
        return ("Produto de alto volume sem margem conhecida: registre o custo de "
                "produção antes de qualquer reajuste de preço.")
    if cls == "Quebra-cabeça":
        return ("Alta margem, baixa procura: invista em divulgação, fotos e "
                "posicionamento de destaque; teste combos com esse produto.")
    return ("Baixa popularidade e baixa margem: considere retirar do cardápio, "
            "reformular ou fundir em um combo mais rentável.")


def oportunidades_cardapio(df_class: pd.DataFrame) -> List[Dict[str, str]]:
    """Lista oportunidades de cardápio a partir da classificação."""
    ops: List[Dict[str, str]] = []
    if df_class is None or df_class.empty:
        return ops
    for _, r in df_class.iterrows():
        cls = r["classificacao"]
        produto = r["produto"]
        if cls == "Estrela":
            ops.append({
                "tipo": "destaque",
                "titulo": f"Destaque '{produto}' (Estrela)",
                "evidencia": f"{r['quantidade']:.0f} unidades vendidas, {r['participacao']:.1f}% do faturamento.",
                "acao": "Mantenha em posição de destaque no cardápio e use como âncora de combos.",
            })
        elif cls == "Quebra-cabeça":
            ops.append({
                "tipo": "divulgacao",
                "titulo": f"Divulgue '{produto}' (Quebra-cabeça)",
                "evidencia": f"Margem alta mas apenas {r['quantidade']:.0f} unidades vendidas ({r['participacao']:.1f}% do faturamento).",
                "acao": "Dê destaque visual, melhore fotos/descrição e inclua em combos sugeridos.",
            })
        elif cls == "Cavalo de batalha":
            ops.append({
                "tipo": "margem",
                "titulo": f"Proteja margem de '{produto}' (Cavalo de batalha)",
                "evidencia": f"{r['quantidade']:.0f} unidades vendidas ({r['participacao']:.1f}% do faturamento) com margem baixa.",
                "acao": "Avalie reajuste de preço ou redução de custo de ingredientes sem alterar a percepção de valor.",
            })
        else:
            ops.append({
                "tipo": "revisao",
                "titulo": f"Reavalie '{produto}' (Abacaxi)",
                "evidencia": f"Baixa popularidade ({r['quantidade']:.0f} unidades) e baixa margem.",
                "acao": "Considere retirar, reformular ou fundir em combo mais rentável.",
            })
    return ops
