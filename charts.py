# -*- coding: utf-8 -*-
"""Gráficos interativos para tomada de decisão (Plotly)."""
from typing import Any, Dict, List, Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from config import (
    COR_PRIMARIA, COR_SUCESSO, COR_ALERTA, COR_PERIGO, COR_TEXTO,
    ETAPAS_FUNIL, COLUNAS_FUNIL_ATRAS, _configurar_grafico, normalizar_classe,
    normalizar_col,
)
from metrics import _soma_col

# ---------------------------------------------------------------------------
# Gráficos existentes (preservados)
# ---------------------------------------------------------------------------
def criar_grafico_fundo(df_f: Optional[pd.DataFrame]) -> Optional[go.Figure]:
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


def criar_grafico_faturamento_por_produto(df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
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
    df_plot = pd.DataFrame(linhas).sort_values("Faturamento", ascending=False).head(12)
    fig = px.bar(
        df_plot, x="Faturamento", y="Produto", color="Dep_%", orientation="h",
        color_continuous_scale=[[0, COR_SUCESSO], [0.5, "#f59e0b"], [1, COR_PERIGO]],
        range_color=[0, 100],
        labels={"Faturamento": "Faturamento (R$)", "Produto": "Produto", "Dep_%": "% vendas com promoção"},
    )
    fig.update_traces(
        hovertemplate="Produto: %{y}<br>Faturamento: %{x:,.2f}<br>% vendas com promoção: %{customdata:.1f}%<extra></extra>",
        customdata=df_plot["Dep_%"].tolist(),
        text=df_plot["Dep_%"].map(lambda v: f"{v:.0f}%"),
        textposition="outside", textfont=dict(size=10),
    )
    _configurar_grafico(fig, titulo="Faturamento por Produto — cor = % vendas com promoção", margem_esquerda=120)
    fig.update_xaxes(tickformat=",.2f")
    return fig


def montar_ranking_complementos(df_c: Optional[pd.DataFrame]) -> Optional[pd.DataFrame]:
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
        linhas.append({"Complemento": comp, "Classificação": classe, "Lojas": lojas, "Pedidos": pedidos, "Valor Total": valor})
    if not linhas:
        return None
    df_rank = pd.DataFrame(linhas).sort_values("Pedidos", ascending=False).reset_index(drop=True)
    df_rank.insert(0, "Ranking", range(1, len(df_rank) + 1))
    return df_rank


def criar_grafico_complementos(df_rank: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_rank is None or df_rank.empty:
        return None
    cor_map = {"Obrigatório": COR_PRIMARIA, "Opcional": "#94a3b8", "Desconhecida": "#cbd5e1"}
    fig = px.bar(df_rank, x="Pedidos", y="Complemento", color="Classificação", orientation="h", color_discrete_map=cor_map)
    _configurar_grafico(fig, titulo="Ranking de Complementos/Adicionais por Pedidos", eixo_y="Complemento", legend_title="Classificação", margem_esquerda=120)
    return fig


def criar_grafico_evolucao(df_f: Optional[pd.DataFrame], df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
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
        linhas.append({"Período": p, "Concluídos": _soma_col(sub, "Concluídos"), "Visitas": _soma_col(sub, "Visitas")})
    df_plot = pd.DataFrame(linhas)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_plot["Período"], y=df_plot["Concluídos"], mode="lines+markers", name="Pedidos Concluídos", line=dict(color=COR_PRIMARIA, width=3), marker=dict(size=8)))
    _configurar_grafico(fig, titulo="Evolução de Pedidos Concluídos por Período", altura=360, eixo_x="Período", eixo_y="Pedidos Concluídos")
    return fig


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
    fig = px.bar(df_plot, x="Conversão", y="Produto", orientation="h", color="Conversão",
                 color_continuous_scale=[[0, COR_PERIGO], [0.5, "#f59e0b"], [1, COR_SUCESSO]], range_color=[0, 1],
                 labels={"Conversão": "Taxa de conversão", "Produto": "Produto"})
    fig.update_traces(hovertemplate="Produto: %{y}<br>Conversão: %{x:.1%}<extra></extra>",
                      text=df_plot["Conversão"].map(lambda v: f"{v:.1%}"), textposition="outside", textfont=dict(size=10))
    fig.update_xaxes(tickformat=".0%")
    _configurar_grafico(fig, titulo="Taxa de Conversão por Produto", margem_esquerda=120)
    return fig


def criar_grafico_pedidos_produto(df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_i is None or df_i.empty or "Nome do item" not in df_i.columns:
        return None
    df = df_i.copy()
    df["Produto"] = df["Nome do item"].fillna("Não informado").astype(str)
    df_plot = df.groupby("Produto", dropna=False).agg(Pedidos=("Pedidos", "sum"), Valor=("Valor Total", "sum")).sort_values("Pedidos", ascending=False).head(12).reset_index()
    fig = px.bar(df_plot, x="Pedidos", y="Produto", orientation="h", color="Valor",
                 color_continuous_scale=[[0, "#e2e8f0"], [1, COR_PRIMARIA]],
                 range_color=[df_plot["Valor"].min(), df_plot["Valor"].max()],
                 labels={"Pedidos": "Pedidos", "Produto": "Produto", "Valor": "Faturamento (R$)"})
    fig.update_traces(hovertemplate="Produto: %{y}<br>Pedidos: %{x}<br>Faturamento: R$ %{customdata:,.2f}<extra></extra>",
                      customdata=df_plot["Valor"].tolist(), text=df_plot["Pedidos"], textposition="outside", textfont=dict(size=10))
    _configurar_grafico(fig, titulo="Pedidos por Produto", margem_esquerda=120)
    return fig


def criar_grafico_complementos_por_classe(df_c: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_c is None or df_c.empty or "Classificação" not in df_c.columns:
        return None
    df = df_c.copy()
    df["Classificação"] = df["Classificação"].map(normalizar_classe)
    resumo = df.groupby("Classificação", dropna=False).agg(Pedidos=("Pedidos", "sum"), Valor=("Valor total", "sum")).reset_index()
    fig = px.pie(resumo, names="Classificação", values="Pedidos", hole=0.45,
                 color="Classificação", color_discrete_map={"Obrigatório": COR_PRIMARIA, "Opcional": "#94a3b8", "Desconhecida": "#cbd5e1"},
                 labels={"Classificação": "Classificação", "Pedidos": "Pedidos"})
    fig.update_traces(textinfo="label+percent", hovertemplate="%{label}: %{value} pedidos (%{percent})<extra></extra>")
    _configurar_grafico(fig, titulo="Pedidos por Classificação de Complemento", altura=360)
    return fig


def criar_grafico_valor_complemento(df_c: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_c is None or df_c.empty or "Nome do complemento" not in df_c.columns:
        return None
    df = df_c.copy()
    df["Complemento"] = df["Nome do complemento"].fillna("Não informado").astype(str)
    df_plot = df.groupby("Complemento", dropna=False).agg(Pedidos=("Pedidos", "sum"), Valor=("Valor total", "sum")).sort_values("Valor", ascending=False).head(12).reset_index()
    fig = px.bar(df_plot, x="Valor", y="Complemento", orientation="h", color="Pedidos",
                 color_continuous_scale=[[0, "#e2e8f0"], [1, COR_ALERTA]],
                 range_color=[df_plot["Pedidos"].min(), df_plot["Pedidos"].max()],
                 labels={"Valor": "Valor total (R$)", "Complemento": "Complemento", "Pedidos": "Pedidos"})
    fig.update_traces(hovertemplate="Complemento: %{y}<br>Valor: R$ %{x:,.2f}<br>Pedidos: %{customdata}<extra></extra>",
                      customdata=df_plot["Pedidos"].tolist(), text=df_plot["Valor"].map(lambda v: f"R$ {v:,.2f}"),
                      textposition="outside", textfont=dict(size=10))
    _configurar_grafico(fig, titulo="Valor por Complemento", margem_esquerda=120)
    return fig


def criar_grafico_share_promocao(df_i: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    if df_i is None or df_i.empty:
        return None
    total_q = _soma_col(df_i, "Vendas total (quantidade)")
    promo_q = _soma_col(df_i, "Vendas total com promoção")
    sem_promo = max(total_q - promo_q, 0)
    fig = go.Figure(data=[go.Pie(labels=["Sem promoção", "Com promoção"], values=[sem_promo, promo_q], hole=0.5,
                                 marker=dict(colors=[COR_SUCESSO, COR_ALERTA]), textinfo="label+percent",
                                 hovertemplate="%{label}: %{value} (%{percent})<extra></extra>")])
    _configurar_grafico(fig, titulo="Share de Vendas: com vs. sem promoção", altura=360)
    return fig

# ===========================================================================
# NOVOS GRÁFICOS DE DECISÃO
# ===========================================================================

def criar_grafico_evolucao_diaria(df_cruzado: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """Evolução do faturamento e pedidos por dia (a partir do cruzado de pedidos)."""
    if df_cruzado is None or df_cruzado.empty:
        return None
    col_data = next((c for c in df_cruzado.columns if pd.api.types.is_datetime64_any_dtype(df_cruzado[c])), None)
    col_valor = next((c for c in df_cruzado.columns if normalizar_col(c) == "totalpagopeloclienter"), None)
    col_id = next((c for c in df_cruzado.columns if normalizar_col(c) == "idcompletodopedido"), None)
    if col_data is None:
        return None
    df = df_cruzado.copy()
    df["_dia"] = pd.to_datetime(df[col_data], errors="coerce").dt.date
    agg = df.groupby("_dia").agg(pedidos=(col_id, "nunique") if col_id else ("_dia", "size"))
    if col_valor:
        agg["faturamento"] = df.groupby("_dia")[col_valor].sum()
    else:
        agg["faturamento"] = 0.0
    agg = agg.reset_index().sort_values("_dia")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=agg["_dia"], y=agg["pedidos"], name="Pedidos", marker_color=COR_PRIMARIA,
                         hovertemplate="Dia: %{x}<br>Pedidos: %{y}<extra></extra>"))
    fig.add_trace(go.Scatter(x=agg["_dia"], y=agg["faturamento"], name="Faturamento (R$)", yaxis="y2",
                             line=dict(color=COR_SUCESSO, width=3), mode="lines+markers",
                             hovertemplate="Dia: %{x}<br>Faturamento: R$ %{y:,.2f}<extra></extra>"))
    fig.update_layout(title="Evolução Diária — Pedidos e Faturamento",
                      xaxis_title="Dia", yaxis_title="Pedidos",
                      yaxis2=dict(title="Faturamento (R$)", overlaying="y", side="right", tickformat=",.2f"),
                      template="plotly_white", height=420, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                      margin=dict(t=80, b=40, l=60, r=60))
    return fig


def criar_grafico_vendas_por_dia_semana(df_cruzado: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """Faturamento/pedidos por dia da semana."""
    if df_cruzado is None or df_cruzado.empty or "_dia_semana" not in df_cruzado.columns:
        return None
    df = df_cruzado.copy()
    col_valor = next((c for c in df.columns if normalizar_col(c) == "totalpagopeloclienter"), None)
    col_id = next((c for c in df.columns if normalizar_col(c) == "idcompletodopedido"), None)
    ordem = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    agg = df.groupby("_dia_semana").agg(pedidos=(col_id, "nunique") if col_id else ("_dia_semana", "size"))
    if col_valor:
        agg["faturamento"] = df.groupby("_dia_semana")[col_valor].sum()
    else:
        agg["faturamento"] = 0.0
    agg = agg.reindex([d for d in ordem if d in agg.index]).reset_index()
    fig = px.bar(agg, x="_dia_semana", y="faturamento", color="pedidos",
                 color_continuous_scale=[[0, "#e2e8f0"], [1, COR_PRIMARIA]],
                 labels={"_dia_semana": "Dia da semana", "faturamento": "Faturamento (R$)", "pedidos": "Pedidos"},
                 hover_data={"faturamento": ":,.2f"})
    fig.update_traces(hovertemplate="%{x}<br>Faturamento: R$ %{y:,.2f}<br>Pedidos: %{customdata}<extra></extra>",
                      customdata=agg["pedidos"].tolist())
    _configurar_grafico(fig, titulo="Faturamento por Dia da Semana", altura=400)
    return fig


def criar_grafico_vendas_por_hora(df_cruzado: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """Pedidos e faturamento por hora do dia."""
    if df_cruzado is None or df_cruzado.empty or "_hora" not in df_cruzado.columns:
        return None
    df = df_cruzado.copy()
    col_valor = next((c for c in df.columns if normalizar_col(c) == "totalpagopeloclienter"), None)
    col_id = next((c for c in df.columns if normalizar_col(c) == "idcompletodopedido"), None)
    agg = df.groupby("_hora").agg(pedidos=(col_id, "nunique") if col_id else ("_hora", "size"))
    if col_valor:
        agg["faturamento"] = df.groupby("_hora")[col_valor].sum()
    else:
        agg["faturamento"] = 0.0
    agg = agg.reindex(range(24)).fillna(0).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=agg["_hora"], y=agg["pedidos"], name="Pedidos", marker_color=COR_PRIMARIA,
                         hovertemplate="Hora: %{x}h<br>Pedidos: %{y}<extra></extra>"))
    fig.add_trace(go.Scatter(x=agg["_hora"], y=agg["faturamento"], name="Faturamento (R$)", yaxis="y2",
                             line=dict(color=COR_SUCESSO, width=3), mode="lines+markers",
                             hovertemplate="Hora: %{x}h<br>Faturamento: R$ %{y:,.2f}<extra></extra>"))
    fig.update_layout(title="Movimento por Hora do Dia",
                      xaxis=dict(title="Hora", tickmode="linear", tick0=0, dtick=2),
                      yaxis=dict(title="Pedidos"), yaxis2=dict(title="Faturamento (R$)", overlaying="y", side="right", tickformat=",.2f"),
                      template="plotly_white", height=400, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                      margin=dict(t=80, b=40, l=60, r=60))
    return fig


def criar_grafico_curva_abc(df_abc: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """Curva ABC de concentração de faturamento por produto."""
    if df_abc is None or df_abc.empty:
        return None
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df_abc["produto"], y=df_abc["participacao_acumulada_pct"], name="Participação acumulada (%)",
                         marker_color=COR_PRIMARIA,
                         hovertemplate="%{x}<br>Acumulada: %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=df_abc["produto"], y=df_abc["participacao_acumulada_pct"], name="Linha acumulada",
                             line=dict(color=COR_PERIGO, width=3, dash="dot"),
                             hovertemplate="%{x}<br>Acumulada: %{y:.1f}%<extra></extra>"))
    fig.add_hline(y=70, line_dash="dash", line_color="#f59e0b", annotation_text="70% (Classe A)", annotation_position="bottom right")
    fig.add_hline(y=90, line_dash="dash", line_color=COR_ALERTA, annotation_text="90% (Classe B)", annotation_position="bottom right")
    fig.update_layout(title="Curva ABC — Concentração de Faturamento por Produto",
                      xaxis_title="Produto", yaxis_title="Participação acumulada (%)",
                      yaxis=dict(tickformat=".0f"), template="plotly_white", height=460,
                      xaxis=dict(tickangle=45),
                      margin=dict(t=80, b=120, l=60, r=40))
    return fig


def criar_grafico_menu_engineering(df_class: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """Scatter popularidade x margem para engenharia de cardápio."""
    if df_class is None or df_class.empty:
        return None
    df = df_class.copy()
    df["margem_plot"] = df["margem_percentual"].fillna(0)
    cor_map = {"Estrela": "#fbbf24", "Cavalo de batalha": COR_PRIMARIA, "Quebra-cabeça": "#a855f7", "Abacaxi": "#94a3b8"}
    fig = px.scatter(df, x="quantidade", y="margem_plot", color="classificacao",
                     size="faturamento", hover_name="produto",
                     color_discrete_map=cor_map,
                     labels={"quantidade": "Quantidade vendida (popularidade)", "margem_plot": "Margem de contribuição (%)", "classificacao": "Classificação"},
                     hover_data={"faturamento": ":,.2f", "quantidade": ":.0f", "margem_percentual": ":.1f", "classificacao": True})
    pop_lim = df["quantidade"].quantile(2 / 3) if len(df) > 1 else 0
    margens = df[df["margem_disponivel"]]["margem_percentual"]
    marg_lim = margens.quantile(2 / 3) if not margens.empty else 0
    fig.add_vline(x=pop_lim, line_dash="dash", line_color="#94a3b8")
    fig.add_hline(y=marg_lim, line_dash="dash", line_color="#94a3b8")
    fig.add_annotation(x=pop_lim, y=df["margem_plot"].max(), text="Limite popularidade", showarrow=False, yshift=-10, font=dict(size=10, color="#64748b"))
    fig.add_annotation(x=df["quantidade"].max(), y=marg_lim, text="Limite margem", showarrow=False, xshift=10, font=dict(size=10, color="#64748b"))
    fig.update_layout(title="Mapa de Engenharia de Cardápio — Popularidade vs. Margem",
                      xaxis_title="Quantidade vendida", yaxis_title="Margem de contribuição (%)",
                      template="plotly_white", height=520,
                      margin=dict(t=80, b=60, l=60, r=60))
    return fig


def criar_grafico_cancelamentos(df_cruzado: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """Distribuição de status e motivos de cancelamento."""
    if df_cruzado is None or df_cruzado.empty:
        return None
    col_status = next((c for c in df_cruzado.columns if normalizar_col(c) == "statuspedido"), None)
    if col_status is None:
        return None
    contagem = df_cruzado[col_status].astype(str).str.strip().str.lower().value_counts()
    cores = [COR_SUCESSO if s == "concluido" else COR_PERIGO for s in contagem.index]
    fig = go.Figure(data=[go.Pie(labels=contagem.index.str.title(), values=contagem.values, hole=0.45,
                                 marker=dict(colors=cores), textinfo="label+percent+value",
                                 hovertemplate="%{label}: %{value} (%{percent})<extra></extra>")])
    _configurar_grafico(fig, titulo="Status dos Pedidos", altura=380)
    return fig


def criar_grafico_logistica(df_cruzado: Optional[pd.DataFrame]) -> Optional[go.Figure]:
    """Tempo de preparo vs entrega por pedido."""
    if df_cruzado is None or df_cruzado.empty:
        return None
    col_preparo = next((c for c in df_cruzado.columns if normalizar_col(c) in ("tempodepreparodopedidomin", "tempopreparomin")), None)
    col_entrega = next((c for c in df_cruzado.columns if normalizar_col(c) in ("tempodaentregarealizadamin", "tempoentregarealmin")), None)
    if col_preparo is None or col_entrega is None:
        return None
    df = df_cruzado.dropna(subset=[col_preparo, col_entrega]).copy()
    if df.empty:
        return None
    id_col = next((c for c in df.columns if normalizar_col(c) in ("idcompletodopedido", "idpedido", "idcurtdopedido", "idcurtdopedido")), None)
    fig = px.scatter(df, x=col_preparo, y=col_entrega, hover_name=id_col,
                     labels={col_preparo: "Tempo de preparo (min)", col_entrega: "Tempo de entrega realizado (min)"},
                     title="Preparo vs. Entrega por Pedido")
    fig.update_traces(marker=dict(color=COR_PRIMARIA, size=10),
                      hovertemplate="Preparo: %{x:.1f} min<br>Entrega: %{y:.1f} min<extra></extra>")
    _configurar_grafico(fig, titulo="Preparo vs. Entrega por Pedido", altura=420)
    return fig
