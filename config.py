# -*- coding: utf-8 -*-
import html
import logging
import unicodedata
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import plotly.graph_objects as go
logger = logging.getLogger(__name__)

# ========================== CONSTANTES (blocos do cardápio - preservado) ==========================
COLUNAS_BLOCO = {
    "funil": [
        "Período", "Marca", "Id da Loja", "Nome da Loja", "Estado (UF)", "Cidade",
        "Visitas", "Visualizações", "Sacola", "Revisão", "Concluídos", "Conversão",
        "Visitas período anterior", "Visualizações período anterior", "Sacola período anterior",
        "Revisão período anterior", "Concluidos período anterior", "Conversão período anterior",
    ],
    "itens": [
        "Período", "Nome da Loja", "Categoria", "Nome do item", "Visitas", "Pedidos",
        "Conversão", "Vendas total (quantidade)", "Vendas total com promoção",
        "Pedidos total com promoção", "Valor Total",
    ],
    "complementos": [
        "Período", "Nome da Loja", "Classificação", "Nome do complemento", "Lojas",
        "Pedidos", "Vendas Total (Quantidade)", "Valor total",
    ],
}

ASSINATURAS = {
    "funil": "concluidosperiodoanterior",
    "itens": "nomedoitem",
    "complementos": "classificacao",
}

ETAPAS_FUNIL = ["Visitas", "Visualizações", "Sacola", "Revisão", "Concluídos"]
PALAVRAS_BEBIDA = ("bebida", "suco", "refrigerante", "cerveja", "vinho")
COLUNAS_FUNIL_ATRAS = {
    "Visitas": "Visitas período anterior",
    "Visualizações": "Visualizações período anterior",
    "Sacola": "Sacola período anterior",
    "Revisão": "Revisão período anterior",
    "Concluídos": "Concluidos período anterior",
}

# ========================== TIPOS DE RELATÓRIO IFOOD (novo) ==========================
# Identificação automática de qual dos 4 relatórios o arquivo é.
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

# ========================== FUNÇÕES AUXILIARES (preservado) ==========================
def normalizar_col(nome: Any) -> str:
    if nome is None:
        return ""
    s = unicodedata.normalize("NFKD", str(nome))
    return "".join(ch for ch in s if ch.isalnum()).lower()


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


# ========================== NOMES CANÔNICOS INTERNOS (novo) ==========================
# Nomes padronizados internos (sem acentos, sem espaços) para facilitar joins.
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
COL_LOG_STATUS = "status_log"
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

# ========================== REGRAS DE QUALIDADE E ALERTAS (novo) ==========================
LIMIARES_ALERTA = {
    "queda_faturamento_pct": -15.0,      # alerta se faturamento cair > 15% vs anterior
    "queda_pedidos_pct": -15.0,
    "aumento_cancelamentos_pct": 20.0,
    "atraso_entrega_min": 10.0,          # alerta se atraso médio > 10 min
    "preparo_medio_max_min": 45.0,
    "taxa_cancelamento_max_pct": 10.0,
    "participacao_produto_min_pct": 2.0,  # produto abaixo disso = cauda longa
}

CLASSIFICACAO_PRIORIDADE = ["Crítica", "Alta", "Média", "Baixa"]

MENUS_ENGINEERING_LIMITES = {
    "popularidade_alta_percentil": 0.66,
    "margem_alta_percentil": 0.66,
}

# ========================== CORES POR TEMA (preservado) ==========================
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

COR_PRIMARIA = CORES_CLARO["cor_primaria"]
COR_TEXTO = CORES_CLARO["texto"]
COR_SUCESSO = CORES_CLARO["cor_sucesso"]
COR_ALERTA = CORES_CLARO["cor_alerta"]
COR_PERIGO = CORES_CLARO["cor_perigo"]


# ========================== UI / ICONES / TEMA PLOTLY ==========================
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


def tema_plotly(tema: str = "claro") -> dict:
    """Retorna dicionário de layout do Plotly adaptado ao tema do app."""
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

    Tema escuro profissional: fundo cinza-azulado escuro, cards ligeiramente mais
    claros, texto branco com bom contraste, bordas sutis.
    Tema claro profissional: fundo cinza muito claro, cards brancos, texto escuro.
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
    
    :root {{
        --cor-primaria: {c['cor_primaria']};
        --cor-primaria-escuro: {c['cor_primaria_escuro']};
        --cor-sucesso: {c['cor_sucesso']};
        --cor-alerta: {c['cor_alerta']};
        --cor-perigo: {c['cor_perigo']};
        --fundo: {c['fundo']};
        --fundo-secundario: {c['fundo_secundario']};
        --card: {c['card']};
        --texto: {c['texto']};
        --texto-suave: {c['texto_suave']};
        --borda: {c['borda']};
        --sombra: {c['sombra']};
        /* Font stack with system fonts as fallback for faster rendering */
        --font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    }}

    /* Ensure font-display: swap for all @font-face rules */
    @font-face {{
        font-family: 'Inter';
        font-display: swap;
        src: local('Inter'), url('https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuLyfAZ9hiJ-Ek-_EeA.woff2') format('woff2');
        unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+2000-206F, U+2074, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
    }}

    /* ========== BASE ========== */
    .stApp {{
        background-color: var(--fundo) !important;
        color: var(--texto) !important;
        transition: background-color 0.3s ease, color 0.3s ease;
        font-family: var(--font-family);
    }}
    .stApp [data-testid="stAppViewContainer"] {{
        background-color: var(--fundo) !important;
    }}
    .stApp [data-testid="stHeader"] {{
        background-color: var(--fundo) !important;
    }}
    .stApp [data-testid="stToolbar"] {{
        background-color: var(--fundo) !important;
    }}

    h1, h2, h3, h4, h5, h6 {{
        color: var(--texto) !important;
        font-weight: 700;
        letter-spacing: -0.02em;
    }}
    p, div, span, label {{
        color: var(--texto) !important;
    }}
    .stMarkdown, .stText, .stCaption {{
        color: var(--texto) !important;
    }}

    /* ========== HEADER / TÍTULO ========== */
    .header {{
        padding: 1.5rem 0 1rem 0;
    }}
    .header h1 {{
        font-size: 1.75rem;
        margin: 0 0 0.25rem 0;
        color: var(--texto) !important;
    }}
    .header p {{
        color: var(--texto-suave) !important;
        margin: 0;
        font-size: 0.95rem;
    }}

    /* ========== SIDEBAR ========== */
    [data-testid="stSidebar"] {{
        background-color: var(--card) !important;
        border-right: 1px solid var(--borda) !important;
        color: var(--texto) !important;
    }}
    [data-testid="stSidebar"] * {{
        color: var(--texto) !important;
    }}
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{
        color: var(--texto) !important;
    }}
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stMultiSelect label,
    [data-testid="stSidebar"] .stCheckbox label,
    [data-testid="stSidebar"] .stFileUploader label {{
        color: var(--texto) !important;
    }}
    [data-testid="stSidebar"] .stSelectbox > div > div,
    [data-testid="stSidebar"] .stMultiSelect > div > div,
    [data-testid="stSidebar"] .stTextInput > div > div {{
        background-color: var(--fundo-secundario) !important;
        color: var(--texto) !important;
        border: 1px solid var(--borda) !important;
    }}

    /* ========== KPI CARDS ========== */
    .kpi-card {{
        background: var(--card) !important;
        border-radius: 14px;
        padding: 1.25rem 1rem;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
        height: 100%;
        display: flex;
        flex-direction: column;
    }}
    .kpi-label {{
        font-size: 0.72rem;
        color: var(--texto-suave) !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 0.55rem;
        font-weight: 700;
    }}
    .kpi-valor {{
        font-size: 1.85rem;
        font-weight: 800;
        color: var(--texto) !important;
        line-height: 1.15;
    }}

    /* ========== SEÇÕES ========== */
    .secao-titulo {{
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--texto) !important;
        margin: 1.6rem 0 0.75rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }}

    .chart-card {{
        background: var(--card) !important;
        border-radius: 14px;
        padding: 1rem 1rem 0.75rem 1rem;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
        margin-bottom: 1rem;
        height: 100%;
    }}

    /* ========== METRIC (st.metric) ========== */
    .stMetric {{
        background: var(--card) !important;
        border: 1px solid var(--borda) !important;
        border-radius: 12px !important;
        padding: 1rem !important;
        box-shadow: var(--sombra);
    }}
    .stMetric [data-testid="stMetricLabel"] {{
        color: var(--texto-suave) !important;
        font-size: 0.75rem !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.06em !important;
    }}
    .stMetric [data-testid="stMetricValue"] {{
        color: var(--texto) !important;
        font-weight: 800 !important;
        font-size: 1.75rem !important;
    }}
    .stMetric [data-testid="stMetricDelta"] {{
        color: var(--texto-suave) !important;
        font-weight: 600 !important;
    }}

    /* ========== DATAFRAME ========== */
    .stDataFrame {{
        background: var(--card) !important;
        border: 1px solid var(--borda) !important;
        border-radius: 10px !important;
    }}

    /* ========== TABS ========== */
    .stTabs [data-baseweb="tab-list"] {{
        background-color: var(--fundo-secundario) !important;
        border-radius: 10px !important;
        padding: 0.25rem !important;
        gap: 0.25rem !important;
    }}
    .stTabs [data-baseweb="tab"] {{
        color: var(--texto-suave) !important;
        background: transparent !important;
        border-radius: 8px !important;
        padding: 0.5rem 1rem !important;
        font-weight: 600 !important;
    }}
    .stTabs [aria-selected="true"] {{
        background: var(--card) !important;
        color: var(--cor-primaria) !important;
        box-shadow: var(--sombra);
    }}

    /* ========== FILE UPLOADER ========== */
    .stFileUploader > div {{
        border: 2px dashed var(--borda) !important;
        border-radius: 10px !important;
        background: var(--fundo-secundario) !important;
        color: var(--texto) !important;
    }}
    .stFileUploader > div:hover {{
        border-color: var(--cor-primaria) !important;
    }}

    /* ========== ALERT ========== */
    .stAlert {{
        background: var(--card) !important;
        border: 1px solid var(--borda) !important;
        color: var(--texto) !important;
        border-radius: 10px !important;
    }}

    /* ========== INSIGHT / ALERTA CARDS ========== */
    .insight-card, .alerta-card {{
        background: var(--card) !important;
        border-radius: 10px !important;
        padding: 0.9rem 1.1rem !important;
        margin-bottom: 0.75rem !important;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
    }}
    .insight-card {{ border-left: 4px solid var(--cor-primaria); }}
    .insight-card.critica {{ border-left-color: var(--cor-perigo); }}
    .insight-card.alta {{ border-left-color: var(--cor-alerta); }}
    .insight-card.media {{ border-left-color: #f59e0b; }}
    .insight-card.baixa {{ border-left-color: var(--cor-sucesso); }}
    .alerta-card {{ border-left: 4px solid var(--cor-perigo); }}
    .alerta-card.alta {{ border-left-color: var(--cor-alerta); }}
    .alerta-card.media {{ border-left-color: #f59e0b; }}
    .alerta-card.baixa {{ border-left-color: var(--cor-sucesso); }}
    .insight-titulo, .alerta-titulo {{
        font-weight: 700;
        color: var(--texto) !important;
        margin-bottom: 0.25rem;
        font-size: 0.95rem;
    }}
    .insight-texto, .alerta-texto {{
        font-size: 0.9rem;
        color: var(--texto-suave) !important;
        margin-bottom: 0.3rem;
    }}
    .insight-acao, .alerta-acao {{
        font-size: 0.85rem;
        color: var(--texto-suave) !important;
        font-style: italic;
    }}
    .insight-meta {{
        font-size: 0.78rem;
        color: var(--texto-suave) !important;
        margin-bottom: 0.3rem;
        display: flex;
        gap: 1rem;
        flex-wrap: wrap;
    }}
    .insight-meta span {{
        background: var(--fundo-secundario);
        padding: 0.15rem 0.5rem;
        border-radius: 4px;
        font-weight: 700;
        color: var(--texto) !important;
    }}
    .insight-impacto {{
        font-size: 0.85rem;
        color: var(--texto-suave) !important;
        margin-top: 0.3rem;
        padding-top: 0.3rem;
        border-top: 1px dashed var(--borda);
    }}

    /* ========== SAÚDE ========== */
    .saude-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 1.1rem;
        border-radius: 30px;
        font-weight: 700;
        font-size: 0.9rem;
        color: #ffffff;
        box-shadow: var(--sombra);
    }}

    /* ========== RODAPÉ ========== */
    .rodape {{
        margin-top: 2.5rem;
        padding-top: 1.25rem;
        border-top: 1px solid var(--borda);
        color: var(--texto-suave);
        font-size: 0.78rem;
        text-align: center;
    }}

    /* ========== BADGES ========== */
    .badge {{
        display: inline-block;
        padding: 0.15rem 0.5rem;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 700;
        color: #ffffff;
        margin-right: 0.3rem;
    }}
    .badge-estrela {{ background: #fbbf24; }}
    .badge-cavalo {{ background: #3b82f6; }}
    .badge-quebra {{ background: #a855f7; }}
    .badge-abacaxi {{ background: #94a3b8; }}

    /* ========== NAVEGAÇÃO SIDEBAR (botões) ========== */
    .nav-item {{
        display: block;
        padding: 0.7rem 1rem;
        border-radius: 8px;
        margin-bottom: 0.3rem;
        cursor: pointer;
        transition: all 0.2s;
        border: 1px solid transparent;
        text-decoration: none;
        color: var(--texto) !important;
        font-weight: 500;
        font-size: 0.9rem;
    }}
    .nav-item:hover {{
        background: var(--fundo-secundario);
        border-color: var(--cor-primaria);
    }}
    .nav-item.active {{
        background: var(--cor-primaria);
        color: #ffffff !important;
        border-color: var(--cor-primaria);
    }}

    /* ========== BOTÃO TEMA ========== */
    .btn-tema {{
        background: var(--card);
        border: 1px solid var(--borda);
        color: var(--texto);
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-size: 0.85rem;
        width: 100%;
        text-align: left;
    }}
    .btn-tema:hover {{
        border-color: var(--cor-primaria);
        color: var(--cor-primaria);
    }}

    /* ========== EXPANDER ========== */
    .streamlit-expanderHeader {{
        background-color: var(--fundo-secundario) !important;
        color: var(--texto) !important;
        border: 1px solid var(--borda) !important;
        border-radius: 8px !important;
    }}

    /* ========== FORÇA DE LEGIBILIDADE ========== */
    .stSelectbox > div > div {{
        background-color: var(--fundo-secundario) !important;
        color: var(--texto) !important;
        border: 1px solid var(--borda) !important;
    }}
    .stMultiSelect > div > div {{
        background-color: var(--fundo-secundario) !important;
        color: var(--texto) !important;
        border: 1px solid var(--borda) !important;
    }}
    .stTextInput > div > div {{
        background-color: var(--fundo-secundario) !important;
        color: var(--texto) !important;
        border: 1px solid var(--borda) !important;
    }}
    .stTextArea > div > div {{
        background-color: var(--fundo-secundario) !important;
        color: var(--texto) !important;
        border: 1px solid var(--borda) !important;
    }}
    .stButton > button {{
        background-color: var(--cor-primaria) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}
    .stButton > button:hover {{
        background-color: var(--cor-primaria-escuro) !important;
    }}
    .stDownloadButton > button {{
        background-color: var(--cor-primaria) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
    }}

    /* ========== TOP HEADER (premium) ========== */
    .top-header {{
        background: var(--card) !important;
        border-bottom: 1px solid var(--borda) !important;
        padding: 1rem 1.5rem !important;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: var(--sombra);
        position: sticky;
        top: 0;
        z-index: 100;
        margin-bottom: 1.5rem;
    }}
    .top-header-left {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }}
    .top-header-logo {{
        width: 36px;
        height: 36px;
        background: var(--cor-primaria);
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #ffffff;
        font-weight: 800;
        font-size: 1.25rem;
    }}
    .top-header-title {{
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--texto) !important;
        letter-spacing: -0.02em;
    }}
    .top-header-subtitle {{
        font-size: 0.8rem;
        color: var(--texto-suave) !important;
    }}
    .top-header-right {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }}

    /* ========== KPI PREMIUM ========== */
    .kpi-premium {{
        background: var(--card) !important;
        border-radius: 16px;
        padding: 1.25rem 1.25rem;
        border: 1px solid var(--borda);
        box-shadow: var(--sombra);
        height: 100%;
        display: flex;
        flex-direction: column;
        transition: transform 0.2s, box-shadow 0.2s;
    }}
    .kpi-premium:hover {{
        transform: translateY(-4px);
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
    }}
    .kpi-premium-header {{
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 0.75rem;
    }}
    .kpi-premium-icon {{
        width: 36px;
        height: 36px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
    }}
    .kpi-premium-icon.faturamento {{ background: #dbeafe; color: #1d4ed8; }}
    .kpi-premium-icon.pedidos {{ background: #dcfce7; color: #166534; }}
    .kpi-premium-icon.ticket {{ background: #fef3c7; color: #92400e; }}
    .kpi-premium-icon.cancelamento {{ background: #fee2e2; color: #991b1b; }}
    .kpi-premium-icon.operacao {{ background: #e0e7ff; color: #3730a3; }}
    .kpi-premium-label {{
        font-size: 0.7rem;
        font-weight: 700;
        color: var(--texto-suave) !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.5rem;
    }}
    .kpi-premium-valor {{
        font-size: 1.75rem;
        font-weight: 800;
        color: var(--texto) !important;
        line-height: 1.2;
    }}
    .kpi-premium-trend {{
        font-size: 0.8rem;
        font-weight: 600;
        margin-top: 0.5rem;
        display: flex;
        align-items: center;
        gap: 0.25rem;
    }}
    .kpi-premium-trend.pos {{ color: #166534 !important; }}
    .kpi-premium-trend.neg {{ color: #991b1b !important; }}
    .kpi-premium-trend.neu {{ color: var(--texto-suave) !important; }}

    /* ========== CARD GRID ========== */
    .card-grid {{
        display: grid;
        gap: 1rem;
        grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    }}

    /* ========== INSIGHT PREMIUM ========== */
    .insight-premium {{
        background: var(--card) !important;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
        display: flex;
        gap: 1rem;
        align-items: flex-start;
    }}
    .insight-premium-emoji {{
        font-size: 1.5rem;
        flex-shrink: 0;
    }}
    .insight-premium-body {{
        flex: 1;
    }}
    .insight-premium-titulo {{
        font-weight: 700;
        color: var(--texto) !important;
        margin: 0 0 0.3rem 0;
        font-size: 0.95rem;
    }}
    .insight-premium-texto {{
        font-size: 0.85rem;
        color: var(--texto-suave) !important;
        margin: 0 0 0.5rem 0;
        line-height: 1.5;
    }}
    .insight-premium-acao {{
        font-size: 0.8rem;
        color: var(--cor-primaria) !important;
        font-weight: 600;
        font-style: normal;
        margin: 0;
    }}

    /* ========== BADGE PRIORIDADE ========== */
    .badge-prioridade {{
        display: inline-flex;
        align-items: center;
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        font-size: 0.7rem;
        font-weight: 700;
        color: #ffffff !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    .badge-prioridade.critica {{ background: #dc2626; }}
    .badge-prioridade.alta {{ background: #ea580c; }}
    .badge-prioridade.media {{ background: #f59e0b; }}
    .badge-prioridade.baixa {{ background: #16a34a; }}

    /* ========== EMPTY STATE ========== */
    .empty-state {{
        text-align: center;
        padding: 4rem 2rem;
        background: var(--card) !important;
        border-radius: 20px;
        border: 1px solid var(--borda);
        box-shadow: var(--sombra);
        max-width: 700px;
        margin: 2rem auto;
    }}
    .empty-state-icon {{
        font-size: 4rem;
        margin-bottom: 1rem;
        display: block;
    }}
    .empty-state-titulo {{
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--texto) !important;
        margin: 0 0 0.5rem 0;
    }}
    .empty-state-texto {{
        font-size: 1rem;
        color: var(--texto-suave) !important;
        margin: 0 0 1.5rem 0;
        line-height: 1.6;
    }}

    /* ========== SECTION ========== */
    .section-premium {{
        margin-bottom: 2rem;
    }}
    .section-premium-header {{
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 1.25rem;
        padding-bottom: 0.75rem;
        border-bottom: 1px solid var(--borda);
    }}
    .section-premium-icon {{
        font-size: 1.25rem;
    }}
    .section-premium-titulo {{
        font-size: 1.1rem;
        font-weight: 700;
        color: var(--texto) !important;
        margin: 0;
    }}

    /* ========== FOOTER ========== */
    .rodape {{
        margin-top: 3rem;
        padding: 1.5rem 0;
        border-top: 1px solid var(--borda);
        color: var(--texto-suave);
        font-size: 0.78rem;
        text-align: center;
    }}
</style>
"""
