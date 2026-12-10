# -*- coding: utf-8 -*-
"""Indicadores de negócio a partir dos dados processados pelo ETL."""
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import streamlit as st
from config import (
    COR_SUCESSO, COR_ALERTA, COR_PERIGO,
    COL_PEDIDO_ID, COL_PEDIDO_DATA, COL_PEDIDO_STATUS, COL_PEDIDO_VALOR_ITENS,
    COL_PEDIDO_TOTAL_PAGO, COL_PEDIDO_VALOR_LIQUIDO, COL_PEDIDO_TAXA_ENTREGA,
    COL_PEDIDO_INCENTIVO_IFOOD, COL_PEDIDO_INCENTIVO_LOJA, COL_PEDIDO_INCENTIVO_REDE,
    COL_PEDIDO_TAXA_SERVICO, COL_PEDIDO_TAXAS_COMISSOES, COL_PEDIDO_FORMA_PAGTO,
    COL_PEDIDO_TIPO_ENTREGA,
    COL_LOG_PREPARO, COL_LOG_ENTREGA_REAL, COL_LOG_ENTREGA_PROMETIDO, COL_LOG_ATRASO,
    COL_LOG_DISTANCIA, COL_LOG_TAXA_ENTREGA, COL_LOG_STATUS, COL_LOG_MOTIVO_CANCELAMENTO,
    COL_ITEM_PRODUTO, COL_ITEM_CATEGORIA, COL_ITEM_PEDIDOS, COL_ITEM_QUANTIDADE,
    COL_ITEM_VALOR, COL_ITEM_PROMO_QTD, COL_ITEM_VISITAS,
    COL_COMPLEMENTO_NOME, COL_COMPLEMENTO_CLASSE, COL_COMPLEMENTO_PEDIDOS,
    COL_COMPLEMENTO_VALOR,
)

# ---------------------------------------------------------------------------
# Utilitários de soma (preservados)
# ---------------------------------------------------------------------------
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


@st.cache_data(max_entries=50)
def _col_existe(df: Optional[pd.DataFrame], col: str) -> bool:
    return df is not None and not df.empty and col in df.columns


def _variacao(valor_atual: float, valor_anterior: float) -> Optional[float]:
    if not valor_anterior:
        return None
    return ((valor_atual - valor_anterior) / valor_anterior) * 100.0


def _variacao_abs(valor_atual: float, valor_anterior: float) -> Optional[float]:
    if not valor_anterior:
        return None
    return valor_atual - valor_anterior


# ---------------------------------------------------------------------------
# Métricas principais (preservadas + expandidas)
# ---------------------------------------------------------------------------
@st.cache_data(max_entries=50)
def calcular_metricas(blocos: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """KPIs executivos do bloco de cardápio (mantido para compatibilidade)."""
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
    score = 50.0
    taxa = metricas.get("taxa_conversao", 0)
    score += taxa * 100
    dep = metricas.get("dep_promo", 0)
    score -= dep * 40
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
    return score, "Crítico", COR_PERIGO


# ===========================================================================
# NOVOS INDICADORES A PARTIR DOS RELATÓRIOS DE PEDIDOS / LOGÍSTICA
# ===========================================================================

@st.cache_data(max_entries=50)
def metricas_pedidos(df_cruzado: Optional[pd.DataFrame]) -> Dict[str, Any]:
    """Indicadores financeiros e de pedidos a partir do relatório de Pedidos."""
    m: Dict[str, Any] = {
        "total_pedidos": 0,
        "pedidos_concluidos": 0,
        "pedidos_cancelados": 0,
        "taxa_cancelamento": 0.0,
        "faturamento_bruto_itens": 0.0,
        "total_pago_cliente": 0.0,
        "valor_liquido": 0.0,
        "ticket_medio": 0.0,
        "ticket_medio_concluido": 0.0,
        "taxa_entrega_media": 0.0,
        "incentivo_ifood": 0.0,
        "incentivo_loja": 0.0,
        "incentivo_rede": 0.0,
        "taxa_servico": 0.0,
        "taxas_comissoes": 0.0,
        "custo_logistico_total": 0.0,
        "margem_bruta_estimada": 0.0,
        "periodo_inicio": None,
        "periodo_fim": None,
        "dados_disponiveis": False,
    }
    if df_cruzado is None or df_cruzado.empty:
        return m

    df = df_cruzado
    m["dados_disponiveis"] = True
    m["total_pedidos"] = int(df[COL_PEDIDO_ID].nunique()) if COL_PEDIDO_ID in df.columns else len(df)

    if COL_PEDIDO_DATA in df.columns:
        datas = pd.to_datetime(df[COL_PEDIDO_DATA], errors="coerce").dropna()
        if not datas.empty:
            m["periodo_inicio"] = datas.min()
            m["periodo_fim"] = datas.max()

    if COL_PEDIDO_STATUS in df.columns:
        status = df[COL_PEDIDO_STATUS].astype(str).str.strip().str.lower()
        m["pedidos_concluidos"] = int((status == "concluido").sum())
        m["pedidos_cancelados"] = int((status == "cancelado").sum())
        m["taxa_cancelamento"] = (m["pedidos_cancelados"] / m["total_pedidos"]) if m["total_pedidos"] else 0.0

    if COL_PEDIDO_VALOR_ITENS in df.columns:
        m["faturamento_bruto_itens"] = float(pd.to_numeric(df[COL_PEDIDO_VALOR_ITENS], errors="coerce").fillna(0).sum())
    if COL_PEDIDO_TOTAL_PAGO in df.columns:
        m["total_pago_cliente"] = float(pd.to_numeric(df[COL_PEDIDO_TOTAL_PAGO], errors="coerce").fillna(0).sum())
    if COL_PEDIDO_VALOR_LIQUIDO in df.columns:
        m["valor_liquido"] = float(pd.to_numeric(df[COL_PEDIDO_VALOR_LIQUIDO], errors="coerce").fillna(0).sum())
    if COL_PEDIDO_TAXA_ENTREGA in df.columns:
        m["taxa_entrega_media"] = float(pd.to_numeric(df[COL_PEDIDO_TAXA_ENTREGA], errors="coerce").fillna(0).sum())

    for col, chave in [
        (COL_PEDIDO_INCENTIVO_IFOOD, "incentivo_ifood"),
        (COL_PEDIDO_INCENTIVO_LOJA, "incentivo_loja"),
        (COL_PEDIDO_INCENTIVO_REDE, "incentivo_rede"),
        (COL_PEDIDO_TAXA_SERVICO, "taxa_servico"),
        (COL_PEDIDO_TAXAS_COMISSOES, "taxas_comissoes"),
    ]:
        if col in df.columns:
            m[chave] = float(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())

    # Custo logístico = taxas e comissões + incentivos (o que o restaurante "paga").
    m["custo_logistico_total"] = m["taxas_comissoes"] + m["taxa_servico"] + m["incentivo_loja"] + m["incentivo_rede"]
    # Margem bruta estimada = total pago - custo logístico (não é lucro líquido).
    m["margem_bruta_estimada"] = m["total_pago_cliente"] - m["custo_logistico_total"]

    n_concluidos = m["pedidos_concluidos"] if m["pedidos_concluidos"] > 0 else m["total_pedidos"]
    m["ticket_medio"] = (m["total_pago_cliente"] / m["total_pedidos"]) if m["total_pedidos"] else 0.0
    m["ticket_medio_concluido"] = (m["total_pago_cliente"] / n_concluidos) if n_concluidos else 0.0

    return m


@st.cache_data(max_entries=50)
def metricas_logistica(df_cruzado: Optional[pd.DataFrame]) -> Dict[str, Any]:
    """Indicadores operacionais de logística."""
    m: Dict[str, Any] = {
        "pedidos_com_logistica": 0,
        "tempo_preparo_medio": 0.0,
        "tempo_entrega_medio": 0.0,
        "tempo_entrega_prometido_medio": 0.0,
        "atraso_medio": 0.0,
        "pedidos_atrasados": 0,
        "taxa_atraso": 0.0,
        "distancia_media_km": 0.0,
        "taxa_entrega_logistica_media": 0.0,
        "dados_disponiveis": False,
    }
    if df_cruzado is None or df_cruzado.empty:
        return m

    df = df_cruzado
    tem_log = df[COL_LOG_PREPARO].notna() if COL_LOG_PREPARO in df.columns else pd.Series(False, index=df.index)
    m["pedidos_com_logistica"] = int(tem_log.sum())
    m["dados_disponiveis"] = m["pedidos_com_logistica"] > 0
    if not m["dados_disponiveis"]:
        return m

    d = df[tem_log]
    if COL_LOG_PREPARO in d.columns:
        m["tempo_preparo_medio"] = float(pd.to_numeric(d[COL_LOG_PREPARO], errors="coerce").mean())
    if COL_LOG_ENTREGA_REAL in d.columns:
        m["tempo_entrega_medio"] = float(pd.to_numeric(d[COL_LOG_ENTREGA_REAL], errors="coerce").mean())
    if COL_LOG_ENTREGA_PROMETIDO in d.columns:
        m["tempo_entrega_prometido_medio"] = float(pd.to_numeric(d[COL_LOG_ENTREGA_PROMETIDO], errors="coerce").mean())
    if COL_LOG_ATRASO in d.columns:
        atraso = pd.to_numeric(d[COL_LOG_ATRASO], errors="coerce").fillna(0)
        m["atraso_medio"] = float(atraso.mean())
        m["pedidos_atrasados"] = int((atraso > 0).sum())
        m["taxa_atraso"] = (m["pedidos_atrasados"] / m["pedidos_com_logistica"]) if m["pedidos_com_logistica"] else 0.0
    if COL_LOG_DISTANCIA in d.columns:
        m["distancia_media_km"] = float(pd.to_numeric(d[COL_LOG_DISTANCIA], errors="coerce").fillna(0).mean())
    if COL_LOG_TAXA_ENTREGA in d.columns:
        m["taxa_entrega_logistica_media"] = float(pd.to_numeric(d[COL_LOG_TAXA_ENTREGA], errors="coerce").fillna(0).sum())

    # Motivos de cancelamento (quando há).
    if COL_LOG_MOTIVO_CANCELAMENTO in d.columns:
        motivos = d[COL_LOG_MOTIVO_CANCELAMENTO].dropna()
        m["motivos_cancelamento"] = motivos.value_counts().to_dict() if not motivos.empty else {}
    else:
        m["motivos_cancelamento"] = {}
    return m


@st.cache_data(max_entries=50)
def metricas_produtos(df_itens: Optional[pd.DataFrame]) -> pd.DataFrame:
    """Ranking de produtos com faturamento, quantidade, participação."""
    if df_itens is None or df_itens.empty:
        return pd.DataFrame()
    col_produto = "Nome do item"
    if col_produto not in df_itens.columns:
        return pd.DataFrame()
    df = df_itens.copy()
    df[COL_ITEM_PRODUTO] = df[col_produto].fillna("Não informado").astype(str)
    df[COL_ITEM_VALOR] = pd.to_numeric(df.get("Valor Total", 0), errors="coerce").fillna(0)
    df[COL_ITEM_QUANTIDADE] = pd.to_numeric(df.get("Vendas total (quantidade)", 0), errors="coerce").fillna(0)
    df[COL_ITEM_PEDIDOS] = pd.to_numeric(df.get("Pedidos", 0), errors="coerce").fillna(0)
    df[COL_ITEM_PROMO_QTD] = pd.to_numeric(df.get("Vendas total com promoção", 0), errors="coerce").fillna(0)
    df[COL_ITEM_VISITAS] = pd.to_numeric(df.get("Visitas", 0), errors="coerce").fillna(0)

    agg = df.groupby(COL_ITEM_PRODUTO, dropna=False).agg(
        quantidade=(COL_ITEM_QUANTIDADE, "sum"),
        pedidos=(COL_ITEM_PEDIDOS, "sum"),
        faturamento=(COL_ITEM_VALOR, "sum"),
        qtd_promocao=(COL_ITEM_PROMO_QTD, "sum"),
        visitas=(COL_ITEM_VISITAS, "sum"),
    ).reset_index()

    total_fat = agg["faturamento"].sum()
    total_qtd = agg["quantidade"].sum()
    agg["participacao_faturamento"] = (agg["faturamento"] / total_fat * 100) if total_fat else 0.0
    agg["participacao_quantidade"] = (agg["quantidade"] / total_qtd * 100) if total_qtd else 0.0
    agg["preco_medio"] = (agg["faturamento"] / agg["quantidade"]).replace([float("inf"), -float("inf")], 0).fillna(0)
    agg["dep_promocao"] = (agg["qtd_promocao"] / agg["quantidade"] * 100).replace([float("inf"), -float("inf")], 0).fillna(0)
    agg["conversao"] = (agg["pedidos"] / agg["visitas"]).replace([float("inf"), -float("inf")], 0).fillna(0)
    agg = agg.sort_values("faturamento", ascending=False).reset_index(drop=True)
    agg.insert(0, "ranking", range(1, len(agg) + 1))
    return agg


@st.cache_data(max_entries=50)
def metricas_categorias(df_itens: Optional[pd.DataFrame]) -> pd.DataFrame:
    """Desempenho por categoria."""
    if df_itens is None or df_itens.empty or "Categoria" not in df_itens.columns:
        return pd.DataFrame()
    df = df_itens.copy()
    df["Categoria"] = df["Categoria"].fillna("Não informado").astype(str)
    df["Valor Total"] = pd.to_numeric(df.get("Valor Total", 0), errors="coerce").fillna(0)
    df["Vendas total (quantidade)"] = pd.to_numeric(df.get("Vendas total (quantidade)", 0), errors="coerce").fillna(0)
    df["Pedidos"] = pd.to_numeric(df.get("Pedidos", 0), errors="coerce").fillna(0)
    agg = df.groupby("Categoria", dropna=False).agg(
        produtos=("Nome do item", "nunique"),
        quantidade=("Vendas total (quantidade)", "sum"),
        pedidos=("Pedidos", "sum"),
        faturamento=("Valor Total", "sum"),
    ).reset_index()
    total = agg["faturamento"].sum()
    agg["participacao"] = (agg["faturamento"] / total * 100) if total else 0.0
    return agg.sort_values("faturamento", ascending=False).reset_index(drop=True)


@st.cache_data(max_entries=50)
def curva_abc(df_itens: Optional[pd.DataFrame]) -> pd.DataFrame:
    """Curva ABC de produtos por faturamento."""
    df = metricas_produtos(df_itens)
    if df.empty:
        return df
    df = df.sort_values("faturamento", ascending=False).reset_index(drop=True)
    df["faturamento_acumulado"] = df["faturamento"].cumsum()
    total = df["faturamento"].sum()
    df["participacao_acumulada_pct"] = (df["faturamento_acumulado"] / total * 100) if total else 0.0
    def classe(p):
        if p <= 70: return "A"
        if p <= 90: return "B"
        return "C"
    df["classe_abc"] = df["participacao_acumulada_pct"].map(classe)
    return df


@st.cache_data(max_entries=50)
def comparar_periodos(df_cruzado_atual: Optional[pd.DataFrame],
                      df_cruzado_anterior: Optional[pd.DataFrame]) -> Dict[str, Any]:
    """Compara dois períodos (atual vs anterior) a partir do cruzado de pedidos."""
    def resumo(df):
        if df is None or df.empty:
            return {"pedidos": 0, "faturamento": 0.0, "total_pago": 0.0, "cancelados": 0}
        m = metricas_pedidos(df)
        return {
            "pedidos": m["total_pedidos"],
            "faturamento": m["faturamento_bruto_itens"],
            "total_pago": m["total_pago_cliente"],
            "cancelados": m["pedidos_cancelados"],
            "ticket_medio": m["ticket_medio"],
        }
    a = resumo(df_cruzado_atual)
    b = resumo(df_cruzado_anterior)
    def variacao(atual, anterior):
        if not anterior:
            return None
        return ((atual - anterior) / anterior) * 100.0
    return {
        "atual": a,
        "anterior": b,
        "variacao_pedidos_pct": variacao(a["pedidos"], b["pedidos"]),
        "variacao_faturamento_pct": variacao(a["faturamento"], b["faturamento"]),
        "variacao_total_pago_pct": variacao(a["total_pago"], b["total_pago"]),
        "variacao_ticket_pct": variacao(a["ticket_medio"], b["ticket_medio"]),
        "variacao_cancelados_pct": variacao(a["cancelados"], b["cancelados"]),
    }


def fmt_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}"


def fmt_percentual(valor: Optional[float]) -> str:
    if valor is None:
        return "N/D"
    return f"{valor * 100:.1f}%"


def fmt_numero(valor: float) -> str:
    return f"{valor:,.0f}"
