# -*- coding: utf-8 -*-
import html
import logging
import unicodedata
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import plotly.graph_objects as go
logger = logging.getLogger(__name__)
# ========================== CONSTANTES ==========================
# Estrutura esperada das colunas de cada bloco, conforme o relatório do iFood.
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

# Assinatura (chave normalizada) usada para LOCALIZAR o início de cada bloco.
# Uma linha é considerada cabeçalho de bloco se conter essa assinatura.
ASSINATURAS = {
    "funil": "concluidosperiodoanterior",
    "itens": "nomedoitem",
    "complementos": "classificacao",
}

# Etapas do funil e as colunas equivalentes do período anterior.
ETAPAS_FUNIL = ["Visitas", "Visualizações", "Sacola", "Revisão", "Concluídos"]
# Palavras que identificam item de bebida (usadas no insight de cross-sell).
PALAVRAS_BEBIDA = ("bebida", "suco", "refrigerante", "cerveja", "vinho")
COLUNAS_FUNIL_ATRAS = {
    "Visitas": "Visitas período anterior",
    "Visualizações": "Visualizações período anterior",
    "Sacola": "Sacola período anterior",
    "Revisão": "Revisão período anterior",
    "Concluídos": "Concluidos período anterior",
}

# Cores da paleta visual (moderna e coerente).
COR_PRIMARIA = "#1f77b4"
COR_SUCESSO = "#2ca02c"
COR_ALERTA = "#ff7f0e"
COR_PERIGO = "#d62728"
COR_TEXTO = "#1f2937"
FUNDO_CARD = "#ffffff"

# ========================== FUNÇÕES AUXILIARES ==========================
def normalizar_col(nome: Any) -> str:
    """Normaliza o nome de uma coluna para comparação tolerante a acentos
    e textos corrompidos (mojibake). Remove tudo que não for alfanumérico."""
    if nome is None:
        return ""
    s = unicodedata.normalize("NFKD", str(nome))
    return "".join(ch for ch in s if ch.isalnum()).lower()


def normalizar_classe(valor: Any) -> str:
    """Normaliza a coluna 'Classificação' para 'Obrigatório' ou 'Opcional'."""
    if valor is None:
        return "Desconhecida"
    s = str(valor).strip().lower()
    if "opcional" in s:
        return "Opcional"
    if "obrig" in s:
        return "Obrigatório"
    return s if s else "Desconhecida"


def _e_bebida(nome: Any) -> bool:
    """Verifica se o nome de um item contém alguma palavra de bebida."""
    s = str(nome).strip().lower()
    return any(p in s for p in PALAVRAS_BEBIDA)


def _chaves_da_linha(linha) -> set:
    """Extrai a chave normalizada de cada célula não vazia de uma linha."""
    chaves = set()
    for v in linha:
        if v is None:
            continue
        k = normalizar_col(v)
        if k:
            chaves.add(k)
    return chaves


def _e_cabecalho(linha, bloco: str) -> bool:
    """Verifica se a linha é o cabeçalho de um bloco (contém a assinatura)."""
    chaves = _chaves_da_linha(linha)
    return ASSINATURAS[bloco] in chaves


def _mapear_colunas(cabecalho, bloco: str) -> List[str]:
    """Converte nomes de colunas detectados (possivelmente corrompidos)
    para os nomes canônicos definidos em COLUNAS_BLOCO."""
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
    """Aplica o layout padrão comum a todos os gráficos do dashboard.

    Parâmetros opcionais permitem personalizar título do eixo Y, título do
    eixo X e do gráfico de legenda sem duplicar código.
    """
    fig.update_layout(
        title=dict(
            text=titulo, x=0.5, xanchor="center",
            font=dict(size=16, color=COR_TEXTO),
        ),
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


# MAPEAMENTO_COLUNAS depende de COLUNAS_BLOCO (definido após).
MAPEAMENTO_COLUNAS = {
    bloco: {normalizar_col(c): c for c in cols}
    for bloco, cols in COLUNAS_BLOCO.items()
}


def _fmt_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}"


def _fmt_percentual(valor: float) -> str:
    return f"{valor * 100:.1f}%"


CSS = """
<style>
    :root {
        --cor-primaria: #2563eb;
        --cor-primaria-escuro: #1d4ed8;
        --cor-sucesso: #16a34a;
        --cor-alerta: #ea580c;
        --cor-perigo: #dc2626;
        --fundo: #f8fafc;
        --fundo-secundario: #f1f5f9;
        --card: #ffffff;
        --texto: #0f172a;
        --texto-suave: #64748b;
        --borda: #e2e8f0;
        --sombra: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
    }

    /* Tema escuro */
    body.tema-escuro, .stApp.tema-escuro {
        --cor-primaria: #3b82f6;
        --cor-primaria-escuro: #60a5fa;
        --cor-sucesso: #4ade80;
        --cor-alerta: #fb923c;
        --cor-perigo: #f87171;
        --fundo: #0f172a;
        --fundo-secundario: #1e293b;
        --card: #1e293b;
        --texto: #f8fafc;
        --texto-suave: #94a3b8;
        --borda: #334155;
        --sombra: 0 4px 6px -1px rgba(0, 0, 0, 0.3), 0 2px 4px -1px rgba(0, 0, 0, 0.2);
    }

    .stApp {
        background-color: var(--fundo);
        transition: background-color 0.3s, color 0.3s;
    }

    h1, h2, h3 {
        color: var(--texto);
        font-weight: 700;
        letter-spacing: -0.02em;
    }

    .header {
        padding: 1.5rem 0 1rem 0;
    }
    .header h1 {
        font-size: 1.75rem;
        margin: 0 0 0.25rem 0;
    }
    .header p {
        color: var(--texto-suave);
        margin: 0;
        font-size: 0.95rem;
    }

    .kpi-card {
        background: var(--card);
        border-radius: 14px;
        padding: 1.25rem 1rem;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
        transition: transform 0.15s, box-shadow 0.15s;
        height: 100%;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.08), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    }
    .kpi-label {
        font-size: 0.72rem;
        color: var(--texto-suave);
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 0.55rem;
        font-weight: 700;
    }
    .kpi-valor {
        font-size: 1.85rem;
        font-weight: 800;
        color: var(--texto);
        line-height: 1.15;
    }
    .kpi-delta-pos { color: var(--cor-sucesso); font-weight: 700; }
    .kpi-delta-neg { color: var(--cor-perigo); font-weight: 700; }
    .kpi-delta-neu { color: var(--texto-suave); font-weight: 600; }

    .secao-titulo {
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--texto);
        margin: 1.6rem 0 0.75rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .chart-card {
        background: var(--card);
        border-radius: 14px;
        padding: 1rem 1rem 0.75rem 1rem;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
        margin-bottom: 1rem;
        height: 100%;
    }

    .insight-card {
        background: var(--card);
        border-left: 4px solid var(--cor-primaria);
        border-radius: 10px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.75rem;
        box-shadow: var(--sombra);
    }
    .insight-card.gargalo { border-left-color: var(--cor-perigo); }
    .insight-card.margem { border-left-color: var(--cor-alerta); }
    .insight-card.cross_sell { border-left-color: var(--cor-sucesso); }
    .insight-titulo {
        font-weight: 700;
        color: var(--texto);
        margin-bottom: 0.25rem;
        font-size: 0.95rem;
    }
    .insight-texto {
        font-size: 0.9rem;
        color: var(--texto-suave);
        margin-bottom: 0.4rem;
    }
    .insight-acao {
        font-size: 0.85rem;
        color: var(--texto-suave);
        font-style: italic;
    }
    .insight-acao::before {
        content: "▶ ";
        font-weight: 700;
        color: var(--cor-primaria);
    }

    .saude-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 1.1rem;
        border-radius: 30px;
        font-weight: 700;
        font-size: 0.9rem;
        color: #ffffff;
        box-shadow: var(--sombra);
    }

    .rodape {
        margin-top: 2.5rem;
        padding-top: 1.25rem;
        border-top: 1px solid var(--borda);
        color: var(--texto-suave);
        font-size: 0.78rem;
        text-align: center;
    }

    [data-testid="stSidebar"] {
        background-color: var(--card);
        border-right: 1px solid var(--borda);
    }
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
        color: var(--texto);
    }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stMultiSelect label,
    [data-testid="stSidebar"] .stCheckbox label {
        color: var(--texto);
    }

    .stMetric {
        background: var(--card);
        border: 1px solid var(--borda);
        border-radius: 12px;
        padding: 1rem;
        box-shadow: var(--sombra);
    }
    .stMetric > div {
        color: var(--texto);
    }
    .stMetric label {
        color: var(--texto-suave) !important;
    }
    .stMetric [data-testid="stMetricValue"] {
        color: var(--texto) !important;
        font-weight: 700;
    }
    .stMetric [data-testid="stMetricDelta"] {
        color: var(--texto-suave) !important;
    }

    .stDataFrame {
        background: var(--card);
        border: 1px solid var(--borda);
        border-radius: 10px;
    }

    .stTabs [data-baseweb="tab-list"] {
        background-color: var(--fundo-secundario);
        border-radius: 10px;
        padding: 0.25rem;
        gap: 0.25rem;
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--texto-suave);
        background: transparent;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background: var(--card);
        color: var(--cor-primaria);
        box-shadow: var(--sombra);
    }

    .stFileUploader > div {
        border: 2px dashed var(--borda);
        border-radius: 10px;
        background: var(--fundo-secundario);
        color: var(--texto);
    }
    .stFileUploader > div:hover {
        border-color: var(--cor-primaria);
    }

    .stAlert {
        background: var(--card);
        border: 1px solid var(--borda);
        color: var(--texto);
    }

    /* Botão de tema customizado */
    .btn-tema {
        background: var(--card);
        border: 1px solid var(--borda);
        color: var(--texto);
        border-radius: 8px;
        padding: 0.4rem 0.8rem;
        font-size: 0.85rem;
        cursor: pointer;
        transition: all 0.2s;
    }
    .btn-tema:hover {
        border-color: var(--cor-primaria);
        color: var(--cor-primaria);
    }
</style>
"""
