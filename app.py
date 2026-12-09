# -*- coding: utf-8 -*-
"""
==============================================================================
 DASHBOARD INTERATIVO — RELATÓRIO iFOOD  (Streamlit + Pandas + Plotly)
==============================================================================
Este arquivo implementa um dashboard web interativo em Python, construído com:
- Streamlit   (apresentação, upload, filtros e layout responsivo)
- Pandas      (ETL, transformação e agregação dos dados)
- Plotly      (gráficos interativos)

O relatório do iFood contém 3 tabelas empilhadas (no mesmo arquivo/planilha):
1. Bloco "funil": métricas de funil da loja
   (Visitas -> Visualizações -> Sacola -> Revisão -> Concluídos)
2. Bloco "itens": itens vendidos (faturamento por produto, promoções)
3. Bloco "complementos": complementos/adicionais (Obrigatórios e Opcionais)

O código identifica DINAMICAMENTE onde começa cada bloco pelos nomes das
colunas (tolerante a acentuação e textos corrompidos "mojibake") e transforma
cada um em um DataFrame limpo e tipado numericamente.

Cada bloco deve conter todas as colunas esperadas (COLUNAS_BLOCO); caso
contrário, uma exceção com a lista de colunas faltantes é levantada.

Ideal para apresentação em entrevista técnica: cada etapa do ETL, dos KPIs,
dos gráficos e dos insights está comentada no código.
"""

# ========================== IMPORTS ==========================
import html
import logging
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

logger = logging.getLogger(__name__)

# ========================== CONFIGURAÇÃO DA PÁGINA ==========================
# Deve ser a primeira chamada do Streamlit no script.
st.set_page_config(
    page_title="iFood Insights",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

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

# ========================== ETL ==========================
def ler_fonte(fonte: Any) -> Any:
    """
    Lê o arquivo de origem (caminho ou objeto de arquivo) e retorna:
      - DataFrame (CSV ou Excel de uma única planilha)
      - dict {nome_da_planilha: DataFrame} (Excel com múltiplas planilhas)
    """
    if hasattr(fonte, "read"):
        nome = str(getattr(fonte, "name", "") or "")
        if nome.lower().endswith((".xlsx", ".xls", ".xlsm")):
            return pd.read_excel(fonte, header=None, sheet_name=None)
        return pd.read_csv(fonte, header=None)
    caminho = str(fonte)
    if caminho.lower().endswith((".xlsx", ".xls", ".xlsm")):
        return pd.read_excel(caminho, header=None, sheet_name=None)
    return pd.read_csv(caminho, header=None)


def _tipar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica tipagem numérica automática: colunas que contenham apenas valores
    numéricos são convertidas para numéricas; o restante permanece texto.
    Também remove espaços das células de texto.
    """
    df = df.copy()
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_numeric_dtype(s):
            continue
        try:
            df[col] = pd.to_numeric(s, errors="raise")
        except (ValueError, TypeError):
            df[col] = s.map(lambda v: v.strip() if isinstance(v, str) else v)
    return df


def extrair_blocos(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """
    Detecta, na base bruta (sem header), onde começa cada bloco e extrai cada
    bloco como DataFrame com colunas canônicas e tipagem numérica aplicada.
    Células com entidades HTML (ex.: "Per&#xed;odo") são decodificadas.
    """
    linhas = [
        [html.unescape(v) if isinstance(v, str) else v for v in linha]
        for linha in df.itertuples(index=False, name=None)
    ]

    # Localiza o índice da linha de cabeçalho de cada bloco.
    posicao: Dict[str, int] = {}
    for i, linha in enumerate(linhas):
        for bloco in COLUNAS_BLOCO:
            if bloco not in posicao and _e_cabecalho(linha, bloco):
                posicao[bloco] = i

    if not posicao:
        raise ValueError(
            "Nenhum bloco foi identificado. Verifique se o arquivo contém os "
            "blocos esperados (funil, itens, complementos)."
        )

    ordem = sorted(posicao.items(), key=lambda kv: kv[1])
    blocos: Dict[str, pd.DataFrame] = {}

    for j, (bloco, i) in enumerate(ordem):
        fim = ordem[j + 1][1] if j + 1 < len(ordem) else len(linhas)

        cab = linhas[i]
        # Remove células vazias no final (comum em CSV com blocos empilhados).
        while cab and (cab[-1] is None or pd.isna(cab[-1]) or str(cab[-1]).strip() == ""):
            cab = cab[:-1]
        n = len(cab)

        dados = []
        for linha in linhas[i + 1:fim]:
            linha = list(linha)[:n]
            while len(linha) < n:
                linha.append(None)
            dados.append(linha)

        colunas_cab = _mapear_colunas(cab, bloco)
        faltando = [c for c in COLUNAS_BLOCO[bloco] if c not in colunas_cab]
        if faltando:
            raise ValueError(
                f"Bloco '{bloco}' detectado, mas colunas esperadas ausentes: "
                + ", ".join(faltando)
            )

        df_bloco = pd.DataFrame(dados, columns=colunas_cab)
        df_bloco = df_bloco.dropna(how="all")
        df_bloco = _tipar_colunas(df_bloco)

        if "Classificação" in df_bloco.columns:
            df_bloco["Classificação"] = df_bloco["Classificação"].map(normalizar_classe)

        blocos[bloco] = df_bloco

    return blocos


def processar_dados(fonte) -> Dict[str, pd.DataFrame]:
    """
    Processa o arquivo (CSV ou Excel) e retorna um dict
    {bloco: DataFrame} com os blocos 'funil', 'itens' e 'complementos'.
    """
    dados = ler_fonte(fonte)
    if isinstance(dados, dict):
        blocos: Dict[str, pd.DataFrame] = {}
        for _, df in dados.items():
            try:
                b = extrair_blocos(df)
            except Exception as exc:
                logger.warning("Bloco ignorado ao processar planilha: %s", exc)
                continue
            for k, v in b.items():
                blocos[k] = v
        return blocos
    return extrair_blocos(dados)


# ========================== FILTROS ==========================
def _opcoes_colunas(blocos: Dict[str, pd.DataFrame], coluna: str) -> List[str]:
    """Retorna as opções distintas da coluna em todos os blocos."""
    valores: set = set()
    for df in blocos.values():
        if df is not None and coluna in df.columns:
            valores.update(str(v) for v in df[coluna].dropna().unique())
    return sorted(valores)


def filtrar_blocos(
    blocos: Dict[str, pd.DataFrame],
    lojas: Optional[List[str]],
    estado: str = "Todos",
    cidade: str = "Todos",
    periodo: str = "Todos",
) -> Dict[str, pd.DataFrame]:
    """
    Aplica os filtros de loja, estado, cidade e período a cada bloco.
    Se um filtro estiver ativo e o bloco não tiver a coluna correspondente,
    o bloco é esvaziado (o filtro não pode ser aplicado a ele).
    """
    # Lista de (rótulo, coluna, valor) dos filtros realmente ativos.
    filtros: List[Tuple[str, str, Any]] = []
    if lojas:
        filtros.append(("Loja", "Nome da Loja", lojas))
    if estado != "Todos":
        filtros.append(("Estado", "Estado (UF)", estado))
    if cidade != "Todos":
        filtros.append(("Cidade", "Cidade", cidade))
    if periodo != "Todos":
        filtros.append(("Período", "Período", periodo))

    nova: Dict[str, pd.DataFrame] = {}
    for nome, df in blocos.items():
        if df is None or df.empty:
            nova[nome] = df
            continue

        # Se algum filtro ativo não tem coluna no bloco, o bloco é esvaziado.
        if any(col not in df.columns for _, col, _ in filtros):
            nova[nome] = df.iloc[0:0]
            continue

        mask = pd.Series(True, index=df.index)
        for rotulo, col, valor in filtros:
            if rotulo == "Loja":
                mask &= df[col].isin(valor)
            else:
                mask &= df[col].astype(str) == valor
        nova[nome] = df[mask]
    return nova


# ========================== MÉTRICAS (KPIs) ==========================
def _soma_col(df: Optional[pd.DataFrame], col: str) -> float:
    """Soma uma coluna numérica (tratando ausência/NaN como zero)."""
    if df is None or df.empty or col not in df.columns:
        return 0.0
    s = pd.to_numeric(df[col], errors="coerce").fillna(0)
    total = s.sum()
    if pd.isna(total):
        return 0.0
    return float(total)


def _variacao(valor_atual: float, valor_anterior: float) -> Optional[float]:
    """Retorna a variação percentual (em %) entre atual e anterior."""
    if not valor_anterior:
        return None
    return ((valor_atual - valor_anterior) / valor_anterior) * 100.0


def calcular_metricas(blocos: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """
    Calcula os KPIs executivos:
    - Faturamento Bruto Total (soma de 'Valor Total' no bloco de itens)
    - Pedidos Concluídos e variação % vs. período anterior
    - Taxa de Conversão Geral (Concluídos / Visitas)
    - Ticket Médio (Faturamento / Pedidos)
    - Dependência de Promoções (vendas com promoção / total de vendas)
    """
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


# ========================== GRÁFICOS ==========================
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


# ========================== INSIGHTS ==========================
def gerar_insights(blocos: Dict[str, pd.DataFrame]) -> List[Dict[str, str]]:
    """
    Gera insights automáticos em linguagem executiva com recomendações de ação.
    Retorna uma lista de dicionários: {"tipo": ..., "titulo": ..., "texto": ..., "acao": ...}
    """
    insights: List[Dict[str, str]] = []
    df_f = blocos.get("funil")
    df_i = blocos.get("itens")
    df_c = blocos.get("complementos")

    # --- 1) Maior gargalo de perda de clientes no funil ---
    if df_f is not None and not df_f.empty:
        etapas = ETAPAS_FUNIL
        atuais = [_soma_col(df_f, c) for c in etapas]
        perdas = []
        for i in range(len(etapas) - 1):
            v_atual = atuais[i]
            v_proximo = atuais[i + 1]
            perda = ((v_atual - v_proximo) / v_atual) if v_atual > 0 else 0.0
            perdas.append((etapas[i], etapas[i + 1], perda))
        if perdas:
            idx = max(range(len(perdas)), key=lambda i: perdas[i][2])
            de, para, perda = perdas[idx]
            insights.append({
                "tipo": "gargalo",
                "titulo": "Maior gargalo de perda no funil",
                "texto": (
                    f"A etapa '{para}' (perdendo de '{de}') é o maior gargalo, com "
                    f"perda de {perda * 100:.1f}% dos clientes da etapa anterior."
                ),
                "acao": (
                    "Revisar o checkout/pagamento e o tempo de confirmação do pedido. "
                    "Teste oferecer frete grátis ou desconto de primeira compra na etapa de revisão."
                ),
            })

    # --- 2) Alertas de margem ---
    if df_i is not None and not df_i.empty and "Nome do item" in df_i.columns:
        df = df_i.copy()
        df["Produto"] = df["Nome do item"].fillna("Não informado").astype(str)
        for produto, g in df.groupby("Produto", dropna=False):
            total_q = _soma_col(g, "Vendas total (quantidade)")
            promo_q = _soma_col(g, "Vendas total com promoção")
            sem_promo = total_q - promo_q
            if total_q > 0 and sem_promo <= 0:
                insights.append({
                    "tipo": "margem",
                    "titulo": f"Produto dependente de desconto: {produto}",
                    "texto": (
                        f"O produto '{produto}' vende 100% das unidades com promoção "
                        "(não há venda sem desconto), comprometendo a margem."
                    ),
                    "acao": (
                        "Avaliar reajuste de preço ou criar combo com margem maior para reduzir a dependência de desconto."
                    ),
                })
            else:
                visita = _soma_col(g, "Visitas")
                pedidos = _soma_col(g, "Pedidos")
                conversao = (pedidos / visita) if visita > 0 else 0.0
                if sem_promo > 0 and conversao >= 0.5:
                    insights.append({
                        "tipo": "margem",
                        "titulo": f"Alta conversão sem desconto: {produto}",
                        "texto": (
                            f"O produto '{produto}' converte {conversao:.0%} sem depender de promoção — produto de margem saudável."
                        ),
                        "acao": "Considere aumentar ligeiramente o preço ou usar como âncora em combos de maior valor.",
                    })

    # --- 3) Oportunidades de cross-sell ---
    if df_i is not None and not df_i.empty and df_c is not None and not df_c.empty:
        nomes_itens = set()
        if "Nome do item" in df_i.columns:
            nomes_itens = set(df_i["Nome do item"].dropna().astype(str))
        opcoes = df_c[df_c["Classificação"] == "Opcional"] if "Classificação" in df_c.columns else df_c.iloc[0:0]
        for nome in opcoes["Nome do complemento"].dropna().unique():
            if str(nome) in nomes_itens:
                insights.append({
                    "tipo": "cross_sell",
                    "titulo": "Oportunidade de cross-sell (complemento = item)",
                    "texto": (
                        f"O complemento opcional '{nome}' também aparece como item vendido. "
                        "Há espaço para venda cruzada em combo."
                    ),
                    "acao": (
                        "Crie um combo 'item + complemento opcional' com preço promocional para aumentar o ticket médio."
                    ),
                })
        if "Nome do item" in df_i.columns:
            bebidas = df_i[df_i["Nome do item"].fillna("").astype(str).map(_e_bebida)]
            for _, r in bebidas.iterrows():
                insights.append({
                    "tipo": "cross_sell",
                    "titulo": "Oportunidade de venda cruzada de bebidas",
                    "texto": (
                        f"O item '{r['Nome do item']}' é uma bebida. "
                        "Bebidas têm alta margem e são ideais para cross-sell com pratos principais."
                    ),
                    "acao": "Sugira bebida automaticamente no carrinho quando houver prato principal (upsell de bebida).",
                })

    return insights


def calcular_saude_negocio(metricas: Dict[str, Any], blocos: Dict[str, pd.DataFrame]) -> Tuple[float, str, str]:
    """
    Calcula um 'score de saúde do negócio' (0 a 100) com base nos KPIs e retorna
    a classificação e a cor associada.

    Regras do score (base 50):
    - taxa de conversão: pontuação proporcional (cada ponto de taxa soma 1 ponto);
    - dependência de promoções: cada ponto de % reduz a pontuação (máx. -40);
    - variação de concluidos vs. período anterior: máximo de ±15 pontos.
    """
    score = 50.0  # base

    taxa = metricas.get("taxa_conversao", 0)
    score += taxa * 100  # conversão alta é bom (até ~100 pontos se 100%)

    dep = metricas.get("dep_promo", 0)
    score -= dep * 40  # muita dependência de promoção penaliza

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
    else:
        return score, "Crítico", COR_PERIGO


# ========================== FORMATAÇÃO ==========================
def _fmt_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}"


def _fmt_percentual(valor: float) -> str:
    return f"{valor * 100:.1f}%"


# ========================== CSS ==========================
CSS = """
<style>
    :root {
        --cor-primaria: #1f77b4;
        --cor-sucesso: #2ca02c;
        --cor-alerta: #ff7f0e;
        --cor-perigo: #d62728;
        --fundo: #f8fafc;
        --card: #ffffff;
        --texto: #0f172a;
        --sombra: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }

    .stApp {
        background-color: var(--fundo);
    }

    h1, h2, h3 {
        color: var(--texto);
        font-weight: 700;
        letter-spacing: -0.02em;
    }

    .kpi-card {
        background: var(--card);
        border-radius: 12px;
        padding: 1.25rem 1rem;
        box-shadow: var(--sombra);
        border: 1px solid #e2e8f0;
        transition: transform 0.2s;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 15px -3px rgba(0, 0, 0, 0.1);
    }
    .kpi-label {
        font-size: 0.8rem;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.5rem;
        font-weight: 600;
    }
    .kpi-valor {
        font-size: 1.75rem;
        font-weight: 800;
        color: var(--texto);
        line-height: 1.2;
    }
    .kpi-delta-pos { color: var(--cor-sucesso); font-weight: 700; }
    .kpi-delta-neg { color: var(--cor-perigo); font-weight: 700; }
    .kpi-delta-neu { color: #64748b; font-weight: 600; }

    .secao-titulo {
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--texto);
        margin: 1.5rem 0 0.75rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .insight-card {
        background: var(--card);
        border-left: 4px solid var(--cor-primaria);
        border-radius: 8px;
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
        color: #334155;
        margin-bottom: 0.4rem;
    }
    .insight-acao {
        font-size: 0.85rem;
        color: #475569;
        font-style: italic;
    }
    .insight-acao::before {
        content: "▶ Ação: ";
        font-weight: 700;
        color: var(--cor-primaria);
        font-style: normal;
    }

    .saude-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.45rem 1rem;
        border-radius: 20px;
        font-weight: 700;
        font-size: 0.9rem;
        color: #ffffff;
    }

    .tabela-destaque th {
        background-color: #f1f5f9 !important;
        color: var(--texto);
        font-weight: 700;
    }

    .rodape {
        margin-top: 2rem;
        padding-top: 1rem;
        border-top: 1px solid #e2e8f0;
        color: #64748b;
        font-size: 0.8rem;
        text-align: center;
    }
</style>
"""

# ========================== UI (STREAMLIT) ==========================
def main():
    st.markdown(CSS, unsafe_allow_html=True)

    st.title("Painel de Insights — Relatório iFood")
    st.markdown(
        "Dashboard interativo gerado a partir do relatório exportado do iFood "
        "(CSV ou Excel). ETL automático, KPIs executivos, visualizações "
        "interativas e diagnóstico de negócio com recomendações de ação."
    )

    # ------------------------- Upload -------------------------
    arquivo = st.file_uploader(
        "Selecione o arquivo CSV ou Excel do relatório",
        type=["csv", "xlsx"],
        help="O arquivo deve conter os blocos: Funil da Loja, Itens Vendidos e Complementos.",
    )

    if arquivo is None:
        st.info("Aguardando o upload do arquivo...")
        st.stop()

    # ------------------------- ETL -------------------------
    try:
        blocos = processar_dados(arquivo)
    except Exception as exc:
        st.error(f"Erro ao processar o arquivo: {exc}")
        st.stop()

    if not blocos:
        st.warning("Nenhum bloco foi identificado no arquivo.")
        st.stop()

    # ------------------------- Sidebar (filtros) -------------------------
    with st.sidebar:
        st.header("Filtros")
        st.markdown("Blocos detectados:")
        for nome in ["funil", "itens", "complementos"]:
            df_b = blocos.get(nome)
            if df_b is not None and not df_b.empty:
                st.write(f"• **{nome}**: {len(df_b)} linha(s)")
        st.divider()
        mostrar_tabela = st.checkbox("Mostrar tabela detalhada de dados", value=False)

        st.subheader("Filtros de dados")
        lojas = st.multiselect(
            "Loja",
            options=_opcoes_colunas(blocos, "Nome da Loja"),
        )
        estado = st.selectbox("Estado", ["Todos"] + _opcoes_colunas(blocos, "Estado (UF)"))
        cidade = st.selectbox("Cidade", ["Todos"] + _opcoes_colunas(blocos, "Cidade"))
        periodo = st.selectbox("Período", ["Todas"] + _opcoes_colunas(blocos, "Período"))

    # Aplica os filtros escolhados a todos os blocos.
    contagens_antes = {n: (len(df) if df is not None else 0) for n, df in blocos.items()}
    blocos = filtrar_blocos(blocos, lojas, estado, cidade, periodo)

    for n, df in blocos.items():
        if contagens_antes.get(n, 0) > 0 and (df is None or df.empty):
            st.warning(f"Filtro aplicado não retornou dados para o bloco '{n}'.")

    if all(df is None or df.empty for df in blocos.values()):
        st.warning("Nenhum dado corresponde aos filtros selecionados.")
        st.stop()

    # ------------------------- KPIs -------------------------
    metricas = calcular_metricas(blocos)

    col1, col2, col3, col4, col5 = st.columns(5, gap="medium")

    with col1:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.markdown('<div class="kpi-label">Faturamento Bruto Total</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="kpi-valor">{_fmt_moeda(metricas["faturamento"])}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.markdown('<div class="kpi-label">Pedidos Concluídos</div>', unsafe_allow_html=True)
        valor = f"{metricas['concluidos']:,.0f}"
        delta = metricas["var_concluidos"]
        if delta is not None:
            cls = "kpi-delta-pos" if delta >= 0 else "kpi-delta-neg"
            st.markdown(
                f'<div class="kpi-valor">{valor}</div>'
                f'<div class="{cls}">{delta:+.1f}% vs. período anterior</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(f'<div class="kpi-valor">{valor}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col3:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.markdown('<div class="kpi-label">Taxa de Conversão Geral</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="kpi-valor">{metricas["taxa_conversao"] * 100:.2f}%</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col4:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.markdown('<div class="kpi-label">Ticket Médio</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="kpi-valor">{_fmt_moeda(metricas["ticket_medio"])}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col5:
        st.markdown('<div class="kpi-card">', unsafe_allow_html=True)
        st.markdown('<div class="kpi-label">Dependência de Promoções</div>', unsafe_allow_html=True)
        dep = metricas["dep_promo"] * 100
        cls = "kpi-delta-pos" if dep <= 30 else ("kpi-delta-neg" if dep >= 70 else "kpi-delta-neu")
        st.markdown(
            f'<div class="kpi-valor">{dep:.1f}%</div>'
            f'<div class="{cls}">vendas com desconto</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    # ------------------------- Score de saúde -------------------------
    score, classificacao, cor_saude = calcular_saude_negocio(metricas, blocos)
    st.markdown(
        f'<div class="saude-badge" style="background-color:{cor_saude}">'
        f"Saúde do negócio: {score:.0f}/100 — {classificacao}"
        f"</div>",
        unsafe_allow_html=True,
    )

    # ------------------------- Gráficos -------------------------
    st.markdown('<div class="secao-titulo">Visualizações Interativas</div>', unsafe_allow_html=True)

    col_g1, col_g2 = st.columns(2, gap="medium")
    with col_g1:
        fig_fundo = criar_grafico_fundo(blocos.get("funil"))
        if fig_fundo is not None:
            st.plotly_chart(fig_fundo, use_container_width=True)
        else:
            st.info("Dados insuficientes para o gráfico de funil.")

    with col_g2:
        fig_prod = criar_grafico_faturamento_por_produto(blocos.get("itens"))
        if fig_prod is not None:
            st.plotly_chart(fig_prod, use_container_width=True)
        else:
            st.info("Dados insuficientes para o gráfico de faturamento por produto.")

    col_g3, col_g4 = st.columns(2, gap="medium")
    with col_g3:
        df_rank = montar_ranking_complementos(blocos.get("complementos"))
        if df_rank is not None:
            fig_comp = criar_grafico_complementos(df_rank)
            if fig_comp is not None:
                st.plotly_chart(fig_comp, use_container_width=True)
            if mostrar_tabela:
                st.markdown("**Ranking detalhado**")
                st.dataframe(df_rank, use_container_width=True, hide_index=True)
        else:
            st.info("Dados insuficientes para o ranking de complementos.")

    with col_g4:
        fig_evo = criar_grafico_evolucao(blocos.get("funil"), blocos.get("itens"))
        if fig_evo is not None:
            st.plotly_chart(fig_evo, use_container_width=True)
        else:
            st.info("Evolução por período indisponível (arquivo com um único período).")

    # ------------------------- Insights -------------------------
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

    # ------------------------- Tabela detalhada -------------------------
    if mostrar_tabela:
        st.markdown('<div class="secao-titulo">Dados Detalhados (blocos extraídos)</div>', unsafe_allow_html=True)
        for nome, df in blocos.items():
            with st.expander(f"Bloco: {nome.title()} ({len(df)} linhas)"):
                st.dataframe(df, use_container_width=True, hide_index=True)

    st.markdown('<div class="rodape">Dashboard iFood Insights · ETL automático · Streamlit + Pandas + Plotly</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()
