# -*- coding: utf-8 -*-
"""Menu Doctor - Otimização de Cardápio Guiada (sem food cost prévio).
Assistente em 3 passos: identifica pratos principais → estima food cost → dá 3 ações concretas.
"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
import streamlit as st
import pandas as pd


@dataclass
class PratoPrincipal:
    """Um prato principal identificado pelo dono."""
    nome: str
    preco_venda: float
    ingredientes_principais: List[str]  # ex: ["pão", "hambúrguer 150g", "queijo", "bacon"]
    categoria: str  # "hamburguer", "pizza", "brasileira", "japonesa", "outro"
    tempo_preparo_min: int = 15
    complexidade: str = "media"  # "baixa" | "media" | "alta"


@dataclass
class EstimativaCusto:
    """Estimativa de custo de ingredientes para um prato."""
    prato_nome: str
    custo_estimado: float
    custo_por_ingrediente: Dict[str, float]
    margem_estimada: float  # %
    margem_absoluta: float  # R$
    classificacao_estimada: str  # "Estrela" | "Cavalo" | "Quebra" | "Abacaxi"
    confianca: str  # "alta" | "media" | "baixa"


@dataclass
class AcaoMenuDoctor:
    """Ação concreta recomendada pelo Menu Doctor."""
    tipo: str  # "retirar" | "subir_preco" | "promover" | "reformular" | "simplificar"
    prato: str
    titulo: str
    descricao: str
    impacto_financeiro: str  # ex: "Economiza R$ 800/mês em ingredientes"
    esforco: str  # "Baixo" | "Médio" | "Alto"
    passos: List[str]
    prioridade: int  # 1 = mais urgente


# =============================================================================
# BASE DE CUSTOS MÉDIOS POR INGREDIENTE (valores de mercado 2024, ajustáveis)
# =============================================================================

CUSTOS_BASE_INGREDIENTES = {
    # Proteínas
    "hamburguer 150g": 4.50,
    "hamburguer 180g": 5.20,
    "hamburguer 200g": 5.80,
    "carne bovina 100g": 3.50,
    "frango desfiado 100g": 2.80,
    "frango grelhado 100g": 3.00,
    "bacon 30g": 1.80,
    "calabresa 50g": 1.50,
    "peito frango 100g": 2.50,
    "carne seca 50g": 3.20,
    "camarão 50g": 4.50,
    "peixe 100g": 4.00,
    
    # Pães e massas
    "pao hamburguer": 1.20,
    "pao brioche": 1.50,
    "pao australiano": 1.80,
    "massa pizza 30cm": 2.50,
    "massa pizza 35cm": 3.00,
    "massa pastel": 0.80,
    "tortilha": 0.60,
    "wrap": 0.90,
    
    # Queijos
    "queijo cheddar 30g": 1.20,
    "queijo mussarela 30g": 1.00,
    "queijo prato 30g": 0.90,
    "queijo coalho 30g": 1.30,
    "cream cheese 30g": 1.10,
    "parmesao 10g": 0.80,
    
    # Vegetais
    "alface 20g": 0.30,
    "tomate 30g": 0.40,
    "cebola 20g": 0.15,
    "pepino 20g": 0.20,
    "batata frita 150g": 1.50,
    "batata rústica 150g": 1.80,
    "onion rings 100g": 1.20,
    "salada mista 50g": 0.80,
    
    # Molhos
    "maionese 20g": 0.25,
    "ketchup 20g": 0.20,
    "mostarda 15g": 0.15,
    "barbecue 20g": 0.30,
    "molho especial 30g": 0.50,
    "molho shoyu 15ml": 0.10,
    "molho tarê 20ml": 0.20,
    
    # Acompanhamentos
    "arroz 100g": 0.40,
    "feijao 100g": 0.50,
    "farofa 50g": 0.60,
    "vinagrete 50g": 0.40,
    "mandioca frita 100g": 1.00,
    "polenta frita 100g": 0.80,
    
    # Bebidas (custo unitário)
    "lata refrigerante 350ml": 1.80,
    "garrafa refrigerante 600ml": 2.50,
    "suco natural 300ml": 2.00,
    "agua 500ml": 0.60,
    "cerveja lata 350ml": 2.50,
    
    # Embalagem (por pedido)
    "embalagem hamburguer": 0.80,
    "embalagem pizza": 1.20,
    "embalagem marmita": 1.00,
    "embalagem combo": 1.50,
    "saco entrega": 0.30,
    "talheres guardanapo": 0.25,
}


def normalizar_ingrediente(ing: str) -> str:
    """Normaliza nome do ingrediente para busca na base."""
    ing = ing.lower().strip()
    # Remove quantidades e unidades comuns
    import re
    ing = re.sub(r'\d+[.,]?\d*\s*(g|kg|ml|l|un|unid|unidade|porcao|porçao|fatia|fatias)', '', ing)
    ing = re.sub(r'\s+', ' ', ing).strip()
    return ing


def estimar_custo_prato(prato: PratoPrincipal) -> EstimativaCusto:
    """Estima custo total do prato baseado nos ingredientes declarados."""
    custo_por_ing = {}
    custo_total = 0.0
    ingredientes_encontrados = 0
    
    for ing in prato.ingredientes_principais:
        ing_norm = normalizar_ingrediente(ing)
        # Busca exata
        if ing_norm in CUSTOS_BASE_INGREDIENTES:
            custo = CUSTOS_BASE_INGREDIENTES[ing_norm]
            custo_por_ing[ing] = custo
            custo_total += custo
            ingredientes_encontrados += 1
        else:
            # Busca parcial
            match = None
            for key in CUSTOS_BASE_INGREDIENTES:
                if key in ing_norm or ing_norm in key:
                    match = key
                    break
            if match:
                custo = CUSTOS_BASE_INGREDIENTES[match]
                custo_por_ing[ing] = custo
                custo_total += custo
                ingredientes_encontrados += 1
            else:
                # Ingrediente não encontrado - marca para ajuste manual
                custo_por_ing[ing] = None
    
    # Adiciona custo de embalagem padrão
    if "hamburguer" in prato.categoria or "burger" in prato.categoria.lower():
        custo_total += CUSTOS_BASE_INGREDIENTES.get("embalagem hamburguer", 0.80)
        custo_por_ing["Embalagem (estimada)"] = CUSTOS_BASE_INGREDIENTES.get("embalagem hamburguer", 0.80)
    elif "pizza" in prato.categoria:
        custo_total += CUSTOS_BASE_INGREDIENTES.get("embalagem pizza", 1.20)
        custo_por_ing["Embalagem (estimada)"] = CUSTOS_BASE_INGREDIENTES.get("embalagem pizza", 1.20)
    else:
        custo_total += CUSTOS_BASE_INGREDIENTES.get("embalagem marmita", 1.00)
        custo_por_ing["Embalagem (estimada)"] = CUSTOS_BASE_INGREDIENTES.get("embalagem marmita", 1.00)
    
    # Adiciona custo de entrega/saco
    custo_total += CUSTOS_BASE_INGREDIENTES.get("saco entrega", 0.30)
    custo_por_ing["Saco entrega"] = CUSTOS_BASE_INGREDIENTES.get("saco entrega", 0.30)
    
    margem_absoluta = prato.preco_venda - custo_total
    margem_pct = (margem_absoluta / prato.preco_venda * 100) if prato.preco_venda > 0 else 0
    
    # Classificação estimada (baseada apenas em margem, popularidade virá dos dados)
    if margem_pct >= 60:
        classificacao = "Estrela (margem alta)"
    elif margem_pct >= 40:
        classificacao = "Cavalo de batalha (margem média)"
    elif margem_pct >= 20:
        classificacao = "Quebra-cabeça (margem baixa)"
    else:
        classificacao = "Abacaxi (margem muito baixa/negativa)"
    
    # Confiança baseada em % ingredientes encontrados
    total_ings = len(prato.ingredientes_principais) + 2  # + embalagem + saco
    pct_encontrados = ingredientes_encontrados / max(len(prato.ingredientes_principais), 1)
    if pct_encontrados >= 0.8:
        confianca = "alta"
    elif pct_encontrados >= 0.5:
        confianca = "media"
    else:
        confianca = "baixa"
    
    return EstimativaCusto(
        prato_nome=prato.nome,
        custo_estimado=round(custo_total, 2),
        custo_por_ingrediente=custo_por_ing,
        margem_estimada=round(margem_pct, 1),
        margem_absoluta=round(margem_absoluta, 2),
        classificacao_estimada=classificacao,
        confianca=confianca,
    )


def gerar_acoes_menu_doctor(
    pratos: List[PratoPrincipal],
    estimativas: List[EstimativaCusto],
    dados_vendas: Dict[str, Any] = None
) -> List[AcaoMenuDoctor]:
    """Gera 3 ações concretas baseadas nas estimativas + dados de vendas."""
    acoes = []
    
    # Ordena por margem estimada (pior primeiro)
    estimativas_ordenadas = sorted(estimativas, key=lambda e: e.margem_estimada)
    
    # Ação 1: Retirar/Reformular Abacaxis (margem muito baixa)
    for est in estimativas_ordenadas[:2]:
        if est.margem_estimada < 25:
            acoes.append(AcaoMenuDoctor(
                tipo="retirar" if est.margem_estimada < 15 else "reformular",
                prato=est.prato_nome,
                titulo=f"{'Retire' if est.margem_estimada < 15 else 'Reformule'} '{est.prato_nome}' — Margem {est.margem_estimada:.0f}%",
                descricao=f"Custo estimado R$ {est.custo_estimado:.2f} vs Preço R$ {next(p.preco_venda for p in pratos if p.nome == est.prato_nome):.2f}. Margem de apenas R$ {est.margem_absoluta:.2f} por unidade.",
                impacto_financeiro=f"Evita prejuízo de R$ {abs(est.margem_absoluta):.2f} por unidade vendida" if est.margem_absoluta < 0 else f"Libera ingredientes/estoque para itens rentáveis",
                esforco="Baixo (desativa no portal iFood)" if est.margem_estimada < 15 else "Médio (ajusta receita/preço)",
                passos=[
                    f"Portal iFood → Cardápio → Desative '{est.prato_nome}'" if est.margem_estimada < 15 else f"Revise receita: reduza porção de ingrediente caro ou suba preço em R$ 3-5",
                    "Comunique equipe: item pausado para focar nos rentáveis",
                    "Monitore: clientes pedem substituto? (se sim, crie opção rentável)",
                ],
                prioridade=1,
            ))
    
    # Ação 2: Subir preço dos Cavalos (margem 25-40%, alta popularidade assumida)
    for est in estimativas:
        if 25 <= est.margem_estimada < 50:
            preco_atual = next(p.preco_venda for p in pratos if p.nome == est.prato_nome)
            novo_preco = round(preco_atual + 3, 2)
            nova_margem_abs = novo_preco - est.custo_estimado
            nova_margem_pct = (nova_margem_abs / novo_preco * 100)
            ganho_mensal = nova_margem_abs - est.margem_absoluta
            # Assume 100 vendas/mês como base conservadora
            ganho_projetado = ganho_mensal * 100
            
            acoes.append(AcaoMenuDoctor(
                tipo="subir_preco",
                prato=est.prato_nome,
                titulo=f"Suba preço de '{est.prato_nome}' de R$ {preco_atual:.2f} → R$ {novo_preco:.2f}",
                descricao=f"Margem atual {est.margem_estimada:.0f}% (R$ {est.margem_absoluta:.2f}/un). Com +R$ 3,00: {nova_margem_pct:.0f}% (R$ {nova_margem_abs:.2f}/un).",
                impacto_financeiro=f"+R$ {ganho_projetado:,.0f}/mês projetado (base 100 vendas/mês)".replace(",", "."),
                esforco="Baixo (2 min no portal iFood)",
                passos=[
                    f"Portal iFood → Cardápio → Edite '{est.prato_nome}' → Preço: R$ {novo_preco:.2f}",
                    "Salve e monitore volume por 7 dias",
                    "Se volume caiu > 15%: volte o preço e teste +R$ 2,00",
                    "Se volume estável: mantenha e aplique em outros Cavalos",
                ],
                prioridade=2,
            ))
            break  # Só uma ação de subir preço por vez
    
    # Ação 3: Promover Quebra-cabeças (margem boa, mas assume baixa popularidade)
    for est in estimativas:
        if est.margem_estimada >= 50:
            acoes.append(AcaoMenuDoctor(
                tipo="promover",
                prato=est.prato_nome,
                titulo=f"Promova '{est.prato_nome}' como 'Prato da Semana' — Margem {est.margem_estimada:.0f}%",
                descricao=f"Esse prato tem excelente margem (R$ {est.margem_absoluta:.2f}/un) mas pode estar escondido no cardápio. Teste destaque por 14 dias.",
                impacto_financeiro=f"Potencial +R$ {est.margem_absoluta * 50:,.0f}/mês se vender 50 extras".replace(",", "."),
                esforco="Baixo (configura destaque + foto no portal)",
                passos=[
                    f"Portal iFood → Cardápio → Edite '{est.prato_nome}' → Marque como 'Destaque' ou 'Prato da Semana'",
                    "Capriche na foto: luz natural, ângulo 45°, prato montado como entregue",
                    "Crie combo: prato + bebida + acompanhamento por preço atrativo",
                    "Monitore vendas do item por 14 dias vs período anterior",
                ],
                prioridade=3,
            ))
            break  # Só uma ação de promover
    
    return acoes[:3]


def render_menu_doctor(dados: Dict[str, Any]) -> None:
    """Renderiza o assistente Menu Doctor em 3 passos."""
    st.markdown("### 🩺 Menu Doctor — Otimização de Cardápio em 3 Passos")
    st.caption("**Não sabe o custo dos ingredientes?** Sem problema. O Menu Doctor estima para você baseado no que você informa.")
    
    # Estado do wizard
    if "menu_doctor_passo" not in st.session_state:
        st.session_state.menu_doctor_passo = 1
    if "menu_doctor_pratos" not in st.session_state:
        st.session_state.menu_doctor_pratos = []
    if "menu_doctor_estimativas" not in st.session_state:
        st.session_state.menu_doctor_estimativas = []
    if "menu_doctor_acoes" not in st.session_state:
        st.session_state.menu_doctor_acoes = []
    
    # Progress indicator
    passos = ["1. Seus Pratos", "2. Estimativa de Custo", "3. Ações Concretas"]
    cols = st.columns(3)
    for i, (col, passo) in enumerate(zip(cols, passos)):
        with col:
            if i + 1 < st.session_state.menu_doctor_passo:
                st.markdown(f"✅ **{passo}**")
            elif i + 1 == st.session_state.menu_doctor_passo:
                st.markdown(f"🔵 **{passo}**")
            else:
                st.markdown(f"⚪ {passo}")
    
    st.divider()
    
    # PASSO 1: Cadastro dos pratos principais
    if st.session_state.menu_doctor_passo == 1:
        render_passo1_pratos()
    
    # PASSO 2: Estimativa de custos
    elif st.session_state.menu_doctor_passo == 2:
        render_passo2_estimativa()
    
    # PASSO 3: Ações concretas
    elif st.session_state.menu_doctor_passo == 3:
        render_passo3_acoes(dados)


def render_passo1_pratos() -> None:
    st.markdown("#### Passo 1: Quais são seus 5-8 pratos principais?")
    st.markdown("""
    Informe os pratos que **você quer otimizar** (os que mais vendem, ou os que tem dúvida).
    Para cada um: nome, preço de venda, ingredientes principais e categoria.
    """)
    
    # Formulário dinâmico
    num_pratos = st.number_input("Quantos pratos quer cadastrar?", min_value=3, max_value=10, value=5, key="md_num_pratos")
    
    pratos = []
    for i in range(int(num_pratos)):
        with st.expander(f"Prato #{i+1}", expanded=i < 3):
            col1, col2 = st.columns(2)
            with col1:
                nome = st.text_input(f"Nome do prato", key=f"md_nome_{i}", placeholder="Ex: X-Burger Clássico")
                preco = st.number_input(f"Preço de venda (R$)", min_value=5.0, max_value=200.0, value=25.0, step=0.5, key=f"md_preco_{i}")
                categoria = st.selectbox(
                    f"Categoria",
                    ["hamburguer", "pizza", "brasileira", "japonesa", "mexicana", "italiana", "vegana", "outro"],
                    key=f"md_cat_{i}"
                )
            with col2:
                ingredientes = st.text_area(
                    f"Ingredientes principais (um por linha)",
                    key=f"md_ing_{i}",
                    placeholder="pão brioche\nhambúrguer 180g\nqueijo cheddar\nbacon\nmaionese especial",
                    height=100,
                )
                tempo_preparo = st.number_input(f"Tempo preparo (min)", min_value=5, max_value=60, value=15, key=f"md_tempo_{i}")
                complexidade = st.select_slider(
                    f"Complexidade",
                    options=["baixa", "media", "alta"],
                    value="media",
                    key=f"md_complex_{i}"
                )
            
            if nome:
                ing_list = [ing.strip() for ing in ingredientes.split("\n") if ing.strip()]
                pratos.append(PratoPrincipal(
                    nome=nome,
                    preco_venda=preco,
                    ingredientes_principais=ing_list,
                    categoria=categoria,
                    tempo_preparo_min=tempo_preparo,
                    complexidade=complexidade,
                ))
    
    if st.button("🔍 Estimar Custos →", type="primary", use_container_width=True, disabled=len(pratos) < 3):
        st.session_state.menu_doctor_pratos = pratos
        st.session_state.menu_doctor_passo = 2
        st.rerun()


def render_passo2_estimativa() -> None:
    st.markdown("#### Passo 2: Estimativa de Custo e Margem")
    st.markdown("""
    Baseado nos ingredientes que você informou, estimamos o custo de cada prato.
    **Revise os valores** — se algum ingrediente não foi reconhecido, ajuste manualmente.
    """)
    
    pratos = st.session_state.menu_doctor_pratos
    estimativas = []
    
    for prato in pratos:
        est = estimar_custo_prato(prato)
        estimativas.append(est)
        
        with st.expander(f"{prato.nome} — R$ {prato.preco_venda:.2f} → Custo est. R$ {est.custo_estimado:.2f} → Margem {est.margem_estimada:.0f}%", expanded=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Preço venda", f"R$ {prato.preco_venda:.2f}")
            with col2:
                st.metric("Custo estimado", f"R$ {est.custo_estimado:.2f}")
            with col3:
                cor_margem = "normal" if est.margem_estimada >= 40 else ("inverse" if est.margem_estimada >= 20 else "off")
                st.metric("Margem", f"{est.margem_estimada:.0f}%", f"R$ {est.margem_absoluta:.2f}/un", delta_color=cor_margem)
            
            st.caption(f"Classificação estimada: **{est.classificacao_estimada}** | Confiança: {est.confianca}")
            
            # Detalhamento por ingrediente
            st.markdown("**Detalhamento de custo:**")
            ing_data = []
            for ing, custo in est.custo_por_ingrediente.items():
                if custo is not None:
                    ing_data.append({"Ingrediente": ing, "Custo (R$)": f"{custo:.2f}"})
                else:
                    ing_data.append({"Ingrediente": ing + " ⚠️", "Custo (R$)": "Ajuste manual"})
            
            if ing_data:
                df_ing = pd.DataFrame(ing_data)
                st.dataframe(df_ing, use_container_width=True, hide_index=True)
            
            # Permite ajuste manual do custo total
            novo_custo = st.number_input(
                "Ajustar custo total se necessário (R$)",
                min_value=0.0,
                max_value=prato.preco_venda * 2,
                value=est.custo_estimado,
                step=0.5,
                key=f"md_ajuste_{prato.nome}",
                help="Se nossa estimativa está errada, coloque o valor real aqui"
            )
            if novo_custo != est.custo_estimado:
                est.custo_estimado = novo_custo
                est.margem_absoluta = prato.preco_venda - novo_custo
                est.margem_estimada = (est.margem_absoluta / prato.preco_venda * 100) if prato.preco_venda > 0 else 0
                if est.margem_estimada >= 60:
                    est.classificacao_estimada = "Estrela (margem alta)"
                elif est.margem_estimada >= 40:
                    est.classificacao_estimada = "Cavalo de batalha (margem média)"
                elif est.margem_estimada >= 20:
                    est.classificacao_estimada = "Quebra-cabeça (margem baixa)"
                else:
                    est.classificacao_estimada = "Abacaxi (margem muito baixa/negativa)"
    
    st.session_state.menu_doctor_estimativas = estimativas
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Voltar", use_container_width=True):
            st.session_state.menu_doctor_passo = 1
            st.rerun()
    with col2:
        if st.button("🎯 Gerar Minhas 3 Ações →", type="primary", use_container_width=True):
            st.session_state.menu_doctor_passo = 3
            st.rerun()


def render_passo3_acoes(dados: Dict[str, Any]) -> None:
    st.markdown("#### Passo 3: Suas 3 Ações Concretas Esta Semana")
    st.markdown("""
    Baseado nas margens estimadas (e nos seus dados de vendas, se disponíveis), 
    aqui estão as **3 ações prioritárias** para melhorar a rentabilidade do cardápio.
    """)
    
    pratos = st.session_state.menu_doctor_pratos
    estimativas = st.session_state.menu_doctor_estimativas
    
    acoes = gerar_acoes_menu_doctor(pratos, estimativas, dados)
    st.session_state.menu_doctor_acoes = acoes
    
    if not acoes:
        st.success("🎉 Seu cardápio parece saudável! Todas as margens estão acima de 40%.")
        st.info("Dica: foque em aumentar volume (marketing) e reduzir preparo (operação).")
        return
    
    for i, acao in enumerate(acoes, 1):
        prioridade_cores = {1: "🔴", 2: "🟠", 3: "🟡"}
        emoji = prioridade_cores.get(acao.prioridade, "⚪")
        
        with st.container():
            st.markdown(
                f"""
                <div style="
                    background: var(--card);
                    border-left: 4px solid var(--cor-primaria);
                    border-radius: 8px;
                    padding: 1.25rem;
                    margin: 1rem 0;
                    box-shadow: var(--sombra);
                ">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.5rem;">
                        <div style="font-size:1.1rem; font-weight:700; color:var(--texto);">
                            {emoji} Ação #{i}: {acao.titulo}
                        </div>
                        <span style="background:var(--cor-primaria); color:white; padding:0.2rem 0.6rem; border-radius:20px; font-size:0.7rem; font-weight:700;">
                            {acao.tipo.upper()}
                        </span>
                    </div>
                    <div style="color:var(--texto-suave); margin-bottom:1rem; line-height:1.5;">
                        {acao.descricao}
                    </div>
                    <div style="display:flex; gap:1.5rem; flex-wrap:wrap; font-size:0.85rem; margin-bottom:1rem;">
                        <span>💰 <b>Impacto:</b> {acao.impacto_financeiro}</span>
                        <span>⚡ <b>Esforço:</b> {acao.esforco}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            
            with st.expander(f"📋 Passo a passo da Ação #{i}", expanded=False):
                for j, passo in enumerate(acao.passos, 1):
                    st.markdown(f"**{j}.** {passo}")
                
                # Checklist de conclusão
                st.markdown("---")
                if st.checkbox(f"✅ Ação #{i} concluída", key=f"md_acao_done_{acao.prato}_{acao.tipo}"):
                    st.success("Registrado! Próxima revisão em 7 dias.")
    
    # Resumo financeiro
    st.divider()
    st.markdown("#### 📊 Resumo do Diagnóstico do Cardápio")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        estrelas = sum(1 for e in estimativas if e.margem_estimada >= 60)
        st.metric("⭐ Estrelas (margem ≥ 60%)", estrelas)
    with col2:
        cavalos = sum(1 for e in estimativas if 40 <= e.margem_estimada < 60)
        st.metric("🐎 Cavalos (40-60%)", cavalos)
    with col3:
        quebras = sum(1 for e in estimativas if 20 <= e.margem_estimada < 40)
        st.metric("🧩 Quebra-cabeças (20-40%)", quebras)
    with col4:
        abacaxis = sum(1 for e in estimativas if e.margem_estimada < 20)
        st.metric("🍍 Abacaxis (< 20%)", abacaxis)
    
    st.caption("💡 Lembre-se: margem estimada ≠ lucro. Não inclui aluguel, folha, luz, gás. Use como guia relativo.")
    
    # Botão reiniciar
    st.divider()
    if st.button("🔄 Refazer Diagnóstico", use_container_width=True):
        for key in ["menu_doctor_passo", "menu_doctor_pratos", "menu_doctor_estimativas", "menu_doctor_acoes"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()


def render_menu_doctor_sidebar() -> None:
    """Renderiza link rápido no sidebar para o Menu Doctor."""
    with st.sidebar.expander("🩺 Menu Doctor", expanded=False):
        st.caption("Otimize seu cardápio em 3 passos sem saber custo exato dos ingredientes.")
        if st.button("Abrir Menu Doctor", use_container_width=True, key="sidebar_menu_doctor"):
            st.session_state.modulo = "🍽️ Engenharia de cardápio"
            st.session_state.menu_doctor_abrir = True
            st.rerun()