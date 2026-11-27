import csv
import gzip
import json
import math
import os
import re

REQUIRED = [
    "supplier_id", "supplier", "country", "city", "purchase_date",
    "amount", "discount", "weight", "units", "unit_price", "contact_email",
]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _norm_header(h):
    h = h.replace("\ufeff", "").strip().lower()
    return h.replace(" ", "_")


def _is_missing(v):
    v = v.strip()
    return v == "" or v == "N/A"


def main():
    # utf-8-sig elimina el BOM inicial; no se modifica ningún valor de datos
    with gzip.open("data/ventas.csv.gz", "rt", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        raw_header = next(reader)
        header = [_norm_header(h) for h in raw_header]
        n = len(header)
        rows = []
        for r in reader:
            if not r:                      # línea totalmente en blanco
                continue
            r = r[:n] + [""] * (n - len(r))  # rellena filas cortas
            rows.append(r)

    idx = {}
    for i, h in enumerate(header):
        idx.setdefault(h, i)

    def col(name):
        return [r[idx[name]] for r in rows] if name in idx else []

    # Duplicados exactos (fila idéntica a una anterior)
    seen, dup_rows = set(), 0
    for r in rows:
        t = tuple(r)
        if t in seen:
            dup_rows += 1
        else:
            seen.add(t)

    # Filas cuyo supplier_id aparece más de una vez (se cuentan todas)
    sid = [v for v in col("supplier_id") if not _is_missing(v)]
    freq = {}
    for v in sid:
        freq[v] = freq.get(v, 0) + 1
    dup_sid_rows = sum(c for c in freq.values() if c > 1)

    # Faltantes por columna
    missing_by_col = {}
    for name, i in idx.items():
        missing_by_col[name] = sum(1 for r in rows if _is_missing(r[i]))

    # Correos inválidos (solo valores presentes)
    invalid_email = sum(
        1 for v in col("contact_email")
        if not _is_missing(v) and not EMAIL_RE.match(v)
    )

    # Unidades numéricas que no son enteros positivos
    invalid_units = 0
    for v in col("units"):
        if _is_missing(v):
            continue
        try:
            x = float(v)
        except ValueError:
            continue                        # no numérico: no se cuenta aquí
        if math.isnan(x) or math.isinf(x):
            continue
        if not (x.is_integer() and x > 0):
            invalid_units += 1

    country_values = sorted({v for v in col("country") if not _is_missing(v)})

    report = {
        "row_count": len(rows),
        "column_count": len(header),
        "missing_required_columns": sorted(c for c in REQUIRED if c not in idx),
        "unexpected_columns": sorted(c for c in set(header) if c not in REQUIRED),
        "duplicate_row_count": dup_rows,
        "duplicate_supplier_id_row_count": dup_sid_rows,
        "missing_value_count_by_column": missing_by_col,
        "invalid_email_count": invalid_email,
        "invalid_unit_count": invalid_units,
        "country_values": country_values,
    }

    os.makedirs("submission", exist_ok=True)
    with open("submission/data_quality_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return report


if __name__ == "__main__":
    main()