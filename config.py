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
        --cor-primaria: #0f62fe;
        --cor-sucesso: #12b81a;
        --cor-alerta: #ff922b;
        --cor-perigo: #dc2626;
        --fundo: #fafafa;
        --card: #ffffff;
        --texto: #111827;
        --texto-suave: #6b7280;
        --borda: #e5e7eb;
        --sombra: 0 1px 3px rgba(0,0,0,0.08), 0 1px 2px rgba(0,0,0,0.05);
    }

    .stApp {
        background-color: var(--fundo);
    }

    blockquote, .stMarkdown p {
        font-size: 0.95rem;
    }

    .secao-titulo {
        font-size: 1.1rem;
        font-weight: 700;
        color: var(--texto);
        margin: 1.5rem 0 0.75rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .chart-card {
        background: var(--card);
        border-radius: 10px;
        padding: 1rem;
        box-shadow: var(--sombra);
        border: 1px solid var(--borda);
        margin-bottom: 1rem;
    }

    .saude-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.45rem 1rem;
        border-radius: 999px;
        font-weight: 700;
        font-size: 0.85rem;
        color: #ffffff;
        box-shadow: var(--sombra);
    }

    .insight-card {
        background: var(--card);
        border-left: 4px solid var(--cor-primaria);
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.6rem;
        box-shadow: var(--sombra);
    }
    .insight-card.gargalo { border-left-color: var(--cor-perigo); }
    .insight-card.margem { border-left-color: var(--cor-alerta); }
    .insight-card.cross_sell { border-left-color: var(--cor-sucesso); }
    .insight-titulo {
        font-weight: 700;
        color: var(--texto);
        margin-bottom: 0.2rem;
        font-size: 0.9rem;
    }
    .insight-texto {
        font-size: 0.85rem;
        color: var(--texto-suave);
        margin-bottom: 0.3rem;
    }
    .insight-acao {
        font-size: 0.8rem;
        color: var(--texto-suave);
        font-style: italic;
    }
    .insight-acao::before {
        content: "▶ ";
        font-weight: 700;
        color: var(--cor-primaria);
    }

    .rodape {
        margin-top: 2.5rem;
        padding-top: 1rem;
        border-top: 1px solid var(--borda);
        color: var(--texto-suave);
        font-size: 0.75rem;
        text-align: center;
    }

    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid var(--borda);
    }
</style>
"""
