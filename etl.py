# -*- coding: utf-8 -*-
"""Motor de importação e processamento dos relatórios do iFood.

Suporta os 4 relatórios (Vendas, Cardápio, Logística, Pedidos),
detecção automática de tipo, validação, deduplicação por ID de pedido,
cruzamento pedidos x logística e cache do Streamlit.
"""
from typing import Any, Dict, List, Optional, Tuple
import logging
import pandas as pd
import streamlit as st

import data_quality as dq
from config import (
    COLUNAS_BLOCO, MAPEAMENTO_COLUNAS, normalizar_col, normalizar_classe,
    _e_cabecalho, _mapear_colunas,
    RELATORIO_VENDAS, RELATORIO_CARDAPIO, RELATORIO_LOGISTICA, RELATORIO_PEDIDOS,
    COLUNAS_PEDIDOS, COLUNAS_LOGISTICA, COLUNAS_VENDAS,
    MAPEAMENTO_PEDIDOS, MAPEAMENTO_LOGISTICA, MAPEAMENTO_VENDAS,
    COL_PEDIDO_ID, COL_PEDIDO_DATA, COL_PEDIDO_STATUS, COL_PEDIDO_VALOR_ITENS,
    COL_PEDIDO_TOTAL_PAGO, COL_PEDIDO_VALOR_LIQUIDO, COL_PEDIDO_FORMA_PAGTO,
    COL_PEDIDO_TIPO_ENTREGA, COL_PEDIDO_INCENTIVO_IFOOD, COL_PEDIDO_INCENTIVO_LOJA,
    COL_PEDIDO_INCENTIVO_REDE, COL_PEDIDO_TAXA_SERVICO, COL_PEDIDO_TAXAS_COMISSOES,
    COL_LOG_PREPARO, COL_LOG_ENTREGA_REAL, COL_LOG_ENTREGA_PROMETIDO, COL_LOG_ATRASO,
    COL_LOG_DISTANCIA, COL_LOG_TAXA_ENTREGA, COL_LOG_VALOR_ITENS, COL_LOG_STATUS,
    COL_LOG_MOTIVO_CANCELAMENTO,
    COL_ITEM_PRODUTO, COL_ITEM_CATEGORIA, COL_ITEM_PEDIDOS, COL_ITEM_QUANTIDADE,
    COL_ITEM_VALOR, COL_ITEM_PROMO_QTD, COL_ITEM_VISITAS,
    COL_COMPLEMENTO_NOME, COL_COMPLEMENTO_CLASSE, COL_COMPLEMENTO_PEDIDOS,
    COL_COMPLEMENTO_VALOR,
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Leitura bruta de arquivo (cacheado)
# ---------------------------------------------------------------------------
@st.cache_data(max_entries=10, show_spinner="Lendo arquivo...")
def ler_fonte(fonte: Any) -> Any:
    """Lê o arquivo de origem (caminho ou objeto de arquivo).

    Retorna DataFrame (CSV/Excel de uma planilha) ou dict {nome_planilha: DataFrame}
    (Excel com múltiplas planilhas).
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


# ---------------------------------------------------------------------------
# Extração de blocos do relatório de Cardápio (preservado, compatível)
# ---------------------------------------------------------------------------
def _tipar_colunas(df: pd.DataFrame) -> pd.DataFrame:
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


def extrair_blocos_cardapio(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Detecta e extrai blocos funil/itens/complementos de um relatório de cardápio."""
    import html as html_mod
    linhas = [
        [html_mod.unescape(v) if isinstance(v, str) else v for v in linha]
        for linha in df.itertuples(index=False, name=None)
    ]

    posicao: Dict[str, int] = {}
    for i, linha in enumerate(linhas):
        for bloco in COLUNAS_BLOCO:
            if bloco not in posicao and _e_cabecalho(linha, bloco):
                posicao[bloco] = i

    if not posicao:
        raise ValueError(
            "Nenhum bloco foi identificdo. Verifique se o arquivo contém os "
            "blocos esperados (funil, itens, complementos)."
        )

    ordem = sorted(posicao.items(), key=lambda kv: kv[1])
    blocos: Dict[str, pd.DataFrame] = {}

    for j, (bloco, i) in enumerate(ordem):
        fim = ordem[j + 1][1] if j + 1 < len(ordem) else len(linhas)

        cab = linhas[i]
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


# ---------------------------------------------------------------------------
# Normalização de relatórios de pedido / logística / vendas
# ---------------------------------------------------------------------------
def _mapear_df_para_canonico(df: pd.DataFrame, mapeamento: Dict[str, str]) -> pd.DataFrame:
    """Renomeia colunas do DataFrame para nomes canônicos internos quando possível."""
    df = df.copy()
    novos_nomes = {}
    for c in df.columns:
        k = normalizar_col(c)
        if k in mapeamento:
            novos_nomes[c] = mapeamento[k]
    df = df.rename(columns=novos_nomes)
    return df


def _converter_datas(df: pd.DataFrame) -> pd.DataFrame:
    """Converte colunas de data para datetime (dayfirst)."""
    df = df.copy()
    for c in df.columns:
        if normalizar_col(c) in ("dataehoradopedido", "dataprodutodopedido"):
            df[c] = pd.to_datetime(df[c], errors="coerce", dayfirst=True)
    return df


def _converter_moedas(df: pd.DataFrame) -> pd.DataFrame:
    """Converte colunas monetárias para numérico."""
    df = df.copy()
    for c in df.columns:
        k = normalizar_col(c)
        if k.endswith("r$") or "valor" in k or "taxa" in k or "incentivo" in k or "comissao" in k:
            try:
                df[c] = pd.to_numeric(df[c], errors="coerce")
            except (ValueError, TypeError):
                pass
    return df


def normalizar_relatorio_pedidos(df: pd.DataFrame) -> pd.DataFrame:
    df = _mapear_df_para_canonico(df, MAPEAMENTO_PEDIDOS)
    df = _converter_datas(df)
    df = _converter_moedas(df)
    # Garante colunas canônicas internas quando existem nomes originais.
    renome = {}
    for c in df.columns:
        k = normalizar_col(c)
        if k in ("idcompletodopedido",):
            renome[c] = COL_PEDIDO_ID
        elif k == "dataehoradopedido":
            renome[c] = COL_PEDIDO_DATA
        elif k == "statusfinaldopedido":
            renome[c] = COL_PEDIDO_STATUS
        elif k == "valordositensr":
            renome[c] = COL_PEDIDO_VALOR_ITENS
        elif k == "totalpagopeloclienter":
            renome[c] = COL_PEDIDO_TOTAL_PAGO
        elif k == "taxadeentregapagpeloclienter":
            renome[c] = COL_PEDIDO_TAXA_ENTREGA
        elif k == "valorporliquido":
            renome[c] = COL_PEDIDO_VALOR_LIQUIDO
        elif k == "formadepagamento":
            renome[c] = COL_PEDIDO_FORMA_PAGTO
        elif k == "tipodeentrega":
            renome[c] = COL_PEDIDO_TIPO_ENTREGA
        elif k == "incentivopromocionaldoifoodr":
            renome[c] = COL_PEDIDO_INCENTIVO_IFOOD
        elif k == "incentivopromocionaldaloja":
            renome[c] = COL_PEDIDO_INCENTIVO_LOJA
        elif k == "incentivopromocionaldarede":
            renome[c] = COL_PEDIDO_INCENTIVO_REDE
        elif k == "taxadeservicor":
            renome[c] = COL_PEDIDO_TAXA_SERVICO
        elif k == "taxasecomissoesr":
            renome[c] = COL_PEDIDO_TAXAS_COMISSOES
    if renome:
        df = df.rename(columns=renome)
    return df


def normalizar_relatorio_logistica(df: pd.DataFrame) -> pd.DataFrame:
    df = _mapear_df_para_canonico(df, MAPEAMENTO_LOGISTICA)
    df = _converter_datas(df)
    df = _converter_moedas(df)
    renome = {}
    for c in df.columns:
        k = normalizar_col(c)
        if k == "idcompletodopedido":
            renome[c] = COL_PEDIDO_ID
        elif k == "dataehoradopedido":
            renome[c] = COL_PEDIDO_DATA
        elif k == "statusfinaldopedido":
            renome[c] = COL_LOG_STATUS
        elif k == "tempodepreparodopedidomin":
            renome[c] = COL_LOG_PREPARO
        elif k == "tempodaentregarealizadamin":
            renome[c] = COL_LOG_ENTREGA_REAL
        elif k == "tempoprometidodeentregamin":
            renome[c] = COL_LOG_ENTREGA_PROMETIDO
        elif k == "tempodeatrasoemrelacaoaotempoprometidodeentregamin":
            renome[c] = COL_LOG_ATRASO
        elif k == "distanciapercorridaatteaoclientekm":
            renome[c] = COL_LOG_DISTANCIA
        elif k == "taxadeentregapagpeloclienter":
            renome[c] = COL_LOG_TAXA_ENTREGA
        elif k == "valortotaldositensdopeditorn":
            renome[c] = COL_LOG_VALOR_ITENS
        elif k == "motivodocancelamento":
            renome[c] = COL_LOG_MOTIVO_CANCELAMENTO
    if renome:
        df = df.rename(columns=renome)
    return df


def normalizar_relatorio_vendas(df: pd.DataFrame) -> pd.DataFrame:
    df = _mapear_df_para_canonico(df, MAPEAMENTO_VENDAS)
    df = _converter_moedas(df)
    return df


# ---------------------------------------------------------------------------
# Processamento principal (cacheado)
# ---------------------------------------------------------------------------
@st.cache_data(max_entries=10, show_spinner="Processando dados...")
def processar_dados(fonte) -> Dict[str, Any]:
    """Processa um único arquivo e retorna dicionário estruturado por tipo."""
    dados = ler_fonte(fonte)
    resultado: Dict[str, Any] = {
        "tipo": None,
        "arquivo": getattr(fonte, "name", str(fonte)),
        "blocos": {},
        "pedidos": None,
        "logistica": None,
        "vendas": None,
        "qualidade": None,
        "cruzado": None,
        "estatisticas_cruzamento": {},
    }

    if isinstance(dados, dict):
        # Excel com múltiplas planilhas: tenta cada uma.
        for _, df in dados.items():
            try:
                tipo, df_limpo, qualidade = dq.validar_arquivo(df, resultado["arquivo"])
            except Exception as exc:
                logger.warning("Falha ao validar planilha: %s", exc)
                continue
            if tipo is not None:
                resultado = _montar_resultado(resultado, tipo, df_limpo, qualidade)
                if resultado["tipo"] is None:
                    resultado["tipo"] = tipo
                continue
            # Fallback: relatório de Cardápio (cada aba corresponde a um bloco;
            # a detecção por assinatura atinge apenas 1 elemento por aba, abaixo do limiar).
            try:
                blocos = extrair_blocos_cardapio(df)
            except Exception as exc:
                logger.warning("Bloco ignorado ao processar planilha: %s", exc)
                continue
            if blocos:
                resultado["tipo"] = RELATORIO_CARDAPIO
                q = dq.RegistroQualidade(resultado["arquivo"], RELATORIO_CARDAPIO)
                q.registros_lidos = sum(len(b) for b in blocos.values())
                q.registros_validos = q.registros_lidos
                q.valido = True
                resultado["qualidade"] = q
                for k, v in blocos.items():
                    if k not in resultado["blocos"]:
                        resultado["blocos"][k] = v
                    elif v is not None and not v.empty:
                        resultado["blocos"][k] = pd.concat(
                            [resultado["blocos"][k], v], ignore_index=True
                        ).drop_duplicates()
        return resultado

    tipo, df_limpo, qualidade = dq.validar_arquivo(dados, resultado["arquivo"])
    if tipo is None:
        # Fallback cardápio para arquivo único (CSV, por exemplo).
        try:
            blocos = extrair_blocos_cardapio(dados)
        except Exception:
            blocos = {}
        if blocos:
            resultado["tipo"] = RELATORIO_CARDAPIO
            q = dq.RegistroQualidade(resultado["arquivo"], RELATORIO_CARDAPIO)
            q.registros_lidos = sum(len(b) for b in blocos.values())
            q.registros_validos = q.registros_lidos
            q.valido = True
            resultado["qualidade"] = q
            resultado["blocos"] = blocos
            return resultado
    resultado = _montar_resultado(resultado, tipo, df_limpo, qualidade)
    if resultado["tipo"] is None:
        resultado["tipo"] = tipo
    return resultado


def _montar_resultado(resultado: Dict[str, Any], tipo: str, df: pd.DataFrame,
                      qualidade: dq.RegistroQualidade) -> Dict[str, Any]:
    resultado["qualidade"] = qualidade
    if tipo == RELATORIO_CARDAPIO:
        try:
            blocos = extrair_blocos_cardapio(df)
            resultado["blocos"] = blocos
        except Exception as exc:
            logger.warning("Falha ao extrair blocos do cardápio: %s", exc)
            qualidade.erros.append(str(exc))
            qualidade.valido = False
    elif tipo == RELATORIO_PEDIDOS:
        df_n = normalizar_relatorio_pedidos(df)
        df_n = dq.remover_duplicados_por_id(df_n)
        resultado["pedidos"] = df_n
    elif tipo == RELATORIO_LOGISTICA:
        df_n = normalizar_relatorio_logistica(df)
        df_n = dq.remover_duplicados_por_id(df_n)
        resultado["logistica"] = df_n
    elif tipo == RELATORIO_VENDAS:
        resultado["vendas"] = normalizar_relatorio_vendas(df)
    return resultado


@st.cache_data(max_entries=10, show_spinner="Cruzando pedidos e logística...")
def cruzar_pedidos_logistica_cache(
    pedidos: Optional[pd.DataFrame], logistica: Optional[pd.DataFrame]
) -> Tuple[Optional[pd.DataFrame], Dict[str, int]]:
    """Wrapper cacheado do cruzamento pedidos x logística."""
    if pedidos is None or pedidos.empty:
        return None, {"pedidos": 0, "logistica": 0, "com_match": 0, "sem_match": 0}
    if logistica is None or logistica.empty:
        return pedidos.assign(_tem_logistica=False), {
            "pedidos": len(pedidos), "logistica": 0, "com_match": 0, "sem_match": len(pedidos),
        }
    return dq.cruzar_pedidos_logistica(pedidos, logistica)


def processar_multiplos_arquivos(fontes: List[Any]) -> Dict[str, Any]:
    """Processa múltiplos arquivos e consolida em uma única estrutura.

    Evita duplicação de pedidos (pelo ID) e combina blocos de cardápio.
    """
    consolidado: Dict[str, Any] = {
        "arquivos": [],
        "tipo": None,
        "blocos": {},
        "pedidos": [],
        "logistica": [],
        "vendas": [],
        "qualidades": [],
        "cruzado": None,
        "estatisticas_cruzamento": {},
    }

    for fonte in fontes:
        try:
            res = processar_dados(fonte)
        except Exception as exc:
            logger.error("Erro ao processar %s: %s", getattr(fonte, "name", fonte), exc)
            continue
        consolidado["arquivos"].append(res["arquivo"])
        if res.get("qualidade"):
            consolidado["qualidades"].append(res["qualidade"].resumo())
        if res.get("tipo") and consolidado["tipo"] is None:
            consolidado["tipo"] = res["tipo"]

        for k, v in (res.get("blocos") or {}).items():
            if k not in consolidado["blocos"]:
                consolidado["blocos"][k] = v
            elif v is not None and not v.empty:
                consolidado["blocos"][k] = pd.concat(
                    [consolidado["blocos"][k], v], ignore_index=True
                ).drop_duplicates()

        if res.get("pedidos") is not None and not res["pedidos"].empty:
            consolidado["pedidos"].append(res["pedidos"])
        if res.get("logistica") is not None and not res["logistica"].empty:
            consolidado["logistica"].append(res["logistica"])
        if res.get("vendas") is not None:
            consolidado["vendas"].append(res["vendas"])

    # Concatena pedidos e remove duplicados globais.
    if consolidado["pedidos"]:
        df_p = pd.concat(consolidado["pedidos"], ignore_index=True)
        df_p = dq.remover_duplicados_por_id(df_p)
        consolidado["pedidos"] = df_p
    else:
        consolidado["pedidos"] = pd.DataFrame()
    if consolidado["logistica"]:
        df_l = pd.concat(consolidado["logistica"], ignore_index=True)
        df_l = dq.remover_duplicados_por_id(df_l)
        consolidado["logistica"] = df_l
    else:
        consolidado["logistica"] = pd.DataFrame()

    if consolidado["pedidos"] is not None or consolidado["logistica"] is not None:
        cruzado, stats = dq.cruzar_pedidos_logistica(
            consolidado["pedidos"], consolidado["logistica"]
        )
        consolidado["cruzado"] = cruzado
        consolidado["estatisticas_cruzamento"] = stats

    return consolidado
