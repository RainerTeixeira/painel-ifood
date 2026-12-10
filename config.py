# -*- coding: utf-8 -*-
"""Gera CSS completo para o tema solicitado - versão sem variáveis CSS para compatibilidade Streamlit."""
import unicodedata
from typing import Any, Dict, List, Optional

import plotly.graph_objects as go


# ========================== TIPOS DE RELATÓRIO ==========================
RELATORIO_VENDAS = "vendas"
RELATORIO_CARDAPIO = "cardapio"
RELATORIO_LOGISTICA = "logistica"
RELATORIO_PEDIDOS = "pedidos"

RELATORIO_NOMES = {
    RELATORIO_VENDAS: "Relatório de Vendas",
    RELATORIO_CARDAPIO: "Relatório de Cardápio",
    RELATORIO_LOGISTICA: "Relatório de Logística",
    RELATORIO_PEDIDOS: "Relatório de Pedidos",
}

# Assinatura de colunas para identificar cada tipo de relatório (normalizado).
RELATORIO_ASSINATURAS = {
    RELATORIO_VENDAS: {"totaldevendaspedidos", "valortotaldavendas", "ticketmedio", "novosclientes"},
    RELATORIO_CARDAPIO: {"nomedoitem", "classificacao", "concluidosperiodoanterior"},
    RELATORIO_LOGISTICA: {"idcompletodopedido", "dataehoradopedido", "tempodepreparodopedidomin", "tempodaentregarealizadamin"},
    RELATORIO_PEDIDOS: {"idcompletodopedido", "dataehoradopedido", "valordositensr", "totalpagopeloclienter", "valorporliquido"},
}

# Colunas canônicas do relatório de Pedidos (financeiro por pedido).
COLUNAS_PEDIDOS = [
    "ID COMPLETO DO PEDIDO", "NOME DA LOJA", "ID DA LOJA", "DATA E HORA DO PEDIDO",
    "TURNO", "ID CURTO DO PEDIDO", "STATUS FINAL DO PEDIDO", "VALOR DOS ITENS (R$)",
    "TOTAL PAGO PELO CLIENTE (R$)", "TAXA DE ENTREGA PAGA PELO CLIENTE (R$)",
    "INCENTIVO PROMOCIONAL DO IFOOD (R$)", "INCENTIVO PROMOCIONAL DA LOJA (R$)",
    "INCENTIVO PROMOCIONAL DA REDE (R$)", "TAXA DE SERVIÇO (R$)",
    "TAXAS E COMISSOES (R$)", "VALOR LÍQUIDO (R$)", "FORMA DE PAGAMENTO",
    "TIPO DE ENTREGA", "PRODUTO LOGÍSTICO", "CANAL DE VENDA",
]

# Colunas canônicas do relatório de Logística (operacional por pedido).
COLUNAS_LOGISTICA = [
    "MARCA DA LOJA", "NOME DA LOJA", "ID DA LOJA", "ID COMPLETO DO PEDIDO",
    "ID CURTO DO PEDIDO", "ID DO PEDIDO NA INTEGRADORA", "DATA E HORA DO PEDIDO",
    "TURNO", "SERVIÇO LOGÍSTICO", "AGRUPAMENTO DE ROTA", "PRIORIDADE DO PEDIDO",
    "STATUS FINAL DO PEDIDO", "CÓDIGO DO CANCELAMENTO", "MOTIVO DO CANCELAMENTO",
    "TEMPO DE PREPARO DO PEDIDO (MIN)", "TEMPO DE ALOCAÇÃO DO ENTREGADOR (MIN)",
    "TEMPO DE ACIONAMENTO DO BOTÃO PRONTO (MIN)", "TEMPO DO ENTREGADOR À CAMINHO DA LOJA (MIN)",
    "TEMPO GLOBAL DO ENTREGADOR ESPERANDO NA LOJA (MIN)",
    "TEMPO DO ENTREGADOR À CAMINHO DO CLIENTE (MIN)",
    "TEMPO DO ENTREGADOR ESPERANDO NO CLIENTE (MIN)",
    "TEMPO PROMETIDO DE ENTREGA (MIN)", "TEMPO DA ENTREGA REALIZADA (MIN)",
    "TEMPO DE ATRASO EM RELAÇÃO AO TEMPO PROMETIDO DE ENTREGA (MIN)",
    "DISTÂNCIA PERCORRIDA ATÉ O CLIENTE (KM)",
    "DISTÂNCIA CONSIDERADA NA COTAÇÃO (APENAS SOB DEMANDA)",
    "TAXA DE ENTREGA PAGA PELO CLIENTE (R$)",
    "FRETE COBRADO DO RESTAURANTE (APENAS SOB DEMANDA)",
    "VALOR TOTAL DOS ITENS DO PEDIDO (R$)",
]

# Colunas do resumo de Vendas (agregado).
COLUNAS_VENDAS = [
    "Período", "Marca", "Serviço", "Logística", "Id da loja", "Nome da loja",
    "Estado (UF)", "Cidade", "Total de vendas (pedidos)", "Valor total de vendas",
    "Taxa de entrega", "Ticket médio", "Novos clientes",
]

# Colunas do Cardápio (blocos: funil, itens, complementos)
COLUNAS_BLOCO = {
    "funil": ["Período", "Visitas", "Visualizações", "Adicionaram ao carrinho", "Revisão do pedido", "Pedidos concluídos"],
    "itens": ["Período", "Nome do item", "Classificação", "Categoria", "Preço médio (R$)", "Quantidade", "Pedidos",
              "Faturamento (R$)", "Participação faturamento (%)", "Pedidos com promoção", "Conversão (%)"],
    "complementos": ["Período", "Nome do complemento", "Tipo", "Pedidos", "Faturamento (R$)", "Participação faturamento (%)"],
}

def normalizar_col(nome: Any) -> str:
    if nome is None:
        return ""
    s = unicodedata.normalize("NFKD", str(nome))
    return "".join(ch for ch in s if ch.isalnum()).lower()


MAPEAMENTO_COLUNAS = {
    bloco: {normalizar_col(c): c for c in cols}
    for bloco, cols in COLUNAS_BLOCO.items()
}

# Mapeamento para relatórios de pedido/logística/vendas (chave normalizada -> nome original).
MAPEAMENTO_PEDIDOS = {normalizar_col(c): c for c in COLUNAS_PEDIDOS}
MAPEAMENTO_LOGISTICA = {normalizar_col(c): c for c in COLUNAS_LOGISTICA}
MAPEAMENTO_VENDAS = {normalizar_col(c): c for c in COLUNAS_VENDAS}


# ========================== NOMES CANÔNICOS INTERNOS ==========================
COL_PEDIDO_ID = "id_pedido"
COL_PEDIDO_DATA = "data_pedido"
COL_PEDIDO_STATUS = "status_pedido"
COL_PEDIDO_VALOR_ITENS = "valor_itens"
COL_PEDIDO_TOTAL_PAGO = "total_pago_cliente"
COL_PEDIDO_TAXA_ENTREGA = "taxa_entrega_cliente"
COL_PEDIDO_VALOR_LIQUIDO = "valor_liquido"
COL_PEDIDO_FORMA_PAGTO = "forma_pagamento"
COL_PEDIDO_TIPO_ENTREGA = "tipo_entrega"
COL_PEDIDO_INCENTIVO_IFOOD = "incentivo_ifood"
COL_PEDIDO_INCENTIVO_LOJA = "incentivo_loja"
COL_PEDIDO_INCENTIVO_REDE = "incentivo_rede"
COL_PEDIDO_TAXA_SERVICO = "taxa_servico"
COL_PEDIDO_TAXAS_COMISSOES = "taxas_comissoes"

COL_LOG_PREPARO = "tempo_preparo_min"
COL_LOG_ENTREGA_REAL = "tempo_entrega_real_min"
COL_LOG_ENTREGA_PROMETIDO = "tempo_entrega_prometido_min"
COL_LOG_ATRASO = "atraso_min"
COL_LOG_DISTANCIA = "distancia_km"
COL_LOG_TAXA_ENTREGA = "taxa_entrega_cliente_log"
COL_LOG_VALOR_ITENS = "valor_itens_log"
COL_LOG_STATUS = "status_pedido"
COL_LOG_MOTIVO_CANCELAMENTO = "motivo_cancelamento"

COL_ITEM_PRODUTO = "produto"
COL_ITEM_CATEGORIA = "categoria"
COL_ITEM_PEDIDOS = "pedidos"
COL_ITEM_QUANTIDADE = "quantidade"
COL_ITEM_VALOR = "valor_total"
COL_ITEM_PROMO_QTD = "qtd_promocao"
COL_ITEM_VISITAS = "visitas"

COL_COMPLEMENTO_NOME = "complemento"
COL_COMPLEMENTO_CLASSE = "classificacao"
COL_COMPLEMENTO_PEDIDOS = "pedidos"
COL_COMPLEMENTO_VALOR = "valor_total"


# ========================== CORES POR TEMA ==========================
CORES_CLARO = {
    "cor_primaria": "#2563eb",
    "cor_primaria_escuro": "#1d4ed8",
    "cor_sucesso": "#16a34a",
    "cor_alerta": "#ea580c",
    "cor_perigo": "#dc2626",
    "fundo": "#f8fafc",
    "fundo_secundario": "#f1f5f9",
    "card": "#ffffff",
    "texto": "#0f172a",
    "texto_suave": "#64748b",
    "borda": "#e2e8f0",
    "sombra": "0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03)",
}

CORES_ESCURO = {
    "cor_primaria": "#3b82f6",
    "cor_primaria_escuro": "#60a5fa",
    "cor_sucesso": "#4ade80",
    "cor_alerta": "#fb923c",
    "cor_perigo": "#f87171",
    "fundo": "#0f172a",
    "fundo_secundario": "#1e293b",
    "card": "#1e293b",
    "texto": "#f8fafc",
    "texto_suave": "#94a3b8",
    "borda": "#334155",
    "sombra": "0 4px 6px -1px rgba(0, 0, 0, 0.3), 0 2px 4px -1px rgba(0, 0, 0, 0.2)",
}


# ========================== CONSTANTES DE UI ==========================
ICONES_MODULOS = {
    "🏠 Dashboard executivo": "📊",
    "📈 Inteligência de vendas": "💰",
    "🍽️ Engenharia de cardápio": "🍽️",
    "📦 Produtos e categorias": "📦",
    "🛒 Pedidos e clientes": "🛒",
    "🚚 Logística e operação": "🚚",
    "🧠 Inteligência comercial": "🧠",
    "🤖 Consultor IA": "🤖",
    "📊 Qualidade e atualização dos dados": "📋",
}

CORES_PRIORIDADE = {
    "Crítica": "#dc2626",
    "Alta": "#ea580c",
    "Média": "#f59e0b",
    "Baixa": "#16a34a",
}

COR_PRIMARIA = CORES_CLARO["cor_primaria"]
COR_TEXTO = CORES_CLARO["texto"]
COR_SUCESSO = CORES_CLARO["cor_sucesso"]
COR_ALERTA = CORES_CLARO["cor_alerta"]
COR_PERIGO = CORES_CLARO["cor_perigo"]


CORES_PRIORIDADE = {
    "Crítica": "#dc2626",
    "Alta": "#ea580c",
    "Média": "#f59e0b",
    "Baixa": "#16a34a",
}

COR_PRIMARIA = CORES_CLARO["cor_primaria"]
COR_TEXTO = CORES_CLARO["texto"]
COR_SUCESSO = CORES_CLARO["cor_sucesso"]
COR_ALERTA = CORES_CLARO["cor_alerta"]
COR_PERIGO = CORES_CLARO["cor_perigo"]


# ========================== CONSTANTES ADICIONAIS PARA ET/DATA_QUALITY ==========================
# Palavras-chave para detectar bebidas
PALAVRAS_BEBIDA = ("bebida", "suco", "refrigerante", "cerveja", "vinho")

# Assinaturas para identificar blocos do cardápio
ASSINATURAS = {
    "funil": "concluidosperiodoanterior",
    "itens": "nomedoitem",
    "complementos": "classificacao",
}

# Etapas do funil
ETAPAS_FUNIL = ["Visitas", "Visualizações", "Sacola", "Revisão", "Concluídos"]

# Colunas do funil (período anterior)
COLUNAS_FUNIL_ATRAS = {
    "Visitas": "Visitas período anterior",
    "Visualizações": "Visualizações período anterior",
    "Sacola": "Sacola período anterior",
    "Revisão": "Revisão período anterior",
    "Concluídos": "Concluidos período anterior",
}

# Limiares para alertas
LIMIARES_ALERTA = {
    "queda_faturamento_pct": -15.0,
    "queda_pedidos_pct": -15.0,
    "aumento_cancelamentos_pct": 20.0,
    "atraso_entrega_min": 10.0,
    "preparo_medio_max_min": 45.0,
    "taxa_cancelamento_max_pct": 10.0,
    "participacao_produto_min_pct": 2.0,
}

# Prioridades
CLASSIFICACAO_PRIORIDADE = ["Crítica", "Alta", "Média", "Baixa"]

# Limites para engenharia de cardápio
MENUS_ENGINEERING_LIMITES = {
    "popularidade_alta_percentil": 0.66,
    "margem_alta_percentil": 0.66,
}

# Funções auxiliares para ETL
def normalizar_classe(valor: Any) -> str:
    if valor is None:
        return "Desconhecida"
    s = str(valor).strip().lower()
    if "opcional" in s:
        return "Opcional"
    if "obrig" in s:
        return "Obrigatório"
    return s if s else "Desconhecida"


def _e_bebida(nome: Any) -> bool:
    s = str(nome).strip().lower()
    return any(p in s for p in PALAVRAS_BEBIDA)


def _chaves_da_linha(linha) -> set:
    chaves = set()
    for v in linha:
        if v is None:
            continue
        k = normalizar_col(v)
        if k:
            chaves.add(k)
    return chaves


def _e_cabecalho(linha, bloco: str) -> bool:
    chaves = _chaves_da_linha(linha)
    return ASSINATURAS[bloco] in chaves


def _mapear_colunas(cabecalho, bloco: str) -> List[str]:
    colunas = []
    for v in cabecalho:
        k = normalizar_col(v)
        if k in MAPEAMENTO_COLUNAS[bloco]:
            colunas.append(MAPEAMENTO_COLUNAS[bloco][k])
        else:
            colunas.append(str(v))
    return colunas


# ========================== FUNÇÕES AUXILIARES ==========================
def _configurar_grafico(
    fig: go.Figure,
    *,
    titulo: str,
    altura: int = 520,
    eixo_y: Optional[str] = None,
    eixo_x: Optional[str] = None,
    legend_title: Optional[str] = None,
    margem_esquerda: int = 60,
) -> None:
    fig.update_layout(
        title=dict(text=titulo, x=0.5, xanchor="center", font=dict(size=16)),
        template="plotly_white",
        margin=dict(t=80, b=40, l=margem_esquerda, r=40),
        height=altura,
    )
    if eixo_y is not None:
        fig.update_yaxes(title_text=eixo_y)
    if eixo_x is not None:
        fig.update_xaxes(title_text=eixo_x)
    if legend_title is not None:
        fig.update_layout(legend=dict(title=dict(text=legend_title)))


def tema_plotly(tema: str = "claro") -> dict:
    c = CORES_ESCURO if tema == "escuro" else CORES_CLARO
    return {
        "paper_bgcolor": c["card"],
        "plot_bgcolor": c["card"],
        "font": {"color": c["texto"], "family": "Inter, system-ui, sans-serif"},
        "title": {"font": {"color": c["texto"], "size": 16}},
        "xaxis": {
            "gridcolor": c["borda"],
            "linecolor": c["borda"],
            "tickcolor": c["texto_suave"],
            "title": {"font": {"color": c["texto_suave"], "size": 12}},
        },
        "yaxis": {
            "gridcolor": c["borda"],
            "linecolor": c["borda"],
            "tickcolor": c["texto_suave"],
            "title": {"font": {"color": c["texto_suave"], "size": 12}},
        },
        "legend": {
            "bgcolor": c["card"],
            "bordercolor": c["borda"],
            "font": {"color": c["texto"]},
        },
        "margin": {"t": 60, "b": 40, "l": 60, "r": 20},
    }


def gerar_css(tema: str = "claro") -> str:
    """Retorna o CSS completo para o tema solicitado ('claro' ou 'escuro').
    
    Versão sem variáveis CSS para compatibilidade total com Streamlit.
    As cores são inlinadas diretamente nas regras.
    """
    c = CORES_ESCURO if tema == "escuro" else CORES_CLARO
    
    # Cores de texto fixas para garantir legibilidade em ambos os temas
    texto_claro = "#f8fafc"
    texto_escuro = "#0f172a"
    texto_suave_claro = "#cbd5e1"
    texto_suave_escuro = "#64748b"

    return f"""
<style>
    /* Preload hints for fonts - improves text rendering performance */
    <link rel="preconnect" href="https://fonts.googleapis.com" crossorigin>
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap">
    
    /* Ensure font-display: swap for all @font-face rules */
    @font-face {{
        font-family: 'Inter';
        font-display: swap;
        src: local('Inter'), url('https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuLyfAZ9hiJ-Ek-_EeA.woff2') format('woff2');
        unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+2000-206F, U+2074, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
    }}

    /* ========== BASE ========== */
    .stApp {{
        background-color: {c['fundo']} !important;
        color: {c['texto']} !important;
        transition: background-color 0.3s ease, color 0.3s ease;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    }}
    .stApp [data-testid="stAppViewContainer"] {{
        background-color: {c['fundo']} !important;
    }}
    .stApp [data-testid="stHeader"] {{
        background-color: {c['fundo']} !important;
    }}
    .stApp [data-testid="stToolbar"] {{
        background-color: {c['fundo']} !important;
    }}

    h1, h2, h3, h4, h5, h6 {{
        color: {c['texto']} !important;
        font-weight: 700;
        letter-spacing: -0.02em;
    }}
    p, div, span, label {{
        color: {c['texto']} !important;
    }}
    .stMarkdown, .stText, .stCaption {{
        color: {c['texto']} !important;
    }}

    /* ========== HEADER / TÍTULO ========== */
    .header {{
        padding: 1.5rem 0 1rem 0;
    }}
    .header h1 {{
        font-size: 1.75rem;
        margin: 0 0 0.25rem 0;
        color: {c['texto']} !important;
    }}
    .header p {{
        color: {c['texto_suave']} !important;
        margin: 0;
        font-size: 0.95rem;
    }}

    /* ========== SIDEBAR ========== */
    [data-testid="stSidebar"] {{
        background-color: {c['card']} !important;
        border-right: 1px solid {c['borda']} !important;
        color: {c['texto']} !important;
    }}
    [data-testid="stSidebar"] * {{
        color: {c['texto']} !important;
    }}
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{
        color: {c['texto']} !important;
    }}
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stMultiSelect label,
    [data-testid="stSidebar"] .stTextInput label,
    [data-testid="stSidebar"] .stNumberInput label {{
        color: {c['texto']} !important;
    }}

    /* ========== BOTÕES ========== */
    .stButton > button {{
        background-color: {c['card']} !important;
        border: 1px solid {c['borda']} !important;
        color: {c['texto']} !important;
        border-radius: 8px !important;
        padding: 0.5rem 1rem !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }}
    .stButton > button:hover {{
        border-color: {c['cor_primaria']} !important;
        color: {c['cor_primaria']} !important;
    }}
    .stButton > button[kind="primary"] {{
        background-color: {c['cor_primaria']} !important;
        border-color: {c['cor_primaria']} !important;
        color: white !important;
    }}
    .stButton > button[kind="primary"]:hover {{
        background-color: {c['cor_primaria_escuro']} !important;
        border-color: {c['cor_primaria_escuro']} !important;
    }}

    /* ========== INPUTS ========== */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div > div,
    .stMultiSelect > div > div > div,
    .stDateInput > div > div > input {{
        background-color: {c['card']} !important;
        border: 1px solid {c['borda']} !important;
        color: {c['texto']} !important;
        border-radius: 8px !important;
    }}
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus {{
        border-color: {c['cor_primaria']} !important;
        box-shadow: 0 0 0 2px {c['cor_primaria']}33 !important;
    }}

    /* ========== METRICS / KPIs ========== */
    [data-testid="stMetric"] {{
        background-color: {c['card']} !important;
        border: 1px solid {c['borda']} !important;
        border-radius: 12px !important;
        padding: 1rem !important;
    }}
    [data-testid="stMetric"] > div {{
        color: {c['texto']} !important;
    }}
    [data-testid="stMetricLabel"] {{
        color: {c['texto_suave']} !important;
    }}
    [data-testid="stMetricValue"] {{
        color: {c['texto']} !important;
    }}

    /* ========== DATAFRAME / TABLES ========== */
    .stDataFrame {{
        background-color: {c['card']} !important;
        border: 1px solid {c['borda']} !important;
        border-radius: 12px !important;
    }}
    .stDataFrame [data-testid="stTable"] {{
        color: {c['texto']} !important;
    }}
    .stDataFrame th {{
        background-color: {c['fundo_secundario']} !important;
        color: {c['texto']} !important;
        border-bottom: 2px solid {c['borda']} !important;
    }}
    .stDataFrame td {{
        color: {c['texto']} !important;
        border-bottom: 1px solid {c['borda']} !important;
    }}

    /* ========== EXPANDER ========== */
    .streamlit-expanderHeader {{
        background-color: {c['fundo_secundario']} !important;
        color: {c['texto']} !important;
        border: 1px solid {c['borda']} !important;
        border-radius: 8px !important;
    }}
    .streamlit-expanderContent {{
        background-color: {c['card']} !important;
        border: 1px solid {c['borda']} !important;
        border-top: none !important;
        border-radius: 0 0 8px 8px !important;
    }}

    /* ========== TABS ========== */
    .stTabs [data-baseweb="tab-list"] {{
        background-color: {c['fundo_secundario']} !important;
        border-radius: 8px !important;
        padding: 0.25rem !important;
    }}
    .stTabs [data-baseweb="tab"] {{
        color: {c['texto_suave']} !important;
        font-weight: 500 !important;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: {c['card']} !important;
        color: {c['cor_primaria']} !important;
        border-radius: 6px !important;
    }}

    /* ========== ALERTAS / MENSAGENS ========== */
    .stAlert {{
        border-radius: 12px !important;
        border: none !important;
    }}
    .stAlert[data-testid="stAlert-success"] {{
        background-color: {c['cor_sucesso']}15 !important;
        border-left: 4px solid {c['cor_sucesso']} !important;
    }}
    .stAlert[data-testid="stAlert-error"] {{
        background-color: {c['cor_perigo']}15 !important;
        border-left: 4px solid {c['cor_perigo']} !important;
    }}
    .stAlert[data-testid="stAlert-warning"] {{
        background-color: {c['cor_alerta']}15 !important;
        border-left: 4px solid {c['cor_alerta']} !important;
    }}
    .stAlert[data-testid="stAlert-info"] {{
        background-color: {c['cor_primaria']}15 !important;
        border-left: 4px solid {c['cor_primaria']} !important;
    }}

    /* ========== PROGRESS BAR ========== */
    .stProgress > div > div {{
        background-color: {c['cor_primaria']} !important;
    }}

    /* ========== SLIDER ========== */
    .stSlider [data-testid="stThumbValue"] {{
        background-color: {c['cor_primaria']} !important;
        color: white !important;
    }}
    .stSlider [role="slider"] {{
        background-color: {c['cor_primaria']} !important;
    }}

    /* ========== CHECKBOX / RADIO ========== */
    .stCheckbox > label > div:first-child {{
        border-color: {c['borda']} !important;
    }}
    .stCheckbox > label > div:first-child[data-checked="true"] {{
        background-color: {c['cor_primaria']} !important;
        border-color: {c['cor_primaria']} !important;
    }}

    /* ========== FILE UPLOADER ========== */
    .stFileUploader {{
        background-color: {c['card']} !important;
        border: 2px dashed {c['borda']} !important;
        border-radius: 12px !important;
    }}
    .stFileUploader:hover {{
        border-color: {c['cor_primaria']} !important;
    }}

    /* ========== CUSTOM COMPONENTS ========== */
    /* Top Header */
    .top-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 1rem 0;
        border-bottom: 1px solid {c['borda']};
        margin-bottom: 1.5rem;
        background: {c['card']};
        border-radius: 12px;
    }}
    .top-header-left {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }}
    .top-header-logo {{
        width: 40px;
        height: 40px;
        background: {c['cor_primaria']};
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-weight: 800;
        font-size: 1.1rem;
    }}
    .top-header-title {{
        font-size: 1.25rem;
        font-weight: 800;
        color: {c['texto']} !important;
        margin: 0;
        letter-spacing: -0.02em;
    }}
    .top-header-subtitle {{
        font-size: 0.8rem;
        color: {c['texto_suave']} !important;
        margin: 0;
    }}
    .top-header-right {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }}
    .btn-tema, .btn-tema-placeholder {{
        background: {c['card']};
        border: 1px solid {c['borda']};
        color: {c['texto']};
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-size: 0.85rem;
        width: 100%;
        text-align: left;
        display: block;
    }}
    .btn-tema:hover, .btn-tema-placeholder:hover {{
        border-color: {c['cor_primaria']};
        color: {c['cor_primaria']};
    }}

    /* KPI Premium */
    .kpi-premium {{
        background: {c['card']};
        border: 1px solid {c['borda']};
        border-radius: 16px;
        padding: 1.25rem;
        text-align: left;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }}
    .kpi-premium:hover {{
        transform: translateY(-2px);
        box-shadow: {c['sombra']};
    }}
    .kpi-premium-header {{
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 0.5rem;
    }}
    .kpi-premium-label {{
        font-size: 0.7rem;
        font-weight: 700;
        color: {c['texto_suave']};
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }}
    .kpi-premium-icon {{
        font-size: 1.5rem;
        width: 40px;
        height: 40px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .kpi-premium-icon.faturamento {{ background: linear-gradient(135deg, {c['cor_primaria']}, {c['cor_primaria_escuro']}); color: white; }}
    .kpi-premium-icon.ticket {{ background: linear-gradient(135deg, #f59e0b, #fbbf24); color: white; }}
    .kpi-premium-icon.pedidos {{ background: linear-gradient(135deg, #8b5cf6, #a78bfa); color: white; }}
    .kpi-premium-icon.cancelamento {{ background: linear-gradient(135deg, {c['cor_perigo']}, #f87171); color: white; }}
    .kpi-premium-icon.operacao {{ background: linear-gradient(135deg, #06b6d4, #22d3ee); color: white; }}
    .kpi-premium-icon.padrao {{ background: {c['fundo_secundario']}; color: {c['texto']}; }}
    .kpi-premium-valor {{
        font-size: 1.5rem;
        font-weight: 800;
        color: {c['texto']};
        line-height: 1.2;
    }}
    .kpi-premium-trend {{
        font-size: 0.75rem;
        font-weight: 600;
        margin-top: 0.5rem;
        padding: 0.25rem 0.5rem;
        border-radius: 6px;
        display: inline-block;
    }}
    .kpi-premium-trend.pos {{ background: {c['cor_sucesso']}15; color: {c['cor_sucesso']}; }}
    .kpi-premium-trend.neg {{ background: {c['cor_perigo']}15; color: {c['cor_perigo']}; }}
    .kpi-premium-trend.neu {{ background: {c['texto_suave']}15; color: {c['texto_suave']}; }}

    /* Chart Card */
    .chart-card {{
        background: {c['card']};
        border: 1px solid {c['borda']};
        border-radius: 16px;
        padding: 1.25rem;
        min-height: 320px;
    }}

    /* Insight / Alert Cards */
    .insight-card, .alerta-card {{
        background: {c['card']};
        border: 1px solid {c['borda']};
        border-radius: 12px;
        padding: 1.25rem;
        margin: 0.75rem 0;
        transition: border-color 0.2s ease;
    }}
    .insight-card.critica, .alerta-card.critica {{ border-left: 4px solid {c['cor_perigo']}; }}
    .insight-card.alta, .alerta-card.alta {{ border-left: 4px solid {c['cor_alerta']}; }}
    .insight-card.media, .alerta-card.media {{ border-left: 4px solid {c['cor_alerta']}; }}
    .insight-card.baixa, .alerta-card.baixa {{ border-left: 4px solid {c['cor_sucesso']}; }}
    .insight-premium-titulo {{
        font-size: 1rem;
        font-weight: 700;
        color: {c['texto']};
        margin-bottom: 0.5rem;
    }}
    .insight-premium-acao {{
        background: {c['cor_primaria']}10;
        border: 1px solid {c['cor_primaria']}30;
        border-radius: 8px;
        padding: 0.75rem;
        margin-top: 0.75rem;
        color: {c['cor_primaria']};
        font-weight: 600;
        font-size: 0.9rem;
    }}
    .badge-prioridade {{
        display: inline-block;
        padding: 0.15rem 0.5rem;
        border-radius: 9999px;
        font-size: 0.65rem;
        font-weight: 700;
        text-transform: uppercase;
    }}
    .badge-prioridade.critica {{ background: {c['cor_perigo']}20; color: {c['cor_perigo']}; }}
    .badge-prioridade.alta {{ background: {c['cor_alerta']}20; color: {c['cor_alerta']}; }}
    .badge-prioridade.media {{ background: {c['cor_alerta']}20; color: {c['cor_alerta']}; }}
    .badge-prioridade.baixa {{ background: {c['cor_sucesso']}20; color: {c['cor_sucesso']}; }}

    /* Menu Engineering Badges */
    .badge-estrela {{ background: #fef08a; color: #854d0e; }}
    .badge-cavalo {{ background: #bfdbfe; color: #1e40af; }}
    .badge-quebra {{ background: #e9d5ff; color: #6b21a8; }}
    .badge-abacaxi {{ background: #f3f4f6; color: #4b5563; }}

    /* Section Header */
    .section-header {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
        margin: 1.5rem 0 1rem 0;
    }}
    .section-header-icon {{
        font-size: 1.25rem;
    }}
    .section-header-title {{
        font-size: 1.1rem;
        font-weight: 700;
        color: {c['texto']};
        margin: 0;
    }}

    /* Divider */
    hr {{
        border-color: {c['borda']} !important;
        margin: 1.5rem 0 !important;
    }}

    /* Empty State */
    .empty-state {{
        text-align: center;
        padding: 3rem 2rem;
        background: {c['card']};
        border: 1px solid {c['borda']};
        border-radius: 16px;
    }}
    .empty-state-icon {{
        font-size: 4rem;
        margin-bottom: 1rem;
    }}
    .empty-state-titulo {{
        font-size: 1.5rem;
        font-weight: 700;
        color: {c['texto']};
        margin-bottom: 0.5rem;
    }}
    .empty-state-texto {{
        color: {c['texto_suave']};
        font-size: 1rem;
        max-width: 500px;
        margin: 0 auto;
    }}

    /* Footer */
    .footer {{
        text-align: center;
        padding: 2rem;
        color: {c['texto_suave']};
        font-size: 0.8rem;
        border-top: 1px solid {c['borda']};
        margin-top: 2rem;
    }}

    /* Scrollbar */
    ::-webkit-scrollbar {{
        width: 8px;
        height: 8px;
    }}
    ::-webkit-scrollbar-track {{
        background: {c['fundo']};
    }}
    ::-webkit-scrollbar-thumb {{
        background: {c['borda']};
        border-radius: 4px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
        background: {c['texto_suave']};
    }}

    /* Selection */
    ::selection {{
        background: {c['cor_primaria']}30;
        color: {c['texto']};
    }}
</style>
"""