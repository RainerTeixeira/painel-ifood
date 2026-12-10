# -*- coding: utf-8 -*-
"""Priorizador de Ações: 'O Que Faço HOJE?'
Uma única ação prioritária por semana com checklist, baseada em
impacto estimado × facilidade de execução ÷ urgência.
"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import streamlit as st


@dataclass
class AcaoPrioritaria:
    """Uma ação única recomendada para a semana."""
    id: str
    titulo: str
    descricao: str
    impacto_estimado: str  # ex: "+R$ 1.200/mês"
    esforco: str  # ex: "5 min no portal iFood"
    urgencia: str  # "Crítica" | "Alta" | "Média" | "Baixa"
    categoria: str  # "preco" | "promocao" | "cardapio" | "operacao" | "qualidade"
    passo_a_passo: List[str]
    medicao: str  # como saber se funcionou
    premissa: str
    data_geracao: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    concluida: bool = False
    data_conclusao: Optional[str] = None


# Base de conhecimento de ações por trigger
ACOES_CATALOGO = {
    # Faturamento
    "queda_faturamento": AcaoPrioritaria(
        id="queda_faturamento",
        titulo="Investigar queda de faturamento",
        descricao="Faturamento caiu >15% vs período anterior. Verificar disponibilidade, preços e promoções dos itens campeões.",
        impacto_estimado="Recuperar R$ X/semana",
        esforco="15-30 min (portal iFood + planilha)",
        urgencia="Crítica",
        categoria="faturamento",
        passo_a_passo=[
            "Abra o portal iFood Gestor → Relatórios → Vendas",
            "Compare faturamento dos últimos 7 dias vs 7 dias anteriores",
            "Identifique quais produtos caíram mais",
            "Verifique se estavam disponíveis nos horários de pico",
            "Confira se preços foram alterados acidentalmente",
            "Veja se promoções concorrentes afetaram",
            "Corrija disponibilidade/preço e monitore 48h",
        ],
        medicao="Faturamento voltar ao nível anterior em 1 semana",
        premissa="Queda não é sazonal (feriado, clima extremo)",
    ),
    
    # Ticket médio
    "ticket_baixo": AcaoPrioritaria(
        id="ticket_baixo",
        titulo="Subir preço do produto campeão em R$ 2-3",
        descricao="Seu item mais vendido tem margem para aumento pequeno sem perder volume. Maior alavanca de ticket.",
        impacto_estimado="+R$ 800-2.000/mês (ex: 500 pedidos × R$ 2)",
        esforco="2 min no portal iFood",
        urgencia="Alta",
        categoria="preco",
        passo_a_passo=[
            "Identifique seu produto campeão (Módulo Produtos → Ranking)",
            "Confira se ele é 'Estrela' ou 'Cavalo de batalha' (Engenharia de Cardápio)",
            "No portal iFood: Cardápio → Editar item → Ajustar preço +R$ 2,00",
            "Salve e monitore volume por 7 dias",
            "Se volume caiu >10%, volte o preço",
        ],
        medicao="Ticket médio subir R$ 2-3 sem queda >10% no volume do item",
        premissa="Item tem conversão > 3% e não é commodity (preço de referência)",
    ),
    
    "ticket_baixo_complementos": AcaoPrioritaria(
        id="ticket_baixo_complementos",
        titulo="Ativar sugestão automática de bebida nos pratos principais",
        descricao="Cross-sell automático: iFood sugere bebida no carrinho. 20-30% aceitam = +R$ 4-8/ticket.",
        impacto_estimado="+R$ 600-1.500/mês",
        esforco="3 min no portal iFood",
        urgencia="Alta",
        categoria="cardapio",
        passo_a_passo=[
            "Portal iFood → Cardápio → Configurações de sugestão",
            "Ative 'Sugerir bebidas nos pratos principais'",
            "Defina preço atrativo (ex: Refri 350ml por R$ 6-7)",
            "Salve e teste fazendo pedido teste",
            "Monitore attach rate de bebidas por 14 dias",
        ],
        medicao="% de pedidos com bebida subir de 15% → 35% em 2 semanas",
        premissa="Tem bebidas cadastradas com fotos e preços competitivos",
    ),
    
    # Dependência de promoção
    "promocao_alta": AcaoPrioritaria(
        id="promocao_alta",
        titulo="Testar 1 dia sem promoção por semana",
        descricao="Dependência de promoção > 60%. Teste remover desconto na 3ª feira (dia fraco) e medir impacto.",
        impacto_estimado="+R$ 500-1.500/mês em margem",
        esforco="5 min no portal iFood",
        urgencia="Alta",
        categoria="promocao",
        passo_a_passo=[
            "Identifique dia de menor movimento (Módulo Vendas → Por dia da semana)",
            "Portal iFood → Promoções → Desative promoções nesse dia",
            "Monitore pedidos e faturamento nesse dia por 3 semanas",
            "Se volume caiu < 15%: mantenha sem promoção = margem pura",
            "Se volume caiu > 20%: reative mas teste desconto menor (10% vs 20%)",
        ],
        medicao="Dependência de promoção cair de 70% → 50% sem perda >15% volume",
        premissa="Dia testado não é seu pico de vendas (sex/sáb/dom)",
    ),
    
    # Cancelamento
    "cancelamento_alto": AcaoPrioritaria(
        id="cancelamento_alto",
        titulo="Corrigir top motivo de cancelamento",
        descricao="Taxa cancelamento > 10%. O motivo #1 costuma ser 'Demora' ou 'Item indisponível'. Correção direta = recupera pedidos.",
        impacto_estimado="Recuperar 3-8 pedidos/semana = +R$ 400-1.200",
        esforco="10-20 min (conferir estoque + ajustar preparo)",
        urgencia="Crítica",
        categoria="operacao",
        passo_a_passo=[
            "Módulo Logística → Motivos de cancelamento → Veja o #1",
            "Se 'Item indisponível': marque como indisponível no portal ANTES do pico",
            "Se 'Demora/Preparo': identifique item mais lento (Grf Preparo×Entrega) e simplifique",
            "Se 'Cliente cancelou': verifique se frete está alto para sua região",
            "Corrija e monitore taxa por 7 dias",
        ],
        medicao="Taxa cancelamento cair de >10% → <8% em 2 semanas",
        premissa="Motivo principal é acionável (estoque/preparo), não externo (cliente arrependido)",
    ),
    
    # Preparo lento
    "preparo_lento": AcaoPrioritaria(
        id="preparo_lento",
        titulo="Simplificar preparo do item mais lento",
        descricao="Preparo médio > 25 min. Item 'gargalo' atrasa TODOS os pedidos. Simplifique montagem ou retire do cardápio no pico.",
        impacto_estimado="Reduzir preparo médio 5-8 min = -30% atrasos",
        esforco="15-30 min (teste na cozinha + portal)",
        urgencia="Alta",
        categoria="operacao",
        passo_a_passo=[
            "Grf Logística → Preparo vs Entrega → Identifique pontos acima da diagonal (preparo > 20 min)",
            "Veja quais itens estão nesses pedidos (Módulo Produtos → Ranking)",
            "Na cozinha: cronometre montagem do item problema",
            "Opções: pré-porcionar ingredientes, simplificar etapas, ou mover para 'sob encomenda'",
            "Teste no próximo pico e meça preparo médio",
        ],
        medicao="Preparo médio cair de 28 min → 20 min em 1 semana",
        premissa="Item não é seu 'Estrela' (se for, invista em equipamento/processo em vez de retirar)",
    ),
    
    # Atraso entrega
    "atraso_alto": AcaoPrioritaria(
        id="atraso_alto",
        titulo="Reduzir preparo para dar folga ao entregador",
        descricao="Atraso médio > 10 min. Você controla preparo; entrega depende do iFood. Meta: preparo < 15 min para compensar variações de trânsito.",
        impacto_estimado="Reduzir atraso 3-5 min = menos cancelamentos + melhor avaliação",
        esforco="10-20 min (ajustar cardápio/processo)",
        urgencia="Alta",
        categoria="operacao",
        passo_a_passo=[
            "Confira preparo médio atual (Dashboard → Logística)",
            "Se preparo > 20 min: aplique ação 'preparo_lento' acima",
            "Se preparo OK (< 15 min) mas atraso alto: embale melhor (evita devolução), confira endereço no iFood",
            "Considere fechar 30 min antes se madrugada tem poucos pedidos e muito atraso",
        ],
        medicao="Atraso médio cair de 12 min → 7 min em 2 semanas",
        premissa="Preparo é o gargalo (preparo + espera entregador > prometido)",
    ),
    
    # Cauda longa
    "cauda_longa": AcaoPrioritaria(
        id="cauda_longa",
        titulo="Remover ou fundir 3 itens da cauda longa",
        descricao="Itens com < 2% participação cada dão trabalho de estoque/preparo. Remova os 3 piores (baixa venda + alta complexidade).",
        impacto_estimado="Menos desperdício, preparo mais rápido, cardápio mais limpo",
        esforco="10 min no portal iFood",
        urgencia="Média",
        categoria="cardapio",
        passo_a_passo=[
            "Módulo Produtos → Curva ABC → Classe C (últimos 10% faturamento)",
            "Identifique 3 itens: baixa venda + ingredientes perecíveis/complexos",
            "Portal iFood → Cardápio → Desative (não delete, pode reativar)",
            "Comunique equipe: 'Itens X, Y, Z pausados para focar nos campeões'",
            "Monitore se clientes reclamam (raro) e faturamento total",
        ],
        medicao="Cardápio enxuto: -15% SKUs, preparo médio -2 min, sem queda faturamento",
        premissa="Itens não são complementares obrigatórios de pratos campeões",
    ),
    
    # Produto campeão sem foto
    "campeao_sem_foto": AcaoPrioritaria(
        id="campeao_sem_foto",
        titulo="Colocar foto profissional no produto campeão",
        descricao="Seu top 1 faturamento não tem foto ou tem foto ruim. Foto boa = +15-25% conversão nesse item.",
        impacto_estimado="+R$ 500-1.500/mês no item campeão",
        esforco="30 min (tirar foto + upload portal)",
        urgencia="Alta",
        categoria="cardapio",
        passo_a_passo=[
            "Módulo Produtos → Ranking → Identifique produto #1",
            "Tire foto: luz natural, prato montado como vai ao cliente, fundo limpo, ângulo 45°",
            "Portal iFood → Cardápio → Editar item → Upload foto",
            "Preencha descrição completa: ingredientes, peso, alergênicos",
            "Monitore conversão desse item por 14 dias",
        ],
        medicao="Conversão do item subir de ex: 3% → 4.5% (+50% relativo)",
        premissa="Item já vende bem (prova de demanda), foto é o único gap",
    ),
    
    # Horário fraco
    "horario_fraco": AcaoPrioritaria(
        id="horario_fraco",
        titulo="Criar promoção 'Happy Hour' no horário vazio",
        descricao="Horário 15-17h ou 22-23h com < 20% da média de pedidos. Promoção direcionada atrai demanda ociosa.",
        impacto_estimado="+5-15 pedidos/dia no horário fraco = +R$ 1.000-3.000/mês",
        esforco="5 min no portal iFood",
        urgencia="Média",
        categoria="promocao",
        passo_a_passo=[
            "Módulo Vendas → Por hora → Identifique horário com menos pedidos",
            "Portal iFood → Promoções → Nova → 'Horário específico'",
            "Ex: 'Combo X-Burger + Batata + Refri por R$ 29 (das 15h às 17h)'",
            "Defina orçamento diário baixo (ex: R$ 30/dia) para testar",
            "Monitore volume no horário por 14 dias",
        ],
        medicao="Pedidos no horário fraco subir 2x (ex: 3 → 6/dia) com margem positiva",
        premissa="Equipe e ingredientes dão conta do volume extra no horário",
    ),
    
    # Qualidade dados
    "dados_incompletos": AcaoPrioritaria(
        id="dados_incompletos",
        titulo="Importar os 4 relatórios iFood (Vendas, Cardápio, Logística, Pedidos)",
        descricao="Painel só tem dados parciais. Com 4 relatórios: ticket real, margem, preparo, entrega, cancelamento, consultor IA completo.",
        impacto_estimado="Desbloqueia TODAS as análises e recomendações",
        esforco="10 min (baixar 4 Excel no portal iFood + arrastar aqui)",
        urgencia="Crítica",
        categoria="qualidade",
        passo_a_passo=[
            "Portal iFood Gestor → Relatórios → Baixe: Vendas, Cardápio, Logística, Pedidos (últimos 30 dias)",
            "Arraste os 4 arquivos de uma vez no painel (sidebar → 'Selecionar relatórios')",
            "Aguarde processamento (barra de progresso)",
            "Verifique Módulo Qualidade: todos válidos, cruzamento pedidos×logística > 80% match",
            "Volte ao Dashboard: agora tem KPIs completos + Consultor IA ativo",
        ],
        medicao="Módulo Qualidade mostra 4/4 relatórios válidos, cruzamento > 80%",
        premissa="Acesso ao portal iFood Gestor com permissão de relatórios",
    ),
}


def detectar_triggers(dados: Dict[str, Any], metricas: Dict[str, Any] = None) -> List[str]:
    """Detecta quais triggers estão ativos baseado nos dados/métricas atuais.
    Retorna lista de IDs de ações candidatas, ordenadas por prioridade."""
    if not dados:
        return ["dados_incompletos"]
    
    triggers_ativos = []
    blocos = dados.get("blocos", {})
    df_cruzado = dados.get("cruzado")
    df_pedidos = blocos.get("pedidos") if isinstance(blocos, dict) else None
    
    # Métricas derivadas se não passadas
    if metricas is None:
        from metrics import calcular_metricas, metricas_pedidos, metricas_logistica
        metricas = calcular_metricas(blocos)
        if df_cruzado is not None:
            m_ped = metricas_pedidos(df_cruzado)
            m_log = metricas_logistica(df_cruzado)
            metricas.update(m_ped)
            metricas.update(m_log)
    
    # 1. Dados incompletos
    tipos_presentes = set(dados.get("tipos_relatorios", []))
    if len(tipos_presentes) < 4:
        triggers_ativos.append("dados_incompletos")
    
    # 2. Queda faturamento
    var_fat = metricas.get("var_faturamento_pct") or metricas.get("var_concluidos")
    if var_fat is not None and var_fat <= -15:
        triggers_ativos.append("queda_faturamento")
    
    # 3. Ticket baixo (heurística: ticket < R$ 35 para maioria categorias)
    ticket = metricas.get("ticket_medio") or metricas.get("ticket_medio_concluido")
    if ticket is not None and ticket < 35:
        triggers_ativos.append("ticket_baixo")
        # Verifica se tem complementos para cross-sell
        if blocos.get("complementos") is not None:
            triggers_ativos.append("ticket_baixo_complementos")
    
    # 4. Dependência promoção alta
    dep_promo = metricas.get("dep_promo", 0)
    if dep_promo > 0.60:
        triggers_ativos.append("promocao_alta")
    
    # 5. Cancelamento alto
    tx_cancel = metricas.get("taxa_cancelamento")
    if tx_cancel is not None and tx_cancel > 0.10:
        triggers_ativos.append("cancelamento_alto")
    
    # 6. Preparo lento
    prep_medio = metricas.get("tempo_preparo_medio")
    if prep_medio is not None and prep_medio > 25:
        triggers_ativos.append("preparo_lento")
    
    # 7. Atraso alto
    atraso = metricas.get("atraso_medio")
    if atraso is not None and atraso > 10:
        triggers_ativos.append("atraso_alto")
    
    # 8. Cauda longa (muitos itens Classe C)
    # Precisa verificar no módulo produtos - simplificado aqui
    df_itens = blocos.get("itens")
    if df_itens is not None and not df_itens.empty:
        from metrics import curva_abc
        df_abc = curva_abc(df_itens)
        if df_abc is not None and not df_abc.empty:
            classe_c = df_abc[df_abc["classe"] == "C"]
            if len(classe_c) > 5:
                triggers_ativos.append("cauda_longa")
    
    # 9. Produto campeão sem foto - não dá pra detectar automaticamente, skip
    
    # 10. Horário fraco
    if df_cruzado is not None:
        from charts import criar_grafico_vendas_por_hora
        # Heurística simplificada: se tem dados de hora
        triggers_ativos.append("horario_fraco")
    
    # Ordenar por prioridade
    ordem_prioridade = {"Crítica": 0, "Alta": 1, "Média": 2, "Baixa": 3}
    triggers_ativos.sort(key=lambda t: ordem_prioridade.get(ACOES_CATALOGO[t].urgencia, 99))
    
    return triggers_ativos


def obter_acao_da_semana(dados: Dict[str, Any], metricas: Dict[str, Any] = None) -> Optional[AcaoPrioritaria]:
    """Retorna a única ação prioritária para esta semana."""
    triggers = detectar_triggers(dados, metricas)
    if not triggers:
        return None
    
    # Pega a de maior prioridade
    trigger_top = triggers[0]
    acao = ACOES_CATALOGO[trigger_top]
    
    # Verifica se já foi concluída esta semana
    historico = st.session_state.get("historico_acoes", {})
    chave_semana = f"{acao.id}_{datetime.now().strftime('%Y-W%U')}"
    if historico.get(chave_semana, {}).get("concluida"):
        # Tenta a próxima
        for t in triggers[1:]:
            a = ACOES_CATALOGO[t]
            chave = f"{a.id}_{datetime.now().strftime('%Y-W%U')}"
            if not historico.get(chave, {}).get("concluida"):
                return a
        return None  # Todas concluídas
    
    return acao


def marcar_acao_concluida(acao_id: str) -> None:
    """Marca ação como concluída no histórico da semana."""
    historico = st.session_state.get("historico_acoes", {})
    chave_semana = f"{acao_id}_{datetime.now().strftime('%Y-W%U')}"
    historico[chave_semana] = {
        "concluida": True,
        "data_conclusao": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    st.session_state.historico_acoes = historico


def obter_historico_acoes(limite: int = 10) -> List[Dict[str, Any]]:
    """Retorna histórico de ações concluídas."""
    historico = st.session_state.get("historico_acoes", {})
    itens = []
    for chave, info in historico.items():
        if info.get("concluida"):
            acao_id = chave.rsplit("_", 1)[0]
            acao = ACOES_CATALOGO.get(acao_id)
            if acao:
                itens.append({
                    "acao": acao.titulo,
                    "data": info["data_conclusao"],
                    "impacto": acao.impacto_estimado,
                })
    itens.sort(key=lambda x: x["data"], reverse=True)
    return itens[:limite]


def render_acao_da_semana(dados: Dict[str, Any], metricas: Dict[str, Any] = None) -> None:
    """Renderiza o card 'O Que Faço HOJE?' no topo do Dashboard."""
    acao = obter_acao_da_semana(dados, metricas)
    
    if not acao:
        st.success("🎉 Nenhuma ação crítica pendente! Sua loja está nos trilhos. Use o Consultor IA para otimizações finas.", icon="✅")
        return
    
    # Card principal
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, var(--cor-primaria) 0%, var(--cor-primaria-escuro) 100%);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            color: white;
            box-shadow: 0 10px 25px -5px rgba(37, 99, 235, 0.4);
        ">
            <div style="display:flex; align-items:flex-start; justify-content:space-between; gap:1rem;">
                <div style="flex:1;">
                    <div style="font-size:0.7rem; font-weight:700; text-transform:uppercase; letter-spacing:0.1em; opacity:0.9; margin-bottom:0.5rem;">
                        🎯 AÇÃO DA SEMANA · {acao.urgencia}
                    </div>
                    <div style="font-size:1.25rem; font-weight:800; line-height:1.3; margin-bottom:0.75rem;">
                        {acao.titulo}
                    </div>
                    <div style="font-size:0.95rem; opacity:0.95; line-height:1.5; margin-bottom:1rem;">
                        {acao.descricao}
                    </div>
                    <div style="display:flex; gap:1.5rem; flex-wrap:wrap; font-size:0.85rem; opacity:0.9;">
                        <span>💰 <b>Impacto:</b> {acao.impacto_estimado}</span>
                        <span>⚡ <b>Esforço:</b> {acao.esforco}</span>
                        <span>📂 <b>Categoria:</b> {acao.categoria.title()}</span>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    # Passo a passo expansível
    with st.expander("📋 Passo a passo (clique para expandir)", expanded=False):
        for i, passo in enumerate(acao.passo_a_passo, 1):
            st.markdown(f"**{i}.** {passo}")
        
        st.divider()
        st.markdown(f"**📏 Como medir sucesso:** {acao.medicao}")
        st.caption(f"⚠️ Premissa: {acao.premissa}")
    
    # Botão concluir
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("✅ Feito!", key=f"btn_concluir_{acao.id}", use_container_width=True, type="primary"):
            marcar_acao_concluida(acao.id)
            st.success("Ação marcada como concluída! Próxima ação aparecerá na semana que vem.")
            st.rerun()
    
    with col2:
        if st.button("⏭️ Pular esta semana", key=f"btn_pular_{acao.id}", use_container_width=True):
            # Marca como pulada (não concluída, mas não mostra mais esta semana)
            historico = st.session_state.get("historico_acoes", {})
            chave_semana = f"{acao.id}_{datetime.now().strftime('%Y-W%U')}"
            historico[chave_semana] = {"pulou": True, "data": datetime.now().strftime("%Y-%m-%d")}
            st.session_state.historico_acoes = historico
            st.rerun()
    
    # Histórico recente
    historico = obter_historico_acoes(5)
    if historico:
        with st.expander("Historico de acoes concluidas", expanded=False):
            for h in historico:
                acao = h['acao']
                data = h['data']
                impacto = h['impacto']
                st.markdown(f"OK **{acao}** - {data} - *Impacto: {impacto}*")


def render_seletor_acao_manual(dados: Dict[str, Any]) -> None:
    """Permite escolher ação manualmente se discordar da automática."""
    triggers = detectar_triggers(dados)
    acoes_disponiveis = [ACOES_CATALOGO[t] for t in triggers]
    
    if not acoes_disponiveis:
        return
    
    with st.expander("🔄 Escolher outra ação prioritária", expanded=False):
        opcoes = {f"{a.titulo} ({a.urgencia})": a.id for a in acoes_disponiveis}
        escolha = st.selectbox("Selecione:", list(opcoes.keys()), key="sel_acao_manual")
        if st.button("Definir como ação da semana", key="btn_definir_manual"):
            acao_id = opcoes[escolha]
            # Salva preferência manual para esta semana
            historico = st.session_state.get("historico_acoes", {})
            chave_semana = f"manual_{datetime.now().strftime('%Y-W%U')}"
            historico[chave_semana] = {"acao_id": acao_id, "data": datetime.now().strftime("%Y-%m-%d")}
            st.session_state.historico_acoes = historico
            st.rerun()