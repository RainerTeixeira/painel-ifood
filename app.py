# -*- coding: utf-8 -*-
import streamlit as st

from config import gerar_css
from etl import processar_dados
from filters import _opcoes_colunas, filtrar_blocos
from metrics import calcular_metricas, calcular_saude_negocio, _fmt_moeda
from charts import (
    criar_grafico_fundo,
    criar_grafico_faturamento_por_produto,
    montar_ranking_complementos,
    criar_grafico_complementos,
    criar_grafico_evolucao,
    criar_grafico_conversao_produto,
    criar_grafico_pedidos_produto,
    criar_grafico_complementos_por_classe,
    criar_grafico_valor_complemento,
    criar_grafico_share_promocao,
)
from insights import gerar_insights

st.set_page_config(
    page_title="Painel iFood Insights — Dashboard de Vendas",
    layout="wide",
    initial_sidebar_state="expanded",
)


def alternar_tema():
    """Alterna entre claro e escuro."""
    st.session_state.tema = "escuro" if st.session_state.tema == "claro" else "claro"


def card(fig, info=None, alt_text=None):
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, alt=alt_text)
    else:
        st.info(info or "Dados insuficientes.")
    st.markdown("</div>", unsafe_allow_html=True)


@st.fragment
def render_tab_visao_geral(blocos):
    """Aba Visão Geral - Funil e Evolução"""
    st.markdown('<div class="secao-titulo">Funil de Conversão</div>', unsafe_allow_html=True)
    fig_fundo = criar_grafico_fundo(blocos.get("funil"))
    card(fig_fundo, "Dados insuficientes para o gráfico de funil.",
         alt_text="Funil de conversão comparando período atual vs anterior: Visitas, Visualizações, Sacola, Revisão, Concluídos")
    
    st.markdown('<div class="secao-titulo">Evolução por Período</div>', unsafe_allow_html=True)
    fig_evolucao = criar_grafico_evolucao(blocos.get("funil"), blocos.get("itens"))
    card(fig_evolucao, "Evolução indisponível (arquivo com um único período).",
         alt_text="Evolução dos pedidos concluídos por período ao longo do tempo")


@st.fragment
def render_tab_produtos(blocos):
    """Aba Produtos - Faturamento, Conversão, Pedidos, Share Promoção"""
    p1, p2 = st.columns(2, gap="medium")
    with p1:
        st.markdown('<div class="secao-titulo">Faturamento por Produto</div>', unsafe_allow_html=True)
        fig = criar_grafico_faturamento_por_produto(blocos.get("itens"))
        card(fig, "Dados insuficientes para faturamento por produto.",
             alt_text="Faturamento por produto (top 12), barras coloridas por percentual de vendas com promoção - verde para margem cheia, vermelho para dependência de desconto")
    with p2:
        st.markdown('<div class="secao-titulo">Conversão por Produto</div>', unsafe_allow_html=True)
        fig = criar_grafico_conversao_produto(blocos.get("itens"))
        card(fig, "Dados insuficientes para conversão por produto.",
             alt_text="Taxa de conversão por produto (top 12), barras horizontais coloridas do vermelho (baixa conversão) ao verde (alta conversão)")
    
    p3, p4 = st.columns(2, gap="medium")
    with p3:
        st.markdown('<div class="secao-titulo">Pedidos por Produto</div>', unsafe_allow_html=True)
        fig = criar_grafico_pedidos_produto(blocos.get("itens"))
        card(fig, "Dados insuficientes para pedidos por produto.",
             alt_text="Quantidade de pedidos por produto (top 12), barras coloridas pelo faturamento total")
    with p4:
        st.markdown('<div class="secao-titulo">Share: Promoção vs. Sem Promoção</div>', unsafe_allow_html=True)
        fig = criar_grafico_share_promocao(blocos.get("itens"))
        card(fig, "Dados insuficientes para share de promoção.",
             alt_text="Distribuição de vendas com e sem promoção: verde para vendas sem promoção, laranja para vendas com promoção")


@st.fragment
def render_tab_complementos(blocos, mostrar_tabela):
    """Aba Complementos - Classe, Valor, Ranking"""
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown('<div class="secao-titulo">Complementos por Classe</div>', unsafe_allow_html=True)
        fig = criar_grafico_complementos_por_classe(blocos.get("complementos"))
        card(fig, "Dados insuficientes para classe de complementos.",
             alt_text="Distribuição de pedidos por classificação de complemento: Obrigatório (azul) vs Opcional (cinza) vs Desconhecida (cinza claro)")
    with c2:
        st.markdown('<div class="secao-titulo">Valor por Complemento</div>', unsafe_allow_html=True)
        fig = criar_grafico_valor_complemento(blocos.get("complementos"))
        card(fig, "Dados insuficientes para valor por complemento.",
             alt_text="Valor total por complemento (top 12), barras horizontais coloridas pela quantidade de pedidos")
    
    st.markdown('<div class="secao-titulo">Ranking de Complementos</div>', unsafe_allow_html=True)
    df_rank = montar_ranking_complementos(blocos.get("complementos"))
    if df_rank is not None:
        fig = criar_grafico_complementos(df_rank)
        card(fig, "Dados insuficientes para o ranking.",
             alt_text="Ranking de complementos por quantidade de pedidos, barras horizontais separadas por classificação Obrigatório (azul) e Opcional (cinza)")
        if mostrar_tabela:
            st.markdown("**Ranking detalhado**")
            st.dataframe(df_rank, use_container_width=True, hide_index=True)
    else:
        st.info("Dados insuficientes para o ranking de complementos.")


@st.fragment
def render_tab_diagnostico(blocos):
    """Aba Diagnóstico - Insights automáticos"""
    st.markdown('<div class="secao-titulo">Inteligência de Negócio — Diagnóstico e Recomendações</div>', unsafe_allow_html=True)
    insights = gerar_insights(blocos)
    if not insights:
        st.info("Nenhum insight automático foi gerado para os dados informados.")
    else:
        tipo_emoji = {"gargalo": "🔴", "margem": "🟠", "cross_sell": "🟢"}
        for insight in insights:
            classe = insight["tipo"]
            emoji = tipo_emoji.get(classe, "⚪")
            st.markdown(
                f'<div class="insight-card {classe}">'
                f'<div class="insight-titulo">{emoji} {insight["titulo"]}</div>'
                f'<div class="insight-texto">{insight["texto"]}</div>'
                f'<div class="insight-acao">{insight["acao"]}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )


def main():
    if "tema" not in st.session_state:
        st.session_state.tema = "claro"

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

    st.title("🍽️ Painel de Insights — Relatório iFood")
    st.caption(
        "Dashboard interativo gerado a partir do relatório exportado do iFood "
        "(CSV ou Excel). ETL automático, KPIs executivos, visualizações "
        "interativas e diagnóstico de negócio."
    )

    arquivo = st.file_uploader(
        "Selecione o arquivo CSV ou Excel do relatório",
        type=["csv", "xlsx"],
        help="O arquivo deve conter os blocos: Funil da Loja, Itens Vendidos e Complementos.",
    )
    if arquivo is None:
        st.info("Aguardando o upload do arquivo...")
        st.stop()

    try:
        blocos = processar_dados(arquivo)
    except Exception as exc:
        st.error(f"Erro ao processar o arquivo: {exc}")
        st.stop()

    if not blocos:
        st.warning("Nenhum bloco foi identificado no arquivo.")
        st.stop()

    with st.sidebar:
        st.header("Filtros")
        st.markdown("Blocos detectados:")
        for nome in ["funil", "itens", "complementos"]:
            df_b = blocos.get(nome)
            if df_b is not None and not df_b.empty:
                st.write(f"• **{nome}**: {len(df_b)} linha(s)")
        st.divider()
        st.subheader("Tema")
        icone = "🌙" if st.session_state.tema == "claro" else "☀️"
        label = "Modo escuro" if st.session_state.tema == "claro" else "Modo claro"
        if st.button(f"{icone} {label}", key="btn_tema", use_container_width=True):
            alternar_tema()
            st.rerun()
        st.divider()
        mostrar_tabela = st.checkbox("Mostrar tabela detalhada de dados", value=False)
        st.subheader("Filtros de dados")
        lojas = st.multiselect("Loja", options=_opcoes_colunas(blocos, "Nome da Loja"))
        estado = st.selectbox("Estado", ["Todos"] + _opcoes_colunas(blocos, "Estado (UF)"))
        cidade = st.selectbox("Cidade", ["Todos"] + _opcoes_colunas(blocos, "Cidade"))
        periodo = st.selectbox("Período", ["Todos"] + _opcoes_colunas(blocos, "Período"))

    contagens_antes = {n: (len(df) if df is not None else 0) for n, df in blocos.items()}
    blocos = filtrar_blocos(blocos, lojas, estado, cidade, periodo)

    for n, df in blocos.items():
        if contagens_antes.get(n, 0) > 0 and (df is None or df.empty):
            st.warning(f"Filtro aplicado não retornou dados para o bloco '{n}'.")
    if all(df is None or df.empty for df in blocos.values()):
        st.warning("Nenhum dado corresponde aos filtros selecionados.")
        st.stop()

    metricas = calcular_metricas(blocos)

    c1, c2, c3, c4, c5 = st.columns(5, gap="small")
    with c1:
        st.metric("Faturamento Bruto Total", _fmt_moeda(metricas["faturamento"]))
    with c2:
        delta = metricas["var_concluidos"]
        st.metric(
            "Pedidos Concluídos",
            f"{metricas['concluidos']:,.0f}",
            delta=f"{delta:+.1f}% vs. anterior" if delta is not None else None,
        )
    with c3:
        st.metric("Taxa de Conversão", f"{metricas['taxa_conversao'] * 100:.2f}%")
    with c4:
        st.metric("Ticket Médio", _fmt_moeda(metricas["ticket_medio"]))
    with c5:
        dep = metricas["dep_promo"] * 100
        st.metric("Dependência de Promoções", f"{dep:.1f}%")

    score, classificacao, cor_saude = calcular_saude_negocio(metricas, blocos)
    st.markdown(
        f'<div class="saude-badge" style="background-color:{cor_saude}">'
        f"Saúde do negócio: {score:.0f}/100 — {classificacao}"
        f"</div>",
        unsafe_allow_html=True,
    )

    # Tabs com fragments independentes
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Visão Geral",
        "🛍️ Produtos",
        "➕ Complementos",
        "💡 Diagnóstico",
    ])

    with tab1:
        render_tab_visao_geral(blocos)

    with tab2:
        render_tab_produtos(blocos)

    with tab3:
        render_tab_complementos(blocos, mostrar_tabela)

    with tab4:
        render_tab_diagnostico(blocos)

    if mostrar_tabela:
        st.markdown('<div class="secao-titulo">Dados Detalhados (blocos extraídos)</div>', unsafe_allow_html=True)
        for nome, df in blocos.items():
            with st.expander(f"Bloco: {nome.title()} ({len(df)} linhas)"):
                st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown('<div class="rodape">Dashboard iFood Insights · ETL automático · Streamlit + Pandas + Plotly</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()