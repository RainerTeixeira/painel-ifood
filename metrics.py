# -*- coding: utf-8 -*-
from typing import Any, Dict, Optional, Tuple
import pandas as pd
import streamlit as st
from config import (COLUNAS_BLOCO, COR_SUCESSO, COR_ALERTA, COR_PERIGO)

@st.cache_data(max_entries=50)
def _soma_col(df: Optional[pd.DataFrame], col: str) -> float:
    """Soma uma coluna numérica (tratando ausência/NaN como zero)."""
    if df is None or df.empty or col not in df.columns:
        return 0.0
    s = pd.to_numeric(df[col], errors="coerce").fillna(0)
    total = s.sum()
    if pd.isna(total):
        return 0.0
    return float(total)


def _variacao(valor_atual: float, valor_anterior: float) -> Optional[float]:
    """Retorna a variação percentual (em %) entre atual e anterior."""
    if not valor_anterior:
        return None
    return ((valor_atual - valor_anterior) / valor_anterior) * 100.0


@st.cache_data(max_entries=50)
def calcular_metricas(blocos: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """
    Calcula os KPIs executivos:
    - Faturamento Bruto Total (soma de 'Valor Total' no bloco de itens)
    - Pedidos Concluídos e variação % vs. período anterior
    - Taxa de Conversão Geral (Concluídos / Visitas)
    - Ticket Médio (Faturamento / Pedidos)
    - Dependência de Promoções (vendas com promoção / total de vendas)
    """
    df_f = blocos.get("funil")
    df_i = blocos.get("itens")

    faturamento = _soma_col(df_i, "Valor Total")
    concluidos = _soma_col(df_f, "Concluídos")
    concluidos_anterior = _soma_col(df_f, "Concluidos período anterior")
    visitas = _soma_col(df_f, "Visitas")
    pedidos = _soma_col(df_i, "Pedidos")

    taxa_conversao = (concluidos / visitas) if visitas > 0 else 0.0
    ticket_medio = (faturamento / pedidos) if pedidos > 0 else 0.0

    total_q = _soma_col(df_i, "Vendas total (quantidade)")
    promo_q = _soma_col(df_i, "Vendas total com promoção")
    dep_promo = (promo_q / total_q) if total_q > 0 else 0.0

    return {
        "faturamento": faturamento,
        "concluidos": concluidos,
        "concluidos_anterior": concluidos_anterior,
        "var_concluidos": _variacao(concluidos, concluidos_anterior),
        "taxa_conversao": taxa_conversao,
        "ticket_medio": ticket_medio,
        "dep_promo": dep_promo,
        "visitas": visitas,
        "pedidos": pedidos,
    }


@st.cache_data(max_entries=50)
def calcular_saude_negocio(metricas: Dict[str, Any], blocos: Dict[str, pd.DataFrame]) -> Tuple[float, str, str]:
    """
    Calcula um 'score de saúde do negócio' (0 a 100) com base nos KPIs e retorna
    a classificação e a cor associada.

    Regras do score (base 50):
    - taxa de conversão: pontuação proporcional (cada ponto de taxa soma 1 ponto);
    - dependência de promoções: cada ponto de % reduz a pontuação (máx. -40);
    - variação de concluidos vs. período anterior: máximo de ±15 pontos.
    """
    score = 50.0  # base

    taxa = metricas.get("taxa_conversao", 0)
    score += taxa * 100  # conversão alta é bom (até ~100 pontos se 100%)

    dep = metricas.get("dep_promo", 0)
    score -= dep * 40  # muita dependência de promoção penaliza

    var = metricas.get("var_concluidos")
    if var is not None:
        if var > 0:
            score += min(var / 10, 15)
        else:
            score += max(var / 10, -15)

    score = max(0, min(100, score))

    if score >= 75:
        return score, "Saudável", COR_SUCESSO
    elif score >= 50:
        return score, "Atenção", COR_ALERTA
    else:
        return score, "Crítico", COR_PERIGO


def _fmt_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}"


def _fmt_percentual(valor: float) -> str:
    return f"{valor * 100:.1f}%"


