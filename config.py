# -*- coding: utf-8 -*-
import html
import logging
import unicodedata
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import plotly.graph_objects as go
logger = logging.getLogger(__name__)

# ========================== CONSTANTES ==========================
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

# ========================== FUNÇÕES AUXILIARES ==========================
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


MAPEAMENTO_COLUNAS = {
    bloco: {normalizar_col(c): c for c in cols}
    for bloco, cols in COLUNAS_BLOCO.items()
}

# Cores por tema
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

# Cores por tema (compatível com imports antigos)
COR_PRIMARIA = CORES_CLARO["cor_primaria"]
COR_TEXTO = CORES_CLARO["texto"]
COR_SUCESSO = CORES_CLARO["cor_sucesso"]
COR_ALERTA = CORES_CLARO["cor_alerta"]
COR_PERIGO = CORES_CLARO["cor_perigo"]


def gerar_css(tema: str = "claro") -> str:
    """Retorna o CSS completo para o tema solicitado ('claro' ou 'escuro')."""
    c = CORES_ESCURO if tema == "escuro" else CORES_CLARO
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

    .stApp {{
        background-color: var(--fundo) !important;
        color: var(--texto) !important;
        transition: background-color 0.3s, color 0.3s;
        font-family: var(--font-family);
    }}

    /* Ensure font-display: swap for all @font-face rules */
    @font-face {{
        font-family: 'Inter';
        font-display: swap;
        src: local('Inter'), url('https://fonts.gstatic.com/s/inter/v18/UcCO3FwrK3iLTeHuS_nVMrMxCp50SjIw2boKoduKmMEVuLyfAZ9hiJ-Ek-_EeA.woff2') format('woff2');
        unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+2000-206F, U+2074, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
    }}

    h1, h2, h3 {{
        color: var(--texto) !important;
        font-weight: 700;
        letter-spacing: -0.02em;
    }}

    .header {{
        padding: 1.5rem 0 1rem 0;
    }}
    .header h1 {{
        font-size: 1.75rem;
        margin: 0 0 0.25rem 0;
    }}
    .header p {{
        color: var(--texto-suave);
        margin: 0;
        font-size: 0.95rem;
    }}

    .kpi-card {{
        background: var(--card) !important;
        border-radius: 14px;
        padding: 1.25rem 1rem;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
        transition: transform 0.15s, box-shadow 0.15s;
        height: 100%;
    }}
    .kpi-card:hover {{
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.08), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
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
    .kpi-delta-pos {{ color: var(--cor-sucesso); font-weight: 700; }}
    .kpi-delta-neg {{ color: var(--cor-perigo); font-weight: 700; }}
    .kpi-delta-neu {{ color: var(--texto-suave); font-weight: 600; }}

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

    .insight-card {{
        background: var(--card) !important;
        border-left: 4px solid var(--cor-primaria);
        border-radius: 10px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.75rem;
        box-shadow: var(--sombra);
    }}
    .insight-card.gargalo {{ border-left-color: var(--cor-perigo); }}
    .insight-card.margem {{ border-left-color: var(--cor-alerta); }}
    .insight-card.cross_sell {{ border-left-color: var(--cor-sucesso); }}
    .insight-titulo {{
        font-weight: 700;
        color: var(--texto) !important;
        margin-bottom: 0.25rem;
        font-size: 0.95rem;
    }}
    .insight-texto {{
        font-size: 0.9rem;
        color: var(--texto-suave) !important;
        margin-bottom: 0.4rem;
    }}
    .insight-acao {{
        font-size: 0.85rem;
        color: var(--texto-suave) !important;
        font-style: italic;
    }}
    .insight-acao::before {{
        content: "▶ ";
        font-weight: 700;
        color: var(--cor-primaria);
    }}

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

    .rodape {{
        margin-top: 2.5rem;
        padding-top: 1.25rem;
        border-top: 1px solid var(--borda);
        color: var(--texto-suave);
        font-size: 0.78rem;
        text-align: center;
    }}

    [data-testid="stSidebar"] {{
        background-color: var(--card) !important;
        border-right: 1px solid var(--borda);
        color: var(--texto) !important;
    }}
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{
        color: var(--texto) !important;
    }}
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stMultiSelect label,
    [data-testid="stSidebar"] .stCheckbox label {{
        color: var(--texto) !important;
    }}

    .stMetric {{
        background: var(--card) !important;
        border: 1px solid var(--borda);
        border-radius: 12px;
        padding: 1rem;
        box-shadow: var(--sombra);
    }}
    .stMetric > div {{
        color: var(--texto) !important;
    }}
    .stMetric label {{
        color: var(--texto-suave) !important;
    }}
    .stMetric [data-testid="stMetricValue"] {{
        color: var(--texto) !important;
        font-weight: 700;
    }}
    .stMetric [data-testid="stMetricDelta"] {{
        color: var(--texto-suave) !important;
    }}

    .stDataFrame {{
        background: var(--card) !important;
        border: 1px solid var(--borda);
        border-radius: 10px;
    }}

    .stTabs [data-baseweb="tab-list"] {{
        background-color: var(--fundo-secundario);
        border-radius: 10px;
        padding: 0.25rem;
        gap: 0.25rem;
    }}
    .stTabs [data-baseweb="tab"] {{
        color: var(--texto-suave);
        background: transparent;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 600;
    }}
    .stTabs [aria-selected="true"] {{
        background: var(--card) !important;
        color: var(--cor-primaria) !important;
        box-shadow: var(--sombra);
    }}

    .stFileUploader > div {{
        border: 2px dashed var(--borda);
        border-radius: 10px;
        background: var(--fundo-secundario);
        color: var(--texto);
    }}
    .stFileUploader > div:hover {{
        border-color: var(--cor-primaria);
    }}

    .stAlert {{
        background: var(--card) !important;
        border: 1px solid var(--borda);
        color: var(--texto);
    }}

    /* Botão de tema customizado */
    .btn-tema {{
        background: var(--card);
        border: 1px solid var(--borda);
        color: var(--texto);
        border-radius: 8px;
        padding: 0.4rem 0.8rem;
        font-size: 0.85rem;
        cursor: pointer;
        transition: all 0.2s;
        width: 100%;
    }}
    .btn-tema:hover {{
        border-color: var(--cor-primaria);
        color: var(--cor-primaria);
    }}

    /* Força cor do texto nos elementos do Streamlit */
    p, div, span, label {{
        color: var(--texto) !important;
    }}
    .stMarkdown, .stText {{
        color: var(--texto) !important;
    }}
</style>
"""
