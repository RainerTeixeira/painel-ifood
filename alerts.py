# -*- coding: utf-8 -*-
"""Sistema de alertas inteligentes com limites configuráveis.
Versão estendida com alertas enriquecidos: custo de oportunidade + passo a passo imediato.
"""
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
            alertas.append(_enriquecer_alerta({
                "nivel": "Crítica",
                "categoria": "qualidade",
                "titulo": f"Falha ao importar {q.get('arquivo', 'arquivo')}",
                "mensagem": "; ".join(q.get("erros", [])[:2]) or "Arquivo não pôde ser lido.",
                "acao": "Substitua o arquivo pelo relatório original do iFood.",
            }, dados, comparacao))
        elif q.get("registros_duplicados", 0) > 0:
            alertas.append(_enriquecer_alerta({
                "nivel": "Média",
                "categoria": "qualidade",
                "titulo": f"Duplicados em {q.get('arquivo', 'arquivo')}",
                "mensagem": f"{q['registros_duplicados']} registro(s) duplicado(s) removido(s) automaticamente.",
                "acao": "Verifique o arquivo fonte para evitar registros repetidos.",
            }, dados, comparacao))

    if df_cruzado is None or df_cruzado.empty:
        return alertas

    m = metricas_pedidos(df_cruzado)
    ml = metricas_logistica(df_cruzado)

    # Queda de faturamento vs anterior.
    if comparacao:
        vf = comparacao.get("variacao_faturamento_pct")
        if vf is not None and vf <= lim["queda_faturamento_pct"]:
            alertas.append(_enriquecer_alerta({
                "nivel": "Crítica" if vf <= -30 else "Alta",
                "categoria": "faturamento",
                "titulo": "Queda de faturamento vs. período anterior",
                "mensagem": f"Faturamento {abs(vf):.1f}% inferior ao período anterior.",
                "acao": "Rever preços, promoções e disponibilidade dos produtos campeões.",
            }, dados, comparacao))
        vp = comparacao.get("variacao_pedidos_pct")
        if vp is not None and vp <= lim["queda_pedidos_pct"]:
            alertas.append(_enriquecer_alerta({
                "nivel": "Alta",
                "categoria": "volume",
                "titulo": "Redução de pedidos vs. período anterior",
                "mensagem": f"{abs(vp):.1f}% menos pedidos que o período anterior.",
                "acao": "Divulgue a loja nos horários e dias de menor movimento.",
            }, dados, comparacao))

    # Cancelamentos.
    if m["pedidos_cancelados"] > 0 and m["taxa_cancelamento"] * 100 >= lim["taxa_cancelamento_max_pct"]:
        alertas.append(_enriquecer_alerta({
            "nivel": "Alta",
            "categoria": "cancelamento",
            "titulo": "Taxa de cancelamento elevada",
            "mensagem": f"{fmt_percentual(m['taxa_cancelamento'])} de cancelamentos ({m['pedidos_cancelados']} pedido(s)).",
            "acao": "Verifique motivos de cancelamento e ajuste disponibilidade/tempo de preparo.",
        }, dados, comparacao))

    # Operação / logística.
    if ml.get("dados_disponiveis"):
        if ml["atraso_medio"] >= lim["atraso_entrega_min"]:
            alertas.append(_enriquecer_alerta({
                "nivel": "Alta",
                "categoria": "operacao",
                "titulo": "Atraso nas entregas",
                "mensagem": f"Atraso médio de {ml['atraso_medio']:.1f} min; {ml['pedidos_atrasados']} pedido(s) fora do prazo.",
                "acao": "Avalie preparo vs alocação do entregador e ajuste a promessa de entrega.",
            }, dados, comparacao))
        if ml["tempo_preparo_medio"] >= lim["preparo_medio_max_min"]:
            alertas.append(_enriquecer_alerta({
                "nivel": "Média",
                "categoria": "operacao",
                "titulo": "Tempo de preparo elevado",
                "mensagem": f"Preparo médio de {ml['tempo_preparo_medio']:.1f} min.",
                "acao": "Revise o fluxo da cozinha nos horários de pico.",
            }, dados, comparacao))

    return alertas


def _enriquecer_alerta(alerta_base: Dict[str, Any], dados: Dict[str, Any], comparacao: Dict[str, Any] = None) -> Dict[str, Any]:
    """Adiciona custo de oportunidade, passo a passo e contexto ao alerta base."""
    categoria = alerta_base.get("categoria", "")
    nivel = alerta_base.get("nivel", "Média")
    
    # Calcula métricas base
    df_cruzado = dados.get("pedidos")
    m = metricas_pedidos(df_cruzado) if df_cruzado is not None else {}
    ml = metricas_logistica(df_cruzado) if df_cruzado is not None else {}
    ticket = m.get("ticket_medio_concluido", m.get("ticket_medio", 0))
    pedidos_semana = _estimar_pedidos_semana(m)
    
    enriquecido = dict(alerta_base)
    
    # Adiciona campos enriquecidos por categoria
    if categoria == "faturamento":
        enriquecido.update(_enriquecer_faturamento(alerta_base, m, pedidos_semana, ticket, comparacao))
    elif categoria == "volume":
        enriquecido.update(_enriquecer_volume(alerta_base, m, pedidos_semana, ticket))
    elif categoria == "cancelamento":
        enriquecido.update(_enriquecer_cancelamento(alerta_base, m, pedidos_semana, ticket, dados))
    elif categoria == "operacao":
        if "atraso" in alerta_base.get("titulo", "").lower():
            enriquecido.update(_enriquecer_atraso(alerta_base, ml, pedidos_semana, ticket))
        else:
            enriquecido.update(_enriquecer_preparo(alerta_base, ml, pedidos_semana, ticket))
    elif categoria == "qualidade":
        enriquecido.update(_enriquecer_qualidade(alerta_base, dados))
    
    # Adiciona passo a passo padrão se não tiver
    if "passo_a_passo" not in enriquecido:
        enriquecido["passo_a_passo"] = _gerar_passo_a_passo_padrao(categoria, alerta_base.get("acao", ""))
    
    return enriquecido


def _estimar_pedidos_semana(m: Dict[str, Any]) -> int:
    """Estima pedidos por semana baseado nos dados do período."""
    pedidos_periodo = m.get("total_pedidos", m.get("pedidos_concluidos", 0))
    periodo_inicio = m.get("periodo_inicio")
    periodo_fim = m.get("periodo_fim")
    
    if periodo_inicio and periodo_fim and hasattr(periodo_inicio, 'date'):
        dias = (periodo_fim - periodo_inicio).days
        semanas = max(dias / 7, 1)
        return int(pedidos_periodo / semanas)
    return max(pedidos_periodo, 1)


def _enriquecer_faturamento(alerta: Dict, m: Dict, pedidos_semana: int, ticket: float, comparacao: Dict) -> Dict:
    queda_pct = abs(comparacao.get("variacao_faturamento_pct", 0)) if comparacao else 0
    faturamento_atual = m.get("total_pago_cliente", m.get("faturamento_bruto_itens", 0))
    faturamento_anterior = faturamento_atual / (1 - queda_pct/100) if queda_pct < 100 else 0
    perda_semanal = (faturamento_anterior - faturamento_atual) / max((comparacao.get("dias_periodo", 7) / 7) if comparacao else 1, 1)
    
    return {
        "custo_oportunidade": f"Perda estimada: {fmt_moeda(perda_semanal)}/semana ({fmt_moeda(perda_semanal * 4)}/mês)",
        "impacto_financeiro": f"Se não corrigir: -{fmt_moeda(perda_semanal * 4)}/mês no faturamento",
        "urgencia_dias": 3 if alerta["nivel"] == "Crítica" else 7,
        "passo_a_passo": [
            "1. Abra Módulo Vendas → Evolução: identifique QUANDO caiu (dia/hora específica)",
            "2. Módulo Produtos → Ranking: quais itens caíram mais? Estavam disponíveis no pico?",
            "3. Portal iFood: verifique se preços foram alterados acidentalmente",
            "4. Confira promoções ativas: concorrente lançou promo agressiva?",
            "5. Corrija disponibilidade/preço HOJE e monitore 48h",
        ],
    }


def _enriquecer_volume(alerta: Dict, m: Dict, pedidos_semana: int, ticket: float) -> Dict:
    queda_pct = abs(m.get("variacao_pedidos_pct", 0)) if "variacao_pedidos_pct" in m else 15
    pedidos_perdidos_semana = int(pedidos_semana * queda_pct / 100)
    perda_receita = pedidos_perdidos_semana * ticket
    
    return {
        "custo_oportunidade": f"~{pedidos_perdidos_semana} pedidos/semana perdidos = -{fmt_moeda(perda_receita)}/semana",
        "impacto_financeiro": f"Projeção mês: -{fmt_moeda(perda_receita * 4)} se não recuperar volume",
        "urgencia_dias": 7,
        "passo_a_passo": [
            "1. Módulo Vendas → Por dia/hora: identifique horários com maior queda",
            "2. Crie promoção 'Happy Hour' dirigida só no horário fraco (ex: 15-17h)",
            "3. Ative iFood Ads: R$ 50-100/semana focado no bairro/raio de entrega",
            "4. Verifique avaliação: se < 4.5, iFood esconde sua loja na busca → foque avaliação",
            "5. Teste: 'Combo Família' nos dias fracos para puxar ticket + volume",
        ],
    }


def _enriquecer_cancelamento(alerta: Dict, m: Dict, pedidos_semana: int, ticket: float, dados: Dict) -> Dict:
    taxa = m.get("taxa_cancelamento", 0) * 100
    cancelados_semana = int(pedidos_semana * taxa / 100)
    perda_receita = cancelados_semana * ticket
    
    # Busca top motivo se disponível
    df_cruzado = dados.get("pedidos")
    top_motivo = "Indisponível"
    if df_cruzado is not None:
        from metrics import metricas_logistica
        ml = metricas_logistica(df_cruzado)
        motivos = ml.get("motivos_cancelamento", {})
        if motivos:
            top_motivo = max(motivos, key=motivos.get)
    
    return {
        "custo_oportunidade": f"~{cancelados_semana} pedidos/semana cancelados = -{fmt_moeda(perda_receita)}/semana",
        "impacto_financeiro": f"Projeção mês: -{fmt_moeda(perda_receita * 4)} + avaliação cai",
        "top_motivo": top_motivo,
        "urgencia_dias": 2,
        "passo_a_passo": [
            f"1. Motivo #1: '{top_motivo}' → ataque esse primeiro",
            "2. Se 'Item indisponível': marque como indisponível no portal ANTES do pico",
            "3. Se 'Demora/Preparo': Módulo Logística → Preparo vs Entrega → identifique item mais lento",
            "4. Simplifique montagem do item problema OU retire do cardápio no horário de pico",
            "5. Se 'Cliente cancelou': verifique se frete está alto para sua região no portal",
        ],
    }


def _enriquecer_atraso(alerta: Dict, ml: Dict, pedidos_semana: int, ticket: float) -> Dict:
    atraso = ml.get("atraso_medio", 0)
    pedidos_atrasados = ml.get("pedidos_atrasados", 0)
    # Estimativa conservadora: 15% dos atrasados cancelam ou dão avaliação baixa
    perdidos = int(pedidos_atrasados * 0.15)
    perda_receita = perdidos * ticket
    
    return {
        "custo_oportunidade": f"~{perdidos} pedidos/semana perdidos por atraso = -{fmt_moeda(perda_receita)}/semana",
        "impacto_financeiro": f"Projeção mês: -{fmt_moeda(perda_receita * 4)} + avaliação cai → menos visibilidade",
        "urgencia_dias": 3,
        "passo_a_passo": [
            "1. Preparo é o gargalo? Módulo Logística → Preparo vs Entrega: pontos acima da diagonal",
            "2. Se preparo > 15 min: identifique item mais lento (Grf Preparo×Entrega) e simplifique",
            "3. Pré-prepare bases 30 min antes do pico (molhos, cortes, porções)",
            "4. Embale melhor: separe quente/frio, use pote térmico → evita devolução",
            "5. Se preparo OK (< 12 min) mas atraso alto: confira endereço no iFood, feche 30 min antes se madrugada vazio",
        ],
    }


def _enriquecer_preparo(alerta: Dict, ml: Dict, pedidos_semana: int, ticket: float) -> Dict:
    preparo = ml.get("tempo_preparo_medio", 0)
    # Prepara lento causa atraso + cancelamento
    atraso_estimado = max(0, preparo - 12)  # folga de 12 min
    pedidos_afetados = int(pedidos_semana * 0.3)  # 30% no pico
    perdidos = int(pedidos_afetados * 0.1 * (atraso_estimado / 10))  # heurística
    perda_receita = perdidos * ticket
    
    return {
        "custo_oportunidade": f"Preparo {preparo:.0f}min → estima {perdidos} pedidos/semana perdidos = -{fmt_moeda(perda_receita)}/semana",
        "impacto_financeiro": f"Projeção mês: -{fmt_moeda(perda_receita * 4)} + equipe estressada + avaliação",
        "urgencia_dias": 7,
        "passo_a_passo": [
            "1. Cronometre montagem dos Top 5 itens no horário REAL de pico (19-21h)",
            "2. Identifique etapa mais lenta: grelha? montagem? embalagem?",
            "4. Mise en place: pré-porcione ingredientes (hambúrgueres pesados, queijo fatiado, bacon cozido)",
            "5. Crie 'kit montagem' por item: tudo na ordem, à mão",
            "6. Teste 'modo pico': cardápio reduzido (Top 8) das 19-21h se preparo > 20 min",
        ],
    }


def _enriquecer_qualidade(alerta: Dict, dados: Dict) -> Dict:
    return {
        "custo_oportunidade": "Dados inválidos = decisões erradas = dinheiro perdido invisível",
        "impacto_financeiro": "Impossível calcular margem real, ticket, preparo, entrega sem dados completos",
        "urgencia_dias": 1,
        "passo_a_passo": [
            "1. Baixe os 4 relatórios originais no portal iFood Gestor (Vendas, Cardápio, Logística, Pedidos)",
            "2. Período: últimos 30 dias (ou mês fechado anterior)",
            "3. Arraste os 4 arquivos de uma vez no painel (sidebar → 'Selecionar relatórios')",
            "4. Aguarde processamento → Módulo Qualidade deve mostrar 4/4 válidos, cruzamento > 80%",
            "5. Volte ao Dashboard: agora tem KPIs completos + Consultor IA ativo",
        ],
    }


def _gerar_passo_a_passo_padrao(categoria: str, acao_base: str) -> List[str]:
    """Gera passo a passo genérico se não houver específico."""
    passos = {
        "faturamento": [
            "1. Identifique quando e onde caiu (Módulo Vendas → Evolução)",
            "2. Verifique disponibilidade dos Top 5 itens nos horários de pico",
            "3. Confira preços e promoções no portal iFood",
            "4. Corrija e monitore 48h",
        ],
        "volume": [
            "1. Identifique horários/dias fracos (Módulo Vendas → Por dia/hora)",
            "2. Crie promoção dirigida no horário fraco",
            "3. Ative iFood Ads com orçamento baixo para testar",
            "4. Monitore volume por 14 dias",
        ],
        "cancelamento": [
            "1. Veja top motivo de cancelamento (Módulo Logística/Inteligência)",
            "2. Corrija a causa raiz (estoque, preparo, frete)",
            "3. Monitore taxa por 7 dias",
        ],
        "operacao": [
            "1. Identifique gargalo: preparo ou entrega? (Módulo Logística)",
            "2. Se preparo: simplifique item mais lento",
            "3. Se entrega: embale melhor, confira endereço",
            "4. Monitore atraso por 7 dias",
        ],
        "qualidade": [
            "1. Baixe 4 relatórios originais do portal iFood",
            "2. Importe todos de uma vez no painel",
            "3. Verifique Módulo Qualidade: 4/4 válidos",
        ],
    }
    return passos.get(categoria, [
        "1. Leia a recomendação do Consultor IA (Módulo 🤖)",
        "2. Execute a ação prioritária da semana (Dashboard → 'O que faço HOJE?')",
        "3. Monitore resultado por 7 dias",
    ])


def resumo_alertas(alertas: List[Dict[str, Any]]) -> Dict[str, int]:
    return {
        "critica": sum(1 for a in alertas if a["nivel"] == "Crítica"),
        "alta": sum(1 for a in alertas if a["nivel"] == "Alta"),
        "media": sum(1 for a in alertas if a["nivel"] == "Média"),
        "baixa": sum(1 for a in alertas if a["nivel"] == "Baixa"),
        "total": len(alertas),
    }


def render_alerta_enriquecido(alerta: Dict[str, Any]) -> None:
    """Renderiza alerta enriquecido com custo de oportunidade e passo a passo."""
    nivel = alerta.get("nivel", "Média")
    cores = {"Crítica": "critica", "Alta": "alta", "Média": "media", "Baixa": "baixa"}
    icones = {"Crítica": "🔴", "Alta": "🟠", "Média": "🟡", "Baixa": "🟢"}
    cor_classe = cores.get(nivel, "media")
    icone = icones.get(nivel, "⚪")
    
    # Card principal
    st.markdown(
        f"""
        <div class="alerta-card {cor_classe}" style="border-left-color: var(--cor-{cor_classe});">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.5rem;">
                <div class="insight-titulo" style="font-size:0.95rem">{icone} {alerta.get('titulo', '')}</div>
                <span class="badge-prioridade {nivel.lower()}">{nivel}</span>
            </div>
            <div class="alerta-texto">{alerta.get('mensagem', '')}</div>
            <div style="font-size:0.85rem; color:var(--cor-alerta); font-weight:600; margin:0.5rem 0;">
                💰 <b>Custo de oportunidade:</b> {alerta.get('custo_oportunidade', 'Não calculado')}
            </div>
            <div style="font-size:0.8rem; color:var(--texto-suave); margin-bottom:0.5rem;">
                📉 <b>Impacto projetado:</b> {alerta.get('impacto_financeiro', 'Não calculado')}
            </div>
            <div style="font-size:0.8rem; color:var(--cor-primaria); font-weight:600; margin-bottom:0.75rem;">
                ⏰ <b>Resolva em:</b> {alerta.get('urgencia_dias', 7)} dias
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    # Passo a passo expansível
    if "passo_a_passo" in alerta and alerta["passo_a_passo"]:
        with st.expander("📋 Plano de ação imediato (clique para expandir)", expanded=False):
            for passo in alerta["passo_a_passo"]:
                st.markdown(passo)
            
            if "top_motivo" in alerta:
                st.caption(f"🎯 Motivo principal detectado: {alerta['top_motivo']}")