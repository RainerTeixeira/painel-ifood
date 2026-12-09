# -*- coding: utf-8 -*-
from typing import Any, Dict, Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config import (COR_PRIMARIA, COR_SUCESSO, COR_ALERTA, COR_PERIGO, COR_TEXTO,
    ETAPAS_FUNIL, COLUNAS_FUNIL_ATRAS, _configurar_grafico, normalizar_classe)
from metrics import _soma_col

@st.cache_data(max_entries=20)
def criar_grafico_fundo(df_f: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """
    Gráfico de funil comparando o período atual vs. o período anterior.
    Etapas: Visitas -> Visualizações -> Sacola -> Revisão -> Concluídos.
    """
    if df_f is None or df_f.empty:
        return None
    etapas = ETAPAS_FUNIL
    colunas_atras = [COLUNAS_FUNIL_ATRAS[e] for e in etapas]
    valores_atuais = [_soma_col(df_f, c) for c in etapas]
    valores_anteriores = [_soma_col(df_f, c) for c in colunas_atras]

    fig = go.Figure()
    fig.add_trace(go.Funnel(
        y=etapas, x=valores_atuais, name="Período atual",
        marker=dict(color=COR_PRIMARIA),
        hovertemplate="Etapa: %{y}<br>Valor: %{x}<extra></extra>",
    ))
    fig.add_trace(go.Funnel(
        y=etapas, x=valores_anteriores, name="Período anterior",
        marker=dict(color="#94a3b8"),
        hovertemplate="Etapa: %{y}<br>Valor: %{x}<extra></extra>",
    ))
    _configurar_grafico(
        fig,
        titulo="Funil de Conversão — Período Atual vs. Período Anterior",
        eixo_y="Etapas do funil",
        eixo_x="Quantidade",
        legend_title="Período",
    )
    return fig


@st.cache_data(max_entries=20)
def criar_grafico_faturamento_por_produto(df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """
    Gráfico de barras horizontais com o Faturamento por Produto,
    colorido pelo percentual de vendas em promoção (margem cheia vs. desconto).
    """
    if df_i is None or df_i.empty or "Nome do item" not in df_i.columns:
        return None
    df = df_i.copy()
    df["Produto"] = df["Nome do item"].fillna("Não informado").astype(str)

    linhas = []
    for produto, g in df.groupby("Produto", dropna=False):
        faturamento = _soma_col(g, "Valor Total")
        total_q = _soma_col(g, "Vendas total (quantidade)")
        promo_q = _soma_col(g, "Vendas total com promoção")
        dep = (promo_q / total_q) if total_q > 0 else 0.0
        linhas.append({"Produto": produto, "Faturamento": faturamento, "Dep_%": dep * 100.0})

    if not linhas:
        return None

    df_plot = pd.DataFrame(linhas)
    df_plot = df_plot.sort_values("Faturamento", ascending=False).head(12)

    # Escala de cores: verde (margem cheia, pouco desconto) -> vermelho (dependente de desconto)
    fig = px.bar(
        df_plot,
        x="Faturamento",
        y="Produto",
        color="Dep_%",
        orientation="h",
        color_continuous_scale=[[0, COR_SUCESSO], [0.5, "#f59e0b"], [1, COR_PERIGO]],
        range_color=[0, 100],
        labels={"Faturamento": "Faturamento (R$)", "Produto": "Produto", "Dep_%": "% vendas com promoção"},
    )
    fig.update_traces(
        hovertemplate="Produto: %{y}<br>Faturamento: %{x:,.2f}<br>% vendas com promoção: %{customdata}",
        customdata=df_plot["Dep_%"].tolist(),
        text=df_plot["Dep_%"].map(lambda v: f"{v:.0f}%"),
        textposition="outside",
        textfont=dict(size=10),
    )
    _configurar_grafico(
        fig,
        titulo="Faturamento por Produto — cor = % vendas com promoção",
        margem_esquerda=120,
    )
    fig.update_xaxes(tickformat=",.2f")
    return fig


@st.cache_data(max_entries=20)
def montar_ranking_complementos(df_c: Optional[pd.DataFrame]) -> Optional[pd.DataFrame]:
    """
    Monta o ranking dos complementos/adicionais mais pedidos,
    separando Obrigatórios de Opcionais.
    Retorna um DataFrame ordenado por Pedidos (descendente).
    """
    if df_c is None or df_c.empty or "Nome do complemento" not in df_c.columns:
        return None
    df = df_c.copy()
    df["Complemento"] = df["Nome do complemento"].fillna("Não informado").astype(str)

    linhas = []
    for comp, g in df.groupby("Complemento", dropna=False):
        pedidos = _soma_col(g, "Pedidos")
        valor = _soma_col(g, "Valor total")
        lojas = int(g["Lojas"].nunique()) if "Lojas" in g.columns else 0
        classe = normalizar_classe(g["Classificação"].iloc[0]) if "Classificação" in g.columns else "Desconhecida"
        linhas.append({
            "Complemento": comp,
            "Classificação": classe,
            "Lojas": lojas,
            "Pedidos": pedidos,
            "Valor Total": valor,
        })

    if not linhas:
        return None

    df_rank = pd.DataFrame(linhas)
    df_rank = df_rank.sort_values("Pedidos", ascending=False).reset_index(drop=True)
    df_rank.insert(0, "Ranking", range(1, len(df_rank) + 1))
    return df_rank


@st.cache_data(max_entries=20)
def criar_grafico_complementos(df_rank: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """
    Gráfico de barras horizontais do ranking de complementos,
    colorido pela Classificação (Obrigatório vs. Opcional).
    """
    if df_rank is None or df_rank.empty:
        return None
    cor_map = {"Obrigatório": COR_PRIMARIA, "Opcional": "#94a3b8"}
    fig = px.bar(
        df_rank,
        x="Pedidos",
        y="Complemento",
        color="Classificação",
        orientation="h",
        color_discrete_map=cor_map,
    )
    _configurar_grafico(
        fig,
        titulo="Ranking de Complementos/Adicionais por Pedidos",
        eixo_y="Complemento",
        legend_title="Classificação",
        margem_esquerda=120,
    )
    return fig


@st.cache_data(max_entries=20)
def criar_grafico_evolucao(df_f: Optional[pd.DataFrame], df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """
    Gráfico de linha com a evolução do faturamento e pedidos por período,
    quando o arquivo contém múltiplos períodos.
    """
    if df_f is None or df_f.empty:
        return None
    col_periodo = "Período"
    if col_periodo not in df_f.columns:
        return None
    períodos = sorted(df_f[col_periodo].dropna().unique().tolist())
    if len(períodos) < 2:
        return None

    linhas = []
    for p in períodos:
        sub = df_f[df_f[col_periodo] == p]
        linhas.append({
            "Período": p,
            "Concluídos": _soma_col(sub, "Concluídos"),
            "Visitas": _soma_col(sub, "Visitas"),
        })
    df_plot = pd.DataFrame(linhas)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_plot["Período"], y=df_plot["Concluídos"],
        mode="lines+markers", name="Pedidos Concluídos",
        line=dict(color=COR_PRIMARIA, width=3),
        marker=dict(size=8),
    ))
    _configurar_grafico(
        fig,
        titulo="Evolução de Pedidos Concluídos por Período",
        altura=360,
        eixo_x="Período",
        eixo_y="Pedidos Concluídos",
    )
    return fig


@st.cache_data(max_entries=20)
def criar_grafico_conversao_produto(df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_i is None or df_i.empty or "Nome do item" not in df_i.columns:
        return None
    df = df_i.copy()
    df["Produto"] = df["Nome do item"].fillna("Não informado").astype(str)
    linhas = []
    for produto, g in df.groupby("Produto", dropna=False):
        visitas = _soma_col(g, "Visitas")
        pedidos = _soma_col(g, "Pedidos")
        conv = (pedidos / visitas) if visitas > 0 else 0.0
        linhas.append({"Produto": produto, "Conversão": conv})
    if not linhas:
        return None
    df_plot = pd.DataFrame(linhas).sort_values("Conversão", ascending=False).head(12)
    fig = px.bar(
        df_plot, x="Conversão", y="Produto", orientation="h",
        color="Conversão", color_continuous_scale=[[0, COR_PERIGO], [0.5, "#f59e0b"], [1, COR_SUCESSO]],
        range_color=[0, 1],
        labels={"Conversão": "Taxa de conversão", "Produto": "Produto"},
    )
    fig.update_traces(
        hovertemplate="Produto: %{y}<br>Conversão: %{x:.1%}<extra></extra>",
        text=df_plot["Conversão"].map(lambda v: f"{v:.1%}"),
        textposition="outside", textfont=dict(size=10),
    )
    fig.update_xaxes(tickformat=".0%")
    _configurar_grafico(
        fig, titulo="Taxa de Conversão por Produto", margem_esquerda=120,
    )
    return fig


@st.cache_data(max_entries=20)
def criar_grafico_pedidos_produto(df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_i is None or df_i.empty or "Nome do item" not in df_i.columns:
        return None
    df = df_i.copy()
    df["Produto"] = df["Nome do item"].fillna("Não informado").astype(str)
    df_plot = df.groupby("Produto", dropna=False).agg(
        Pedidos=("Pedidos", "sum"), Valor=("Valor Total", "sum"),
    ).sort_values("Pedidos", ascending=False).head(12).reset_index()
    fig = px.bar(
        df_plot, x="Pedidos", y="Produto", orientation="h",
        color="Valor", color_continuous_scale=[[0, "#e2e8f0"], [1, COR_PRIMARIA]],
        range_color=[df_plot["Valor"].min(), df_plot["Valor"].max()],
        labels={"Pedidos": "Pedidos", "Produto": "Produto", "Valor": "Faturamento (R$)"},
    )
    fig.update_traces(
        hovertemplate="Produto: %{y}<br>Pedidos: %{x}<br>Faturamento: R$ %{customdata:,.2f}<extra></extra>",
        customdata=df_plot["Valor"].tolist(),
        text=df_plot["Pedidos"], textposition="outside", textfont=dict(size=10),
    )
    _configurar_grafico(
        fig, titulo="Pedidos por Produto", margem_esquerda=120,
    )
    return fig


@st.cache_data(max_entries=20)
def criar_grafico_complementos_por_classe(df_c: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_c is None or df_c.empty or "Classificação" not in df_c.columns:
        return None
    df = df_c.copy()
    df["Classificação"] = df["Classificação"].map(normalizar_classe)
    resumo = df.groupby("Classificação", dropna=False).agg(
        Pedidos=("Pedidos", "sum"), Valor=("Valor total", "sum"),
    ).reset_index()
    fig = px.pie(
        resumo, names="Classificação", values="Pedidos", hole=0.45,
        color="Classificação",
        color_discrete_map={"Obrigatório": COR_PRIMARIA, "Opcional": "#94a3b8", "Desconhecida": "#cbd5e1"},
        labels={"Classificação": "Classificação", "Pedidos": "Pedidos"},
    )
    fig.update_traces(
        textinfo="label+percent", hovertemplate="%{label}: %{value} pedidos (%{percent})<extra></extra>",
    )
    _configurar_grafico(fig, titulo="Pedidos por Classificação de Complemento", altura=360)
    return fig


@st.cache_data(max_entries=20)
def criar_grafico_valor_complemento(df_c: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_c is None or df_c.empty or "Nome do complemento" not in df_c.columns:
        return None
    df = df_c.copy()
    df["Complemento"] = df["Nome do complemento"].fillna("Não informado").astype(str)
    df_plot = df.groupby("Complemento", dropna=False).agg(
        Pedidos=("Pedidos", "sum"), Valor=("Valor total", "sum"),
    ).sort_values("Valor", ascending=False).head(12).reset_index()
    fig = px.bar(
        df_plot, x="Valor", y="Complemento", orientation="h",
        color="Pedidos", color_continuous_scale=[[0, "#e2e8f0"], [1, COR_ALERTA]],
        range_color=[df_plot["Pedidos"].min(), df_plot["Pedidos"].max()],
        labels={"Valor": "Valor total (R$)", "Complemento": "Complemento", "Pedidos": "Pedidos"},
    )
    fig.update_traces(
        hovertemplate="Complemento: %{y}<br>Valor: R$ %{x:,.2f}<br>Pedidos: %{customdata}<extra></extra>",
        customdata=df_plot["Pedidos"].tolist(),
        text=df_plot["Valor"].map(lambda v: f"R$ {v:,.2f}"),
        textposition="outside", textfont=dict(size=10),
    )
    _configurar_grafico(
        fig, titulo="Valor por Complemento", margem_esquerda=120,
    )
    return fig


@st.cache_data(max_entries=20)
def criar_grafico_share_promocao(df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_i is None or df_i.empty:
        return None
    total_q = _soma_col(df_i, "Vendas total (quantidade)")
    promo_q = _soma_col(df_i, "Vendas total com promoção")
    sem_promo = max(total_q - promo_q, 0)
    fig = go.Figure(data=[go.Pie(
        labels=["Sem promoção", "Com promoção"],
        values=[sem_promo, promo_q],
        hole=0.5,
        marker=dict(colors=[COR_SUCESSO, COR_ALERTA]),
        textinfo="label+percent",
        hovertemplate="%{label}: %{value} (%{percent})<extra></extra>",
    )])
    _configurar_grafico(fig, titulo="Share de Vendas: com vs. sem promoção", altura=360)
    return fig



