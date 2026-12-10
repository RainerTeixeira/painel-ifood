# -*- coding: utf-8 -*-
"""Filtros e exploração dos dados: período, produto, categoria, status, dia da semana, horário."""
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
from config import normalizar_col

# ---------------------------------------------------------------------------
# Opções de coluna (preservado, compatível)
# ---------------------------------------------------------------------------
def _opcoes_colunas(blocos: Dict[str, pd.DataFrame], coluna: str) -> List[str]:
    valores: set = set()
    for df in blocos.values():
        if df is not None and coluna in df.columns:
            valores.update(str(v) for v in df[coluna].dropna().unique())
    return sorted(valores)


def opcoes_coluna_df(df: Optional[pd.DataFrame], coluna: str) -> List[str]:
    """Opções distintas de uma coluna em um único DataFrame."""
    if df is None or df.empty or coluna not in df.columns:
        return []
    return sorted(str(v) for v in df[coluna].dropna().unique())


# ---------------------------------------------------------------------------
# Filtro de blocos (cardápio) - preservado e estendido
# ---------------------------------------------------------------------------
def filtrar_blocos(
    blocos: Dict[str, pd.DataFrame],
    lojas: Optional[List[str]] = None,
    estado: str = "Todos",
    cidade: str = "Todos",
    periodo: str = "Todos",
    produtos: Optional[List[str]] = None,
    categorias: Optional[List[str]] = None,
    status: Optional[List[str]] = None,
) -> Dict[str, pd.DataFrame]:
    """
    Aplica filtros a cada bloco de cardápio.
    lojas/estado/cidade/periodo mantêm compatibilidade com a versão anterior.
    produtos/categorias filtram o bloco 'itens'.
    status filtra blocos que tenham coluna de status (quando aplicável).
    """
    filtros: List[Tuple[str, str, Any]] = []
    if lojas:
        filtros.append(("Loja", "Nome da Loja", list(lojas)))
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

        colunas_necessarias = [col for _, col, _ in filtros]
        if any(col not in df.columns for col in colunas_necessarias):
            nova[nome] = df.iloc[0:0]
            continue

        mask = pd.Series(True, index=df.index)
        for rotulo, col, valor in filtros:
            if rotulo == "Loja":
                mask &= df[col].isin(valor)
            else:
                mask &= df[col].astype(str) == valor

        # Filtro específico de produto (bloco itens).
        if produtos and nome == "itens" and "Nome do item" in df.columns:
            mask &= df["Nome do item"].astype(str).isin(produtos)

        # Filtro específico de categoria (bloco itens).
        if categorias and nome == "itens" and "Categoria" in df.columns:
            mask &= df["Categoria"].astype(str).isin(categorias)

        nova[nome] = df[mask]

    return nova


# ---------------------------------------------------------------------------
# Filtros no DataFrame cruzado de pedidos (+logística)
# ---------------------------------------------------------------------------
def _col_data(df: pd.DataFrame) -> Optional[str]:
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            return c
    return None


def filtrar_pedidos(
    df: Optional[pd.DataFrame],
    periodo_inicio=None,
    periodo_fim=None,
    status: Optional[List[str]] = None,
    formas_pagamento: Optional[List[str]] = None,
    tipos_entrega: Optional[List[str]] = None,
    valor_min: Optional[float] = None,
    valor_max: Optional[float] = None,
) -> Optional[pd.DataFrame]:
    """Filtra o DataFrame cruzado de pedidos por período, status, pagamento, entrega e valor."""
    if df is None or df.empty:
        return df
    df = df.copy()

    col_data = _col_data(df)
    if col_data and (periodo_inicio is not None or periodo_fim is not None):
        datas = pd.to_datetime(df[col_data], errors="coerce")
        if periodo_inicio is not None:
            mask = datas >= pd.Timestamp(periodo_inicio)
            df = df[mask]
            datas = datas[mask]
        if periodo_fim is not None:
            mask = datas <= pd.Timestamp(periodo_fim) + pd.Timedelta(days=1)
            df = df[mask]

    col_status = next((c for c in df.columns if normalizar_col(c) == "statuspedido"), None)
    if status and col_status:
        df = df[df[col_status].astype(str).str.strip().str.lower().isin([s.lower() for s in status])]

    col_pagto = next((c for c in df.columns if normalizar_col(c) == "formadepagamento"), None)
    if formas_pagamento and col_pagto:
        df = df[df[col_pagto].astype(str).isin(formas_pagamento)]

    col_entrega = next((c for c in df.columns if normalizar_col(c) == "tipoentrega"), None)
    if tipos_entrega and col_entrega:
        df = df[df[col_entrega].astype(str).isin(tipos_entrega)]

    col_valor = next((c for c in df.columns if normalizar_col(c) == "totalpagopeloclienter"), None)
    if col_valor:
        v = pd.to_numeric(df[col_valor], errors="coerce")
        if valor_min is not None:
            df = df[v >= valor_min]
        if valor_max is not None:
            df = df[v <= valor_max]

    return df


def adicionar_colunas_tempo(df: Optional[pd.DataFrame]) -> Optional[pd.DataFrame]:
    """Adiciona colunas de dia da semana, hora, mês e trimestre a partir da data do pedido."""
    if df is None or df.empty:
        return df
    df = df.copy()
    col_data = _col_data(df)
    if col_data is None:
        return df
    datas = pd.to_datetime(df[col_data], errors="coerce")
    df["_dia_semana"] = datas.dt.day_name(locale="pt_BR").fillna("Não informado")
    df["_hora"] = datas.dt.hour
    df["_mes"] = datas.dt.month
    df["_turno_calculado"] = datas.dt.hour.apply(
        lambda h: "Manhã" if 6 <= h < 12 else ("Almoço" if 12 <= h < 18 else ("Jantar" if 18 <= h < 23 else "Madrugada"))
    )
    return df


def opcoes_dia_semana(df: Optional[pd.DataFrame]) -> List[str]:
    if df is None or df.empty or "_dia_semana" not in df.columns:
        return []
    return sorted(str(v) for v in df["_dia_semana"].dropna().unique())


def opcoes_hora(df: Optional[pd.DataFrame]) -> List[int]:
    if df is None or df.empty or "_hora" not in df.columns:
        return []
    return sorted(int(v) for v in df["_hora"].dropna().unique())


def filtrar_por_dia_semana(df: Optional[pd.DataFrame], dias: Optional[List[str]]) -> Optional[pd.DataFrame]:
    if df is None or df.empty or not dias or "_dia_semana" not in df.columns:
        return df
    return df[df["_dia_semana"].isin(dias)]


def filtrar_por_hora(df: Optional[pd.DataFrame], horas: Optional[List[int]]) -> Optional[pd.DataFrame]:
    if df is None or df.empty or not horas or "_hora" not in df.columns:
        return df
    return df[df["_hora"].isin(horas)]
