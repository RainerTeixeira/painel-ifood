# -*- coding: utf-8 -*-
import html
import logging
from typing import Any, Dict
import pandas as pd
import streamlit as st
from config import (COLUNAS_BLOCO, MAPEAMENTO_COLUNAS, normalizar_col, normalizar_classe,
    _e_cabecalho, _mapear_colunas)
logger = logging.getLogger(__name__)

@st.cache_data(max_entries=10, show_spinner="Lendo arquivo...")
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


@st.cache_data(max_entries=10, show_spinner="Extraindo blocos...")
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


@st.cache_data(max_entries=10, show_spinner="Processando dados...")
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


