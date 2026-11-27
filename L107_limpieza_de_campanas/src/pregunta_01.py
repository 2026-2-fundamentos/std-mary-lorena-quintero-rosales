import glob
import os

import pandas as pd

MESES = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}

# Por si los archivos traen los nombres originales del dataset de bank marketing
RENOMBRAR = {
    "default": "credit_default",
    "housing": "mortgage",
    "duration": "contact_duration",
    "campaign": "number_contacts",
    "previous": "previous_campaign_contacts",
    "poutcome": "previous_outcome",
    "y": "campaign_outcome",
    "cons.price.idx": "cons_price_idx",
    "euribor3m": "euribor_three_months",
}


def clean_campaign_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    (aquí va el docstring original del enunciado)
    """
    archivos = sorted(glob.glob("data/bank-marketing-campaing-*.csv.gz"))
    df = pd.concat(
        [pd.read_csv(a, compression="gzip") for a in archivos],
        ignore_index=True,
    )

    df.columns = [c.strip().lower() for c in df.columns]
    if "number_contacts" not in df.columns:
        df = df.rename(columns=RENOMBRAR)
    if "client_id" not in df.columns:
        df.insert(0, "client_id", range(len(df)))

    # ---------- client ----------
    client = df[
        ["client_id", "age", "job", "marital", "education",
         "credit_default", "mortgage"]
    ].copy()
    client["job"] = (
        client["job"].str.replace(".", "", regex=False)
        .str.replace("-", "_", regex=False)
    )
    client["education"] = client["education"].str.replace(".", "_", regex=False)
    client["education"] = client["education"].mask(client["education"] == "unknown")
    client["credit_default"] = (client["credit_default"] == "yes").astype(int)
    client["mortgage"] = (client["mortgage"] == "yes").astype(int)

    # ---------- campaign ----------
    campaign = df[
        ["client_id", "number_contacts", "contact_duration",
         "previous_campaign_contacts", "previous_outcome",
         "campaign_outcome"]
    ].copy()
    campaign["previous_outcome"] = (df["previous_outcome"] == "success").astype(int)
    campaign["campaign_outcome"] = (df["campaign_outcome"] == "yes").astype(int)

    mes = df["month"].astype(str).str.strip().str.lower().str[:3].map(MESES)
    fecha = pd.to_datetime(
        pd.DataFrame({"year": 2022, "month": mes, "day": df["day"]})
    )
    campaign["last_contact_date"] = fecha.dt.strftime("%Y-%m-%d")

    # ---------- economics ----------
    economics = df[["client_id", "cons_price_idx", "euribor_three_months"]].copy()

    os.makedirs("submission", exist_ok=True)
    client.to_csv("submission/client.csv", index=False)
    campaign.to_csv("submission/campaign.csv", index=False)
    economics.to_csv("submission/economics.csv", index=False)

    return client, campaign, economics