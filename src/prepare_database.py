from pathlib import Path
import sys

import numpy as np
import pandas as pd

# Caminhos
RAIZ_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_RAW = RAIZ_PROJETO / "data" / "raw" / "online_retail.csv"
PASTA_PROCESSED = RAIZ_PROJETO / "data" / "processed"
CAMINHO_CLEAN = PASTA_PROCESSED / "database_clean.parquet"
CAMINHO_RFM = PASTA_PROCESSED / "database_rfm.parquet"

# URL
URL_KAGGLE = "https://www.kaggle.com/datasets/ulrikthygepedersen/online-retail-dataset"

# Referência de renomeação
MAPA_COLUNAS = {
    "InvoiceNo": "invoice_no",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "UnitPrice": "unit_price",
    "CustomerID": "customer_id",
    "Country": "country",
}

# Referência de códigos errados
CODIGOS_OPERACIONAIS = [
    "POST", "D", "DOT", "M", "m", "S",
    "AMAZONFEE", "PADS", "B", "CRUK", "BANK CHARGES", "C2",
]


def limpar_dados(df_bruto: pd.DataFrame) -> pd.DataFrame:
    df_clean = df_bruto.copy().rename(columns=MAPA_COLUNAS)

    # Tipagem inicial e remoção de duplicatas exatas
    df_clean["invoice_date"] = pd.to_datetime(
        df_clean["invoice_date"], format="%Y-%m-%d %H:%M:%S"
    )
    df_clean = df_clean.drop_duplicates()

    # Tratamento de nulos
    df_clean["description"] = df_clean["description"].fillna("Não Informado")
    df_clean = df_clean.dropna(subset=["customer_id"]).copy()
    df_clean["customer_id"] = df_clean["customer_id"].astype(int).astype(str)

    # Garantia de tipagem de texto (str)
    for col in ("invoice_no", "stock_code", "description", "country"):
        df_clean[col] = df_clean[col].astype(str)

    # Remoção de cancelamentos, códigos operacionais e valores inválidos
    df_clean = df_clean[
        (~df_clean["invoice_no"].str.startswith(("C", "c")))
        & (~df_clean["stock_code"].isin(CODIGOS_OPERACIONAIS))
        & (df_clean["quantity"] > 0)
        & (df_clean["unit_price"] > 0)
        & (~df_clean["country"].isin(["Unspecified", "European Community"]))
    ].copy()

    # Padronização de texto
    df_clean["country"] = (
        df_clean["country"]
        .replace({
            "EIRE": "Ireland",
            "RSA": "South Africa",
            "USA": "United States",
        })
        .str.strip()
        .str.title()
    )
    df_clean["description"] = df_clean["description"].str.strip()

    # Coluna de faturamento por linha
    df_clean["total_price"] = (df_clean["unit_price"] * df_clean["quantity"]).round(2)

    return df_clean


def calcular_rfm(df_clean: pd.DataFrame) -> pd.DataFrame:
    data_referencia = df_clean["invoice_date"].max() + pd.Timedelta(days=1)

    df_rfm = (
        df_clean.groupby("customer_id", as_index=False)
        .agg(
            recency=("invoice_date", lambda x: (data_referencia - x.max()).days),
            frequency=("invoice_no", "nunique"),
            monetary=("total_price", "sum"),
        )
    )
    df_rfm["monetary"] = df_rfm["monetary"].round(2)

    # Pontuação em quintis (1 a 5)
    df_rfm["r_score"] = pd.qcut(
        df_rfm["recency"], q=5, labels=range(5, 0, -1)
    ).astype(int)
    df_rfm["f_score"] = pd.qcut(
        df_rfm["frequency"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]
    ).astype(int)
    df_rfm["m_score"] = pd.qcut(
        df_rfm["monetary"], q=5, labels=range(1, 6)
    ).astype(int)

    df_rfm["rfm_points"] = (
        df_rfm[["r_score", "f_score", "m_score"]].astype(str).agg("-".join, axis=1)
    )

    # Classificação por regras de negócio
    condicoes = [
        (df_rfm["r_score"] >= 4) & (df_rfm["f_score"] >= 4) & (df_rfm["m_score"] >= 4),
        (df_rfm["r_score"] >= 3) & (df_rfm["f_score"] >= 4),
        (df_rfm["r_score"] >= 4) & (df_rfm["f_score"].between(2, 3)),
        (df_rfm["r_score"] >= 4) & (df_rfm["f_score"] == 1),
        (df_rfm["r_score"] == 3),
        (df_rfm["r_score"] <= 2) & ((df_rfm["f_score"] >= 3) | (df_rfm["m_score"] >= 4)),
    ]
    segmentos = [
        "Campeões",
        "Clientes fiéis",
        "Potenciais fiéis",
        "Novos clientes",
        "Em atenção",
        "Em risco",
    ]
    df_rfm["segment"] = np.select(condicoes, segmentos, default="Hibernando")

    return df_rfm


def main() -> None:
    if not CAMINHO_RAW.exists():
        print(
            f"[Erro] Base bruta não encontrada em: {CAMINHO_RAW}\n"
            f"Baixe o dataset no Kaggle ({URL_KAGGLE}) e salve o arquivo "
            f"como 'online_retail.csv' dentro da pasta 'data/raw/'."
        )
        sys.exit(1)

    print(f"Lendo base bruta: {CAMINHO_RAW}")
    df_bruto = pd.read_csv(CAMINHO_RAW)

    print("Aplicando limpeza de dados...")
    df_clean = limpar_dados(df_bruto)

    print("Calculando métricas e segmentos RFM...")
    df_rfm = calcular_rfm(df_clean)

    PASTA_PROCESSED.mkdir(parents=True, exist_ok=True)
    df_clean.to_parquet(CAMINHO_CLEAN, index=False)
    df_rfm.to_parquet(CAMINHO_RFM, index=False)

    print(f"Concluído! {CAMINHO_CLEAN.name} ({df_clean.shape[0]} linhas)")
    print(f"Concluído! {CAMINHO_RFM.name} ({df_rfm.shape[0]} clientes)")
    print("Para abrir o dashboard, execute: streamlit run app.py")


if __name__ == "__main__":
    main()