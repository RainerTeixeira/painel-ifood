# -*- coding: utf-8 -*-
"""IFood Intelligence Pro — Dashboard de inteligência comercial, operacional e estratégica.

Módulos:
  1. Dashboard executivo
  2. Inteligência de vendas
  3. Engenharia de cardápio
  4. Produtos e categorias
  5. Pedidos e clientes
  6. Logística e operação
  7. Inteligência comercial
  8. Consultor IA
  9. Qualidade e atualização dos dados
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np

from config import (
    gerar_css, RELATORIO_NOMES, _configurar_grafico, normalizar_col,
    tema_plotly, ICONES_MODULOS, CORES_PRIORIDADE,
)
from etl import processar_multiplos_arquivos, processar_dados
from filters import (
    _opcoes_colunas, filtrar_blocos, filtrar_pedidos,
    adicionar_colunas_tempo, opcoes_dia_semana, opcoes_hora,
    filtrar_por_dia_semana, filtrar_por_hora,
)
from metrics import (
    calcular_metricas, calcular_saude_negocio, metricas_pedidos, metricas_logistica,
    metricas_produtos, metricas_categorias, curva_abc, comparar_periodos,
    fmt_moeda, fmt_percentual, fmt_numero,
)
from menu_engineering import classificar_cardapio, recomendacao_produto, oportunidades_cardapio
from recommendations import gerar_recomendacoes, top_3_acoes
from alerts import gerar_alertas, resumo_alertas
from insights import gerar_insights, identificar_oportunidades
from charts import (
    criar_grafico_fundo, criar_grafico_faturamento_por_produto,
    montar_ranking_complementos, criar_grafico_complementos,
    criar_grafico_evolucao, criar_grafico_conversao_produto,
    criar_grafico_pedidos_produto, criar_grafico_complementos_por_classe,
    criar_grafico_valor_complemento, criar_grafico_share_promocao,
    criar_grafico_evolucao_diaria, criar_grafico_vendas_por_dia_semana,
    criar_grafico_vendas_por_hora, criar_grafico_curva_abc,
    criar_grafico_menu_engineering, criar_grafico_cancelamentos,
    criar_grafico_logistica,
)

# Fase 1 - Novos módulos
from explanations import (
    render_glossario_contexto, render_modo_simples_toggle, modo_explicacao_simples,
    reescrever_em_simples, obter_tooltip_kpi, obter_tooltip_grafico,
)
from prioritizer import render_acao_da_semana, render_seletor_acao_manual
from onboarding import render_onboarding, resetar_onboarding
from exporter import render_botao_exportar, render_modal_exportar

# Fase 2 - Novos módulos
from growth_playbooks import obter_playbook_ativo, render_playbook_card, render_seletor_playbook
from menu_doctor import render_menu_doctor
from alerts import render_alerta_enriquecido

st.set_page_config(
    page_title="iFood Intelligence Pro — Gestão Comercial",
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="🍽️",
)

MODULOS = [
    "🏠 Dashboard executivo",
    "📈 Inteligência de vendas",
    "🍽️ Engenharia de cardápio",
    "📦 Produtos e categorias",
    "🛒 Pedidos e clientes",
    "🚚 Logística e operação",
    "🧠 Inteligência comercial",
    "🤖 Consultor IA",
    "📊 Qualidade e atualização dos dados",
]

MODULO_GRUPOS = {
    "🏠 Dashboard executivo": "Gestão",
    "📈 Inteligência de vendas": "Vendas",
    "🍽️ Engenharia de cardápio": "Cardápio",
    "📦 Produtos e categorias": "Cardápio",
    "🛒 Pedidos e clientes": "Operação",
    "🚚 Logística e operação": "Operação",
    "🧠 Inteligência comercial": "Estratégia",
    "🤖 Consultor IA": "Estratégia",
    "📊 Qualidade e atualização dos dados": "Administração",
}

# ---------------------------------------------------------------------------
# Estado
# ---------------------------------------------------------------------------
def _inicializar_estado():
    if "tema" not in st.session_state:
        st.session_state.tema = "escuro"
    if "modulo" not in st.session_state:
        st.session_state.modulo = MODULOS[0]
    if "dados" not in st.session_state:
        st.session_state.dados = None
    if "filtros" not in st.session_state:
        st.session_state.filtros = {}
    if "usuario" not in st.session_state:
        st.session_state.usuario = "Gestor da Loja"


# ---------------------------------------------------------------------------
# Componentes visuais
# ---------------------------------------------------------------------------
def top_header():
    """Header superior fixo com logo, título, usuário e controles."""
    tema_atual = st.session_state.tema
    icone_tema = "🌙" if tema_atual == "claro" else "☀️"
    label_tema = "Modo escuro" if tema_atual == "claro" else "Modo claro"

    st.markdown(
        f"""
        <div class="top-header">
            <div class="top-header-left">
                <div class="top-header-logo">IF</div>
                <div>
                    <div class="top-header-title">iFood Intelligence Pro</div>
                    <div class="top-header-subtitle">Plataforma de inteligência comercial • {st.session_state.usuario}</div>
                </div>
            </div>
            <div class="top-header-right">
                <span class="btn-tema-placeholder">{icone_tema} {label_tema}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # Botão real de tema (funcional) posicionado à direita via colunas
    c1, c2 = st.columns([10, 1])
    with c2:
        if st.button(f"{icone_tema} {label_tema}", key="btn_tema_top", use_container_width=True, help="Alternar tema claro/escuro"):
            st.session_state.tema = "escuro" if st.session_state.tema == "claro" else "claro"
            st.rerun()


def kpi_premium(label, valor, icone="📊", tipo="padrao", trend=None, trend_label=None):
    """KPI card premium com ícone, cor por tipo e tendência opcional."""
    icone_html = f'<div class="kpi-premium-icon {tipo}">{icone}</div>'
    trend_html = ""
    if trend is not None:
        classe_trend = "pos" if trend > 0 else ("neg" if trend < 0 else "neu")
        seta = "▲" if trend > 0 else ("▼" if trend < 0 else "–")
        cor_txt = "positiva" if trend > 0 else ("negativa" if trend < 0 else "neutra")
        trend_html = (
            f'<div class="kpi-premium-trend {classe_trend}">'
            f'{seta} {abs(trend):.1f}% {trend_label or ""}'
            f'</div>'
        )
    st.markdown(
        f"""
        <div class="kpi-premium">
            <div class="kpi-premium-header">
                <div style="font-size:0.7rem;font-weight:700;color:var(--texto-suave);text-transform:uppercase;letter-spacing:0.08em">{label}</div>
                {icone_html}
            </div>
            <div class="kpi-premium-valor">{valor}</div>
            {trend_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def card(fig, info=None, altura=None):
    """Card de gráfico com tema aplicado."""
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    if fig is not None:
        if altura:
            fig.update_layout(height=altura)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info(info or "Dados insuficientes.")
    st.markdown("</div>", unsafe_allow_html=True)


def insight_card(titulo, texto, acao, emoji="💡", classe="cross_sell"):
    """Card de insight/oportunidade premium."""
    st.markdown(
        f"""
        <div class="insight-premium">
            <div class="insight-premium-emoji">{emoji}</div>
            <div class="insight-premium-body">
                <div class="insight-premium-titulo">{titulo}</div>
                <div class="insight-premium-texto">{texto}</div>
                <div class="insight-premium-acao">▶ {acao}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def alert_card(titulo, texto, acao, nivel="Alta", icone="⚠️"):
    """Card de alerta com badge de prioridade."""
    cor = CORES_PRIORIDADE.get(nivel, "#94a3b8")
    classe = nivel.lower()
    st.markdown(
        f"""
        <div class="alerta-card {classe}">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:0.5rem">
                <div class="insight-titulo" style="font-size:0.95rem">{icone} {titulo}</div>
                <span class="badge-prioridade {classe}">{nivel}</span>
            </div>
            <div class="alerta-texto">{texto}</div>
            <div style="font-size:0.8rem;color:var(--texto-suave);font-style:italic;margin-top:0.35rem">▶ {acao}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def secao(titulo, icone="📌"):
    """Cabeçalho de seção premium."""
    st.markdown(
        f"""
        <div class="section-premium">
            <div class="section-premium-header">
                <span class="section-premium-icon">{icone}</span>
                <h3 class="section-premium-titulo">{titulo}</h3>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def rodape():
    st.markdown('<div class="rodape">iFood Intelligence Pro · Streamlit + Pandas + Plotly · Dados reais do iFood</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# CARREGAMENTO DE DADOS (sidebar)
# ---------------------------------------------------------------------------
def sidebar_upload():
    st.sidebar.markdown("### 📁 Relatórios do iFood")
    st.sidebar.caption("Importe um ou mais dos 4 relatórios (Excel). O sistema identifica cada tipo automaticamente.")
    arquivos = st.sidebar.file_uploader(
        "Selecionar relatórios",
        type=["xlsx", "csv"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        help="Vendas, Cardápio, Logística e Pedidos.",
    )
    if arquivos:
        chave = tuple(sorted(a.name for a in arquivos))
        if st.session_state.get("arquivos_chave") != chave:
            with st.spinner("Processando relatórios..."):
                try:
                    dados = processar_multiplos_arquivos(arquivos)
                    st.session_state.dados = dados
                    st.session_state.arquivos_chave = chave
                    st.sidebar.success(f"{len(arquivo)} arquivo(s) processado(s).", icon="✅")
                except Exception as exc:
                    st.sidebar.error(f"Erro ao processar: {exc}", icon="❌")
                    st.session_state.dados = None
    elif st.session_state.dados is None:
        st.sidebar.info("Nenhum relatório importado ainda.")
        st.sidebar.caption("Use os arquivos Excel da raiz do projeto.")


def sidebar_navegacao():
    st.sidebar.markdown("### 🧭 Navegação")
    grupo_atual = None
    for modulo in MODULOS:
        grupo = MODULO_GRUPOS[modulo]
        if grupo != grupo_atual:
            grupo_atual = grupo
            st.sidebar.markdown(f'<div style="font-size:0.7rem;font-weight:700;color:var(--texto-suave);text-transform:uppercase;letter-spacing:0.1em;margin:0.75rem 0 0.3rem 0">{grupo}</div>', unsafe_allow_html=True)
        ativo = " active" if st.session_state.modulo == modulo else ""
        if st.sidebar.button(
            f"{ICONES_MODULOS[modulo]}  {modulo.split(' ', 1)[1] if ' ' in modulo else modulo}",
            key=f"nav_{modulo}",
            use_container_width=True,
        ):
            st.session_state.modulo = modulo
            st.rerun()
        # Marca visual ativa via CSS injetado (simplificado)
    st.sidebar.divider()
    st.sidebar.markdown("### ⚙️ Conta")
    st.sidebar.text_input("Usuário", value=st.session_state.usuario, key="usuario_input", disabled=True)
    
    # Toggle de tema no sidebar
    tema_atual = st.session_state.tema
    icone_tema = "🌙" if tema_atual == "claro" else "☀️"
    label_tema = "Modo escuro" if tema_atual == "claro" else "Modo claro"
    if st.sidebar.button(f"{icone_tema} {label_tema}", key="btn_tema_sidebar", use_container_width=True, help="Alternar tema claro/escuro"):
        st.session_state.tema = "escuro" if st.session_state.tema == "claro" else "claro"
        st.rerun()
    
    st.sidebar.caption(f"Tema: {st.session_state.tema.title()}")
    st.sidebar.button("🔄 Recarregar dados", key="btn_recarregar", use_container_width=True)
    
    st.sidebar.divider()
    # Modo explicação simples
    render_modo_simples_toggle()
    
    st.sidebar.divider()
    # Glossário contextual
    modulo_atual = st.session_state.get("modulo", MODULOS[0])
    render_glossario_contexto(modulo_atual.split(" ", 1)[1].lower() if " " in modulo_atual else "executivo")


def sidebar_filtros(dados):
    st.sidebar.markdown("### 🔍 Filtros")
    df_cruzado = dados.get("cruzado") if dados else None
    blocos = dados.get("blocos") if dados else {}

    lojas = st.sidebar.multiselect("Loja", options=_opcoes_colunas(blocos, "Nome da Loja"), label_visibility="collapsed")
    estado = st.sidebar.selectbox("Estado (UF)", ["Todos"] + _opcoes_colunas(blocos, "Estado (UF)"), label_visibility="collapsed")
    cidade = st.sidebar.selectbox("Cidade", ["Todos"] + _opcoes_colunas(blocos, "Cidade"), label_visibility="collapsed")
    periodo = st.sidebar.selectbox("Período (cardápio)", ["Todos"] + _opcoes_colunas(blocos, "Período"), label_visibility="collapsed")

    produtos = categorias = status = None
    if df_cruzado is not None and not df_cruzado.empty:
        df_temp = adicionar_colunas_tempo(df_cruzado)
        produtos = st.sidebar.multiselect("Produto", options=sorted(str(v) for v in df_temp["Nome do item"].dropna().unique()) if "Nome do item" in df_temp.columns else [], label_visibility="collapsed")
        categorias = st.sidebar.multiselect("Categoria", options=sorted(str(v) for v in df_temp["Categoria"].dropna().unique()) if "Categoria" in df_temp.columns else [], label_visibility="collapsed")
        status_opts = sorted(str(v) for v in df_temp["STATUS FINAL DO PEDIDO"].dropna().unique()) if "STATUS FINAL DO PEDIDO" in df_temp.columns else []
        status = st.sidebar.multiselect("Status do pedido", options=status_opts, label_visibility="collapsed")

    return {
        "lojas": lojas, "estado": estado, "cidade": cidade, "periodo": periodo,
        "produtos": produtos, "categorias": categorias, "status": status,
    }


# ===========================================================================
# PÁGINA INICIAL (quando não há dados)
# ===========================================================================
def pagina_inicial():
    st.markdown(
        """
        <div class="empty-state">
            <span class="empty-state-icon">🍽️</span>
            <h1 class="empty-state-titulo">Bem-vindo ao iFood Intelligence Pro</h1>
            <p class="empty-state-texto">
                Transforme os dados da sua loja no iFood em decisões comerciais inteligentes.
                Importe os quatro relatórios (Vendas, Cardápio, Logística e Pedidos) para
                desbloquear faturamento, ticket médio, cancelamentos, tempo de preparo e entrega,
                engenharia de cardápio, consultor IA e alertas automáticos.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown(
            """
            <div class="kpi-premium" style="text-align:center">
                <div class="kpi-premium-icon faturamento">💰</div>
                <div class="kpi-premium-label">Faturamento</div>
                <div style="font-size:1.5rem;font-weight:800;color:var(--texto)">–</div>
                <div style="font-size:0.75rem;color:var(--texto-suave);margin-top:0.5rem">Valor total vendido</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="kpi-premium" style="text-align:center">
                <div class="kpi-premium-icon pedidos">📦</div>
                <div class="kpi-premium-label">Pedidos</div>
                <div style="font-size:1.5rem;font-weight:800;color:var(--texto)">–</div>
                <div style="font-size:0.75rem;color:var(--texto-suave);margin-top:0.5rem">Quantidade de pedidos</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="kpi-premium" style="text-align:center">
                <div class="kpi-premium-icon ticket">🎫</div>
                <div class="kpi-premium-label">Ticket médio</div>
                <div style="font-size:1.5rem;font-weight:800;color:var(--texto)">–</div>
                <div style="font-size:0.75rem;color:var(--texto-suave);margin-top:0.5rem">Valor médio por pedido</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### 🚀 O que você vai encontrar")
    cols = st.columns(4, gap="medium")
    features = [
        ("📊", "Dashboard executivo", "Saúde do negócio, KPIs, alertas e oportunidades em uma tela."),
        ("📈", "Vendas", "Faturamento, ticket médio, evolução, produtos campeões e dias/horários de pico."),
        ("🍽️", "Cardápio", "Engenharia de cardápio: estrelas, cavalos de batalha, quebra-cabeças e abacaxis."),
        ("🤖", "Consultor IA", "Recomendações com diagnóstico, evidência, prioridade e impacto estimado."),
    ]
    for (icone, t, d), col in zip(features, cols):
        with col:
            st.markdown(
                f"""
                <div class="chart-card" style="height:160px;display:flex;flex-direction:column;justify-content:center">
                    <div style="font-size:1.5rem;margin-bottom:0.5rem">{icone}</div>
                    <div style="font-weight:700;color:var(--texto);font-size:0.95rem;margin-bottom:0.3rem">{t}</div>
                    <div style="font-size:0.8rem;color:var(--texto-suave);line-height:1.4">{d}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    rodape()


# ===========================================================================
# MÓDULO 1 — DASHBOARD EXECUTIVO
# ===========================================================================
def modulo_executivo(dados, filtros):
    top_header()
    df_cruzado = dados.get("cruzado") if dados else None
    blocos = dados.get("blocos") if dados else {}

    blocos_f = filtrar_blocos(blocos, filtros["lojas"], filtros["estado"], filtros["cidade"], filtros["periodo"])
    df_temp = adicionar_colunas_tempo(df_cruzado) if df_cruzado is not None else None

    metricas_cardapio = calcular_metricas(blocos_f)
    m = metricas_pedidos(df_cruzado) if df_cruzado is not None else {}
    ml = metricas_logistica(df_cruzado) if df_cruzado is not None else {}

    # Métricas combinadas para o priorizador
    metricas_combinadas = {**metricas_cardapio, **m, **ml}

    # 🎯 Ação da Semana - Card prioritário no topo
    render_acao_da_semana(dados, metricas_combinadas)
    render_seletor_acao_manual(dados)

    secao("📌 Indicadores principais", "💼")
    c1, c2, c3, c4, c5 = st.columns(5, gap="small")
    with c1:
        kpi_premium("Faturamento do período", fmt_moeda(m.get("total_pago_cliente", metricas_cardapio["faturamento"])), "💰", "faturamento")
    with c2:
        kpi_premium("Total de pedidos", fmt_numero(m.get("total_pedidos", metricas_cardapio["pedidos"])), "📦", "pedidos")
    with c3:
        kpi_premium("Ticket médio", fmt_moeda(m.get("ticket_medio", metricas_cardapio["ticket_medio"])), "🎫", "ticket")
    with c4:
        kpi_premium("Itens vendidos", fmt_numero(metricas_cardapio.get("pedidos", 0)), "🍽️", "padrao")
    with c5:
        tc = m.get("taxa_cancelamento")
        kpi_premium("Taxa de cancelamento", fmt_percentual(tc) if tc is not None else "N/D", "❌", "cancelamento")

    c6, c7, c8 = st.columns(3, gap="small")
    with c6:
        te = ml.get("tempo_entrega_medio")
        kpi_premium("Entrega média", f"{te:.1f} min" if te else "N/D", "🚚", "operacao")
    with c7:
        tp = ml.get("tempo_preparo_medio")
        kpi_premium("Preparo médio", f"{tp:.1f} min" if tp else "N/D", "👨‍🍳", "operacao")
    with c8:
        score, classificacao, cor_saude = calcular_saude_negocio(metricas_cardapio, blocos_f)
        kpi_premium("Saúde do negócio", f"{score:.0f}/100", "❤️", "padrao")

    st.caption(
        f"Período: {m['periodo_inicio'].date()} a {m['periodo_fim'].date()} · "
        f"Bruto (itens): {fmt_moeda(m.get('faturamento_bruto_itens',0))} · "
        f"Pago cliente: {fmt_moeda(m.get('total_pago_cliente',0))} · "
        f"Líquido (após taxas): {fmt_moeda(m.get('valor_liquido',0))}"
    )

    st.divider()
    secao("📈 Evolução e desempenho", "📊")
    g1, g2 = st.columns(2, gap="medium")
    with g1:
        card(criar_grafico_fundo(blocos_f.get("funil")), "Funil indisponível.")
    with g2:
        card(criar_grafico_evolucao_diaria(df_temp), "Evolução diária indisponível.")

    g3, g4 = st.columns(2, gap="medium")
    with g3:
        card(criar_grafico_vendas_por_dia_semana(df_temp), "Por dia da semana indisponível.")
    with g4:
        card(criar_grafico_vendas_por_hora(df_temp), "Por horário indisponível.")

    st.divider()
    secao("🏆 Produtos campeões", "🥇")
    df_prod = metricas_produtos(blocos_f.get("itens")) if blocos_f.get("itens") is not None else None
    if df_prod is not None and not df_prod.empty:
        top3 = df_prod.head(3)
        cols = st.columns(3)
        for i, (_, r) in enumerate(top3.iterrows()):
            with cols[i]:
                st.markdown(
                    f"""
                    <div class="kpi-premium" style="text-align:center">
                        <div style="font-size:1.2rem;margin-bottom:0.5rem">#{i+1}</div>
                        <div class="kpi-premium-label">{r['produto']}</div>
                        <div class="kpi-premium-valor">{fmt_moeda(r['faturamento'])}</div>
                        <div style="font-size:0.75rem;color:var(--texto-suave);margin-top:0.3rem">{fmt_numero(r['quantidade'])} un. · {r['participacao_faturamento']:.1f}% do faturamento</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    else:
        st.info("Dados de produtos indisponíveis (importe o Relatório de Cardápio).")

    st.divider()
    
    # 📋 Meu Plano de Crescimento (Growth Playbook)
    secao("📋 Meu Plano de Crescimento Semanal", "📋")
    playbook = obter_playbook_ativo(dados, metricas_combinadas)
    render_playbook_card(playbook)
    render_seletor_playbook(dados, metricas_combinadas)
    
    st.divider()
    secao("🚨 Alertas importantes", "⚠️")
    alertas = gerar_alertas(dados) if dados else []
    if alertas:
        for a in alertas[:6]:
            render_alerta_enriquecido(a)
    else:
        st.success("Nenhum alerta ativo. Os indicadores estão dentro dos limites esperados.", icon="✅")

    st.divider()
    secao("💡 Principais oportunidades", "🚀")
    ops = identificar_oportunidades(dados) if dados else []
    if ops:
        for op in ops[:5]:
            insight_card(op["titulo"], op["evidencia"], op["acao"], "🟢", "cross_sell")
    else:
        st.info("Importe os relatórios para ver oportunidades automáticas.", icon="ℹ️")

    rodape()


# ===========================================================================
# MÓDULO 2 — INTELIGÊNCIA DE VENDAS
# ===========================================================================
def modulo_vendas(dados, filtros):
    top_header()
    df_cruzado = dados.get("cruzado") if dados else None
    blocos = dados.get("blocos") if dados else {}
    blocos_f = filtrar_blocos(blocos, filtros["lojas"], filtros["estado"], filtros["cidade"], filtros["periodo"])

    met = calcular_metricas(blocos_f)
    m = metricas_pedidos(df_cruzado) if df_cruzado is not None else {}
    df_temp = adicionar_colunas_tempo(df_cruzado) if df_cruzado is not None else None

    secao("💰 Indicadores financeiros", "💵")
    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        kpi_premium("Faturamento bruto (itens)", fmt_moeda(m.get("faturamento_bruto_itens", met["faturamento"])), "💰", "faturamento")
    with c2:
        kpi_premium("Total pago cliente", fmt_moeda(m.get("total_pago_cliente", met["faturamento"])), "💳", "padrao")
    with c3:
        kpi_premium("Valor líquido", fmt_moeda(m.get("valor_liquido", 0)), "🏦", "padrao")
    with c4:
        kpi_premium("Ticket médio", fmt_moeda(m.get("ticket_medio_concluido", met["ticket_medio"])), "🎫", "ticket")

    c5, c6, c7, c8 = st.columns(4, gap="small")
    with c5:
        kpi_premium("Pedidos", fmt_numero(m.get("total_pedidos", met["pedidos"])), "📦", "pedidos")
    with c6:
        kpi_premium("Concluídos", fmt_numero(m.get("pedidos_concluidos", met["concluidos"])), "✅", "padrao")
    with c7:
        kpi_premium("Cancelados", fmt_numero(m.get("pedidos_cancelados", 0)), "❌", "cancelamento")
    with c8:
        kpi_premium("Taxa conversão", fmt_percentual(met["taxa_conversao"]), "🔄", "padrao")

    st.caption(
        "Faturamento bruto = soma dos itens vendidos. Total pago = o que o cliente pagou (inclui taxa de entrega). "
        "Valor líquido = o que resta para a loja após taxas, comissões e incentivos. Faturamento ≠ lucro."
    )
    st.divider()

    secao("📊 Evolução e comparativos", "📈")
    g1, g2 = st.columns(2, gap="medium")
    with g1:
        card(criar_grafico_evolucao_diaria(df_temp), "Evolução diária indisponível.")
    with g2:
        card(criar_grafico_evolucao(blocos_f.get("funil"), blocos_f.get("itens")), "Evolução por período indisponível.")
    g3, g4 = st.columns(2, gap="medium")
    with g3:
        card(criar_grafico_vendas_por_dia_semana(df_temp), "Indisponível.")
    with g4:
        card(criar_grafico_vendas_por_hora(df_temp), "Indisponível.")

    st.divider()
    secao("🥇 Produtos mais vendidos e maior faturamento", "🏆")
    p1, p2 = st.columns(2, gap="medium")
    with p1:
        card(criar_grafico_pedidos_produto(blocos_f.get("itens")), "Indisponível.")
    with p2:
        card(criar_grafico_faturamento_por_produto(blocos_f.get("itens")), "Indisponível.")

    st.divider()
    secao("🎟️ Promoções e dependência de desconto", "🏷️")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        card(criar_grafico_share_promocao(blocos_f.get("itens")), "Indisponível.")
    with c2:
        dep = met["dep_promo"] * 100
        st.markdown(
            f"""
            <div class="chart-card" style="height:320px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center">
                <div style="font-size:2.5rem;font-weight:800;color:var(--cor-primaria)">{dep:.1f}%</div>
                <div style="font-size:0.85rem;color:var(--texto-suave);margin-top:0.5rem">Dependência de promoções</div>
                <div style="font-size:0.8rem;color:var(--texto-suave);margin-top:0.25rem">% quantidade vendida com desconto</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    rodape()


# ===========================================================================
# MÓDULO 3 — ENGENHARIA DE CARDÁPIO
# ===========================================================================
def modulo_cardapio(dados, filtros):
    top_header()
    blocos = dados.get("blocos") if dados else {}
    blocos_f = filtrar_blocos(blocos, filtros["lojas"], filtros["estado"], filtros["cidade"], filtros["periodo"])
    df_itens = blocos_f.get("itens")

    # Tabs: Engenharia Clássica | Menu Doctor
    tab1, tab2 = st.tabs(["🗺️ Engenharia de Cardápio", "🩺 Menu Doctor"])

    with tab1:
        secao("⚙️ Custos de ingredientes (opcional)", "🧾")
        st.caption("Informe o custo de ingrediente por produto para calcular margem real. Sem isso, a classificação usa apenas popularidade.")
        custo_input = st.text_area(
            "Custos (formato: Produto = valor, um por linha)",
            placeholder="Mini Franguinho = 8.50\nBife Acebolado = 12.00",
            height=100,
            label_visibility="collapsed",
        )
        custos = {}
        if custo_input.strip():
            for linha in custo_input.splitlines():
                if "=" in linha:
                    nome, val = linha.split("=", 1)
                    try:
                        custos[nome.strip()] = float(val.strip().replace("R$", "").replace(",", "."))
                    except ValueError:
                        st.warning(f"Custo inválido para '{nome.strip()}'.", icon="⚠️")

        df_class = classificar_cardapio(df_itens, custos if custos else None) if df_itens is not None and not df_itens.empty else pd.DataFrame()

        st.divider()
        secao("🗺️ Mapa: Popularidade vs. Margem", "🗺️")
        card(criar_grafico_menu_engineering(df_class), "Insira o Relatório de Cardápio para ver o mapa.")

        st.divider()
        secao("📋 Classificação dos produtos", "📋")
        if not df_class.empty:
            for _, r in df_class.iterrows():
                badge_map = {"Estrela": "badge-estrela", "Cavalo de batalha": "badge-cavalo", "Quebra-cabeça": "badge-quebra", "Abacaxi": "badge-abacaxi"}
                cls = r["classificacao"]
                margem_txt = fmt_moeda(r["margem_unitario"]) + f" ({r['margem_percentual']:.1f}%)" if r["margem_disponivel"] else "Não informada"
                emoji_map = {"Estrela": "⭐", "Cavalo de batalha": "🐎", "Quebra-cabeça": "🧩", "Abacaxi": "🍍"}
                insight_card(
                    f"{emoji_map.get(cls,'📦')} {r['produto']} — {cls}",
                    f"{fmt_numero(r['quantidade'])} unidades · {fmt_moeda(r['faturamento'])} · {r['participacao']:.1f}% do faturamento · Preço médio {fmt_moeda(r['preco_medio'])} · Margem {margem_txt}",
                    recomendacao_produto(r),
                    emoji_map.get(cls, "📦"),
                    cls.lower().replace(" ", "_"),
                )
        else:
            st.info("Nenhum produto disponível. Importe o Relatório de Cardápio.", icon="ℹ️")

        st.divider()
        secao("🚀 Oportunidades de cardápio", "🚀")
        ops = oportunidades_cardapio(df_class) if not df_class.empty else []
        for op in ops:
            insight_card(op["titulo"], op["evidencia"], op["acao"], "🟢", "cross_sell")

    with tab2:
        render_menu_doctor(dados)

    rodape()


# ===========================================================================
# MÓDULO 4 — PRODUTOS E CATEGORIAS
# ===========================================================================
def modulo_produtos(dados, filtros):
    top_header()
    blocos = dados.get("blocos") if dados else {}
    blocos_f = filtrar_blocos(blocos, filtros["lojas"], filtros["estado"], filtros["cidade"], filtros["periodo"], produtos=filtros["produtos"], categorias=filtros["categorias"])
    df_itens = blocos_f.get("itens")

    secao("📊 Curva ABC — concentração de faturamento", "📉")
    df_abc = curva_abc(df_itens) if df_itens is not None and not df_itens.empty else pd.DataFrame()
    card(criar_grafico_curva_abc(df_abc), "Curva ABC indisponível.")

    st.divider()
    secao("🏅 Ranking de produtos", "📋")
    df_prod = metricas_produtos(df_itens) if df_itens is not None and not df_itens.empty else pd.DataFrame()
    if not df_prod.empty:
        st.dataframe(
            df_prod[["ranking", "produto", "quantidade", "pedidos", "faturamento", "participacao_faturamento", "preco_medio", "dep_promocao", "conversao"]].rename(columns={
                "produto": "Produto", "quantidade": "Qtd.", "pedidos": "Pedidos",
                "faturamento": "Faturamento", "participacao_faturamento": "Participação %",
                "preco_medio": "Preço médio", "dep_promocao": "% promoção", "conversao": "Conversão",
            }),
            use_container_width=True, hide_index=True,
            column_config={
                "Faturamento": st.column_config.NumberColumn(format="R$ %.2f"),
                "Preço médio": st.column_config.NumberColumn(format="R$ %.2f"),
                "Participação %": st.column_config.NumberColumn(format="%.2f%%"),
                "% promoção": st.column_config.NumberColumn(format="%.1f%%"),
                "Conversão": st.column_config.NumberColumn(format="%.2f"),
            },
        )
    else:
        st.info("Dados de produtos indisponíveis.", icon="ℹ️")

    st.divider()
    secao("🗂️ Desempenho por categoria", "🗂️")
    df_cat = metricas_categorias(df_itens) if df_itens is not None and not df_itens.empty else pd.DataFrame()
    if not df_cat.empty:
        st.dataframe(df_cat.rename(columns={
            "Categoria": "Categoria", "produtos": "Produtos", "quantidade": "Qtd.",
            "pedidos": "Pedidos", "faturamento": "Faturamento", "participacao": "Participação %",
        }), use_container_width=True, hide_index=True,
        column_config={"Faturamento": st.column_config.NumberColumn(format="R$ %.2f"), "Participação %": st.column_config.NumberColumn(format="%.2f%%")})
    else:
        st.info("Categorias indisponíveis (o relatório de cardápio mostra 'Em 1 categorias').", icon="ℹ️")

    rodape()


# ===========================================================================
# MÓDULO 5 — PEDIDOS E CLIENTES
# ===========================================================================
def modulo_pedidos(dados, filtros):
    top_header()
    df_cruzado = dados.get("cruzado") if dados else None
    if df_cruzado is None or df_cruzado.empty:
        st.info("Importe o Relatório de Pedidos para ver esta análise.", icon="ℹ️")
        rodape()
        return

    df_temp = adicionar_colunas_tempo(df_cruzado)

    secao("📊 Status e cancelamentos", "📋")
    card(criar_grafico_cancelamentos(df_temp), "Indisponível.")

    st.divider()
    secao("💳 Formas de pagamento", "💳")
    col_pagto = next((c for c in df_temp.columns if normalizar_col(c) == "formadepagamento"), None)
    if col_pagto:
        contagem = df_temp[col_pagto].value_counts()
        fig = px.bar(
            x=contagem.index.astype(str), y=contagem.values,
            labels={"x": "Forma de pagamento", "y": "Pedidos"},
            title="Pedidos por forma de pagamento",
            color_discrete_sequence=[CORES_CLARO["cor_primaria"] if st.session_state.tema == "claro" else CORES_ESCURO["cor_primaria"]],
        )
        _configurar_grafico(fig, titulo="Pedidos por forma de pagamento", altura=400)
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    secao("💰 Distribuição por faixa de valor", "💰")
    col_valor = next((c for c in df_temp.columns if normalizar_col(c) == "totalpagopeloclienter"), None)
    if col_valor:
        vals = pd.to_numeric(df_temp[col_valor], errors="coerce").dropna()
        bins = [0, 25, 50, 75, 100, 150, 1000]
        labels = ["0-25", "25-50", "50-75", "75-100", "100-150", "150+"]
        df_temp["_faixa"] = pd.cut(vals, bins=bins, labels=labels)
        faixa = df_temp["_faixa"].value_counts().reindex(labels).fillna(0)
        fig = go.Figure(data=[go.Bar(x=faixa.index.astype(str), y=faixa.values, marker_color="#3b82f6")])
        fig.update_layout(title="Pedidos por faixa de valor (R$)", xaxis_title="Faixa", yaxis_title="Pedidos",
                          template="plotly_white", height=400, margin=dict(t=60, b=40, l=60, r=40))
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    secao("👥 Clientes", "👥")
    st.info("O iFood não disponibiliza identificador confiável do cliente nestes relatórios, portanto métricas de recorrência/retenção não são calculáveis para evitar dados inventados.", icon="ℹ️")

    rodape()


# ===========================================================================
# MÓDULO 6 — LOGÍSTICA E OPERAÇÃO
# ===========================================================================
def modulo_logistica(dados, filtros):
    top_header()
    df_cruzado = dados.get("cruzado") if dados else None
    if df_cruzado is None or df_cruzado.empty:
        st.info("Importe os Relatórios de Pedidos e Logística para ver esta análise.", icon="ℹ️")
        rodape()
        return

    ml = metricas_logistica(df_cruzado)

    secao("⏱️ Indicadores de eficiência", "⏱️")
    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        kpi_premium("Pedidos com logística", fmt_numero(ml.get("pedidos_com_logistica", 0)), "📦", "padrao")
    with c2:
        kpi_premium("Preparo médio", f"{ml.get('tempo_preparo_medio', 0):.1f} min" if ml.get("tempo_preparo_medio") else "N/D", "👨‍🍳", "operacao")
    with c3:
        kpi_premium("Entrega média", f"{ml.get('tempo_entrega_medio', 0):.1f} min" if ml.get("tempo_entrega_medio") else "N/D", "🚚", "operacao")
    with c4:
        kpi_premium("Atraso médio", f"{ml.get('atraso_medio', 0):.1f} min" if ml.get("atraso_medio") else "N/D", "⚠️", "cancelamento")

    c5, c6 = st.columns(2, gap="small")
    with c5:
        kpi_premium("Pedidos atrasados", fmt_numero(ml.get("pedidos_atrasados", 0)), "📉", "padrao")
    with c6:
        kpi_premium("Taxa de atraso", fmt_percentual(ml.get("taxa_atraso", 0)), "📊", "padrao")

    st.divider()
    secao("🔗 Preparo vs. Entrega", "🔗")
    card(criar_grafico_logistica(df_cruzado), "Relação preparo×entrega indisponível.")

    st.divider()
    secao("⚠️ Motivos de cancelamento (logística)", "⚠️")
    motivos = ml.get("motivos_cancelamento", {})
    if motivos:
        st.write(motivos)
    else:
        st.info("Não há motivos de cancelamento registrados nos dados de logística.", icon="ℹ️")

    st.caption("Correlação ≠ causalidade: atrasos podem estar ligados ao preparo, à alocação do entregador ou a fatores externos. Os dados de logística cobrem apenas o período do relatório (ex.: 02–08/12).")
    rodape()


# ===========================================================================
# MÓDULO 7 — INTELIGÊNCIA COMERCIAL
# ===========================================================================
def modulo_inteligencia(dados, filtros):
    top_header()
    secao("🚨 Alertas inteligentes", "🚨")
    alertas = gerar_alertas(dados) if dados else []
    resumo = resumo_alertas(alertas)
    c1, c2, c3, c4, c5 = st.columns(5, gap="small")
    with c1:
        kpi_premium("Total", fmt_numero(resumo["total"]), "📋", "padrao")
    with c2:
        kpi_premium("Críticas", fmt_numero(resumo["critica"]), "🔴", "cancelamento")
    with c3:
        kpi_premium("Altas", fmt_numero(resumo["alta"]), "🟠", "padrao")
    with c4:
        kpi_premium("Médias", fmt_numero(resumo["media"]), "🟡", "padrao")
    with c5:
        kpi_premium("Baixas", fmt_numero(resumo["baixa"]), "🟢", "padrao")

    if alertas:
        for a in alertas:
            render_alerta_enriquecido(a)
    else:
        st.success("Nenhum alerta ativo.", icon="✅")

    st.divider()
    secao("💡 Oportunidades de vendas", "🚀")
    ops = identificar_oportunidades(dados) if dados else []
    if ops:
        for op in ops:
            insight_card(op["titulo"], op["evidencia"], op["acao"], "🟢", "cross_sell")
    else:
        st.info("Importe os relatórios para ver oportunidades automáticas.", icon="ℹ️")

    st.divider()
    secao("🔎 Insights automáticos (cardápio)", "🔎")
    blocos = dados.get("blocos") if dados else {}
    blocos_f = filtrar_blocos(blocos, filtros["lojas"], filtros["estado"], filtros["cidade"], filtros["periodo"])
    insights = gerar_insights(blocos_f)
    if insights:
        tipo_emoji = {"gargalo": "🔴", "margem": "🟠", "cross_sell": "🟢"}
        for ins in insights:
            classe = ins["tipo"]
            emoji = tipo_emoji.get(classe, "⚪")
            insight_card(ins["titulo"], ins["texto"], ins["acao"], emoji, classe)
    else:
        st.info("Nenhum insight automático gerado para os dados informados.", icon="ℹ️")

    rodape()


# ===========================================================================
# MÓDULO 8 — CONSULTOR IA
# ===========================================================================
def modulo_consultor(dados, filtros):
    top_header()
    secao("🤖 Consultor IA — Inteligência Comercial", "🤖")
    st.caption("Recomendações personalizadas com diagnóstico, evidência, prioridade e forma de medir o resultado.")

    if dados is None:
        st.info("Importe os relatórios para ativar o Consultor IA.", icon="ℹ️")
        rodape()
        return

    comparacao = None
    recs_input = dict(dados)
    recs_input["comparacao"] = comparacao
    recs = gerar_recomendacoes(recs_input)

    # Modo explicação simples
    modo_simples = modo_explicacao_simples()

    secao("🏆 As 3 ações mais importantes agora", "🏆")
    top3 = top_3_acoes(recs)
    if top3:
        cols = st.columns(3)
        prioridade_cor = {"Crítica": "alerta-card critica", "Alta": "alerta-card alta", "Média": "alerta-card media", "Baixa": "alerta-card baixa"}
        for i, r in enumerate(top3):
            with cols[i]:
                cls = prioridade_cor.get(r["prioridade"], "alerta-card baixa")
                cor = CORES_PRIORIDADE.get(r["prioridade"], "#94a3b8")
                diagnostico = reescrever_em_simples(r["diagnostico"]) if modo_simples else r["diagnostico"]
                evidencia = reescrever_em_simples(r["evidencia"]) if modo_simples else r["evidencia"]
                acao = reescrever_em_simples(r["acao"]) if modo_simples else r["acao"]
                st.markdown(
                    f"""
                    <div class="{cls}" style="border-left-color:{cor}">
                        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:0.5rem">
                            <div class="insight-titulo" style="font-size:0.9rem">#{i+1} · {r["prioridade"]}</div>
                            <span class="badge-prioridade {r['prioridade'].lower()}">{r["prioridade"]}</span>
                        </div>
                        <div class="insight-premium-titulo" style="font-size:0.95rem">{r["titulo"]}</div>
                        <div style="font-size:0.8rem;color:var(--texto-suave);margin:0.3rem 0"><b>Diagnóstico:</b> {diagnostico}</div>
                        <div style="font-size:0.8rem;color:var(--texto-suave);margin:0.3rem 0"><b>Evidência:</b> {evidencia}</div>
                        <div class="insight-premium-acao" style="margin-top:0.5rem">▶ {acao}</div>
                        <div style="font-size:0.75rem;color:var(--texto-suave);margin-top:0.4rem"><b>Medição:</b> {r["medicao"]}</div>
                        <div style="font-size:0.75rem;color:var(--texto-suave)"><b>Impacto:</b> {r["impacto"]}</div>
                        <div style="font-size:0.7rem;color:var(--texto-suave);font-style:italic;margin-top:0.3rem">Premissa: {r["premissa"]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    else:
        st.info("Nenhuma recomendação gerada com os dados atuais.", icon="ℹ️")

    st.divider()
    secao("📋 Todas as recomendações", "📋")
    if recs:
        tipo_emoji = {"fato": "✅", "hipotese": "❓", "recomendacao": "💡", "projecao": "🔮"}
        for r in recs:
            emoji = tipo_emoji.get(r["tipo"], "📄")
            classe = f"insight-card {r['prioridade'].lower()}"
            cor = CORES_PRIORIDADE.get(r["prioridade"], "#94a3b8")
            diagnostico = reescrever_em_simples(r["diagnostico"]) if modo_simples else r["diagnostico"]
            evidencia = reescrever_em_simples(r["evidencia"]) if modo_simples else r["evidencia"]
            acao = reescrever_em_simples(r["acao"]) if modo_simples else r["acao"]
            st.markdown(
                f"""
                <div class="{classe}" style="border-left-color:{cor}">
                    <div style="display:flex;gap:0.5rem;align-items:flex-start;margin-bottom:0.3rem">
                        <span style="font-size:1rem">{emoji}</span>
                        <span class="badge-prioridade {r['prioridade'].lower()}" style="font-size:0.65rem">{r["prioridade"]}</span>
                        <span style="font-size:0.65rem;color:var(--texto-suave);background:var(--fundo-secundario);padding:0.1rem 0.4rem;border-radius:4px">{r.get('categoria','')}</span>
                    </div>
                    <div class="insight-premium-titulo" style="font-size:0.95rem">{r["titulo"]}</div>
                    <div style="font-size:0.8rem;color:var(--texto-suave);margin:0.2rem 0"><b>Diagnóstico:</b> {diagnostico}</div>
                    <div style="font-size:0.8rem;color:var(--texto-suave);margin:0.2rem 0"><b>Evidência:</b> {evidencia}</div>
                    <div style="font-size:0.8rem;color:var(--texto-suave);margin:0.2rem 0"><b>Indicador:</b> {r["indicador"]} · <b>Oportunidade:</b> {r["oportunidade"]}</div>
                    <div class="insight-premium-acao" style="margin-top:0.4rem">▶ {acao}</div>
                    <div style="font-size:0.75rem;color:var(--texto-suave);margin-top:0.3rem"><b>Medição:</b> {r["medicao"]} · <b>Impacto:</b> {r["impacto"]}</div>
                    <div style="font-size:0.7rem;color:var(--texto-suave);font-style:italic">Premissa: {r["premissa"]}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("Nenhuma recomendação disponível.", icon="ℹ️")

    st.divider()
    secao("ℹ️ Como interpretar", "ℹ️")
    st.markdown(
        "- **Fato comprovado**: diretamente observável nos dados.\n"
        "- **Hipótese**: interpretação que precisa de confirmação.\n"
        "- **Recomendação**: ação sugerida com base na evidência.\n"
        "- **Projeção**: estimativa futura (não usada sem base histórica suficiente).\n"
        "Toda estimativa financeira informa suas premissas e incertezas; não são previsões garantidas."
    )

    rodape()


# ===========================================================================
# MÓDULO 9 — QUALIDADE E ATUALIZAÇÃO DOS DADOS
# ===========================================================================
def modulo_qualidade(dados):
    top_header()
    secao("📥 Importar / atualizar relatórios", "📥")
    st.caption("Substitua ou adicione arquivos Excel. O sistema reconhece o tipo automaticamente e evita importações duplicadas.")
    arquivos = st.file_uploader(
        "Selecionar relatórios do iFood (Excel/CSV)",
        type=["xlsx", "csv"],
        accept_multiple_files=True,
        key="uploader_qualidade",
        label_visibility="collapsed",
    )
    if arquivos:
        chave = tuple(sorted(a.name for a in arquivos))
        if st.session_state.get("qualidade_chave") != chave:
            with st.spinner("Validando e importando..."):
                try:
                    dados_novos = processar_multiplos_arquivos(arquivos)
                    st.session_state.dados = dados_novos
                    st.session_state.qualidade_chave = chave
                    st.success(f"{len(arquivo)} arquivo(s) importado(s) com sucesso.", icon="✅")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Erro ao importar: {exc}", icon="❌")

    st.divider()
    secao("📋 Relatórios carregados atualmente", "📋")
    if dados and dados.get("arquivos"):
        for nome in dados["arquivos"]:
            st.markdown(f"• {nome}")
    else:
        st.info("Nenhum relatório carregado.", icon="ℹ️")

    st.divider()
    secao("🔎 Controle de qualidade por arquivo", "🔎")
    if dados and dados.get("qualidades"):
        for q in dados["qualidades"]:
            status = "✅ Válido" if q["valido"] else "❌ Inválido"
            with st.expander(f"{q['arquivo']} — {status} ({q['registros_validos']}/{q['registros_lidos']} registros válidos)"):
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.metric("Registros lidos", q["registros_lidos"])
                    st.metric("Registros válidos", q["registros_validos"])
                with c2:
                    st.metric("Duplicados removidos", q["registros_duplicados"])
                    st.metric("Com nulos", q["registros_com_nulos"])
                with c3:
                    st.metric("Tipo", q["tipo"].title())
                    st.write(f"Período: {q.get('data_inicio','-')} a {q.get('data_fim','-')}")
                if q["colunas_ausentes"]:
                    st.warning("Colunas ausentes: " + ", ".join(q["colunas_ausentes"]), icon="⚠️")
                if q["avisos"]:
                    for aviso in q["avisos"]:
                        st.info(aviso, icon="ℹ️")
                if q["erros"]:
                    for erro in q["erros"]:
                        st.error(erro, icon="❌")
    else:
        st.info("Nenhum resultado de qualidade disponível.", icon="ℹ️")

    st.divider()
    secao("🔗 Cruzamento Pedidos × Logística", "🔗")
    if dados and dados.get("estatisticas_cruzamento"):
        est = dados["estatisticas_cruzamento"]
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Pedidos", est.get("pedidos", 0))
        with c2:
            st.metric("Registros de logística", est.get("logistica", 0))
        with c3:
            st.metric("Com correspondência", est.get("com_match", 0))
        st.caption("O cruzamento usa o ID COMPLETO DO PEDIDO. O valor financeiro vem do relatório de Pedidos; o operacional, do de Logística. Não há duplicação de faturamento.")
    else:
        st.info("Importe Pedidos e Logística para ver o cruzamento.", icon="ℹ️")

    rodape()


# ===========================================================================
# NAVEGAÇÃO PRINCIPAL
# ===========================================================================
def main():
    _inicializar_estado()
    st.markdown(gerar_css(st.session_state.tema), unsafe_allow_html=True)

    # Fix viewport for accessibility - remove user-scalable=no to allow zoom
    st.markdown(
        """
        <script>
            // Fix viewport meta tag for accessibility
            var viewport = document.querySelector('meta[name="viewport"]');
            if (viewport) {
                viewport.setAttribute('content', 'width=device-width, initial-scale=1.0');
            }
        </script>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown(
            '<div style="padding:0.5rem 0 1rem 0">'
            '<div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:0.5rem">'
            '<div style="width:32px;height:32px;background:var(--cor-primaria);border-radius:8px;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:800">IF</div>'
            '<div style="font-weight:700;color:var(--texto);font-size:1.1rem">iFood Intelligence Pro</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.divider()
        dados = st.session_state.dados
        sidebar_upload()
        if dados:
            filtros = sidebar_filtros(dados)
        else:
            filtros = {}
        st.divider()
        sidebar_navegacao()
        st.divider()
        # Botão de exportar resumo executivo
        if dados:
            from recommendations import gerar_recomendacoes
            from alerts import gerar_alertas
            recomendacoes = gerar_recomendacoes(dados) if dados else []
            alertas = gerar_alertas(dados) if dados else []
            render_botao_exportar(dados, None, recomendacoes, alertas)
        st.divider()
        st.markdown(
            f'<div style="font-size:0.75rem;color:var(--texto-suave);border-top:1px solid var(--borda);padding-top:0.5rem">'
            f"Usuário: {st.session_state.usuario}<br>Tema: {st.session_state.tema.title()}"
            f"</div>",
            unsafe_allow_html=True,
        )

    if not dados:
        pagina_inicial()
        return

    # Onboarding guiado (primeira importação)
    if render_onboarding(dados):
        return

    # Roteamento por módulo.
    modulo = st.session_state.modulo
    if modulo == MODULOS[0]:
        modulo_executivo(dados, filtros)
    elif modulo == MODULOS[1]:
        modulo_vendas(dados, filtros)
    elif modulo == MODULOS[2]:
        modulo_cardapio(dados, filtros)
    elif modulo == MODULOS[3]:
        modulo_produtos(dados, filtros)
    elif modulo == MODULOS[4]:
        modulo_pedidos(dados, filtros)
    elif modulo == MODULOS[5]:
        modulo_logistica(dados, filtros)
    elif modulo == MODULOS[6]:
        modulo_inteligencia(dados, filtros)
    elif modulo == MODULOS[7]:
        modulo_consultor(dados, filtros)
    elif modulo == MODULOS[8]:
        modulo_qualidade(dados)


if __name__ == "__main__":
    main()
