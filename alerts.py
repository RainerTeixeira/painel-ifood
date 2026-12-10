# -*- coding: utf-8 -*-
"""Sistema de alertas inteligentes com limites configuráveis."""
from typing import Any, Dict, List, Optional
import pandas as pd
from metrics import metricas_pedidos, metricas_logistica, fmt_moeda, fmt_percentual
from config import LIMIARES_ALERTA


def gerar_alertas(dados: Dict[str, Any],
                  limiares: Optional[Dict[str, float]] = None) -> List[Dict[str, Any]]:
    """
    Gera alertas automáticos baseados nos dados reais.

    dados: dicionário com 'pedidos', 'logistica', 'qualidades', 'comparacao'.
    limiares: dicionário opcional para sobrescrever LIMIARES_ALERTA.
    """
    lim = dict(LIMIARES_ALERTA)
    if limiares:
        lim.update(limiares)

    alertas: List[Dict[str, Any]] = []
    df_cruzado = dados.get("pedidos")
    comparacao = dados.get("comparacao")
    qualidades = dados.get("qualidades") or []

    # Falhas de importação.
    for q in qualidades:
        if not q.get("valido"):
            alertas.append({
                "nivel": "Crítica",
                "categoria": "qualidade",
                "titulo": f"Falha ao importar {q.get('arquivo', 'arquivo')}",
                "mensagem": "; ".join(q.get("erros", [])[:2]) or "Arquivo não pôde ser lido.",
                "acao": "Substitua o arquivo pelo relatório original do iFood.",
            })
        elif q.get("registros_duplicados", 0) > 0:
            alertas.append({
                "nivel": "Média",
                "categoria": "qualidade",
                "titulo": f"Duplicados em {q.get('arquivo', 'arquivo')}",
                "mensagem": f"{q['registros_duplicados']} registro(s) duplicado(s) removido(s) automaticamente.",
                "acao": "Verifique o arquivo fonte para evitar registros repetidos.",
            })

    if df_cruzado is None or df_cruzado.empty:
        return alertas

    m = metricas_pedidos(df_cruzado)
    ml = metricas_logistica(df_cruzado)

    # Queda de faturamento vs anterior.
    if comparacao:
        vf = comparacao.get("variacao_faturamento_pct")
        if vf is not None and vf <= lim["queda_faturamento_pct"]:
            alertas.append({
                "nivel": "Crítica" if vf <= -30 else "Alta",
                "categoria": "faturamento",
                "titulo": "Queda de faturamento vs. período anterior",
                "mensagem": f"Faturamento {abs(vf):.1f}% inferior ao período anterior.",
                "acao": "Rever preços, promoções e disponibilidade dos produtos campeões.",
            })
        vp = comparacao.get("variacao_pedidos_pct")
        if vp is not None and vp <= lim["queda_pedidos_pct"]:
            alertas.append({
                "nivel": "Alta",
                "categoria": "volume",
                "titulo": "Redução de pedidos vs. período anterior",
                "mensagem": f"{abs(vp):.1f}% menos pedidos que o período anterior.",
                "acao": "Divulgue a loja nos horários e dias de menor movimento.",
            })

    # Cancelamentos.
    if m["pedidos_cancelados"] > 0 and m["taxa_cancelamento"] * 100 >= lim["taxa_cancelamento_max_pct"]:
        alertas.append({
            "nivel": "Alta",
            "categoria": "cancelamento",
            "titulo": "Taxa de cancelamento elevada",
            "mensagem": f"{fmt_percentual(m['taxa_cancelamento'])} de cancelamentos ({m['pedidos_cancelados']} pedido(s)).",
            "acao": "Verifique motivos de cancelamento e ajuste disponibilidade/tempo de preparo.",
        })

    # Operação / logística.
    if ml.get("dados_disponiveis"):
        if ml["atraso_medio"] >= lim["atraso_entrega_min"]:
            alertas.append({
                "nivel": "Alta",
                "categoria": "operacao",
                "titulo": "Atraso nas entregas",
                "mensagem": f"Atraso médio de {ml['atraso_medio']:.1f} min; {ml['pedidos_atrasados']} pedido(s) fora do prazo.",
                "acao": "Avalie preparo vs alocação do entregador e ajuste a promessa de entrega.",
            })
        if ml["tempo_preparo_medio"] >= lim["preparo_medio_max_min"]:
            alertas.append({
                "nivel": "Média",
                "categoria": "operacao",
                "titulo": "Tempo de preparo elevado",
                "mensagem": f"Preparo médio de {ml['tempo_preparo_medio']:.1f} min.",
                "acao": "Revise o fluxo da cozinha nos horários de pico.",
            })

    return alertas


def resumo_alertas(alertas: List[Dict[str, Any]]) -> Dict[str, int]:
    return {
        "critica": sum(1 for a in alertas if a["nivel"] == "Crítica"),
        "alta": sum(1 for a in alertas if a["nivel"] == "Alta"),
        "media": sum(1 for a in alertas if a["nivel"] == "Média"),
        "baixa": sum(1 for a in alertas if a["nivel"] == "Baixa"),
        "total": len(alertas),
    }
