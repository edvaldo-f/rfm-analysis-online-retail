from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

# Criação da página
st.set_page_config(page_title="Análise RFM - Online Retail", layout="wide")

# Definições
ORDEM_SEGMENTOS = [
    "Campeões",
    "Clientes fiéis",
    "Potenciais fiéis",
    "Novos clientes",
    "Em atenção",
    "Em risco",
    "Hibernando",
]

CORES_SEGMENTOS = {
    "Campeões": "#2563EB",
    "Clientes fiéis": "#0D9488",
    "Potenciais fiéis": "#10B981",
    "Novos clientes": "#38BDF8",
    "Em atenção": "#F59E0B",
    "Em risco": "#DC2626",
    "Hibernando": "#64748B",
}

# Formatação
def formatar_int(valor: float | int) -> str:
    return f"{int(valor):,}".replace(",", ".")


def formatar_gbp(valor: float) -> str:
    return f"£ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_pct(valor: float) -> str:
    return f"{valor:.2f}%".replace(".", ",")

# Carregamento de dados
@st.cache_data
def carregar_dados():
    raiz = Path(__file__).parent
    df_clean = pd.read_parquet(raiz / "data" / "processed" / "database_clean.parquet")
    df_rfm = pd.read_parquet(raiz / "data" / "processed" / "database_rfm.parquet")

    data_inicio = df_clean["invoice_date"].min().strftime("%d/%m/%Y")
    data_fim = df_clean["invoice_date"].max().strftime("%d/%m/%Y")

    paises = df_clean[["customer_id", "country"]].drop_duplicates("customer_id")
    df_rfm = df_rfm.merge(paises, on="customer_id", how="left")

    df_comportamento = (
        df_clean.groupby(["customer_id", "invoice_no"], as_index=False)
        .agg(
            valor_pedido=("total_price", "sum"),
            itens_pedido=("quantity", "sum"),
            skus_unicos_pedido=("stock_code", "nunique"),
        )
        .groupby("customer_id", as_index=False)
        .agg(
            ticket_medio=("valor_pedido", "mean"),
            itens_medios_pedido=("itens_pedido", "mean"),
            diversidade_media_pedido=("skus_unicos_pedido", "mean"),
        )
        .merge(df_rfm[["customer_id", "segment"]], on="customer_id", how="inner")
    )

    return df_rfm, df_comportamento, data_inicio, data_fim


df_rfm, df_comportamento, data_inicio, data_fim = carregar_dados()

# Cabeçalho principal
st.title("Análise RFM — Online Retail")
st.caption(
    f"Segmentação de clientes e diagnóstico comercial | "
    f"Período analisado: {data_inicio} a {data_fim} | Moeda: Libra Esterlina (£)"
)

# Barra lateral e filtros
st.sidebar.header("Filtros (Visão Geral RFM)")
opcoes_segmentos = [s for s in ORDEM_SEGMENTOS if s in df_rfm["segment"].unique()]
segmentos_selecionados = st.sidebar.multiselect(
    "Segmento RFM",
    options=opcoes_segmentos,
    default=opcoes_segmentos,
)
paises_selecionados = st.sidebar.multiselect(
    "País",
    options=sorted(df_rfm["country"].unique()),
    default=sorted(df_rfm["country"].unique()),
)
st.sidebar.caption(
    "Os filtros acima atualizam os KPIs e a aba **Visão Geral RFM**. "
    "A aba **Perguntas de Negócio** exibe a base completa consolidada."
)

df_rfm_filtrado = df_rfm[
    (df_rfm["segment"].isin(segmentos_selecionados))
    & (df_rfm["country"].isin(paises_selecionados))
]

# Abas principais
aba_rfm, aba_perguntas = st.tabs(["Visão Geral RFM", "Perguntas de Negócio"])

def formatar_gbp_compacto(valor: float) -> str:
    if abs(valor) >= 1_000_000:
        return f"£ {valor / 1_000_000:.2f} mi".replace(".", ",")
    if abs(valor) >= 1_000:
        return f"£ {valor / 1_000:.1f} mil".replace(".", ",")
    return formatar_gbp(valor)

with aba_rfm:
    # Conferência de dados
    if df_rfm_filtrado.empty:
        st.warning("Nenhum cliente encontrado para os filtros selecionados. Ajuste a barra lateral.")
    else:
        total_clientes = df_rfm_filtrado["customer_id"].nunique()
        receita_filtrada = df_rfm_filtrado["monetary"].sum()
        total_pedidos = df_rfm_filtrado["frequency"].sum()
        ticket_medio_pedido = receita_filtrada / total_pedidos
        recencia_media = df_rfm_filtrado["recency"].mean()

        # KPI's
        kpi_clientes, kpi_receita, kpi_ticket, kpi_recencia = st.columns(
            [0.95, 1.25, 1.2, 1.0], gap="small"
        )
        kpi_clientes.metric("Clientes Selecionados", formatar_int(total_clientes))
        kpi_receita.metric(
            "Receita Total",
            formatar_gbp_compacto(receita_filtrada),
            help=f"Valor exato: {formatar_gbp(receita_filtrada)}",
        )
        kpi_ticket.metric("Ticket Médio / Pedido", formatar_gbp(ticket_medio_pedido))
        kpi_recencia.metric(
            "Recência Média",
            f"{recencia_media:.1f} dias".replace(".", ","),
    )
    st.header("Panorama da Segmentação RFM")

    resumo_seg = (
        df_rfm_filtrado.groupby("segment", as_index=False)
        .agg(
            clientes=("customer_id", "nunique"),
            receita_total=("monetary", "sum"),
            gasto_medio_cliente=("monetary", "mean"),
            recencia_media=("recency", "mean"),
        )
        .assign(
            pct_clientes=lambda d: d["clientes"] / d["clientes"].sum() * 100,
            pct_receita=lambda d: d["receita_total"] / d["receita_total"].sum() * 100,
        )
    )

    col_pareto, col_scatter = st.columns(2)

    with col_pareto:
        df_pareto = resumo_seg.melt(
            id_vars="segment",
            value_vars=["pct_clientes", "pct_receita"],
            var_name="metrica",
            value_name="percentual",
        )
        df_pareto["metrica"] = df_pareto["metrica"].map(
            {"pct_clientes": "% de Clientes", "pct_receita": "% de Receita"}
        )

        fig_pareto = px.bar(
            df_pareto,
            x="segment",
            y="percentual",
            color="metrica",
            barmode="group",
            text_auto=".1f",
            category_orders={"segment": ORDEM_SEGMENTOS},
            color_discrete_map={
                "% de Clientes": "#94A3B8",
                "% de Receita": "#2563EB",
            },
            labels={
                "segment": "Segmento",
                "percentual": "Participação (%)",
                "metrica": "",
            },
            title="Participação de Clientes vs. Receita por Segmento",
        )
        fig_pareto.update_traces(textposition="outside", cliponaxis=False)
        fig_pareto.update_layout(
            xaxis_title="",
            yaxis_title="Participação (%)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            height=420,
        )
        st.plotly_chart(fig_pareto, use_container_width=True)

    with col_scatter:
        usar_log = st.toggle("Escala logarítmica na receita", value=True)
        fig_scatter = px.scatter(
            df_rfm_filtrado,
            x="recency",
            y="monetary",
            color="segment",
            log_y=usar_log,
            hover_data={
                "customer_id": True,
                "rfm_points": True,
                "frequency": True,
                "country": True,
                "recency": True,
                "monetary": ":,.2f",
            },
            color_discrete_map=CORES_SEGMENTOS,
            category_orders={"segment": ORDEM_SEGMENTOS},
            labels={
                "recency": "Recência (dias)",
                "monetary": "Receita Total (£)",
                "frequency": "Pedidos",
                "country": "País",
                "rfm_points": "Score RFM",
                "segment": "Segmento",
            },
            title="Dispersão: Recência vs. Receita por Cliente",
        )
        fig_scatter.update_traces(marker=dict(size=7, opacity=0.72))
        fig_scatter.update_layout(height=380)
        st.plotly_chart(fig_scatter, use_container_width=True)

    st.subheader("Resumo por Segmento")
    tabela_resumo = resumo_seg.sort_values(by="receita_total", ascending=False).copy()
    tabela_exibicao = pd.DataFrame(
        {
            "Segmento": tabela_resumo["segment"],
            "Clientes": tabela_resumo["clientes"].apply(formatar_int),
            "% Clientes": tabela_resumo["pct_clientes"].apply(formatar_pct),
            "Receita Total": tabela_resumo["receita_total"].apply(formatar_gbp),
            "% Receita": tabela_resumo["pct_receita"].apply(formatar_pct),
            "Gasto Médio / Cliente": tabela_resumo["gasto_medio_cliente"].apply(formatar_gbp),
            "Recência Média (dias)": tabela_resumo["recencia_media"].apply(
                lambda v: f"{v:.1f}".replace(".", ",")
            ),
        }
    )
    st.dataframe(tabela_exibicao, use_container_width=True, hide_index=True)

with aba_perguntas:
    st.header("Perguntas de Negócio")
    st.info(
        "As análises e conclusões abaixo consideram a **base completa consolidada** "
        "(sem os filtros da barra lateral) para manter a precisão das respostas."
    )

    # Pergunta 1
    resumo_p1 = (
        df_rfm.groupby("segment", as_index=False)["monetary"]
        .sum()
        .assign(pct_receita=lambda d: d["monetary"] / d["monetary"].sum() * 100)
        .sort_values(by="monetary", ascending=True)
    )
    receita_total_base = resumo_p1["monetary"].sum()
    rec_campeoes = resumo_p1.loc[resumo_p1["segment"] == "Campeões", "monetary"].sum()
    rec_risco = resumo_p1.loc[resumo_p1["segment"] == "Em risco", "monetary"].sum()
    rec_atencao = resumo_p1.loc[resumo_p1["segment"] == "Em atenção", "monetary"].sum()
    rec_risco_atencao = rec_risco + rec_atencao
    rec_demais = receita_total_base - rec_campeoes - rec_risco_atencao

    df_macro_p1 = pd.DataFrame(
        {
            "grupo": ["Campeões", "Em risco", "Em atenção", "Demais segmentos"],
            "monetary": [rec_campeoes, rec_risco, rec_atencao, rec_demais],
        }
    )

    fig_p1_rosca = px.pie(
        df_macro_p1,
        names="grupo",
        values="monetary",
        hole=0.48,
        color="grupo",
        color_discrete_map={
            "Campeões": CORES_SEGMENTOS["Campeões"],
            "Em risco": CORES_SEGMENTOS["Em risco"],
            "Em atenção": CORES_SEGMENTOS["Em atenção"],
            "Demais segmentos": "#CBD5E1",
        },
        title="Concentração de Receita: Campeões vs. Risco e Atenção",
    )
    fig_p1_rosca.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="%{label}<br>£ %{value:,.2f} (%{percent})<extra></extra>",
    )
    fig_p1_rosca.update_layout(showlegend=False, height=380)

    resumo_p1["rotulo"] = resumo_p1["monetary"].apply(formatar_gbp)
    fig_p1_bar = px.bar(
        resumo_p1,
        x="monetary",
        y="segment",
        orientation="h",
        color="segment",
        text="rotulo",
        color_discrete_map=CORES_SEGMENTOS,
        labels={"monetary": "Receita Total (£)", "segment": ""},
        title="Receita Total por Segmento (£)",
    )
    fig_p1_bar.update_traces(textposition="outside", cliponaxis=False)
    fig_p1_bar.update_layout(
        showlegend=False,
        xaxis_range=[0, resumo_p1["monetary"].max() * 1.28],
        height=380,
    )

    pergunta_1 = (
        "1. Quanto da receita total está concentrada nos Campeões e quanto "
        "dinheiro está parado nos perfis Em risco e Em atenção?"
    )
    resposta_1 = (
        f"Cerca de **{formatar_pct(rec_campeoes / receita_total_base * 100)}** "
        f"({formatar_gbp(rec_campeoes)}) da receita total está concentrada apenas nos *Campeões*, "
        f"enquanto *Em risco* e *Em atenção* somam **{formatar_pct(rec_risco_atencao / receita_total_base * 100)}** "
        f"({formatar_gbp(rec_risco_atencao)}).\n\n"
        "Esse cenário alerta para a dependência de uma parcela restrita da base e para o volume "
        "relevante de receita em risco de abandono.\n\n"
        "**Recomendação:** direcionar campanhas de reativação (*win-back*) com prazo limitado aos clientes "
        "*Em risco* (cuja queda principal é de recência) e aplicar ações de *cross-sell* e fidelização "
        "para elevar o valor de *Clientes fiéis* e *Potenciais fiéis*."
    )

    with st.expander(pergunta_1, expanded=True):
        col_p1_a, col_p1_b = st.columns(2)
        with col_p1_a:
            st.plotly_chart(fig_p1_rosca, use_container_width=True)
        with col_p1_b:
            st.plotly_chart(fig_p1_bar, use_container_width=True)
        st.markdown(resposta_1)

    # Pergunta 2
    df_vip = df_rfm[df_rfm["segment"].isin(["Campeões", "Clientes fiéis"])].copy()
    df_vip["regiao"] = df_vip["country"].apply(
        lambda c: "Reino Unido" if c == "United Kingdom" else "Internacional"
    )

    vip_regiao = (
        df_vip.groupby("regiao", as_index=False)
        .agg(clientes=("customer_id", "nunique"), receita_total=("monetary", "sum"))
        .assign(
            pct_clientes=lambda d: d["clientes"] / d["clientes"].sum() * 100,
            pct_receita=lambda d: d["receita_total"] / d["receita_total"].sum() * 100,
        )
    )
    vip_regiao_melt = vip_regiao.melt(
        id_vars="regiao",
        value_vars=["pct_clientes", "pct_receita"],
        var_name="metrica",
        value_name="percentual",
    )
    vip_regiao_melt["metrica"] = vip_regiao_melt["metrica"].map(
        {"pct_clientes": "% de Clientes", "pct_receita": "% de Receita"}
    )

    fig_p2_regiao = px.bar(
        vip_regiao_melt,
        x="regiao",
        y="percentual",
        color="metrica",
        barmode="group",
        text_auto=".2f",
        color_discrete_map={"% de Clientes": "#94A3B8", "% de Receita": "#2563EB"},
        labels={"regiao": "", "percentual": "Participação (%)", "metrica": ""},
        title="Clientes VIP: Reino Unido vs. Internacional",
    )
    fig_p2_regiao.update_traces(textposition="outside", cliponaxis=False)
    fig_p2_regiao.update_layout(
        yaxis_range=[0, 108],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=400,
    )

    vip_pais = (
        df_vip.groupby("country", as_index=False)
        .agg(clientes=("customer_id", "nunique"), receita_total=("monetary", "sum"))
        .assign(
            pct_clientes=lambda d: d["clientes"] / d["clientes"].sum() * 100,
            pct_receita=lambda d: d["receita_total"] / d["receita_total"].sum() * 100,
        )
    )
    top_intl = (
        vip_pais[vip_pais["country"] != "United Kingdom"]
        .sort_values(by="receita_total", ascending=False)
        .head(10)
        .sort_values(by="receita_total", ascending=True)
        .copy()
    )
    top_intl["rotulo"] = top_intl.apply(
        lambda r: f"{formatar_gbp(r['receita_total'])} ({int(r['clientes'])} cli.)",
        axis=1,
    )

    fig_p2_intl = px.bar(
        top_intl,
        x="receita_total",
        y="country",
        orientation="h",
        text="rotulo",
        hover_data={"clientes": True, "pct_clientes": ":.2f", "pct_receita": ":.2f"},
        color_discrete_sequence=["#0D9488"],
        labels={
            "receita_total": "Receita Total (£)",
            "country": "",
            "clientes": "Clientes",
            "pct_clientes": "% Clientes VIP",
            "pct_receita": "% Receita VIP",
        },
        title="Top 10 Mercados Internacionais por Receita VIP (£)",
    )
    fig_p2_intl.update_traces(textposition="outside", cliponaxis=False)
    fig_p2_intl.update_layout(
        xaxis_range=[0, top_intl["receita_total"].max() * 1.42],
        height=400,
    )

    uk = vip_pais.loc[vip_pais["country"] == "United Kingdom"].iloc[0]
    fr = vip_pais.loc[vip_pais["country"] == "France"].iloc[0]
    de = vip_pais.loc[vip_pais["country"] == "Germany"].iloc[0]
    nl = vip_pais.loc[vip_pais["country"] == "Netherlands"].iloc[0]
    ie = vip_pais.loc[vip_pais["country"] == "Ireland"].iloc[0]
    au = vip_pais.loc[vip_pais["country"] == "Australia"].iloc[0]
    intl_pct_cli = 100 - uk["pct_clientes"]
    intl_pct_rec = 100 - uk["pct_receita"]

    pergunta_2 = (
        "2. Como os segmentos de maior valor (Campeões e Clientes fiéis) se "
        "distribuem entre o Reino Unido e os mercados internacionais?"
    )
    resposta_2 = (
        f"O Reino Unido concentra **{formatar_pct(uk['pct_clientes'])}** dos clientes VIP "
        f"({formatar_int(uk['clientes'])} clientes) e **{formatar_pct(uk['pct_receita'])}** da receita gerada por eles. "
        f"Os mercados internacionais representam apenas **{formatar_pct(intl_pct_cli)}** dos clientes VIP, "
        f"mas respondem por **{formatar_pct(intl_pct_rec)}** da receita — indicando pedidos médios bem maiores fora do país.\n\n"
        f"Entre os mercados externos, **França** ({formatar_int(fr['clientes'])} clientes; {formatar_pct(fr['pct_receita'])} da receita) "
        f"e **Alemanha** ({formatar_int(de['clientes'])} clientes; {formatar_pct(de['pct_receita'])} da receita) lideram em quantidade de clientes. "
        "Por outro lado, três países chamam atenção pela receita concentrada em pouquíssimos compradores:\n\n"
        f"- **Holanda:** {formatar_int(nl['clientes'])} clientes — {formatar_pct(nl['pct_receita'])} da receita VIP ({formatar_gbp(nl['receita_total'])})\n"
        f"- **Irlanda:** {formatar_int(ie['clientes'])} clientes — {formatar_pct(ie['pct_receita'])} da receita VIP ({formatar_gbp(ie['receita_total'])})\n"
        f"- **Austrália:** {formatar_int(au['clientes'])} clientes — {formatar_pct(au['pct_receita'])} da receita VIP ({formatar_gbp(au['receita_total'])})\n\n"
        "**Recomendação:** estruturar ações comerciais B2B/atacado nos mercados internacionais de alto ticket "
        "e proteger a retenção dessas contas estratégicas."
    )

    with st.expander(pergunta_2, expanded=True):
        col_p2_a, col_p2_b = st.columns(2)
        with col_p2_a:
            st.plotly_chart(fig_p2_regiao, use_container_width=True)
        with col_p2_b:
            st.plotly_chart(fig_p2_intl, use_container_width=True)
        st.markdown(resposta_2)

    # Pergunta 3
    segmentos_funil = ["Novos clientes", "Em atenção", "Em risco"]
    df_prop = (
        df_rfm[df_rfm["segment"].isin(segmentos_funil)]
        .groupby("segment", as_index=False)
        .agg(clientes=("customer_id", "nunique"))
        .assign(pct=lambda d: d["clientes"] / d["clientes"].sum() * 100)
    )
    df_prop["rotulo"] = df_prop.apply(
        lambda r: f"{formatar_int(r['clientes'])} ({formatar_pct(r['pct'])})", axis=1
    )

    fig_p3_prop = px.bar(
        df_prop,
        x="segment",
        y="clientes",
        color="segment",
        text="rotulo",
        color_discrete_map=CORES_SEGMENTOS,
        category_orders={"segment": segmentos_funil},
        labels={"segment": "", "clientes": "Quantidade de Clientes"},
        title="Parte 1 — Proporção: Novos Clientes vs. Em Atenção e Em Risco",
    )
    fig_p3_prop.update_traces(textposition="outside", cliponaxis=False)
    fig_p3_prop.update_layout(
        showlegend=False,
        yaxis_range=[0, df_prop["clientes"].max() * 1.2],
        height=340,
    )

    segmentos_comp = [
        "Novos clientes",
        "Potenciais fiéis",
        "Em atenção",
        "Em risco",
        "Hibernando",
    ]
    df_p3_comp = (
        df_comportamento[df_comportamento["segment"].isin(segmentos_comp)]
        .groupby("segment", as_index=False)[
            ["ticket_medio", "itens_medios_pedido", "diversidade_media_pedido"]
        ]
        .mean()
        .round(2)
    )

    def criar_barra_metrica(df_dados, coluna_y, titulo, formato_texto):
        fig = px.bar(
            df_dados,
            x="segment",
            y=coluna_y,
            color="segment",
            text_auto=formato_texto,
            color_discrete_map=CORES_SEGMENTOS,
            category_orders={"segment": segmentos_comp},
            labels={"segment": "", coluna_y: titulo},
            title=titulo,
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(
            showlegend=False,
            xaxis_tickangle=-25,
            yaxis_range=[0, df_dados[coluna_y].max() * 1.22],
            height=340,
        )
        return fig

    fig_p3_ticket = criar_barra_metrica(
        df_p3_comp, "ticket_medio", "Ticket Médio por Pedido (£)", ".0f"
    )
    fig_p3_itens = criar_barra_metrica(
        df_p3_comp, "itens_medios_pedido", "Itens Médios por Pedido", ".0f"
    )
    fig_p3_div = criar_barra_metrica(
        df_p3_comp, "diversidade_media_pedido", "Diversidade Média (SKUs/pedido)", ".1f"
    )

    n_novos = int(df_prop.loc[df_prop["segment"] == "Novos clientes", "clientes"].iloc[0])
    n_atencao = int(df_prop.loc[df_prop["segment"] == "Em atenção", "clientes"].iloc[0])
    n_risco = int(df_prop.loc[df_prop["segment"] == "Em risco", "clientes"].iloc[0])
    p_novos = float(df_prop.loc[df_prop["segment"] == "Novos clientes", "pct"].iloc[0])
    p_atencao = float(df_prop.loc[df_prop["segment"] == "Em atenção", "pct"].iloc[0])
    p_risco = float(df_prop.loc[df_prop["segment"] == "Em risco", "pct"].iloc[0])
    razao_evasao = f"{(n_atencao + n_risco) / n_novos:.1f}".replace(".", ",")

    t_novos = float(df_p3_comp.loc[df_p3_comp["segment"] == "Novos clientes", "ticket_medio"].iloc[0])
    t_pot = float(df_p3_comp.loc[df_p3_comp["segment"] == "Potenciais fiéis", "ticket_medio"].iloc[0])
    d_novos = float(df_p3_comp.loc[df_p3_comp["segment"] == "Novos clientes", "diversidade_media_pedido"].iloc[0])
    d_pot = float(df_p3_comp.loc[df_p3_comp["segment"] == "Potenciais fiéis", "diversidade_media_pedido"].iloc[0])
    d_risco = float(df_p3_comp.loc[df_p3_comp["segment"] == "Em risco", "diversidade_media_pedido"].iloc[0])

    pergunta_3 = (
        "3. Qual é a proporção de Novos clientes em relação aos segmentos Em atenção e Em risco, "
        "e quais diferenças comportamentais diferenciam Potenciais fiéis dos grupos de abandono?"
    )
    resposta_3 = (
        f"Entre esses três segmentos, *Novos clientes* somam apenas **{formatar_int(n_novos)} ({formatar_pct(p_novos)})**, "
        f"contra **{formatar_int(n_atencao)} ({formatar_pct(p_atencao)})** *Em atenção* e "
        f"**{formatar_int(n_risco)} ({formatar_pct(p_risco)})** *Em risco* — aproximadamente "
        f"**{razao_evasao} clientes esfriando ou em risco para cada novo comprador**.\n\n"
        f"Na análise por pedido, *Em risco* ainda mantém alto ticket médio e volume de itens por compra, "
        f"mas apresenta menor diversidade média de produtos por pedido ({str(d_risco).replace('.', ',')} SKUs). "
        f"Já os *Novos clientes* compram em menor valor ({formatar_gbp(t_novos)}), porém com boa variedade de itens "
        f"({str(d_novos).replace('.', ',')} SKUs/pedido) — próxima à dos *Potenciais fiéis* "
        f"({str(d_pot).replace('.', ',')} SKUs/pedido), que saltam para {formatar_gbp(t_pot)} de ticket médio.\n\n"
        "**Recomendação:** combinar aquisição de novos compradores com réguas de retenção após a primeira compra "
        "(incentivando retorno rápido e aumento gradual do ticket médio via kits e ofertas de variedade) "
        "para acelerar a migração de *Novos clientes* para *Potenciais fiéis*."
    )

    with st.expander(pergunta_3, expanded=True):
        st.plotly_chart(fig_p3_prop, use_container_width=True)
        st.markdown("**Parte 2 — Comparativo Comportamental Médio por Pedido**")
        col_m1, col_m2, col_m3 = st.columns(3)
        with col_m1:
            st.plotly_chart(fig_p3_ticket, use_container_width=True)
        with col_m2:
            st.plotly_chart(fig_p3_itens, use_container_width=True)
        with col_m3:
            st.plotly_chart(fig_p3_div, use_container_width=True)
        st.markdown(resposta_3)