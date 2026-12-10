# -*- coding: utf-8 -*-
"""Growth Playbooks - Planos de ação sequenciais por estágio da loja.
Baseado no diagnóstico automático, gera plano semanal: 'Faça isso primeiro, depois isso'.
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
import streamlit as st
from datetime import datetime, timedelta


class EstagioLoja(Enum):
    INICIANTE = "iniciante"           # 0-50 pedidos/semana
    CRESCIMENTO = "crescimento"       # 50-200 pedidos/semana, crescendo
    ESTAGNADA = "estagnada"           # Queda > 10% vs mês anterior
    MADURA = "madura"                 # 200+ pedidos/semana, estável


@dataclass
class TarefaSemanal:
    semana: int
    titulo: str
    descricao: str
    acoes: List[str]
    metrica_alvo: str
    esforco_estimado: str  # "Baixo" | "Médio" | "Alto"
    prioridade: str       # "Crítica" | "Alta" | "Média" | "Baixa"
    concluida: bool = False
    data_conclusao: Optional[str] = None


@dataclass
class Playbook:
    estagio: EstagioLoja
    nome: str
    descricao: str
    duracao_semanas: int
    tarefas: List[TarefaSemanal]
    metricas_chave: List[str]  # O que acompanhar semanalmente


# =============================================================================
# PLAYBOOKS DEFINIDOS
# =============================================================================

PLAYBOOK_INICIANTE = Playbook(
    estagio=EstagioLoja.INICIANTE,
    nome="🚀 Loja Iniciante (0-50 pedidos/semana)",
    descricao="""Sua loja está no começo. O foco é **validar o cardápio**, **ativar primeiras vendas** e **construir reputação**.
    
Não tente otimizar margem ainda. Foque em: volume, avaliação 4.8+, e consistência operacional.""",
    duracao_semanas=8,
    tarefas=[
        TarefaSemanal(
            semana=1,
            titulo="Cardápio Mínimo Viável (5-8 itens bem feitos)",
            descricao="Menos itens = menos erro, preparo mais rápido, estoque controlado. Escolha seus 5-8 melhores pratos.",
            acoes=[
                "Liste todos os itens atuais no portal iFood",
                "Identifique os 3 mais vendidos (ou que você faz melhor)",
                "Desative itens com < 2 pedidos/semana ou ingredientes perecíveis únicos",
                "Garanta que os 5-8 restantes tenham: foto boa, descrição completa, preço competitivo",
                "Configure complementos obrigatórios (batata, bebida) nos pratos principais",
            ],
            metrica_alvo="Cardápio com 5-8 itens ativos, todos com foto",
            esforco_estimado="Médio (30-60 min)",
            prioridade="Crítica",
        ),
        TarefaSemanal(
            semana=2,
            titulo="Promoção de Primeira Compra + Frete Grátis",
            descricao="Remove barreira de entrada. Cliente novo testa sem risco. iFood subsidia parte do frete em muitas cidades.",
            acoes=[
                "Portal iFood → Promoções → Nova → 'Primeira compra'",
                "Ofereça: 20% OFF (máx R$ 15) + Frete grátis se disponível",
                "Limite: 1 uso por CPF, válido 14 dias",
                "Orçamento: R$ 50-100/semana para testar",
                "Monitore: quantos novos clientes / custo por aquisição",
            ],
            metrica_alvo="10-20 novos clientes na semana, CAC < R$ 15",
            esforco_estimado="Baixo (10 min)",
            prioridade="Crítica",
        ),
        TarefaSemanal(
            semana=3,
            titulo="Fotos Profissionais dos 3 Itens Principais",
            descricao="Foto é o #1 driver de conversão no iFood. Sem foto = -50% conversão. Foto ruim = -30%.",
            acoes=[
                "Contrate fotógrafo local (R$ 150-300) OU use celular com luz natural",
                "Padrão: prato montado como vai ao cliente, ângulo 45°, fundo limpo, luz lateral",
                "Itens: seu Top 3 por faturamento potencial",
                "Upload no portal iFood → Cardápio → Editar cada item",
                "Teste A/B: compare conversão antes/depois (7 dias cada)",
            ],
            metrica_alvo="Conversão dos 3 itens subir 20%+ (ex: 3% → 3.6%)",
            esforco_estimado="Médio (1-2h incluindo fotos)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=4,
            titulo="Horário de Pico: Estoque e Preparo < 20 min",
            descricao="No pico (19-21h) você perde dinheiro se não entrega rápido. Preparo > 20 min = cancelamento + avaliação baixa.",
            acoes=[
                "Identifique horário de pico (Módulo Vendas → Por hora)",
                "Pré-prepare bases (molhos, cortes, porções) 30 min antes do pico",
                "Simplifique montagem dos itens do pico (menos etapas)",
                "Garanta estoque dos ingredientes dos Top 5 itens",
                "Teste: cronometre preparo real no próximo pico",
            ],
            metrica_alvo="Preparo médio no pico < 20 min, cancelamento < 5%",
            esforco_estimado="Médio (ajuste processo cozinha)",
            prioridade="Crítica",
        ),
        TarefaSemanal(
            semana=5,
            titulo="Avaliações: Meta 4.8+ e Resposta 100%",
            descricao="Avaliação < 4.5 = iFood te esconde na busca. Responda TODAS (elogios e críticas) em < 24h.",
            acoes=[
                "Configure alerta de nova avaliação no app iFood Gestor",
                "Responda em < 2h: 'Obrigado! Volte sempre' (elogio) ou 'Peço desculpas, vou corrigir X' (crítica)",
                "Crítica de 'demora': avise cozinha, ajuste preparo",
                "Crítica de 'frio': melhore embalagem (pote térmico, separe quente/frio)",
                "Peça avaliação no sacola/recibo: 'Sua opinião nos ajuda a melhorar!'",
            ],
            metrica_alvo="Nota ≥ 4.7, 100% respondidas, 0 críticas não respondidas > 24h",
            esforco_estimado="Baixo (5 min/dia)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=6,
            titulo="Ticket Médio: Ativar Sugestão de Bebida + Complemento",
            descricao="Cross-sell automático: 25-35% aceitam bebida sugerida. +R$ 6-8 por pedido = +R$ 1.000-2.000/mês.",
            acoes=[
                "Portal iFood → Cardápio → Configurações → 'Sugerir bebidas nos pratos principais'",
                "Cadastre bebidas com preço atrativo (Refri 350ml R$ 6-7, Suco R$ 8-9)",
                "Configure complementos obrigatórios: 'Escolha sua batata' (P/M/G) nos burgers",
                "Teste: faça pedido teste e veja se sugestão aparece no carrinho",
                "Monitore attach rate de bebidas por 14 dias",
            ],
            metrica_alvo="Attach rate bebida ≥ 30%, ticket médio +R$ 5",
            esforco_estimado="Baixo (10 min configuração)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=7,
            titulo="Consistência: Checklist Diário de Abertura",
            descricao="Operação consistente = menos erro, preparo mais rápido, avaliação melhor.",
            acoes=[
                "Crie checklist físico na cozinha:",
                "☐ Ingredientes Top 5 repostos",
                "☐ Embalagens (potes, talheres, sacolas) conferidas",
                "☐ Impressora iFood ligada, papel OK",
                "☐ Fotos dos pratos do dia conferidas no app",
                "☐ Promoções ativas conferidas",
                "☐ Equipe briefada: horário pico, itens especiais",
                "Responsável: gerente/turno assina checklist",
            ],
            metrica_alvo="0 falhas de estoque/embalagem na semana, preparo estável",
            esforco_estimado="Baixo (5 min/dia)",
            prioridade="Média",
        ),
        TarefaSemanal(
            semana=8,
            titulo="Graduação: Diagnóstico Completo + Próximo Playbook",
            descricao="Agora você tem volume, avaliação, operação. Hora de otimizar margem e crescer.",
            acoes=[
                "Importe os 4 relatórios no painel (Vendas, Cardápio, Logística, Pedidos)",
                "Leia o Dashboard Executivo: saúde, alertas, ação da semana",
                "Módulo Engenharia de Cardápio: classifique seus itens (precisa custo ingredientes)",
                "Módulo Consultor IA: veja top 3 ações personalizadas",
                "Identifique seu estágio atual → próximo playbook",
            ],
            metrica_alvo="Painel 100% funcional, próximo playbook definido",
            esforco_estimado="Médio (30 min importação + leitura)",
            prioridade="Alta",
        ),
    ],
    metricas_chave=["Pedidos/semana", "Conversão", "Avaliação", "Preparo médio", "Cancelamento", "Ticket médio"],
)


PLAYBOOK_ESTAGNADA = Playbook(
    estagio=EstagioLoja.ESTAGNADA,
    nome="📉 Loja Estagnada/Queda (queda > 10% vs mês anterior)",
    descricao="""Sua loja parou de crescer ou está caindo. O foco é **diagnóstico rápido → ação única prioritária → estabilizar → voltar a crescer**.
    
Não faça tudo junto. Uma ação por semana, medida na sexta.""",
    duracao_semanas=6,
    tarefas=[
        TarefaSemanal(
            semana=1,
            titulo="Diagnóstico: Onde está o sangramento?",
            descricao="Antes de agir, entenda a causa raiz. Use o painel: Faturamento, Ticket, Conversão, Cancelamento, Preparo.",
            acoes=[
                "Compare últimas 4 semanas vs 4 anteriores (Módulo Vendas → Evolução)",
                "Identifique: Faturamento caiu por MENOS PEDIDOS ou MENOR TICKET?",
                "Se menos pedidos: conversão caiu? cancelamento subiu? tráfego caiu?",
                "Se menor ticket: dependência promoção subiu? mix de produtos mudou?",
                "Verifique alertas críticos no Dashboard (🚨)",
                "Anote: 'Meu problema principal é: ______'",
            ],
            metrica_alvo="Diagnóstico escrito em 1 frase: ex 'Conversão caiu de 5% para 3% por fotos ruins'",
            esforco_estimado="Baixo (15 min leitura painel)",
            prioridade="Crítica",
        ),
        TarefaSemanal(
            semana=2,
            titulo="Ação Corretiva #1: Corrigir a causa raiz identificada",
            descricao="Foque 100% na causa raiz da semana 1. Não disperse.",
            acoes=[
                "Se conversão caiu: fotos/preços/descrições dos Top 5 itens",
                "Se cancelamento subiu: top motivo (demora? item indisponível?) → corrija",
                "Se ticket caiu: dependência promoção > 60%? Teste 1 dia sem promo",
                "Se preparo subiu: item gargalo → simplifique ou retire no pico",
                "Se tráfego caiu: avaliação < 4.5? iFood te esconde. Foque avaliação",
                "Defina: 'Esta semana eu vou: ______'",
            ],
            metrica_alvo="Indicador raiz melhorar 10%+ (ex: conversão 3% → 3.3%)",
            esforco_estimado="Variável (conforme causa)",
            prioridade="Crítica",
        ),
        TarefaSemanal(
            semana=3,
            titulo="Estabilizar: Parar a queda e confirmar correção",
            descricao="Ação da semana 2 funcionou? Se sim, mantenha. Se não, pivô.",
            acoes=[
                "Compare indicador raiz: semana 2 vs semana 1 vs baseline",
                "Se melhorou ≥ 10%: mantenha a ação, adicione monitoramento semanal",
                "Se não melhorou: reavalie diagnóstico (volte à semana 1)",
                "Verifique efeitos colaterais: a correção não piorou outro indicador?",
                "Documente: 'O que funcionou: ______. O que não: ______'",
            ],
            metrica_alvo="Indicador raiz estável ou subindo 2 semanas seguidas",
            esforco_estimado="Baixo (monitoramento)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=4,
            titulo="Recuperar Volume: Promoção Direcionada no Dia/Horário Fraco",
            descricao="Não faça promoção geral (mata margem). Promoção cirúrgica onde tem ociosidade.",
            acoes=[
                "Identifique dia/horário fraco (Módulo Vendas → Por dia/hora)",
                "Crie combo atrativo só nesse slot: ex 'Terça do Burger: X-Burger + Batata + Refri R$ 29 (15-17h)'",
                "Orçamento baixo: R$ 30-50/dia, só no horário fraco",
                "Monitore: volume no slot, margem do combo, canibalização de outros horários",
                "Se funciona: expanda para 2 dias/semana",
            ],
            metrica_alvo="Volume no slot fraco +50%, margem do combo > 40%",
            esforco_estimado="Baixo (10 min config)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=5,
            titulo="Otimizar Margem: Auditoria de Promoções + Preço Campeão",
            descricao="Dependência de promoção alta = margem baixa. Suba preço do campeão + corte promoções ruins.",
            acoes=[
                "Módulo Vendas → Share Promoção: qual % vendas com desconto?",
                "Liste promoções ativas no portal iFood → qual ROI de cada?",
                "Desative promoção com ROI < 1.5 (gasta mais em desconto que traz em volume)",
                "Suba preço do produto campeão em R$ 2-3 (teste 7 dias, veja volume)",
                "Configure cross-sell automático (bebida + complemento) para compensar",
            ],
            metrica_alvo="Dependência promoção -10pp (ex: 70% → 60%), ticket +R$ 3",
            esforco_estimado="Médio (30 min portal + teste)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=6,
            titulo="Novo Ciclo: Definir Metas Trimestrais + Próximo Playbook",
            descricao="Estabilizou. Agora planeje crescimento sustentável.",
            acoes=[
                "Defina metas 90 dias: Pedidos/semana, Ticket, Avaliação, Margem estimada",
                "Escolha próximo playbook: Crescimento (se volume ok) ou Madura (se 200+ ped/sem)",
                "Configure relatório semanal automático (painel → exportar WhatsApp toda 2ª)",
                "Agende revisão mensal: 30 min toda 1ª segunda do mês",
                "Comemore a virada! 🎉",
            ],
            metrica_alvo="Plano 90 dias escrito, próximo playbook ativo",
            esforco_estimado="Baixo (planejamento)",
            prioridade="Média",
        ),
    ],
    metricas_chave=["Faturamento semanal", "Ticket médio", "Conversão", "Cancelamento", "Dependência promoção", "Preparo médio"],
)


PLAYBOOK_CRESCIMENTO = Playbook(
    estagio=EstagioLoja.CRESCIMENTO,
    nome="📈 Loja em Crescimento (50-200 pedidos/semana, subindo)",
    descricao="""Você está crescendo. O perigo agora é **quebrar a operação** (preparo lento, cancelamento, avaliação caindo) ou **deixar margem na mesa**.
    
Foco: escalar sem quebrar, otimizar margem, profissionalizar.""",
    duracao_semanas=8,
    tarefas=[
        TarefaSemanal(
            semana=1,
            titulo="Engenharia de Cardápio: Classificar TODOS os itens (precisa custo ingredientes)",
            descricao="Sem custo = sem margem real. Classifique: Estrela 🌟, Cavalo 🐎, Quebra-cabeça 🧩, Abacaxi 🍍.",
            acoes=[
                "Levante custo de ingrediente dos Top 15 itens (planilha: item = custo total ingredientes)",
                "Insira no painel: Módulo Engenharia → 'Custos de ingredientes'",
                "Analise mapa: Estrelas = proteja/desaqueça, Cavalos = suba preço/corte custo, Quebra = divulgue, Abacaxis = retire",
                "Ação imediata: retire 2-3 Abacaxis, suba preço de 2-3 Cavalos em R$ 2-3",
                "Planeje: 'Prato da Semana' rotativo para testar Quebra-cabeças",
            ],
            metrica_alvo="100% itens Top 15 classificados, 2 Abacaxis removidos, 2 Cavalos com preço subido",
            esforco_estimado="Alto (levantamento custos + análise)",
            prioridade="Crítica",
        ),
        TarefaSemanal(
            semana=2,
            titulo="Operação: Preparo < 15 min consistente no pico",
            descricao="Crescendo = mais pedidos simultâneos. Preparo > 15 min no pico = gargalo exponencial.",
            acoes=[
                "Módulo Logística → Preparo vs Entrega: identifique outliers no pico (19-21h)",
                "Cronometre montagem de cada item Top 10 no horário real de pico",
                "Implemente: mise en place pré-porcionada, estações dedicadas, kit montagem",
                "Teste 'modo pico': cardápio reduzido (Top 8) das 19-21h se preparo > 20 min",
                "Treine equipe: 'Regra dos 12 min' - ticket impresso → pronto em ≤ 12 min",
            ],
            metrica_alvo="Preparo médio pico < 15 min, p95 < 20 min",
            esforco_estimado="Alto (processo cozinha + treino)",
            prioridade="Crítica",
        ),
        TarefaSemanal(
            semana=3,
            titulo="Margem Real: Food Cost % por item + Meta 30% food cost médio",
            descricao="Food cost = custo ingredientes / preço venda. Meta: média ponderada ≤ 30%. Item > 35% = ação.",
            acoes=[
                "Calcule food cost % de cada item Top 15 (custo / preço)",
                "Itens > 35%: suba preço, reduza porção, troque ingrediente, ou retire",
                "Itens 25-30%: candidatos a 'Estrela' - invista em divulgação",
                "Negocie com fornecedor: volume maior = desconto 5-10% nos Top 5 ingredientes",
                "Implemente controle: pesagem de porções 1x/semana (auditoria)",
            ],
            metrica_alvo="Food cost médio ponderado ≤ 30%, 0 itens > 35% no Top 10",
            esforco_estimado="Médio (cálculos + negociação)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=4,
            titulo="Equipe: Turnos, Escala e Treinamento Padronizado",
            descricao="Crescimento exige gente. Padronize para não depender de 'o cara que sabe fazer'.",
            acoes=[
                "Mapeie volume por hora/dia → dimensione equipe (1 pessoa / 15 pedidos/hora no pico)",
                "Crie escala semanal fixa + banco de horas para picos imprevistos",
                "Documente receitas: ficha técnica com foto, peso, tempo, ordem de montagem",
                "Treine: 1h/semana rotação de estações (todo mundo sabe fazer tudo)",
                "KPI equipe: preparo médio, erros/pedido, avaliação menção 'equipe'",
            ],
            metrica_alvo="0 faltas não cobertas, 100% equipe treinada em todas estações",
            esforco_estimado="Alto (gestão RH + documentação)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=5,
            titulo="Marketing Local: iFood Ads + Redes Sociais + Parcerias",
            descricao="Tráfego orgânico tem teto. iFood Ads (R$ 0,50-2,00/clique) + Instagram local = previsibilidade.",
            acoes=[
                "Ative iFood Ads: campanha 'Descubra nossa loja' + 'Prato da Semana'",
                "Orçamento: 5-10% do faturamento bruto em marketing (ex: R$ 500-1.000/mês)",
                "Instagram: 3 posts/semana (prato do dia, bastidores, cliente feliz), geo-target bairro",
                "Parceria: condomínios/escritórios próximos = 'Almoço corporativo' com desconto volume",
                "Monitore CAC (custo aquisição cliente) por canal: meta < R$ 20",
            ],
            metrica_alvo="CAC < R$ 20, tráfego pago = 20-30% do total, ROAS > 4x",
            esforco_estimado="Médio (config ads + conteúdo)",
            prioridade="Média",
        ),
        TarefaSemanal(
            semana=6,
            titulo="Expansão Inteligente: Dark Kitchen / Segundo Ponto / Novo Cardápio",
            descricao="Se operação roda lisa (preparo < 15 min, cancelamento < 5%, avaliação > 4.7), escale.",
            acoes=[
                "Checklist pré-escala: preparo < 15 min? cancelamento < 5%? avaliação > 4.7? margem > 20%?",
                "Opção A: Dark kitchen em bairro adjacente (mesmo cardápio, novo raio entrega)",
                "Opção B: Segundo cardápio (marca virtual) no mesmo imóvel - ex: 'Só Pratos Brasileiros'",
                "Opção C: Horário estendido (almoço se só janta, ou madrugada se fecha cedo)",
                "Teste A/B: novo conceito 30 dias, meta 50 pedidos/semana incremental",
                "Não escale se checklist falhar - conserta base primeiro",
            ],
            metrica_alvo="Checklist 100% verde → decisão de expansão tomada",
            esforco_estimado="Alto (estratégico)",
            prioridade="Média",
        ),
        TarefaSemanal(
            semana=7,
            titulo="Finanças: DRE Semanal Simplificado + Caixa Mínimo",
            descricao="Crescer consome caixa. Controle: DRE semanal (receita - variáveis - fixas = lucro). Caixa mínimo = 2x fixas.",
            acoes=[
                "Planilha semanal: Faturamento líquido - Food cost - Embalagem - Entrega - Marketing = Margem contrib.",
                "Menos fixas (aluguel, folha, luz, gás, aluguel equipamentos) = Lucro operacional",
                "Regra: saque só se lucro > 0 E caixa > 2x despesas fixas mensais",
                "Reserva: 10% lucro → fundo expansão, 5% → bônus equipe",
                "Revise fixas mensal: dá pra reduzir aluguel? renegociar contratos?",
            ],
            metrica_alvo="DRE semanal atualizado, caixa > 2x fixas, lucro operacional > 0",
            esforco_estimado="Médio (planilha + disciplina)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=8,
            titulo="Graduação: Playbook Loja Madura + Sistema de Gestão",
            descricao="200+ pedidos/semana, operação lisa, margem controlada. Hora de profissionalizar gestão.",
            acoes=[
                "Implemente reuniões: Diária 10min (pico), Semanal 30min (KPIs), Mensal 1h (estratégia)",
                "Dashboard executivo: 5 números na parede da cozinha (Pedidos, Ticket, Preparo, Cancelamento, Avaliação)",
                "Automatize: relatórios iFood → planilha (API ou export agendado)",
                "Próximo: Playbook Loja Madura (foco: eficiência, multi-unidade, franquia)",
                "Celebre a jornada! De 0 a 200+ pedidos/semana é conquista rara 🏆",
            ],
            metrica_alvo="Rotinas de gestão implementadas, próximo playbook definido",
            esforco_estimado="Médio (implementação rotinas)",
            prioridade="Média",
        ),
    ],
    metricas_chave=["Pedidos/semana", "Preparo médio pico", "Food cost %", "Margem contribuição", "Cancelamento", "Avaliação", "Caixa"],
)


PLAYBOOK_MADURA = Playbook(
    estagio=EstagioLoja.MADURA,
    nome="🏆 Loja Madura (200+ pedidos/semana, estável)",
    descricao="""Você chegou no topo do jogo individual. Foco: **eficiência extrema**, **múltiplas unidades/marcas**, **sistema que roda sem você**.
    
Meta: lucro consistente, tempo livre, opção de escalar ou vender.""",
    duracao_semanas=12,
    tarefas=[
        TarefaSemanal(
            semana=1,
            titulo="Auditoria Completa: Onde estão os últimos 5-10% de eficiência?",
            descricao="Em loja madura, ganhos vêm de detalhes: -2 min preparo, -1% cancelamento, +R$ 2 ticket.",
            acoes=[
                "Benchmark interno: compare esta semana vs melhor semana dos últimos 3 meses",
                "Gap analysis: cada KPI vs meta madura (preparo < 12 min, cancel < 3%, conversão > 6%, ticket > R$ 55)",
                "Identifique 3 'quick wins' técnicos: ex: troca embalagem, atalho no sistema, novo fornecedor",
                "Implemente e meça 1 por semana",
                "Documente SOPs (Procedimentos Operacionais Padrão) de tudo que funciona",
            ],
            metrica_alvo="3 quick wins implementados, SOPs atualizados",
            esforco_estimado="Médio (análise + implementação)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=2,
            titulo="Multi-Marcas: Segunda Marca Virtual (Dark Kitchen) no Mesmo Imóvel",
            descricao="Mesmo aluguel, mesma equipe, novo faturamento. Ex: 'Burgers' + 'Brasileira' + 'Saudável'.",
            acoes=[
                "Analise dados: qual categoria tem melhor margem/preparo? → candidata a 2ª marca",
                "Crie cardápio enxuto (8-10 itens) focado na categoria, marca própria",
                "Configure no iFood: nova loja virtual, mesmo endereço, horário complementar",
                "Teste 30 dias: meta 30-50 pedidos/semana incrementais, margem > 25%",
                "Se funciona: replique para 3ª marca (máx 3 por cozinha)",
            ],
            metrica_alvo="2ª marca ativa, 30+ ped/sem incremental, margem > 25%",
            esforco_estimado="Alto (cardápio + config + marketing)",
            prioridade="Alta",
        ),
        TarefaSemanal(
            semana=3,
            titulo="Sistema de Gestão: KPIs Diários Automatizados + Alertas no WhatsApp",
            descricao="Você não deve olhar planilha todo dia. Sistema te avisa se algo sai do trilho.",
            acoes=[
                "Configure exportação automática relatórios iFood (API ou script diário)",
                "Planilha/Power BI: 5 KPIs diários (Pedidos, Faturamento, Ticket, Preparo, Cancelamento)",
                "Regras de alerta WhatsApp (Zapier/Make/n8n): se preparo > 15 min → avisa gerente",
                "Relatório semanal automático toda 2ª feira 8h no WhatsApp do dono/sócios",
                "Reunião semanal 30 min: só discute o que fugiu do normal",
            ],
            metrica_alvo="0 verificação manual diária, alertas 100% automatizados",
            esforco_estimado="Alto (técnico/automação)",
            prioridade="Alta",
        ),
        # ... mais tarefas para completar 12 semanas
    ],
    metricas_chave=["Lucro líquido", "ROIC", "Pedidos/unidade", "Eficiência preparo", "Satisfação equipe", "Caixa livre"],
)


# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================

PLAYBOOKS = {
    EstagioLoja.INICIANTE: PLAYBOOK_INICIANTE,
    EstagioLoja.CRESCIMENTO: PLAYBOOK_CRESCIMENTO,
    EstagioLoja.ESTAGNADA: PLAYBOOK_ESTAGNADA,
    EstagioLoja.MADURA: PLAYBOOK_MADURA,
}


def detectar_estagio_loja(dados: Dict[str, Any], metricas: Dict[str, Any] = None) -> EstagioLoja:
    """Detecta estágio atual da loja baseado em métricas."""
    from metrics import calcular_metricas, metricas_pedidos
    
    if not dados:
        return EstagioLoja.INICIANTE
    
    blocos = dados.get("blocos", {})
    df_cruzado = dados.get("cruzado")
    
    if metricas is None:
        metricas = calcular_metricas(blocos)
        if df_cruzado is not None:
            m_ped = metricas_pedidos(df_cruzado)
            metricas.update(m_ped)
    
    # Pedidos/semana (aproximado: pedidos_concluidos no período / semanas no período)
    pedidos_periodo = metricas.get("concluidos", metricas.get("pedidos", 0))
    periodo_inicio = metricas.get("periodo_inicio")
    periodo_fim = metricas.get("periodo_fim")
    
    if periodo_inicio and periodo_fim:
        dias = (periodo_fim - periodo_inicio).days
        semanas = max(dias / 7, 1)
        pedidos_semana = pedidos_periodo / semanas
    else:
        pedidos_semana = pedidos_periodo  # fallback
    
    # Queda vs anterior
    var_fat = metricas.get("var_faturamento_pct") or metricas.get("var_concluidos", 0)
    
    # Lógica de decisão
    if var_fat <= -10:
        return EstagioLoja.ESTAGNADA
    elif pedidos_semana >= 200:
        return EstagioLoja.MADURA
    elif pedidos_semana >= 50:
        return EstagioLoja.CRESCIMENTO
    else:
        return EstagioLoja.INICIANTE


def obter_playbook_ativo(dados: Dict[str, Any], metricas: Dict[str, Any] = None) -> Playbook:
    """Retorna o playbook recomendado para a loja atual."""
    estagio = detectar_estagio_loja(dados, metricas)
    return PLAYBOOKS[estagio]


def obter_tarefa_semana_atual(playbook: Playbook) -> Optional[TarefaSemanal]:
    """Retorna a tarefa da semana atual baseada na data de início do playbook."""
    inicio_key = f"playbook_inicio_{playbook.estagio.value}"
    inicio_str = st.session_state.get(inicio_key)
    
    if not inicio_str:
        # Primeira vez: define início como hoje
        inicio = datetime.now().date()
        st.session_state[inicio_key] = inicio.isoformat()
    else:
        inicio = datetime.fromisoformat(inicio_str).date()
    
    hoje = datetime.now().date()
    semanas_decorridas = (hoje - inicio).days // 7
    semana_atual = min(semanas_decorridas + 1, playbook.duracao_semanas)
    
    if semana_atual <= len(playbook.tarefas):
        return playbook.tarefas[semana_atual - 1]
    return None


def marcar_tarefa_concluida(playbook: Playbook, semana: int) -> None:
    """Marca tarefa da semana como concluída."""
    chave = f"playbook_{playbook.estagio.value}_semana_{semana}"
    st.session_state[chave] = {
        "concluida": True,
        "data": datetime.now().isoformat(),
    }


def render_playbook_card(playbook: Playbook) -> None:
    """Renderiza card do playbook ativo com tarefa da semana."""
    tarefa = obter_tarefa_semana_atual(playbook)
    
    if not tarefa:
        st.success(f"🎉 Playbook **{playbook.nome}** concluído! Todas as {playbook.duracao_semanas} semanas completadas.")
        st.info("👉 Hora de avançar para o próximo estágio. Verifique seu novo diagnóstico no Dashboard.")
        return
    
    # Header do playbook
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, var(--cor-primaria) 0%, var(--cor-primaria-escuro) 100%);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1rem;
            color: white;
            box-shadow: 0 10px 25px -5px rgba(37, 99, 235, 0.4);
        ">
            <div style="font-size:0.7rem; font-weight:700; text-transform:uppercase; letter-spacing:0.1em; opacity:0.9; margin-bottom:0.5rem;">
                📋 {playbook.nome} — Semana {playbook.tarefas.index(tarefa)+1} de {playbook.duracao_semanas}
            </div>
            <div style="font-size:1.1rem; font-weight:700; line-height:1.3; margin-bottom:0.75rem;">
                {tarefa.titulo}
            </div>
            <div style="font-size:0.9rem; opacity:0.95; line-height:1.5; margin-bottom:1rem;">
                {tarefa.descricao}
            </div>
            <div style="display:flex; gap:1.5rem; flex-wrap:wrap; font-size:0.8rem; opacity:0.9;">
                <span>⚡ Esforço: {tarefa.esforco_estimado}</span>
                <span>🎯 Prioridade: {tarefa.prioridade}</span>
                <span>📏 Meta: {tarefa.metrica_alvo[:50]}...</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    # Ações da semana
    with st.expander("📝 Ações desta semana (clique para expandir)", expanded=True):
        for i, acao in enumerate(tarefa.acoes, 1):
            st.markdown(f"**{i}.** {acao}")
        
        st.divider()
        st.markdown(f"**📏 Como medir sucesso:** {tarefa.metrica_alvo}")
    
    # Botões
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("✅ Concluí esta semana", key=f"btn_playbook_{playbook.estagio.value}_{tarefa.semana}", use_container_width=True, type="primary"):
            marcar_tarefa_concluida(playbook, tarefa.semana)
            st.success("Semana marcada como concluída! Próxima semana disponível na 2ª feira.")
            st.rerun()
    
    with col2:
        if st.button("⏭️ Pular semana", key=f"btn_pular_playbook_{playbook.estagio.value}_{tarefa.semana}", use_container_width=True):
            marcar_tarefa_concluida(playbook, tarefa.semana)
            st.info("Semana pulada. Próxima disponível na 2ª feira.")
            st.rerun()
    
    # Progresso geral
    st.divider()
    concluidas = sum(1 for t in playbook.tarefas if st.session_state.get(f"playbook_{playbook.estagio.value}_semana_{t.semana}", {}).get("concluida"))
    progresso = concluidas / playbook.duracao_semanas
    st.progress(progresso)
    st.caption(f"Progresso do playbook: {concluidas}/{playbook.duracao_semanas} semanas ({progresso*100:.0f}%)")
    
    # Métricas-chave para acompanhar
    with st.expander("📊 Métricas para acompanhar esta semana", expanded=False):
        cols = st.columns(min(len(playbook.metricas_chave), 4))
        for i, metrica in enumerate(playbook.metricas_chave):
            with cols[i % len(cols)]:
                st.markdown(f"**{metrica}**")


def render_seletor_playbook(dados: Dict[str, Any], metricas: Dict[str, Any] = None) -> None:
    """Permite escolher playbook manualmente."""
    with st.expander("🔄 Escolher outro playbook", expanded=False):
        st.markdown("**Playbooks disponíveis:**")
        for estagio, pb in PLAYBOOKS.items():
            ativo = " 👉 **ATUAL**" if estagio == detectar_estagio_loja(dados, metricas) else ""
            if st.button(f"{pb.nome}{ativo}", key=f"sel_pb_{estagio.value}", use_container_width=True):
                # Reseta início do playbook selecionado
                chave_inicio = f"playbook_inicio_{estagio.value}"
                if chave_inicio in st.session_state:
                    del st.session_state[chave_inicio]
                st.rerun()