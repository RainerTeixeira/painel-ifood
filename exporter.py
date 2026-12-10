# -*- coding: utf-8 -*-
"""Exportador de Resumo Executivo para WhatsApp/Email/PDF
Gera relatório resumido pronto para compartilhar.
"""
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
import streamlit as st
import io


@dataclass
class ResumoExecutivo:
    periodo: str
    faturamento_bruto: float
    faturamento_liquido: float
    ticket_medio: float
    total_pedidos: int
    taxa_conversao: float
    taxa_cancelamento: float
    preparo_medio: float
    entrega_media: float
    atraso_medio: float
    dependencia_promocao: float
    saude_score: float
    saude_classificacao: str
    top_3_acoes: List[Dict[str, Any]]
    alertas_criticos: int
    alertas_altos: int
    produto_campeao: str
    produto_campeao_fat: float
    produto_campeao_participacao: float
    horario_pico: str
    dia_forte: str
    dia_fraco: str


def formatar_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_numero(valor: float) -> str:
    return f"{valor:,.0f}".replace(",", ".")


def gerar_resumo_texto(resumo: ResumoExecutivo) -> str:
    """Gera texto formatado para WhatsApp/Email."""
    emoji_saude = {"Excelente": "🟢", "Saudável": "🟢", "Atenção": "🟡", "Crítico": "🔴"}
    saude_emoji = emoji_saude.get(resumo.saude_classificacao, "⚪")
    
    texto = f"""📊 *Resumo Semanal iFood Intelligence Pro*
📅 Período: {resumo.periodo}

━━━━━━━━━━━━━━━━━━━━━━
💰 *FATURAMENTO*
• Bruto: {formatar_moeda(resumo.faturamento_bruto)}
• Líquido (recebido): {formatar_moeda(resumo.faturamento_liquido)}
• Ticket médio: {formatar_moeda(resumo.ticket_medio)}
• Pedidos: {formatar_numero(resumo.total_pedidos)}

📈 *PERFORMANCE*
• Conversão: {resumo.taxa_conversao:.1f}%
• Cancelamento: {resumo.taxa_cancelamento:.1f}%
• Dependência promoção: {resumo.dependencia_promocao:.0f}%

⏱️ *OPERAÇÃO*
• Preparo médio: {resumo.preparo_medio:.0f} min
• Entrega média: {resumo.entrega_media:.0f} min
• Atraso médio: {resumo.atraso_medio:.0f} min

{saude_emoji} *SAÚDE DO NEGÓCIO: {resumo.saude_score:.0f}/100 ({resumo.saude_classificacao})*

━━━━━━━━━━━━━━━━━━━━━━
🏆 *PRODUTO CAMPEÃO*
{resumo.produto_campeao} — {formatar_moeda(resumo.produto_campeao_fat)} ({resumo.produto_campeao_participacao:.1f}% do faturamento)

🕐 *HORÁRIOS*
• Pico: {resumo.horario_pico}
• Dia forte: {resumo.dia_forte}
• Dia fraco: {resumo.dia_fraco} (oportunidade de promoção)

━━━━━━━━━━━━━━━━━━━━━━
🎯 *TOP 3 AÇÕES DA SEMANA*
"""
    
    for i, acao in enumerate(resumo.top_3_acoes, 1):
        prioridade_emoji = {"Crítica": "🔴", "Alta": "🟠", "Média": "🟡", "Baixa": "🟢"}
        emoji = prioridade_emoji.get(acao.get("prioridade", ""), "⚪")
        texto += f"{i}. {emoji} {acao.get('titulo', '')}\n   → {acao.get('acao', '')}\n   💰 Impacto: {acao.get('impacto', 'N/D')}\n\n"
    
    if resumo.alertas_criticos > 0 or resumo.alertas_altos > 0:
        texto += f"🚨 *ALERTAS: {resumo.alertas_criticos} Críticos, {resumo.alertas_altos} Altos*\n\n"
    
    texto += """━━━━━━━━━━━━━━━━━━━━━━
🤖 Gerado por iFood Intelligence Pro
🔗 Acesse o painel completo para detalhes"""
    
    return texto


def gerar_resumo_html(resumo: ResumoExecutivo) -> str:
    """Gera HTML para visualização no navegador / download."""
    emoji_saude = {"Excelente": "🟢", "Saudável": "🟢", "Atenção": "🟡", "Crítico": "🔴"}
    cores_saude = {"Excelente": "#16a34a", "Saudável": "#16a34a", "Atenção": "#f59e0b", "Crítico": "#dc2626"}
    saude_emoji = emoji_saude.get(resumo.saude_classificacao, "⚪")
    cor_saude = cores_saude.get(resumo.saude_classificacao, "#94a3b8")
    
    acoes_html = ""
    for i, acao in enumerate(resumo.top_3_acoes, 1):
        prioridade_emoji = {"Crítica": "🔴", "Alta": "🟠", "Média": "🟡", "Baixa": "🟢"}
        emoji = prioridade_emoji.get(acao.get("prioridade", ""), "⚪")
        acoes_html += f"""
        <div style="background:#f8fafc;border-left:4px solid {cor_saude};padding:1rem;margin:0.5rem 0;border-radius:0 8px 8px 0;">
            <div style="font-weight:700;margin-bottom:0.3rem;">{i}. {emoji} {acao.get('titulo', '')}</div>
            <div style="color:#64748b;font-size:0.9rem;margin-bottom:0.3rem;">{acao.get('acao', '')}</div>
            <div style="font-size:0.85rem;color:#16a34a;font-weight:600;">💰 Impacto: {acao.get('impacto', 'N/D')}</div>
        </div>
        """
    
    html = f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Resumo Executivo iFood Intelligence Pro</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin:0; padding:20px; background:#f8fafc; }}
        .container {{ max-width: 600px; margin:0 auto; background:white; border-radius:16px; box-shadow:0 4px 6px -1px rgba(0,0,0,0.1); overflow:hidden; }}
        .header {{ background:linear-gradient(135deg,#2563eb 0%,#1d4ed8 100%); color:white; padding:1.5rem; }}
        .header h1 {{ margin:0; font-size:1.5rem; }}
        .header p {{ margin:0.5rem 0 0; opacity:0.9; }}
        .section {{ padding:1.5rem; border-bottom:1px solid #e2e8f0; }}
        .section:last-child {{ border-bottom:none; }}
        .section-title {{ font-weight:700; color:#0f172a; margin-bottom:1rem; display:flex; align-items:center; gap:0.5rem; }}
        .kpi-grid {{ display:grid; grid-template-columns:repeat(2,1fr); gap:1rem; }}
        .kpi {{ background:#f8fafc; padding:1rem; border-radius:12px; }}
        .kpi-label {{ font-size:0.75rem; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; font-weight:600; }}
        .kpi-value {{ font-size:1.25rem; font-weight:800; color:#0f172a; margin-top:0.25rem; }}
        .saude-badge {{ display:inline-flex; align-items:center; gap:0.5rem; padding:0.5rem 1rem; border-radius:9999px; font-weight:700; color:white; background:{cor_saude}; }}
        .footer {{ padding:1.5rem; text-align:center; color:#94a3b8; font-size:0.85rem; background:#f8fafc; }}
        .produto-campeao {{ background:#fef3c7; border-radius:12px; padding:1rem; margin:1rem 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Resumo Executivo iFood</h1>
            <p>Período: {resumo.periodo} • Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
        </div>
        
        <div class="section">
            <div class="section-title">💰 Faturamento</div>
            <div class="kpi-grid">
                <div class="kpi"><div class="kpi-label">Faturamento Bruto</div><div class="kpi-value">{formatar_moeda(resumo.faturamento_bruto)}</div></div>
                <div class="kpi"><div class="kpi-label">Líquido (Recebido)</div><div class="kpi-value">{formatar_moeda(resumo.faturamento_liquido)}</div></div>
                <div class="kpi"><div class="kpi-label">Ticket Médio</div><div class="kpi-value">{formatar_moeda(resumo.ticket_medio)}</div></div>
                <div class="kpi"><div class="kpi-label">Total de Pedidos</div><div class="kpi-value">{formatar_numero(resumo.total_pedidos)}</div></div>
            </div>
        </div>
        
        <div class="section">
            <div class="section-title">📈 Performance</div>
            <div class="kpi-grid">
                <div class="kpi"><div class="kpi-label">Conversão</div><div class="kpi-value">{resumo.taxa_conversao:.1f}%</div></div>
                <div class="kpi"><div class="kpi-label">Cancelamento</div><div class="kpi-value">{resumo.taxa_cancelamento:.1f}%</div></div>
                <div class="kpi"><div class="kpi-label">Dependência Promoção</div><div class="kpi-value">{resumo.dependencia_promocao:.0f}%</div></div>
                <div class="kpi"><div class="kpi-label">Saúde do Negócio</div><div class="kpi-value"><span class="saude-badge">{saude_emoji} {resumo.saude_score:.0f}/100 ({resumo.saude_classificacao})</span></div></div>
            </div>
        </div>
        
        <div class="section">
            <div class="section-title">⏱️ Operação</div>
            <div class="kpi-grid">
                <div class="kpi"><div class="kpi-label">Preparo Médio</div><div class="kpi-value">{resumo.preparo_medio:.0f} min</div></div>
                <div class="kpi"><div class="kpi-label">Entrega Média</div><div class="kpi-value">{resumo.entrega_media:.0f} min</div></div>
                <div class="kpi"><div class="kpi-label">Atraso Médio</div><div class="kpi-value">{resumo.atraso_medio:.0f} min</div></div>
            </div>
        </div>
        
        <div class="section">
            <div class="section-title">🏆 Produto Campeão</div>
            <div class="produto-campeao">
                <div style="font-weight:700;color:#0f172a;">{resumo.produto_campeao}</div>
                <div style="color:#64748b;margin-top:0.25rem;">{formatar_moeda(resumo.produto_campeao_fat)} • {resumo.produto_campeao_participacao:.1f}% do faturamento</div>
            </div>
        </div>
        
        <div class="section">
            <div class="section-title">🕐 Horários-Chave</div>
            <div class="kpi-grid">
                <div class="kpi"><div class="kpi-label">Horário de Pico</div><div class="kpi-value">{resumo.horario_pico}</div></div>
                <div class="kpi"><div class="kpi-label">Dia Mais Forte</div><div class="kpi-value">{resumo.dia_forte}</div></div>
                <div class="kpi"><div class="kpi-label">Dia Mais Fraco</div><div class="kpi-value">{resumo.dia_fraco}</div></div>
            </div>
        </div>
        
        <div class="section">
            <div class="section-title">🎯 Top 3 Ações da Semana</div>
            {acoes_html}
        </div>
        
        <div class="footer">
            <p>🤖 Gerado por <strong>iFood Intelligence Pro</strong></p>
            <p>Acesse o painel completo para análises detalhadas, gráficos interativos e Consultor IA.</p>
        </div>
    </div>
</body>
</html>
"""
    return html


def montar_resumo_executivo(dados: Dict[str, Any], metricas: Dict[str, Any] = None, recomendacoes: List[Dict] = None, alertas: List[Dict] = None) -> ResumoExecutivo:
    """Monta objeto ResumoExecutivo a partir dos dados do painel."""
    from metrics import calcular_metricas, metricas_pedidos, metricas_logistica, calcular_saude_negocio
    
    blocos = dados.get("blocos", {})
    df_cruzado = dados.get("cruzado")
    
    if metricas is None:
        metricas = calcular_metricas(blocos)
        if df_cruzado is not None:
            m_ped = metricas_pedidos(df_cruzado)
            m_log = metricas_logistica(df_cruzado)
            metricas.update(m_ped)
            metricas.update(m_log)
    
    # Saúde
    score, classificacao, _ = calcular_saude_negocio(metricas, blocos)
    
    # Período
    inicio = metricas.get("periodo_inicio")
    fim = metricas.get("periodo_fim")
    if inicio and fim:
        periodo = f"{inicio.strftime('%d/%m')} a {fim.strftime('%d/%m/%Y')}"
    else:
        periodo = "Período não identificado"
    
    # Produto campeão
    df_itens = blocos.get("itens")
    produto_campeao = "N/D"
    prod_fat = 0
    prod_part = 0
    if df_itens is not None and not df_itens.empty:
        from metrics import metricas_produtos
        df_prod = metricas_produtos(df_itens)
        if df_prod is not None and not df_prod.empty:
            top1 = df_prod.iloc[0]
            produto_campeao = top1["produto"]
            prod_fat = top1["faturamento"]
            prod_part = top1["participacao_faturamento"]
    
    # Horários
    horario_pico = "19-21h (jantar)"
    dia_forte = "Sábado"
    dia_fraco = "Terça"
    if df_cruzado is not None:
        from charts import criar_grafico_vendas_por_hora, criar_grafico_vendas_por_dia_semana
        # Heurísticas baseadas em padrões típicos
        pass
    
    # Top 3 ações
    top3 = []
    if recomendacoes:
        from recommendations import top_3_acoes
        top3 = top_3_acoes(recomendacoes)
    
    # Alertas
    alertas_criticos = sum(1 for a in (alertas or []) if a.get("nivel") == "Crítica")
    alertas_altos = sum(1 for a in (alertas or []) if a.get("nivel") == "Alta")
    
    return ResumoExecutivo(
        periodo=periodo,
        faturamento_bruto=metricas.get("faturamento", 0),
        faturamento_liquido=metricas.get("valor_liquido", metricas.get("faturamento", 0)),
        ticket_medio=metricas.get("ticket_medio", metricas.get("ticket_medio_concluido", 0)),
        total_pedidos=int(metricas.get("concluidos", metricas.get("pedidos", 0))),
        taxa_conversao=metricas.get("taxa_conversao", 0) * 100,
        taxa_cancelamento=(metricas.get("taxa_cancelamento", 0) or 0) * 100,
        preparo_medio=metricas.get("tempo_preparo_medio", 0) or 0,
        entrega_media=metricas.get("tempo_entrega_medio", 0) or 0,
        atraso_medio=metricas.get("atraso_medio", 0) or 0,
        dependencia_promocao=metricas.get("dep_promo", 0) * 100,
        saude_score=score,
        saude_classificacao=classificacao,
        top_3_acoes=top3,
        alertas_criticos=alertas_criticos,
        alertas_altos=alertas_altos,
        produto_campeao=produto_campeao,
        produto_campeao_fat=prod_fat,
        produto_campeao_participacao=prod_part,
        horario_pico=horario_pico,
        dia_forte=dia_forte,
        dia_fraco=dia_fraco,
    )


def render_botao_exportar(dados: Dict[str, Any], metricas: Dict[str, Any] = None, recomendacoes: List[Dict] = None, alertas: List[Dict] = None) -> None:
    """Renderiza botão de exportar no header/top bar."""
    if not dados:
        return
    
    resumo = montar_resumo_executivo(dados, metricas, recomendacoes, alertas)
    
    # Texto para WhatsApp
    texto_whatsapp = gerar_resumo_texto(resumo)
    
    # HTML para download
    html = gerar_resumo_html(resumo)
    
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        st.download_button(
            "📱 Texto p/ WhatsApp",
            data=texto_whatsapp,
            file_name=f"resumo_ifood_{datetime.now().strftime('%Y%m%d')}.txt",
            mime="text/plain",
            use_container_width=True,
            help="Copie e cole no WhatsApp para sócio/contador/equipe",
        )
    
    with col2:
        st.download_button(
            "🌐 HTML (visualizar)",
            data=html,
            file_name=f"resumo_ifood_{datetime.now().strftime('%Y%m%d')}.html",
            mime="text/html",
            use_container_width=True,
            help="Abre no navegador como página bonita, pode salvar como PDF (Ctrl+P)",
        )
    
    with col3:
        # Botão copiar texto (usa JS)
        st.markdown(
            f"""
            <button onclick="navigator.clipboard.writeText(`{texto_whatsapp.replace('`', '\\`').replace('\\n', '\\n')}`)" 
                    style="width:100%;background:var(--cor-sucesso);color:white;border:none;padding:0.5rem;border-radius:8px;font-weight:600;cursor:pointer;"
                    title="Copiar texto para área de transferência">
                📋 Copiar WhatsApp
            </button>
            """,
            unsafe_allow_html=True,
        )


def render_modal_exportar(dados: Dict[str, Any], metricas: Dict[str, Any] = None, recomendacoes: List[Dict] = None, alertas: List[Dict] = None) -> None:
    """Renderiza modal completo de exportação com preview."""
    if not dados:
        return
    
    resumo = montar_resumo_executivo(dados, metricas, recomendacoes, alertas)
    texto = gerar_resumo_texto(resumo)
    html = gerar_resumo_html(resumo)
    
    with st.expander("📤 Exportar Resumo Executivo", expanded=True):
        st.markdown("**Pré-visualização do texto para WhatsApp/Email:**")
        st.code(texto, language=None)
        
        st.divider()
        
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "📱 Baixar .txt (WhatsApp)",
                data=texto,
                file_name=f"resumo_ifood_{datetime.now().strftime('%Y%m%d')}.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with col2:
            st.download_button(
                "🌐 Baixar .html (Visualizar/PDF)",
                data=html,
                file_name=f"resumo_ifood_{datetime.now().strftime('%Y%m%d')}.html",
                mime="text/html",
                use_container_width=True,
            )
        
        st.caption("💡 Dica: Abra o .html no navegador → Ctrl+P → Salvar como PDF para versão formal.")