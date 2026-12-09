# -*- coding: utf-8 -*-
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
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


