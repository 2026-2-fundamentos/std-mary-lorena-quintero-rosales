import json
import os

import numpy as np
import pandas as pd

MIN_K = 5


def _agregar_grupos(df):
    df["age_group"] = np.select(
        [df["age"] < 30, df["age"] < 40, df["age"] < 50],
        ["18-29", "30-39", "40-49"],
        default="50-64",
    )
    df["bmi_group"] = np.select(
        [df["bmi"] < 18.5, df["bmi"] < 25, df["bmi"] < 30],
        ["bajo peso", "normal", "sobrepeso"],
        default="obesidad",
    )
    df["children_group"] = np.select(
        [df["children"] == 0, df["children"] <= 2],
        ["0", "1-2"],
        default="3+",
    )
    return df


def _evaluar(df, qi):
    tam = df.groupby(qi)["charges"].transform("size")
    publicado = df[tam >= MIN_K]

    # diversidad del atributo sensible, solo entre clases publicadas
    g = publicado.groupby(qi)["fuma"]
    sin_div = (g.nunique() == 1)
    tam_pub = g.size()

    resumen = {
        "quasi_identifiers": list(qi),
        "equivalence_classes": int(df.groupby(qi).ngroups),
        "k_before_suppression": int(tam.min()),
        "suppressed_records": int((tam < MIN_K).sum()),
        "published_records": int(len(publicado)),
        "published_classes": int(len(tam_pub)),
        "classes_without_smoker_diversity": int(sin_div.sum()),
        "records_without_smoker_diversity": int(tam_pub[sin_div].sum()),
    }
    return resumen, publicado


def pregunta_01():
    """
    (aquí va el docstring original del enunciado)
    """
    df = pd.read_csv("data/insurance.csv.gz")
    df["fuma"] = df["smoker"].astype(str).str.strip().str.lower().eq("yes")
    df = _agregar_grupos(df)

    # ---------- riesgo original (sin generalizar) ----------
    qi_orig = ["age", "sex", "bmi", "children", "region"]
    tam_orig = df.groupby(qi_orig)["charges"].transform("size")

    # ---------- esquemas ----------
    esquemas = {
        "with_children": ["age_group", "sex", "bmi_group", "children_group", "region"],
        "without_children": ["age_group", "sex", "bmi_group", "region"],
    }
    schemes, publicados = {}, {}
    for nombre, qi in esquemas.items():
        schemes[nombre], publicados[nombre] = _evaluar(df, qi)

    # el que suprime menos registros (en empate, el primero: with_children)
    seleccionado = min(schemes, key=lambda n: schemes[n]["suppressed_records"])
    pub = publicados[seleccionado]

    report = {
        "original_k": int(tam_orig.min()),
        "original_unique_records": int((tam_orig == 1).sum()),
        "schemes": schemes,
        "selected_scheme": seleccionado,
        "mean_charges_original": float(df["charges"].mean()),
        "mean_charges_published": float(pub["charges"].mean()),
        "smoker_rate_original": float(df["fuma"].mean()),
        "smoker_rate_published": float(pub["fuma"].mean()),
    }

    os.makedirs("submission", exist_ok=True)
    with open("submission/privacy_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    columnas = esquemas[seleccionado] + ["smoker", "charges"]
    pub[columnas].to_csv("submission/insurance_published.csv", index=False)

    return report