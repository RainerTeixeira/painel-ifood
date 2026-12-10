# -*- coding: utf-8 -*-
"""Onboarding Guiado: 'Primeiros Passos com Seus Dados'
Wizard de 4 passos na primeira importação para orientar o dono da loja.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
import streamlit as st
from datetime import datetime


@dataclass
class PassoOnboarding:
    id: str
    titulo: str
    descricao: str
    acao_principal: str  # Texto do botão principal
    chave_estado: str  # Chave no session_state para marcar completo
    validacao: callable = None  # Função que retorna True se passo válido
    proximo_passos: List[str] = field(default_factory=list)  # IDs dos próximos passos


PASSOS_ONBOARDING = [
    PassoOnboarding(
        id="boas_vindas",
        titulo="Bem-vindo ao iFood Intelligence Pro! 🍽️",
        descricao="""Este painel transforma os relatórios do iFood em **decisões claras para crescer sua loja**.
        
**O que você vai ganhar:**
- 📊 **Visão única**: Faturamento real, ticket, conversão, cancelamento, preparo, entrega
- 🍽️ **Cardápio inteligente**: Quais pratos dar lucro, quais retirar, onde subir preço
- 🤖 **Consultor IA**: 3 ações prioritárias por semana com impacto estimado em reais
- 🚨 **Alertas proativos**: "Seu preparo está 28 min → perde 3 pedidos/semana = -R$ 450/mês"

**Para começar:** Baixe os 4 relatórios no portal iFood Gestor e arraste aqui.""",
        acao_principal="📁 Já tenho os relatórios → Importar",
        chave_estado="onboarding_arquivos_importados",
        validacao=lambda dados: dados is not None and len(dados.get("tipos_relatorios", [])) > 0,
        proximo_passos=["diagnostico_inicial"],
    ),
    PassoOnboarding(
        id="diagnostico_inicial",
        titulo="Seu diagnóstico inicial 📋",
        descricao="""Com base nos seus dados, aqui está o raio-X da sua loja:
        
**O que já sei:**
- 📅 Período analisado: {periodo}
- 📦 Total de pedidos: {total_pedidos}
- 💰 Faturamento bruto: {faturamento}
- 🎫 Ticket médio: {ticket}
- 🔄 Conversão: {conversao}%
- ❌ Cancelamento: {cancelamento}%
- ⏱️ Preparo médio: {preparo} min
- 🚚 Entrega média: {entrega} min

**Próximo:** Vou te mostrar **onde está a maior oportunidade de dinheiro**.""",
        acao_principal="🎯 Mostrar minha maior oportunidade",
        chave_estado="onboarding_viu_diagnostico",
        validacao=lambda _: True,
        proximo_passos=["acao_prioritaria"],
    ),
    PassoOnboarding(
        id="acao_prioritaria",
        titulo="Sua ação #1 desta semana 🎯",
        descricao="""Baseado no seu diagnóstico, a **única coisa que vai fazer mais diferença agora** é:

**{acao_titulo}**
{acao_descricao}

💰 **Impacto estimado:** {acao_impacto}
⚡ **Esforço:** {acao_esforco}
📋 **Passos:** {acao_passos} passos simples

**Por que esta?** É a de maior (impacto × facilidade ÷ urgência) para sua situação atual.""",
        acao_principal="✅ Vou fazer isso hoje",
        chave_estado="onboarding_acao_definida",
        validacao=lambda _: True,
        proximo_passos=["compromisso"],
    ),
    PassoOnboarding(
        id="compromisso",
        titulo="Combinado? 🤝",
        descricao="""**Resumo do seu plano:**
1. ✅ Dados importados ({tipos} relatórios)
2. ✅ Diagnóstico lido
3. 🎯 Ação da semana: **{acao_titulo}**

**Quer que eu te lembre na segunda-feira?**
- Vou salvar sua ação no painel
- Na próxima vez que abrir, vou perguntar: "Conseguiu fazer?"
- Se sim → próxima ação. Se não → ajusto o plano.

**Dica:** O painel funciona melhor se você importar dados **toda semana** (2ª feira). Leva 2 minutos.""",
        acao_principal="🚀 Começar a usar o painel!",
        chave_estado="onboarding_concluido",
        validacao=lambda _: True,
        proximo_passos=[],
    ),
]


def inicializar_onboarding() -> None:
    """Inicializa estado do onboarding se não existir."""
    if "onboarding_ativo" not in st.session_state:
        st.session_state.onboarding_ativo = False
    if "onboarding_passo_atual" not in st.session_state:
        st.session_state.onboarding_passo_atual = 0
    if "onboarding_dados" not in st.session_state:
        st.session_state.onboarding_dados = {}
    if "onboarding_concluido" not in st.session_state:
        st.session_state.onboarding_concluido = False


def deve_mostrar_onboarding(dados: Dict[str, Any]) -> bool:
    """Verifica se deve mostrar onboarding (primeira importação com dados válidos)."""
    inicializar_onboarding()
    
    # Já concluiu onboarding
    if st.session_state.onboarding_concluido:
        return False
    
    # Não tem dados ainda
    if not dados:
        return False
    
    # Tem dados mas onboarding não foi ativado
    # Ativa se tem dados válidos e não está no meio do onboarding
    tipos = dados.get("tipos_relatorios", [])
    if len(tipos) > 0 and not st.session_state.onboarding_ativo:
        st.session_state.onboarding_ativo = True
        st.session_state.onboarding_passo_atual = 0
        return True
    
    return st.session_state.onboarding_ativo


def obter_dados_diagnostico(dados: Dict[str, Any]) -> Dict[str, str]:
    """Extrai dados formatados para o diagnóstico do passo 2."""
    from metrics import calcular_metricas, metricas_pedidos, metricas_logistica
    
    blocos = dados.get("blocos", {})
    df_cruzado = dados.get("cruzado")
    
    metricas = calcular_metricas(blocos)
    if df_cruzado is not None:
        m_ped = metricas_pedidos(df_cruzado)
        m_log = metricas_logistica(df_cruzado)
        metricas.update(m_ped)
        metricas.update(m_log)
    
    # Período
    inicio = metricas.get("periodo_inicio")
    fim = metricas.get("periodo_fim")
    if inicio and fim:
        periodo = f"{inicio.strftime('%d/%m')} a {fim.strftime('%d/%m/%Y')}"
    else:
        periodo = "Período não identificado"
    
    return {
        "periodo": periodo,
        "total_pedidos": f"{metricas.get('concluidos', metricas.get('pedidos', 0)):,.0f}".replace(",", "."),
        "faturamento": f"R$ {metricas.get('faturamento', 0):,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        "ticket": f"R$ {metricas.get('ticket_medio', metricas.get('ticket_medio_concluido', 0)):,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        "conversao": f"{metricas.get('taxa_conversao', 0)*100:.1f}",
        "cancelamento": f"{metricas.get('taxa_cancelamento', 0)*100:.1f}" if metricas.get("taxa_cancelamento") else "N/D",
        "preparo": f"{metricas.get('tempo_preparo_medio', 0):.0f}" if metricas.get("tempo_preparo_medio") else "N/D",
        "entrega": f"{metricas.get('tempo_entrega_medio', 0):.0f}" if metricas.get("tempo_entrega_medio") else "N/D",
    }


def obter_acao_onboarding(dados: Dict[str, Any]) -> Dict[str, str]:
    """Obtém a ação prioritária formatada para o onboarding."""
    from prioritizer import obter_acao_da_semana
    
    acao = obter_acao_da_semana(dados)
    if not acao:
        return {
            "acao_titulo": "Importar relatórios completos",
            "acao_descricao": "Traga os 4 relatórios (Vendas, Cardápio, Logística, Pedidos) para desbloquear todas as análises.",
            "acao_impacto": "Desbloqueia Consultor IA completo + alertas + margem real",
            "acao_esforco": "10 min (baixar 4 Excel + arrastar aqui)",
            "acao_passos": "4",
        }
    
    return {
        "acao_titulo": acao.titulo,
        "acao_descricao": acao.descricao,
        "acao_impacto": acao.impacto_estimado,
        "acao_esforco": acao.esforco,
        "acao_passos": str(len(acao.passo_a_passo)),
    }


def render_passo_onboarding(passo: PassoOnboarding, dados: Dict[str, Any], context: Dict[str, str] = None) -> bool:
    """Renderiza um passo do onboarding. Retorna True se usuário completou."""
    context = context or {}
    
    # Formata descrição com contexto
    descricao = passo.descricao.format(**context) if context else passo.descricao
    
    st.markdown(
        f"""
        <div style="
            background: var(--card);
            border: 1px solid var(--borda);
            border-radius: 16px;
            padding: 2rem;
            max-width: 700px;
            margin: 1rem auto;
            box-shadow: var(--sombra);
        ">
            <div style="text-align:center; margin-bottom:1.5rem;">
                <div style="font-size:0.8rem; color:var(--cor-primaria); font-weight:700; text-transform:uppercase; letter-spacing:0.1em;">
                    Passo {PASSOS_ONBOARDING.index(passo)+1} de {len(PASSOS_ONBOARDING)}
                </div>
            </div>
            <h2 style="text-align:center; color:var(--texto); margin-bottom:1.5rem;">{passo.titulo}</h2>
            <div style="color:var(--texto); line-height:1.7; font-size:1rem; white-space:pre-wrap;">
{descricao}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    # Progress bar
    progresso = (PASSOS_ONBOARDING.index(passo) + 1) / len(PASSOS_ONBOARDING)
    st.progress(progresso)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button(passo.acao_principal, use_container_width=True, type="primary", key=f"btn_onboarding_{passo.id}"):
            st.session_state[passo.chave_estado] = True
            # Avança para próximo passo
            idx_atual = PASSOS_ONBOARDING.index(passo)
            if idx_atual + 1 < len(PASSOS_ONBOARDING):
                st.session_state.onboarding_passo_atual = idx_atual + 1
            else:
                st.session_state.onboarding_concluido = True
                st.session_state.onboarding_ativo = False
            st.rerun()
            return True
    
    return False


def render_onboarding(dados: Dict[str, Any]) -> bool:
    """Renderiza onboarding completo se ativo. Retorna True se onboarding rodando."""
    if not deve_mostrar_onboarding(dados):
        return False
    
    # Overlay modal style
    st.markdown(
        """
        <style>
        .onboarding-overlay {
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.7);
            z-index: 9999;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 2rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    
    passo_idx = st.session_state.onboarding_passo_atual
    passo = PASSOS_ONBOARDING[passo_idx]
    
    # Prepara contexto baseado no passo
    context = {}
    if passo.id == "diagnostico_inicial":
        context = obter_dados_diagnostico(dados)
    elif passo.id == "acao_prioritaria":
        context = obter_acao_onboarding(dados)
    elif passo.id == "compromisso":
        context = {
            "tipos": len(dados.get("tipos_relatorios", [])),
            "acao_titulo": obter_acao_onboarding(dados)["acao_titulo"],
        }
    
    render_passo_onboarding(passo, dados, context)
    
    return True


def resetar_onboarding() -> None:
    """Reseta onboarding para recomeçar."""
    for key in list(st.session_state.keys()):
        if key.startswith("onboarding_"):
            del st.session_state[key]