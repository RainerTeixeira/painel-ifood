# -*- coding: utf-8 -*-
"""Controle de qualidade e validação dos dados importados."""
from typing import Any, Dict, List, Optional, Tuple
import logging
import pandas as pd
from config import (
    COLUNAS_PEDIDOS, COLUNAS_LOGISTICA, COLUNAS_VENDAS, COLUNAS_BLOCO,
    COL_PEDIDO_ID, COL_LOG_PREPARO, COL_LOG_ENTREGA_REAL, COL_LOG_ENTREGA_PROMETIDO,
    COL_LOG_ATRASO, COL_LOG_DISTANCIA, COL_LOG_TAXA_ENTREGA, COL_LOG_VALOR_ITENS,
    COL_LOG_STATUS, COL_LOG_MOTIVO_CANCELAMENTO,
    COL_ITEM_PRODUTO, COL_ITEM_VALOR,
)
logger = logging.getLogger(__name__)


class ErroImportacao(Exception):
    """Erro capturado durante a importação de um relatório."""
    pass


class RegistroQualidade:
    """Resultado da validação de um arquivo importado."""
    def __init__(self, nome_arquivo: str, tipo_relatorio: str):
        self.nome_arquivo = nome_arquivo
        self.tipo_relatorio = tipo_relatorio
        self.registros_lidos = 0
        self.registros_validos = 0
        self.registros_duplicados = 0
        self.registros_com_nulos = 0
        self.colunas_ausentes: List[str] = []
        self.colunas_presentes: List[str] = []
        self.erros: List[str] = []
        self.avisos: List[str] = []
        self.data_inicio: Optional[str] = None
        self.data_fim: Optional[str] = None
        self.valido = False

    def resumo(self) -> Dict[str, Any]:
        return {
            "arquivo": self.nome_arquivo,
            "tipo": self.tipo_relatorio,
            "registros_lidos": self.registros_lidos,
            "registros_validos": self.registros_validos,
            "registros_duplicados": self.registros_duplicados,
            "registros_com_nulos": self.registros_com_nulos,
            "colunas_ausentes": self.colunas_ausentes,
            "colunas_presentes": self.colunas_presentes,
            "erros": self.erros,
            "avisos": self.avisos,
            "data_inicio": self.data_inicio,
            "data_fim": self.data_fim,
            "valido": self.valido,
        }


def normalizar_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Remove linhas/colunas totalmente vazias e normaliza cabeçalhos."""
    df = df.dropna(axis=0, how="all").dropna(axis=1, how="all")
    df = df.reset_index(drop=True)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _promover_primeira_linha_a_cabecalho(df: pd.DataFrame) -> pd.DataFrame:
    """Quando o arquivo foi lido sem header (colunas 0,1,2...), usa a primeira
    linha de dados como nomes de colunas e a remove do corpo."""
    if df.empty:
        return df
    if all(str(c).isdigit() for c in df.columns):
        df = df.copy()
        df.columns = [str(c).strip() for c in df.iloc[0].tolist()]
        df = df.iloc[1:].reset_index(drop=True)
    return df


def detectar_tipo_relatorio(df: pd.DataFrame) -> Optional[str]:
    """Identifica qual dos 4 relatórios do iFood o DataFrame representa.

    Suporta arquivos lidos sem header (colunas 0,1,2...), usando a primeira
    linha como candidatos a nomes de coluna.
    """
    colunas_norm = {normalizar_col(c) for c in df.columns}
    # Se as colunas são inteiros (header=None), considera também a linha 0.
    if all(str(c).isdigit() for c in df.columns) and not df.empty:
        colunas_norm |= {normalizar_col(v) for v in df.iloc[0].tolist() if pd.notna(v)}

    pontuacao = {}
    for tipo, assinatura in {
        "vendas": {"totaldevendaspedidos", "valortotaldavendas", "ticketmedio", "novosclientes"},
        "cardapio": {"nomedoitem", "classificacao", "concluidosperiodoanterior"},
        "logistica": {"idcompletodopedido", "dataehoradopedido", "tempodepreparodopedidomin", "tempodaentregarealizadamin"},
        "pedidos": {"idcompletodopedido", "dataehoradopedido", "valordositensr", "totalpagopeloclienter", "valorporliquido"},
    }.items():
        intersecao = colunas_norm & assinatura
        pontuacao[tipo] = len(intersecao)
    if not pontuacao:
        return None
    tipo = max(pontuacao, key=pontuacao.get)
    return tipo if pontuacao[tipo] >= 2 else None


def colunas_efetivas(df: pd.DataFrame) -> List[str]:
    """Retorna os nomes efetivos das colunas. Quando o arquivo foi lido sem
    header (colunas 0,1,2...), usa a primeira linha como nomes de coluna."""
    if df.empty:
        return [str(c) for c in df.columns]
    if all(str(c).isdigit() for c in df.columns):
        return [str(v).strip() for v in df.iloc[0].tolist()]
    return [str(c) for c in df.columns]


def linhas_dados(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna apenas as linhas de dados: promove a linha 0 a cabeçalho (quando
    as colunas são inteiros) e a remove do corpo."""
    if df.empty:
        return df
    if all(str(c).isdigit() for c in df.columns):
        df = df.copy()
        df.columns = [str(v).strip() for v in df.iloc[0].tolist()]
        return df.iloc[1:].reset_index(drop=True)
    return df


def normalizar_col(nome: Any) -> str:
    import unicodedata
    if nome is None:
        return ""
    s = unicodedata.normalize("NFKD", str(nome))
    return "".join(ch for ch in s if ch.isalnum()).lower()


def validar_arquivo(df_bruto: pd.DataFrame, nome_arquivo: str) -> Tuple[Optional[str], Optional[pd.DataFrame], RegistroQualidade]:
    """
    Valida um DataFrame bruto lido de Excel/CSV.
    Retorna (tipo_relatorio, df_limpo, qualidade) ou (None, None, qualidade) em falha.
    """
    q = RegistroQualidade(nome_arquivo, "desconhecido")
    df = normalizar_dataframe(df_bruto)
    if df.empty:
        q.erros.append("Arquivo vazio após remoção de linhas/colunas em branco.")
        q.valido = False
        return None, None, q

    # Quando lido sem header (colunas 0,1,2...), a linha 0 é o cabeçalho.
    colunas = colunas_efetivas(df)

    tipo = detectar_tipo_relatorio(df)
    q.tipo_relatorio = tipo or "desconhecido"

    if tipo is None:
        q.erros.append(
            "Não foi possível identificar o tipo de relatório. "
            "Esperado um dos 4 relatórios do iFood: Vendas, Cardápio, Logística ou Pedidos."
        )
        q.valido = False
        # Para cardápio a linha 0 é parte da estrutura de blocos; para os demais
        # relatórios ela é cabeçalho e deve ser removida das linhas de dados.
        df_dados = df if (tipo == "cardapio") else linhas_dados(df)
        return None, df_dados, q

    # O cardápio mantém a linha 0 (cabeçalho de blocos) para extração posterior.
    # Os demais relatórios promovem a linha 0 a cabeçalho e removem do corpo.
    df_dados = df if tipo == "cardapio" else linhas_dados(df)

    q.registros_lidos = len(df_dados)
    q.colunas_presentes = colunas

    # Verifica colunas essenciais por tipo.
    essenciais = {
        "vendas": ["Total de vendas (pedidos)", "Valor total de vendas", "Id da loja"],
        "cardapio": ["Nome do item", "Valor Total"],
        "logistica": ["ID COMPLETO DO PEDIDO", "DATA E HORA DO PEDIDO", "STATUS FINAL DO PEDIDO"],
        "pedidos": ["ID COMPLETO DO PEDIDO", "DATA E HORA DO PEDIDO", "STATUS FINAL DO PEDIDO", "VALOR DOS ITENS (R$)"],
    }[tipo]

    colunas_df = set(colunas)
    ausentes = [c for c in essenciais if c not in colunas_df]
    if ausentes:
        q.colunas_ausentes = ausentes
        q.erros.append(f"Colunas essenciais ausentes: {', '.join(ausentes)}")
        q.valido = False
        return tipo, df_dados, q

    # Datas.
    col_data = None
    for c in colunas:
        if normalizar_col(c) == "dataehoradopedido":
            col_data = c
            break
    if col_data and col_data in df_dados.columns:
        datas = pd.to_datetime(df_dados[col_data], errors="coerce", dayfirst=True)
        nulas = datas.isna().sum()
        if nulas > 0:
            q.registros_com_nulos += int(nulas)
            q.avisos.append(f"{nulas} registro(s) com data/hora inválida.")
        datas_validas = datas.dropna()
        if not datas_validas.empty:
            q.data_inicio = str(datas_validas.min().date())
            q.data_fim = str(datas_validas.max().date())

    # Duplicidades por ID de pedido (quando disponível).
    col_id = None
    for c in colunas:
        if normalizar_col(c) == "idcompletodopedido":
            col_id = c
            break
    if col_id and col_id in df_dados.columns:
        ids = df_dados[col_id].astype(str)
        duplicados = int(ids.duplicated().sum())
        q.registros_duplicados = duplicados
        if duplicados > 0:
            q.avisos.append(f"{duplicados} registro(s) duplicado(s) pelo ID do pedido.")

    # Nulos em colunas essenciais.
    nulos_essenciais = 0
    for c in essenciais:
        if c in df_dados.columns:
            nulos_essenciais += int(df_dados[c].isna().sum())
    if nulos_essenciais > 0:
        q.registros_com_nulos += nulos_essenciais
        q.avisos.append(f"{nulos_essenciais} valor(es) ausente(s) em colunas essenciais.")

    q.registros_validos = q.registros_lidos - q.registros_duplicados
    q.valido = len(q.erros) == 0
    return tipo, df_dados, q


def remover_duplicados_por_id(df: pd.DataFrame) -> pd.DataFrame:
    """Remove linhas duplicadas mantendo a primeira ocorrência por ID do pedido."""
    col_id = None
    for c in df.columns:
        if normalizar_col(c) == "idcompletodopedido":
            col_id = c
            break
    if col_id is None:
        return df
    antes = len(df)
    df = df.drop_duplicates(subset=[col_id], keep="first")
    logger.info("Removidos %d duplicados por %s", antes - len(df), col_id)
    return df


def validar_valores_monetarios(df: pd.DataFrame, colunas: List[str]) -> List[str]:
    """Retorna avisos sobre valores monetários fora do esperado (negativos inesperados)."""
    avisos: List[str] = []
    for c in colunas:
        if c not in df.columns:
            continue
        s = pd.to_numeric(df[c], errors="coerce")
        negativos = int((s < 0).sum())
        if negativos > 0:
            avisos.append(f"{negativos} valor(es) negativo(s) na coluna '{c}'.")
    return avisos


def cruzar_pedidos_logistica(df_pedidos: pd.DataFrame, df_logistica: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """
    Faz join entre pedidos e logística pelo ID COMPLETO DO PEDIDO.
    Retorna (df_cruzado, estatisticas). Não duplica faturamento: o valor financeiro
    vem de pedidos; o logístico vem de logística.
    """
    col_id_p = next((c for c in df_pedidos.columns if normalizar_col(c) in ("idcompletodopedido", "idpedido")), None)
    col_id_l = next((c for c in df_logistica.columns if normalizar_col(c) in ("idcompletodopedido", "idpedido")), None)
    stats = {"pedidos": len(df_pedidos), "logistica": len(df_logistica), "com_match": 0, "sem_match": 0}

    if col_id_p is None or col_id_l is None:
        stats["com_match"] = 0
        stats["sem_match"] = stats["pedidos"]
        return df_pedidos.assign(_tem_logistica=False), stats

    df_p = df_pedidos.copy()
    df_l = df_logistica.copy()
    df_p[col_id_p] = df_p[col_id_p].astype(str).str.strip()
    df_l[col_id_l] = df_l[col_id_l].astype(str).str.strip()

    colunas_log_uteis = [col_id_l]
    candidatos = {
        COL_LOG_PREPARO: [COL_LOG_PREPARO, "TEMPO DE PREPARO DO PEDIDO (MIN)"],
        COL_LOG_ENTREGA_REAL: [COL_LOG_ENTREGA_REAL, "TEMPO DA ENTREGA REALIZADA (MIN)"],
        COL_LOG_ENTREGA_PROMETIDO: [COL_LOG_ENTREGA_PROMETIDO, "TEMPO PROMETIDO DE ENTREGA (MIN)"],
        COL_LOG_ATRASO: [COL_LOG_ATRASO, "TEMPO DE ATRASO EM RELAÇÃO AO TEMPO PROMETIDO DE ENTREGA (MIN)"],
        COL_LOG_DISTANCIA: [COL_LOG_DISTANCIA, "DISTÂNCIA PERCORRIDA ATÉ O CLIENTE (KM)"],
        COL_LOG_TAXA_ENTREGA: [COL_LOG_TAXA_ENTREGA, "TAXA DE ENTREGA PAGA PELO CLIENTE (R$)"],
        COL_LOG_VALOR_ITENS: [COL_LOG_VALOR_ITENS, "VALOR TOTAL DOS ITENS DO PEDIDO (R$)"],
        COL_LOG_STATUS: [COL_LOG_STATUS, "STATUS FINAL DO PEDIDO"],
        COL_LOG_MOTIVO_CANCELAMENTO: [COL_LOG_MOTIVO_CANCELAMENTO, "MOTIVO DO CANCELAMENTO"],
    }
    for alvo, opcoes in candidatos.items():
        achado = next((o for o in opcoes if o in df_l.columns), None)
        if achado:
            colunas_log_uteis.append(achado)
            candidatos[alvo] = achado  # substitui por nome real encontrado

    df_l_sub = df_l[colunas_log_uteis].copy()
    renome = {col_id_l: COL_PEDIDO_ID}
    for alvo, real in candidatos.items():
        if alvo != real and real in df_l_sub.columns:
            renome[real] = alvo
    df_l_sub = df_l_sub.rename(columns=renome)

    df_cruzado = df_p.merge(df_l_sub, left_on=col_id_p, right_on=COL_PEDIDO_ID, how="left")
    tem = df_cruzado[COL_LOG_PREPARO].notna() if COL_LOG_PREPARO in df_cruzado.columns else pd.Series(False, index=df_cruzado.index)
    stats["com_match"] = int(tem.sum())
    stats["sem_match"] = stats["pedidos"] - stats["com_match"]
    return df_cruzado, stats
