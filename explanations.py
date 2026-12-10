# -*- coding: utf-8 -*-
"""Explicações em português claro para métricas, gráficos, insights e alertas.
Sistema de tooltips educativos, glossário contextual e modo 'explicação simples'.
"""
from typing import Dict, Any, Optional
import streamlit as st


GLOSSARIO = {
    "faturamento_bruto": {
        "titulo": "Faturamento Bruto",
        "simples": "Quanto a loja vendeu no total (soma de todos os itens), antes de descontar taxas e comissões.",
        "exemplo": "Se vendeu 100 X-Burgers a R$ 30 = R$ 3.000 de faturamento bruto.",
        "acao": "Acompanhe semanalmente. Se caiu > 10% vs semana anterior, investigue.",
    },
    "faturamento_liquido": {
        "titulo": "Faturamento Líquido (Valor Líquido)",
        "simples": "O que sobra para a loja depois que o iFood desconta taxa de serviço, comissão, taxa de entrega e incentivos. NÃO É LUCRO (não desconta custo de ingredientes, aluguel, folha).",
        "exemplo": "Cliente pagou R$ 35. iFood descontou R$ 8 de taxas. Loja recebeu R$ 27. Se custo do ingrediente foi R$ 10, lucro real = R$ 17.",
        "acao": "Use para saber quanto entrou no caixa. Para lucro real, subtraia custos variáveis e fixos.",
    },
    "ticket_medio": {
        "titulo": "Ticket Médio",
        "simples": "Quanto cada cliente gasta em média por pedido. Fórmula: Faturamento Bruto ÷ Total de Pedidos.",
        "exemplo": "Faturamento R$ 10.000 ÷ 250 pedidos = R$ 40/ticket. Se subir para R$ 45 com mesmo volume = +R$ 1.250/semana.",
        "acao": "Meta: aumentar R$ 5-10 sem perder volume. Estratégias: combos, sugestão de bebida, complementos.",
    },
    "taxa_conversao": {
        "titulo": "Taxa de Conversão",
        "simples": "De cada 100 pessoas que viram seu cardápio, quantas fizeram o pedido. Fórmula: Pedidos Concluídos ÷ Visitas ao cardápio.",
        "exemplo": "1.000 visitas, 50 pedidos = 5% conversão. Média iFood: 3-8% dependendo da categoria.",
        "acao": "Se < 3%: melhore fotos, descrições, preços, tempo de preparo. Se > 8%: ótimo, foque em trazer mais tráfego.",
    },
    "dependencia_promocao": {
        "titulo": "Dependência de Promoção",
        "simples": "% das vendas que só aconteceram com desconto. Alto = cliente só compra com promoção = margem baixa.",
        "exemplo": "78% dependência = de 100 itens vendidos, 78 foram com desconto. Margem nesses itens costuma ser negativa.",
        "acao": "Meta: < 40%. Teste: remova promoção em 1 dia da semana, veja se volume cai pouco. Suba preço base dos campeões.",
    },
    "taxa_cancelamento": {
        "titulo": "Taxa de Cancelamento",
        "simples": "% de pedidos cancelados (pelo cliente, loja ou iFood) sobre o total. Inclui cancelamentos antes e depois do preparo.",
        "exemplo": "12% cancelamento = 12 de 100 pedidos não viraram receita. Média saudável: < 8%.",
        "acao": "Se > 10%: verifique motivos (demora, item indisponível, erro preço). Corrija o top motivo primeiro.",
    },
    "preparo_medio": {
        "titulo": "Tempo Médio de Preparo",
        "simples": "Tempo entre o pedido entrar na tela e a loja apertar 'Pronto'. Inclui montagem + cozimento.",
        "exemplo": "22 min preparo médio. Meta: < 20 min (hamburgueria), < 15 min (pizza/brasileira), < 30 min (japonesa complexa).",
        "acao": "Identifique itens mais lentos (gráfico Preparo × Entrega). Simplifique montagem, pré-preparo, ou retire itens complexos do cardápio.",
    },
    "entrega_media": {
        "titulo": "Tempo Médio de Entrega",
        "simples": "Tempo entre 'Pronto' e 'Entregue'. Depende do entregador, distância, trânsito.",
        "exemplo": "18 min entrega. Prometido pelo iFood: 25 min. Atraso = entrega - prometido.",
        "acao": "Pouco controle direto. Garanta preparo rápido para dar folga ao entregador. Embale bem para evitar devoluções.",
    },
    "atraso_medio": {
        "titulo": "Atraso Médio",
        "simples": "Minutos além do tempo prometido pelo iFood. Fórmula: Entrega Real - Tempo Prometido. Negativo = adiantou.",
        "exemplo": "Prometido 25 min, entregou em 32 min = 7 min atraso. Média 12 min = muitos clientes recebendo tarde.",
        "acao": "Meta: < 5 min. Se alto: reduza preparo, verifique embalagem, confira se endereço de entrega está correto no iFood.",
    },
    "curva_abc": {
        "titulo": "Curva ABC (Classificação de Produtos)",
        "simples": "Ranking de produtos por faturamento acumulado. Classe A = top 70% do faturamento (poucos itens, muito dinheiro). Classe B = 70-90%. Classe C = últimos 10% (muitos itens, pouco dinheiro).",
        "exemplo": "5 itens (Classe A) geram 70% do faturamento. 30 itens (Classe C) geram só 10%. Foque nos A, simplifique os C.",
        "acao": "Proteja preço e disponibilidade dos A. Considere remover ou fundir itens C que dão trabalho.",
    },
    "engenharia_cardapio": {
        "titulo": "Engenharia de Cardápio (Matriz Popularidade × Margem)",
        "simples": "Classifica cada prato em 4 tipos cruzando: 'Vende muito?' (popularidade) e 'Dá lucro?' (margem).",
        "exemplo": "Estrela ⭐ = vende muito + lucra muito → mantenha destaque. Cavalo 🐎 = vende muito + lucra pouco → suba preço ou corte custo. Quebra-cabeça 🧩 = vende pouco + lucra muito → divulgue mais. Abacaxi 🍍 = vende pouco + lucra pouco → retire ou reformule.",
        "acao": "Precisa informar custo de ingrediente por prato para ver a margem real. Sem custo, usa só popularidade.",
    },
    "margem_contribuicao": {
        "titulo": "Margem de Contribuição",
        "simples": "(Preço de venda - Custo dos ingredientes) ÷ Preço de venda. % que sobra de cada venda para pagar custos fixos (aluguel, luz, folha) e gerar lucro.",
        "exemplo": "X-Burger R$ 30, custo ingredientes R$ 10. Margem = (30-10)/30 = 66,7%. A cada venda, R$ 20 pagam custos fixos/lucro.",
        "acao": "Meta: > 60% nos itens principais. < 40% = prejuízo provável após custos fixos. Suba preço ou negocie ingredientes.",
    },
    "saude_negocio": {
        "titulo": "Saúde do Negócio (Score 0-100)",
        "simples": "Nota única combinando: faturamento, conversão, ticket, cancelamento, preparo, promoções. 0-40 = Crítico, 40-60 = Atenção, 60-80 = Saudável, 80-100 = Excelente.",
        "exemplo": "Score 72 = Saudável. Faturamento crescendo, conversão boa, preparo ok. Ações: manter e otimizar margem.",
        "acao": "Use como termômetro semanal. Se caiu > 10 pontos, vá direto nos alertas críticos.",
    },
    "share_promocao": {
        "titulo": "Share Promoção vs Sem Promoção",
        "simples": "Divisão das vendas: quantas foram com desconto ativo vs preço cheio. Verde = preço cheio (margem total), Laranja = com promoção (margem reduzida).",
        "exemplo": "60% verde, 40% laranja = 40% das vendas deram desconto. Se laranja > 50%, revise estratégia promocional.",
        "acao": "Teste dias sem promoção. Use promoção só em horários/dias de baixa demanda para atrair tráfego.",
    },
    "vendas_dia_semana": {
        "titulo": "Vendas por Dia da Semana",
        "simples": "Faturamento e volume de pedidos em cada dia. Mostra quais dias são fortes e quais precisam de ação.",
        "exemplo": "Sexta/Sábado = 45% do faturamento semanal. Terça = 8%. Promoção 'Terça do Burger' pode equilibrar.",
        "acao": "Crie promoções direcionadas para dias fracos. Garanta estoque e equipe nos dias fortes.",
    },
    "vendas_hora": {
        "titulo": "Vendas por Hora do Dia",
        "simples": "Pico de pedidos por hora (0-23h). Alinha preparo, equipe e estoque com a demanda real.",
        "exemplo": "Pico 19-21h (jantar). Preparo sobe para 35 min nesse horário → atrasos. Pré-prepare das 17-18h.",
        "acao": "Ajuste horário de funcionamento. Feche se madrugada < 2 pedidos/hora. Estenda se 22-23h tem demanda.",
    },
    "funil_conversao": {
        "titulo": "Funil de Conversão",
        "simples": "Jornada do cliente: Visita → Visualiza cardápio → Adiciona na sacola → Vai para revisão → Conclui pagamento. Onde mais perde gente?",
        "exemplo": "1000 visitas → 600 visualizam → 200 sacola → 150 revisão → 80 concluem. Maior perda: Visualiza→Sacola (66% saem).",
        "acao": "Se perde em Visualiza→Sacola: fotos ruins, preços altos, descrição fraca. Se perde em Revisão→Conclui: frete caro, forma pagamento, travamento app.",
    },
    "complementos": {
        "titulo": "Complementos (Adicionais)",
        "simples": "Itens extras que o cliente adiciona ao prato (batata, bebida, queijo extra). Obrigatórios = deve escolher 1. Opcionais = pode adicionar.",
        "exemplo": "X-Burger tem 'Batata Frita' obrigatório (escolhe tamanho) e 'Queijo Extra' opcional. Opcional bem sugerido = +R$ 5-8/ticket.",
        "acao": "Configure complementos obrigatórios para garantir acompanhamento. Sugira opcionais no carrinho (cross-sell automático).",
    },
    "cauda_longa": {
        "titulo": "Cauda Longa (Produtos de Baixa Participação)",
        "simples": "Itens que vendem pouco individualmente (< 2% do faturamento cada) mas juntos podem ser muitos SKUs gerando complexidade.",
        "exemplo": "20 itens vendendo < 1% cada = 15% do cardápio, 5% do faturamento, 40% do trabalho de preparo/estoque.",
        "acao": "Revise mensalmente. Remova ou funda em combos itens que não vendem e dão trabalho (ex: molhos especiais pouco pedidos).",
    },
    "cross_sell": {
        "titulo": "Cross-Sell (Venda Cruzada)",
        "simples": "Sugerir item complementar junto com o prato principal. Ex: bebida + hambúrguer, sobremesa + prato principal.",
        "exemplo": "Cliente pede X-Burger. App sugere 'Adicione Refri 350ml por R$ 6'. 30% aceitam = +R$ 1,80/ticket médio.",
        "acao": "Configure no portal iFood: sugestão automática de bebida nos pratos principais. Teste preço da sugestão.",
    },
    "elasticidade_preco": {
        "titulo": "Elasticidade de Preço (Estimada)",
        "simples": "Quanto o volume de vendas cai quando você sobe o preço. Ex: elasticidade -1,5 = subir 10% no preço → cai 15% no volume.",
        "exemplo": "X-Burger R$ 28 → R$ 30 (+7%). Se elástica -1,2: volume cai 8,4%. Faturamento: antes 100×28=2.800, depois 92×30=2.760 (ligeira queda).",
        "acao": "Itens 'Estrela' (alta popularidade, alta margem) aguentam aumento. Itens 'Cavalo' (alta popularidade, baixa margem) precisam cuidado.",
    },
}


TOOLTIPS_KPI = {
    "faturamento_bruto": "Soma do valor de todos os itens vendidos. Não desconta taxas do iFood.",
    "faturamento_liquido": "O que a loja recebe de verdade após taxas, comissões e incentivos. Não é lucro (não desconta ingredientes).",
    "ticket_medio": "Faturamento bruto ÷ Total de pedidos. Meta: subir R$ 5-10 sem perder volume.",
    "taxa_conversao": "Pedidos concluídos ÷ Visitas ao cardápio. Média iFood: 3-8%. < 3% = melhore cardápio/preços.",
    "dependencia_promocao": "% de itens vendidos só com desconto. Meta: < 40%. Alto = margem baixa.",
    "taxa_cancelamento": "Pedidos cancelados ÷ Total. Meta: < 8%. > 10% = investigue motivo principal.",
    "preparo_medio": "Tempo entre pedido entrar e loja marcar 'Pronto'. Meta: < 20 min (hamburgueria).",
    "entrega_media": "Tempo entre 'Pronto' e 'Entregue'. Depende do entregador/distância.",
    "atraso_medio": "Entrega real - Tempo prometido pelo iFood. Meta: < 5 min.",
    "saude_negocio": "Score 0-100 combinando faturamento, conversão, ticket, cancelamento, preparo, promoções. > 80 = excelente.",
}


TOOLTIPS_GRAFICO = {
    "funil": "Onde você perde clientes: Visita → Visualiza → Sacola → Revisão → Concluiu. A maior queda = prioridade de correção.",
    "faturamento_produto": "Top 12 produtos por faturamento. Cor da barra = % vendido com promoção (verde = preço cheio, vermelho = dependente de desconto).",
    "conversao_produto": "Taxa de conversão por produto. Verde = converte bem, Vermelho = precisa melhorar foto/preço/descrição.",
    "pedidos_produto": "Volume de pedidos por produto. Cor = faturamento total. Identifica itens que vendem pouco mas dão faturamento (preço alto).",
    "share_promocao": "Divisão vendas com vs sem desconto. Meta: maior fatia verde (preço cheio).",
    "evolucao_diaria": "Barras = pedidos/dia, Linha = faturamento/dia. Picos = dias de promoção ou fim de semana.",
    "vendas_dia_semana": "Faturamento por dia. Barras coloridas pelo volume. Dias fracos = oportunidade de promoção direcionada.",
    "vendas_hora": "Pedidos (barras) e faturamento (linha) por hora 0-23h. Alinhe preparo/equipe com picos.",
    "curva_abc": "Faturamento acumulado por produto. Linha 70% = fim Classe A (top produtos). Linha 90% = fim Classe B.",
    "menu_engineering": "Scatter: X = Popularidade (qtd vendida), Y = Margem %, Tamanho = Faturamento. Quadrantes = Estrela/Cavalo/Quebra/Abacaxi.",
    "cancelamentos": "Pizza: Concluído (verde) vs Cancelado (vermelho). Se vermelho > 15%, investigue motivos.",
    "logistica_preparo_entrega": "Cada ponto = 1 pedido. X = Preparo, Y = Entrega. Diagonal = preparo = entrega. Acima = entrega lenta.",
    "complementos_classe": "Pizza: Obrigatório vs Opcional. Obrigatório deve ter 100% attach rate.",
    "valor_complemento": "Top complementos por valor total. Cor = volume de pedidos.",
}


def obter_explicacao(chave: str, modo: str = "simples") -> str:
    """Retorna explicação para uma chave do glossário.
    
    Args:
        chave: Chave do glossário (ex: 'ticket_medio')
        modo: 'simples' (1 frase) | 'completa' (simples + exemplo + ação)
    """
    item = GLOSSARIO.get(chave)
    if not item:
        return ""
    if modo == "simples":
        return item["simples"]
    return f"""**{item['titulo']}**  
{item['simples']}  

💡 **Exemplo:** {item['exemplo']}  

🎯 **Ação recomendada:** {item['acao']}"""


def obter_tooltip_kpi(chave: str) -> str:
    return TOOLTIPS_KPI.get(chave, "")


def obter_tooltip_grafico(chave: str) -> str:
    return TOOLTIPS_GRAFICO.get(chave, "")


def render_tooltip(texto: str, icone: str = "ℹ️", chave_glossario: str = None) -> None:
    """Renderiza um ícone de ajuda com tooltip expansível."""
    if chave_glossario:
        explicacao = obter_explicacao(chave_glossario, "completa")
        with st.expander(f"{icone} O que é isso?", expanded=False):
            st.markdown(explicacao)
    else:
        st.markdown(
            f'<span title="{texto}" style="cursor:help; font-size:0.9rem; margin-left:0.3rem">{icone}</span>',
            unsafe_allow_html=True,
        )


def render_kpi_com_explicacao(label: str, valor: str, chave_glossario: str, icone: str = "📊", tipo: str = "padrao", trend: float = None, trend_label: str = None):
    """KPI premium com ícone de explicação integrada."""
    from config import kpi_premium
    
    # Renderiza KPI normal
    kpi_premium(label, valor, icone, tipo, trend, trend_label)
    
    # Adiciona explicação expansível abaixo
    explicacao = obter_explicacao(chave_glossario, "simples")
    if explicacao:
        st.caption(f"ℹ️ {explicacao}")


def render_glossario_contexto(modulo: str = None) -> None:
    """Renderiza glossário colapsível contextual para um módulo."""
    modulos_chaves = {
        "executivo": ["faturamento_bruto", "faturamento_liquido", "ticket_medio", "taxa_conversao", "dependencia_promocao", "taxa_cancelamento", "preparo_medio", "entrega_media", "atraso_medio", "saude_negocio"],
        "vendas": ["faturamento_bruto", "faturamento_liquido", "ticket_medio", "taxa_conversao", "dependencia_promocao", "share_promocao", "vendas_dia_semana", "vendas_hora", "funil_conversao"],
        "cardapio": ["engenharia_cardapio", "margem_contribuicao", "curva_abc", "cauda_longa", "cross_sell", "complementos", "elasticidade_preco"],
        "produtos": ["curva_abc", "cauda_longa", "faturamento_produto", "conversao_produto"],
        "pedidos": ["taxa_cancelamento", "funil_conversao", "ticket_medio"],
        "logistica": ["preparo_medio", "entrega_media", "atraso_medio", "logistica_preparo_entrega"],
        "inteligencia": ["saude_negocio", "taxa_cancelamento", "dependencia_promocao", "cauda_longa", "cross_sell"],
        "consultor": ["saude_negocio", "ticket_medio", "taxa_conversao", "dependencia_promocao", "taxa_cancelamento", "preparo_medio", "atraso_medio", "elasticidade_preco", "cross_sell"],
    }
    
    chaves = modulos_chaves.get(modulo, list(GLOSSARIO.keys())[:10])
    
    with st.sidebar.expander("📚 Glossário Rápido", expanded=False):
        for chave in chaves:
            item = GLOSSARIO.get(chave)
            if item:
                st.markdown(f"**{item['titulo']}**")
                st.caption(item['simples'])
                st.divider()


def modo_explicacao_simples() -> bool:
    """Verifica se o modo 'explicação simples' está ativo."""
    return st.session_state.get("modo_simples", False)


def toggle_modo_simples() -> None:
    """Alterna o modo explicação simples."""
    st.session_state.modo_simples = not st.session_state.get("modo_simples", False)


def render_modo_simples_toggle() -> None:
    """Renderiza toggle para modo explicação simples no sidebar."""
    modo_atual = modo_explicacao_simples()
    label = "🔤 Modo Explicação Simples" if not modo_atual else "📊 Modo Técnico"
    if st.sidebar.button(label, use_container_width=True, key="toggle_modo_simples"):
        toggle_modo_simples()
        st.rerun()
    
    if modo_atual:
        st.sidebar.caption("Ativo: diagnósticos e evidências reescritos em linguagem leiga.")


def reescrever_em_simples(texto_tecnico: str, contexto: str = "") -> str:
    """Reescreve texto técnico em português simples (para modo simples).
    
    Substituições baseadas em padrões comuns nos insights/alertas/recomendações.
    """
    if not modo_explicacao_simples():
        return texto_tecnico
    
    substituicoes = {
        "faturamento bruto": "vendas totais",
        "valor líquido": "o que a loja recebe",
        "ticket médio": "gasto médio por cliente",
        "taxa de conversão": "% de visitantes que compram",
        "dependência de promoção": "% de vendas só com desconto",
        "margem bruta estimada": "sobra estimada antes de custos fixos",
        "margem de contribuição": "lucro por item (preço - ingredientes)",
        "curva abc": "ranking: A=top 70% faturamento, B=70-90%, C=resto",
        "percentil 66%": "top 1/3 (acima da maioria)",
        "cauda longa": "itens que vendem pouco individualmente",
        "cross-sell": "venda cruzada (sugerir item extra)",
        "elasticidade": "sensibilidade do volume ao preço",
        "gargalo": "ponto onde mais perde clientes",
        "engenharia de cardápio": "classificação: vende muito/pouco × lucra muito/pouco",
        "abacaxi": "vende pouco e lucra pouco → retire",
        "quebra-cabeça": "vende pouco mas lucra muito → divulgue",
        "cavalo de batalha": "vende muito mas lucra pouco → suba preço ou corte custo",
        "estrela": "vende muito e lucra muito → proteja",
        "share de promoção": "divisão vendas com/sem desconto",
        "preparo médio": "tempo médio pra ficar pronto",
        "entrega média": "tempo médio pra chegar no cliente",
        "atraso médio": "minutos além do prometido pelo iFood",
        "taxa de cancelamento": "% de pedidos cancelados",
        "saúde do negócio": "nota 0-100 combinando tudo",
    }
    
    resultado = texto_tecnico
    for tecnico, simples in substituicoes.items():
        import re
        resultado = re.sub(rf"\b{tecnico}\b", simples, resultado, flags=re.IGNORECASE)
    
    return resultado