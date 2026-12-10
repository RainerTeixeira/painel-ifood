# Relatório Completo de Análise do Painel iFood

**Data:** 10/12/2026  
**Projeto:** painel-ifood (iFood Intelligence Pro)  
**Versão analisada:** Código-fonte completo

---

## 1. Arquitetura e Módulos Atuais

### 1.1 Estrutura de Arquivos
```
painel-ifood/
├── app.py                 # Aplicação principal Streamlit (1085 linhas)
├── config.py              # Configurações, constantes, temas, CSS (991 linhas)
├── etl.py                 # Motor de importação e processamento (427 linhas)
├── metrics.py             # Indicadores de negócio (357 linhas)
├── charts.py              # Gráficos Plotly interativos (376 linhas)
├── menu_engineering.py    # Engenharia de cardápio (144 linhas)
├── recommendations.py     # Consultor IA (267 linhas)
├── alerts.py              # Sistema de alertas (111 linhas)
├── insights.py            # Insights automáticos e oportunidades (210 linhas)
├── data_quality.py        # Qualidade e validação de dados (305 linhas)
├── filters.py             # Filtros de dados (183 linhas)
├── requirements.txt       # Dependências
└── .streamlit/config.toml # Configuração Streamlit
```

### 1.2 Nove Módulos Funcionais (app.py)

| Módulo | Ícone | Grupo | Descrição |
|--------|-------|-------|-----------|
| **1. Dashboard executivo** | 🏠 | Gestão | KPIs principais, saúde do negócio, evolução, top produtos, alertas, oportunidades |
| **2. Inteligência de vendas** | 📈 | Vendas | Faturamento, ticket médio, evolução, produtos campeões, dependência de promoções |
| **3. Engenharia de cardápio** | 🍽️ | Cardápio | Classificação Estrela/Cavalo/Quebra-cabeça/Abacaxi, mapa popularidade×margem, recomendações |
| **4. Produtos e categorias** | 📦 | Cardápio | Curva ABC, ranking de produtos, desempenho por categoria |
| **5. Pedidos e clientes** | 🛒 | Operação | Status/cancelamentos, formas de pagamento, faixas de valor, limitação de dados de cliente |
| **6. Logística e operação** | 🚚 | Operação | Preparo/entrega/atraso, correlação preparo×entrega, motivos cancelamento logística |
| **7. Inteligência comercial** | 🧠 | Estratégia | Alertas inteligentes, oportunidades de vendas, insights automáticos (gargalo, margem, cross-sell) |
| **8. Consultor IA** | 🤖 | Estratégia | Recomendações personalizadas (fato/hipótese/recomendação/projeção) com diagnóstico, evidência, prioridade, ação, medição, impacto, premissa |
| **9. Qualidade e atualização dos dados** | 📊 | Administração | Importação/validação, controle de qualidade por arquivo, cruzamento pedidos×logística |

---

## 2. Fontes de Dados Suportadas (4 Tipos de Relatório iFood)

### 2.1 Detecção Automática por Assinatura de Colunas
O sistema identifica automaticamente o tipo de relatório ao importar (config.py: `RELATORIO_ASSINATURAS`):

| Tipo | Nome Exibido | Assinatura (colunas normalizadas) | Colunas Canônicas |
|------|--------------|-----------------------------------|-------------------|
| **Vendas** | Relatório de Vendas | `totaldevendaspedidos`, `valortotaldavendas`, `ticketmedio`, `novosclientes` | `COLUNAS_VENDAS` (11 colunas) |
| **Cardápio** | Relatório de Cardápio | `nomedoitem`, `classificacao`, `concluidosperiodoanterior` | Blocos: `funil`, `itens`, `complementos` (`COLUNAS_BLOCO`) |
| **Logística** | Relatório de Logística | `idcompletodopedido`, `dataehoradopedido`, `tempodepreparodopedidomin`, `tempodaentregarealizadamin` | `COLUNAS_LOGISTICA` (28 colunas) |
| **Pedidos** | Relatório de Pedidos | `idcompletodopedido`, `dataehoradopedido`, `valordositensr`, `totalpagopeloclienter`, `valorporliquido` | `COLUNAS_PEDIDOS` (19 colunas) |

### 2.2 Processamento (etl.py)
- **Leitura**: Excel (múltiplas abas) ou CSV via `pd.read_excel(header=None, sheet_name=None)`
- **Normalização**: Mapeamento de colunas para nomes canônicos internos (`COL_PEDIDO_ID`, `COL_PEDIDO_DATA`, etc.)
- **Deduplicação**: Remove duplicados por `ID COMPLETO DO PEDIDO` (data_quality.py: `remover_duplicados_por_id`)
- **Cruzamento**: Join pedidos × logística pelo ID do pedido (left join, preserva financeiro de pedidos + operacional de logística)
- **Cache**: `@st.cache_data(max_entries=10)` em leitura e processamento

---

## 3. Métricas, Gráficos, Insights, Alertas e Recomendações

### 3.1 Métricas Principais (metrics.py)

#### Métricas de Cardápio (blocos funil/itens)
- Faturamento, Pedidos Concluídos, Variação vs anterior
- Taxa de conversão (Concluídos / Visitas)
- Ticket médio (Faturamento / Pedidos)
- Dependência de promoções (% quantidade vendida com desconto)

#### Métricas de Pedidos (relatório Pedidos + cruzado)
- Total pedidos, Concluídos, Cancelados, Taxa cancelamento
- Faturamento bruto itens, Total pago cliente, Valor líquido
- Ticket médio (total e só concluídos)
- Incentivos iFood/Loja/Rede, Taxa serviço, Taxas comissões
- Custo logístico total, Margem bruta estimada
- Período início/fim

#### Métricas de Logística (relatório Logística + cruzado)
- Pedidos com logística, Preparo médio, Entrega média, Entrega prometida média
- Atraso médio, Pedidos atrasados, Taxa atraso
- Distância média, Taxa entrega logística
- Motivos de cancelamento (contagem)

#### Métricas de Produtos e Categorias
- Ranking: produto, quantidade, pedidos, faturamento, participação %, preço médio, % promoção, conversão
- Curva ABC: classe A (≤70%), B (≤90%), C (>90%) por faturamento acumulado
- Categorias: produtos, quantidade, pedidos, faturamento, participação %

### 3.2 Gráficos (charts.py)

| Gráfico | Função | Descrição |
|---------|--------|-----------|
| Funil conversão | `criar_grafico_fundo` | Funnel atual vs anterior (Visitas → Visualizações → Sacola → Revisão → Concluídos) |
| Faturamento por produto | `criar_grafico_faturamento_por_produto` | Barras horizontais top 12, cor = % vendas com promoção |
| Ranking complementos | `criar_grafico_complementos` | Barras por pedidos, cor = Obrigatório/Opcional |
| Evolução por período | `criar_grafico_evolucao` | Linha pedidos concluídos por período (cardápio) |
| Conversão por produto | `criar_grafico_conversao_produto` | Barras horizontais top 12 |
| Pedidos por produto | `criar_grafico_pedidos_produto` | Barras horizontais top 12, cor = faturamento |
| Complementos por classe | `criar_grafico_complementos_por_classe` | Pizza Obrigatório vs Opcional |
| Valor por complemento | `criar_grafico_valor_complemento` | Barras horizontais |
| Share promoção | `criar_grafico_share_promocao` | Pizza com/sem promoção |
| **Evolução diária** | `criar_grafico_evolucao_diaria` | **NOVO**: Barras pedidos + linha faturamento por dia (cruzado) |
| **Vendas por dia semana** | `criar_grafico_vendas_por_dia_semana` | **NOVO**: Barras faturamento, cor = pedidos |
| **Vendas por hora** | `criar_grafico_vendas_por_hora` | **NOVO**: Barras pedidos + linha faturamento 0-23h |
| **Curva ABC** | `criar_grafico_curva_abc` | **NOVO**: Barras participação acumulada + linhas 70%/90% |
| **Mapa engenharia cardápio** | `criar_grafico_menu_engineering` | **NOVO**: Scatter popularidade × margem, quadrantes coloridos |
| **Cancelamentos** | `criar_grafico_cancelamentos` | **NOVO**: Pizza status (concluído/cancelado) |
| **Logística preparo×entrega** | `criar_grafico_logistica` | **NOVO**: Scatter tempo preparo vs entrega por pedido |

### 3.3 Insights Automáticos (insights.py → `gerar_insights`)

| Tipo | Título | Trigger | Ação Sugerida |
|------|--------|---------|---------------|
| **gargalo** | Maior gargalo de perda no funil | Etapa com maior % perda entre etapas consecutivas | Revisar checkout/pagamento, testar frete grátis na revisão |
| **margem** | Produto dependente de desconto | 100% vendas com promoção (sem venda sem desconto) | Reajustar preço ou criar combo com margem maior |
| **margem** | Alta conversão sem desconto | Conversão ≥ 50% sem depender de promoção | Aumentar preço ligeiramente ou usar como âncora em combos |
| **cross_sell** | Oportunidade cross-sell (complemento = item) | Complemento opcional também aparece como item vendido | Criar combo "item + complemento" com preço promocional |
| **cross_sell** | Venda cruzada de bebidas | Item detectado como bebida (palavras-chave) | Sugerir bebida automaticamente no carrinho com prato principal |

### 3.4 Oportunidades de Vendas (insights.py → `identificar_oportunidades`)

| Tipo | Título | Evidência | Ação |
|------|--------|-----------|------|
| `horario_baixa` | Horários com baixa demanda | Horas com < 50% da média de pedidos/hora | Promoções relâmpago/combos exclusivos nesses horários |
| `destaque_produto` | Destaque o campeão | Top 1 produto por faturamento | Manter visível no topo, boas fotos, descrição completa |
| `categoria_crescimento` | Categoria com potencial | Última categoria por faturamento | Avaliar se baixa por falta de divulgação/variedade; adicionar itens |
| `queda_vendas` | Queda inesperada de vendas | Faturamento ≤ -10% vs anterior | Verificar disponibilidade, atrasos, concorrência no pico |
| `ticket_medio` | Venda adicional com complementos | Top complemento opcional por pedidos | Sugerir automaticamente no carrinho dos pratos principais |
| `combo` | Combo sugerido: Produto1 + Produto2 | Top 2 produtos mais vendidos | Criar combo com preço ligeiramente inferior à soma individual |

### 3.5 Alertas Inteligentes (alerts.py → `gerar_alertas`)

| Nível | Categoria | Trigger (limiares configuráveis em `LIMIARES_ALERTA`) |
|-------|-----------|--------------------------------------------------------|
| **Crítica** | qualidade | Arquivo inválido / não identificado |
| **Média** | qualidade | Registros duplicados detectados |
| **Crítica/Alta** | faturamento | Queda ≥ 15% vs anterior (Crítica se ≥ 30%) |
| **Alta** | volume | Queda pedidos ≥ 15% vs anterior |
| **Alta** | cancelamento | Taxa cancelamento ≥ 10% |
| **Alta** | operação | Atraso médio ≥ 10 min |
| **Média** | operação | Preparo médio ≥ 45 min |

Resumo: `resumo_alertas()` retorna contadores por nível (crítica, alta, média, baixa, total).

### 3.6 Recomendações do Consultor IA (recommendations.py → `gerar_recomendacoes`)

**Estrutura de cada recomendação:**
```python
{
    "tipo": "fato" | "hipotese" | "recomendacao" | "projecao",
    "categoria": "qualidade|faturamento|volume|cancelamento|margem|operacao|produto|cauda|categoria",
    "prioridade": "Crítica" | "Alta" | "Média" | "Baixa",
    "titulo": "...",
    "diagnostico": "...",
    "evidencia": "...",
    "indicador": "...",
    "oportunidade": "...",
    "acao": "...",
    "medicao": "...",           # Como medir resultado
    "impacto": "...",           # Estimativa financeira (com premissas)
    "premissa": "..."           # Premissas e incertezas
}
```

**Cenários cobertos (21 recomendações possíveis):**
1. **Qualidade**: Falha importação (Crítica), Duplicados (Média)
2. **Faturamento**: Queda ≥ 15% vs anterior (Crítica)
3. **Volume**: Queda pedidos ≥ 15% (Alta)
4. **Ticket médio**: Aumentar ticket via complementos/combos (Média) - *com cálculo de impacto: R$ 1 × total_pedidos*
5. **Cancelamento**: Taxa > 5% (Alta) - *impacto: cancelados × ticket_medio*
6. **Margem**: Acompanhar margem bruta estimada (Média, hipótese) - *não é lucro, não inclui food cost*
7. **Operação - Atrasos**: Atraso médio > 5 min (Alta)
8. **Operação - Preparo**: Preparo médio > 30 min (Média)
9. **Produto campeão**: Destacar top 1 (Baixa)
10. **Cauda longa**: Reavaliar produto < 2% participação (Baixa)
11. **Categoria top**: Focar na melhor categoria (Baixa)

**Ordenação**: Por prioridade (Crítica → Alta → Média → Baixa) via `top_3_acoes()` retorna top 3.

---

## 4. Engenharia de Cardápio (menu_engineering.py)

### 4.1 Classificação (4 Quadrantes)
Baseado em **popularidade** (quantidade vendida, percentil 66%) e **margem de contribuição** (preço - custo / preço, percentil 66% dos produtos com custo informado):

| Classificação | Popularidade | Margem | Emoji | Badge CSS | Ação Recomendada |
|---------------|--------------|--------|-------|-----------|------------------|
| **Estrela** | Alta | Alta | ⭐ | `badge-estrela` (amarelo) | Manter destaque, proteger preço, usar como âncora de combos |
| **Cavalo de batalha** | Alta | Baixa | 🐎 | `badge-cavalo` (azul) | Reajustar preço ou reduzir custo ingredientes sem alterar percepção |
| **Quebra-cabeça** | Baixa | Alta | 🧩 | `badge-quebra` (roxo) | Investir em divulgação, fotos, posicionamento, testar combos |
| **Abacaxi** | Baixa | Baixa | 🍍 | `badge-abacaxi` (cinza) | Retirar, reformular ou fundir em combo rentável |

### 4.2 Entrada de Custos (Opcional)
- Interface no módulo "Engenharia de cardápio": text_area formato `Produto = valor` (ex: `Mini Franguinho = 8.50`)
- Sem custos: classificação usa apenas popularidade, margem = "Não informada"

### 4.3 Oportunidades de Cardápio (`oportunidades_cardapio`)
Gera insights por classificação (mesma estrutura de `insight_card`): tipo `destaque`/`divulgacao`/`margem`/`revisao` com título, evidência, ação.

### 4.4 Visualização: Mapa Popularidade × Margem
Scatter plot (Plotly) com:
- Eixo X: Quantidade vendida (popularidade)
- Eixo Y: Margem de contribuição %
- Tamanho: Faturamento
- Cor: Classificação (Estrela=amarelo, Cavalo=azul, Quebra=roxo, Abacaxi=cinza)
- Linhas tracejadas: limites percentil 66% popularidade e margem

---

## 5. Consultor IA - Detalhamento Completo (recommendations.py)

### 5.1 Filosofia de Design
- **Separação epistemológica**: Fato comprovado vs Hipótese vs Recomendação vs Projeção
- **Transparência**: Toda estimativa financeira informa premissas e incertezas
- **Acionabilidade**: Cada recomendação tem ação prática + forma de medir + impacto estimado
- **Priorização**: Ordenação por severidade (Crítica → Baixa)

### 5.2 Tipos de Recomendação
| Tipo | Definição | Exemplo |
|------|-----------|---------|
| **fato** | Diretamente observável nos dados | "Faturamento caiu 18% vs anterior" |
| **hipotese** | Interpretação que precisa confirmação | "Margem bruta estimada não é lucro" |
| **recomendacao** | Ação sugerida baseada na evidência | "Ofereça bebida como sugestão no carrinho" |
| **projecao** | Estimativa futura (não usada sem base histórica suficiente) | - |

### 5.3 Categorias e Prioridades
| Categoria | Prioridades Típicas | Foco |
|-----------|---------------------|------|
| qualidade | Crítica, Média | Integridade dos dados |
| faturamento | Crítica | Queda de receita |
| volume | Alta | Queda de pedidos |
| ticket_medio | Média | Aumento valor/pedido |
| cancelamento | Alta | Recuperar pedidos perdidos |
| margem | Média | Entender rentabilidade real |
| operacao | Alta, Média | Atrasos, preparo |
| produto | Baixa | Destaque campeão |
| cauda | Baixa | Itens de baixa participação |
| categoria | Baixa | Foco na melhor categoria |

### 5.4 Exemplo de Recomendação Completa (Top 1 - Crítica)
```json
{
  "tipo": "fato",
  "categoria": "faturamento",
  "prioridade": "Crítica",
  "titulo": "Queda relevante de faturamento vs. período anterior",
  "diagnostico": "Faturamento caiu 18.5% no período atual.",
  "evidencia": "R$ 12.500,00 vs R$ 15.300,00",
  "indicador": "Faturamento bruto",
  "oportunidade": "Recuperar o faturamento perdido e estabilizar as vendas.",
  "acao": "Rever preços, promoções ativas e disponibilidade dos produtos campeões nos horários de pico.",
  "medicao": "Faturamento voltar ao nível do período anterior no próximo ciclo.",
  "impacto": "R$ 2.800,00",
  "premissa": "Comparação entre períodos de mesma duração."
}
```

### 5.5 Interface no App (modulo_consultor)
- **Seção "As 3 ações mais importantes agora"**: Cards visuais com badge de prioridade colorida
- **Seção "Todas as recomendações"**: Lista completa com emoji por tipo (✅ fato, ❓ hipótese, 💡 recomendação, 🔮 projeção)
- **Seção "Como interpretar"**: Guia rápido dos 4 tipos

---

## 6. Módulo de Qualidade de Dados (data_quality.py)

### 6.1 Classe `RegistroQualidade`
Armazena resultado da validação por arquivo:
- `nome_arquivo`, `tipo_relatorio`
- `registros_lidos`, `registros_validos`, `registros_duplicados`, `registros_com_nulos`
- `colunas_ausentes`, `colunas_presentes`
- `erros`, `avisos`
- `data_inicio`, `data_fim` (período coberto)
- `valido` (boolean)
- Método `resumo()` → dict para exibição

### 6.2 Pipeline de Validação (`validar_arquivo`)
1. **Normalização**: Remove linhas/colunas vazias, strip em cabeçalhos
2. **Promoção header**: Se colunas são inteiros (0,1,2...), usa linha 0 como cabeçalho
3. **Detecção tipo**: `detectar_tipo_relatorio` por assinatura (≥2 colunas match)
4. **Validação colunas essenciais** por tipo:
   - Vendas: Total de vendas, Valor total, Id da loja
   - Cardápio: Nome do item, Valor Total
   - Logística: ID COMPLETO DO PEDIDO, DATA E HORA, STATUS FINAL
   - Pedidos: ID COMPLETO, DATA E HORA, STATUS FINAL, VALOR DOS ITENS
5. **Datas**: Parse `DATA E HORA DO PEDIDO` (dayfirst), registra início/fim, avisos nulos
6. **Duplicidades**: Conta por ID COMPLETO DO PEDIDO
7. **Nulos essenciais**: Conta em colunas obrigatórias
8. **Resultado**: `valido = len(erros) == 0`

### 6.3 Cruzamento Pedidos × Logística (`cruzar_pedidos_logistica`)
- **Join**: Left join pedidos → logística por `ID COMPLETO DO PEDIDO` (string stripped)
- **Colunas logísticas úteis**: Preparo, Entrega real, Entrega prometida, Atraso, Distância, Taxa entrega, Valor itens log, Status log, Motivo cancelamento
- **Estatísticas**: `{pedidos, logistica, com_match, sem_match}`
- **Não duplica faturamento**: Financeiro vem de pedidos, operacional de logística
- **Flag**: `_tem_logistica` no resultado

### 6.4 Interface no App (modulo_qualidade)
- **Importar/atualizar**: Mesmo uploader da sidebar, mas com validação detalhada
- **Relatórios carregados**: Lista nomes dos arquivos
- **Controle de qualidade por arquivo**: Expander com métricas (lidos, válidos, duplicados, nulos, tipo, período) + avisos/erros
- **Cruzamento Pedidos × Logística**: Métricas de match + explicação

---

## 7. TOP 10 Melhorias de Maior Impacto

**Perfil do usuário-alvo:** Dono de loja iFood que:
- ❌ Não sabe como crescer a loja
- ❌ Não tem um bom cardápio
- ✅ Precisa de **orientação acionável**, não apenas dados

---

### 🥇 1. **Playbooks de Crescimento por Estágio** (CRÍTICO)
**Problema:** O Consultor IA dá recomendações pontuais, mas não um **plano sequencial** ("faça isso primeiro, depois isso").
**Solução:** Implementar **Growth Playbooks** baseados no diagnóstico da loja:
```
Playbook "Loja Iniciante (0-50 pedidos/semana)":
  Semana 1: Configurar cardápio mínimo viável (5-8 itens bem feitos)
  Semana 2: Ativar promoção de primeira compra + frete grátis
  Semana 3: Fotos profissionais dos 3 itens principais
  Semana 4: Horário de pico - garantir estoque e preparo < 20min
  Métrica semanal: Pedidos, Taxa conversão, Avaliação

Playbook "Loja Estagnada (queda >10% vs mês anterior)":
  Diagnóstico automático → Ação prioritária única por semana
```
**Implementação:** Novo módulo `growth_playbooks.py` + seção no Consultor IA "📋 Meu Plano de Ação Semanal"

---

### 🥈 2. **Otimização de Cardápio Guiada (Menu Doctor)** (CRÍTICO)
**Problema:** Engenharia de cardápio exige custo de ingredientes (que o dono não tem) e dá recomendações genéricas.
**Solução:** **Assistente de Cardápio em 3 passos**:
```
Passo 1: "Quais são seus 5 pratos principais?" → UI simples (nome + preço + ingredientes principais)
Passo 2: Estimativa automática de food cost por ingrediente (base de dados interna + ajuste manual)
Passo 3: Classificação automática + 3 ações concretas:
  - "Retire X (Abacaxi) - economiza R$ Y/semana em ingredientes"
  - "Suba preço de Y (Cavalo) em R$ 2,00 - +R$ Z/mês sem perder volume"
  - "Promova Z (Quebra-cabeça) como 'Prato da Semana' - teste por 14 dias"
```
**Implementação:** Novo módulo `menu_doctor.py` + integração no módulo 3 (Engenharia de Cardápio) como aba "🩺 Menu Doctor"

---

### 🥉 3. **Benchmarking Anônimo vs. Pares** (ALTO)
**Problema:** O dono não sabe se "ticket médio R$ 45" é bom ou ruim.
**Solução:** Comparação anônima com lojas similares:
- **Dimensões**: Categoria (hamburgueria, japonesa, brasileira...), porte (pedidos/semana), região (capital/interior)
- **Métricas**: Ticket médio, Taxa conversão, % promoção, Preparo médio, Atraso médio, Cancelamento
- **Visualização**: "Você está no percentil 30% no ticket médio para hamburguerias de médio porte em SP"
- **Fonte**: Agregação anônima de dados dos usuários do painel (opt-in) + dados públicos iFood (se disponível)
**Implementação:** `benchmarking.py` + seção no Dashboard Executivo "📊 Como eu me comparo?"

---

### 4. **Explicações em "Português Claro" para Cada Métrica** (ALTO)
**Problema:** Termos como "Margem bruta estimada", "Curva ABC classe B", "Percentil 66%" confundem.
**Solução:** Sistema de **Tooltips Educativos + Glossário Contextual**:
- Cada KPI/gráfico tem ícone ℹ️ com explicação em 1 frase: "Ticket médio = quanto cada cliente gasta em média. Se subir R$ 5 com 100 pedidos/semana = +R$ 2.000/mês."
- Glossário lateral colapsível no módulo Consultor IA
- Modo "Explicação Simples" (toggle) que reescreve diagnósticos/evidências em linguagem leiga
**Implementação:** `explanations.py` + wrapper nos componentes `kpi_premium`, `insight_card`, `alert_card`

---

### 5. **Priorizador de Ações: "O Que Faço HOJE?"** (ALTO)
**Problema:** Muitas recomendações, paralisia de decisão.
**Solução:** **Uma única ação prioritária por dia/semana** com:
- **Critério**: Maior (impacto estimado × facilidade de execução / urgência)
- **Formato**: Card grande no topo do Dashboard: "🎯 Ação da semana: Suba o preço do X-Burger em R$ 2,00 (impacto estimado: +R$ 1.200/mês, esforço: 5 min no portal iFood)"
- **Checklist**: Botão "Feito" → move para histórico, sugere próxima
**Implementação:** Lógica em `recommendations.py` → `get_acao_unica_semana()` + UI no Dashboard Executivo

---

### 6. **Simulador de Cenários ("E Se...?")** (MÉDIO-ALTO)
**Problema:** Dono não consegue prever efeito de mudar preço, ativar promo, estender horário.
**Solução:** Simulador simples com sliders:
```
📊 Simulador Rápido
┌─────────────────────────────────────┐
│ Preço do X-Burger:  R$ 28,00 [=====]  →  R$ 30,00  (elasticidade estimada: -8% volume)
│ Promoção fim de semana: [Ativar]     →  +15% pedidos sábado/domingo, -12% margem
│ Estender horário até 23h: [Sim]      →  +8 pedidos/noite, +R$ 400 preparo extra
│                                     │
│ RESULTADO: +R$ 2.300/mês faturamento │
│          +R$ 800/mês margem estimada  │
└─────────────────────────────────────┘
```
**Base**: Elasticidade estimada por categoria (literatura + dados agregados anônimos)
**Implementação:** `simulator.py` + aba no Consultor IA "🔮 Simulador"

---

### 7. **Alertas Proativos com Contexto de "Por Que Importa"** (MÉDIO)
**Problema:** Alerta "Atraso médio 12 min" não diz o que fazer nem o custo real.
**Solução:** Alertas enriquecidos:
```
🚨 ALERTA: Atraso médio 12 min (limite: 10 min)
💰 CUSTO ESTIMADO: ~3 pedidos/semana cancelados por demora = -R$ 450/mês
🎯 AÇÃO IMEDIATA: Reduzir preparo do X-Burger (item + lento) de 18→14 min
📋 PASSO A PASSO: 1) Cronometre o preparo hoje  2) Identifique gargalo  3) Ajuste montagem
```
**Implementação:** Estender `alerts.py` → `enriquecer_alerta_com_contexto()` + integração no módulo 7

---

### 8. **Onboarding Guiado: "Primeiros Passos com Seus Dados"** (MÉDIO)
**Problema:** Usuário importa arquivos e vê dashboard vazio/confuso.
**Solução:** Wizard de 4 passos na primeira importação:
```
Passo 1: "Ótimo! Seus dados de 02-08/12 cobrem 47 pedidos. Vamos começar?"
Passo 2: "Seu ticket médio é R$ 42,30. A média de hamburguerias é R$ 48. Quer ver como subir?"
Passo 3: "Seu produto campeão é X-Burger (32% do faturamento). Ele tem boa foto?"
Passo 4: "Aqui está seu plano da semana: [Ação única]. Quer que eu te lembre na 2ª feira?"
```
**Implementação:** `onboarding.py` + state `st.session_state.onboarding_step` + modal no primeiro acesso

---

### 9. **Gestão de Promoções Inteligente** (MÉDIO)
**Problema:** Dependência de promoção alta (ex: 78%) mas dono não sabe quais promoções funcionam.
**Solução:** Módulo "🎯 Gestão de Promoções":
- **Audit**: Lista promoções ativas no iFood + % vendas em cada + impacto na margem
- **Recomendação**: "Promoção 'Combo Família' gera 40% dos pedidos com desconto mas margem -18%. Teste remover 3ª feira."
- **Teste A/B Simulado**: "Se desativar promoção X na 3ª feira: -12% pedidos, +R$ 800 margem/semana"
- **Calendário**: Sugestão de dias/horários para promoções baseada em demanda baixa
**Implementação:** `promotions.py` + aba no módulo 2 (Inteligência de Vendas)

---

### 10. **Exportação de Relatório Executivo para WhatsApp/Email** (MÉDIO)
**Problema:** Dono precisa mostrar resultados para sócio/contador mas não sabe tirar print de tudo.
**Solução:** Botão **"📤 Gerar Resumo Executivo"**:
- PDF/Imagem única com: KPIs principais, Top 3 ações, Gráfico evolução, Alerta crítico
- Texto pronto para WhatsApp: "📊 Resumo semanal: Faturamento R$ 18.500 (+5%), Ticket R$ 44, Ação: Subir preço X-Burger. Ver painel: [link]"
- Agendamento: "Enviar toda 2ª feira 9h automaticamente"
**Implementação:** `exporter.py` + botão no header/top_header + integração com `st.download_button`

---

## 8. Resumo da Arquitetura Técnica Atual

### Pontos Fortes
✅ Arquitetura modular bem separada (ETL, métricas, gráficos, IA, qualidade)  
✅ Detecção automática dos 4 relatórios iFood  
✅ Cruzamento pedidos × logística sem duplicar faturamento  
✅ Cache Streamlit otimizado (`@st.cache_data`)  
✅ Sistema de alertas com limiares configuráveis  
✅ Consultor IA com epistemologia clara (fato/hipótese/recomendação/projeção)  
✅ Engenharia de cardápio com classificação clássica (BCG matrix adaptada)  
✅ Qualidade de dados robusta (validação, duplicatas, nulos, período)  
✅ UI premium com tema claro/escuro, CSS customizado, componentes reutilizáveis  

### Gaps Técnicos para as Melhorias
| Melhoria | Módulos Novos/Necessários | Complexidade |
|----------|---------------------------|--------------|
| Growth Playbooks | `growth_playbooks.py`, estado de plano semanal | Média |
| Menu Doctor | `menu_doctor.py`, base food cost, UI multi-step | Alta |
| Benchmarking | `benchmarking.py`, agregação anônima, opt-in LGPD | Alta |
| Explicações Simples | `explanations.py`, wrappers UI, glossário | Baixa |
| Ação Única/Semana | Extensão `recommendations.py`, scoring, checklist | Média |
| Simulador | `simulator.py`, elasticidades, UI sliders | Média-Alta |
| Alertas Enriquecidos | Extensão `alerts.py`, cálculo custo oportunidade | Média |
| Onboarding | `onboarding.py`, wizard state, modal | Baixa |
| Gestão Promoções | `promotions.py`, parse promoções iFood, simulação | Média-Alta |
| Exportação | `exporter.py`, geração PDF/imagem, agendamento | Média |

---

## 9. Próximos Passos Recomendados (Roadmap)

### Fase 1 - Fundação (Semanas 1-2) - **Alto impacto, baixa complexidade**
1. ✅ Explicações em português claro (tooltips + glossário)
2. ✅ Ação única da semana no Dashboard ("O que faço HOJE?")
3. ✅ Onboarding guiado primeira importação
4. ✅ Exportação resumo executivo WhatsApp/Email

### Fase 2 - Inteligência Acionável (Semanas 3-5) - **Core value**
5. ✅ Growth Playbooks por estágio (iniciante/estagnada/crescimento)
6. ✅ Menu Doctor (otimização cardápio guiada sem food cost prévio)
7. ✅ Alertas enriquecidos com custo de oportunidade + passo a passo

### Fase 3 - Diferenciação Competitiva (Semanas 6-10) - **Moat**
8. ✅ Simulador de cenários ("E se...?")
9. ✅ Benchmarking anônimo vs pares
10. ✅ Gestão de promoções inteligente + calendário

---

**Fim do Relatório**  
*Análise baseada na leitura completa de 11 módulos Python (~3.500 linhas de código)*