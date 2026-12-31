import os
import warnings

import pandas as pd
import numpy as np
from pathlib import Path
from etl.common.db import execute, get_connection, fetchall, load_env

import re

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^\d{1,2}:\d{2}:\d{2}(\.\d+)?$")

def sanitize_races_types(df: pd.DataFrame) -> pd.DataFrame:
    """Corrige les valeurs incohérentes de races : date/time invalides -> None."""
    if "date" in df.columns:
        df["date"] = df["date"].map(lambda x: x if (x is None or DATE_RE.match(str(x))) else None)
    if "time" in df.columns:
        df["time"] = df["time"].map(lambda x: x if (x is None or TIME_RE.match(str(x))) else None)
    return df


EXPECTED = {
    "circuits": ["circuitId","circuitRef","name","location","country","lat","lng","alt","url"],
    "constructors": ["constructorId","constructorRef","name","nationality","url"],
    "drivers": ["driverId","driverRef","number","code","forename","surname","dob","nationality","url"],
    "races": ["raceId","year","round","circuitId","name","date","time","url"],
    "results": [
        "resultId","raceId","driverId","constructorId","number","grid","position",
        "positionText","positionOrder","points","laps","time","milliseconds",
        "fastestLap","rank","fastestLapTime","fastestLapSpeed","statusId"
    ],
    "qualifying": ["qualifyId","raceId","driverId","constructorId","number","position","Q1","Q2","Q3"],
    "pit_stops": ["raceId","driverId","stop","lap","time","duration","milliseconds"],
    "status": ["statusId","status"],
    "lap_times": ["raceId","driverId","lap","position","time","milliseconds"],
}

REQUIRED = {
    "circuits": ["circuitId"],
    "constructors": ["constructorId"],
    "drivers": ["driverId"],
    "races": ["raceId"],
    "results": ["resultId"],
    "qualifying": ["qualifyId"],
    "pit_stops": ["raceId","driverId","stop"],
    "status": ["statusId"],
    "lap_times": ["raceId","driverId","lap"],
}

NUMERIC = {
    "circuits": ["circuitId","lat","lng","alt"],
    "constructors": ["constructorId"],
    "drivers": ["driverId","number"],
    "races": ["raceId","year","round","circuitId"],
    "results": ["resultId","raceId","driverId","constructorId","number","grid","position",
                "positionOrder","points","laps","milliseconds","fastestLap","rank","statusId"],
    "qualifying": ["qualifyId","raceId","driverId","constructorId","number","position"],
    "pit_stops": ["raceId","driverId","stop","lap","milliseconds"],
    "status": ["statusId"],
    "lap_times": ["raceId","driverId","lap","position","milliseconds"],
}

def detect_separator(path: str) -> str:
    comma = semi = 0
    with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
        for _ in range(5):
            line = f.readline()
            if not line:
                break
            comma += line.count(",")
            semi  += line.count(";")
    return "," if comma >= semi else ";"

def canon(s: str) -> str:
    """minuscule + alphanum uniquement (retire BOM/espaces bizarres)."""
    if s is None:
        return ""
    s = str(s)
    if s and s[0] == "\ufeff":
        s = s[1:]
    return "".join(ch for ch in s.lower() if ch.isalnum())

def to_builtin(v):
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except Exception:
        pass
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    return v

def finalize_nulls(df: pd.DataFrame) -> pd.DataFrame:
    df = df.where(pd.notnull(df), None).astype(object)
    for c in df.columns:
        df[c] = df[c].map(to_builtin)
    return df

def normalize_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Nettoie les valeurs :
    - NaN/None/''/'\\N'/'nan'/'NaN'/'None' -> None
    - sinon, trim des chaînes.
    """
    def _norm(x):
        try:
            if pd.isna(x):
                return None
        except Exception:
            pass
        if isinstance(x, str):
            sx = x.strip()
            if sx in ("", r"\N", "nan", "NaN", "None"):
                return None
            return sx
        return x

    for c in df.columns:
        df[c] = df[c].map(_norm)
    return df

def to_numeric_safe(df: pd.DataFrame, table: str) -> pd.DataFrame:
    for c in NUMERIC.get(table, []):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df
def coerce_required_keys_numeric(df: pd.DataFrame, table: str) -> pd.DataFrame:
    for k in REQUIRED.get(table, []):
        if k in df.columns:
            s = df[k].astype(str).str.replace(r"[^\d]", "", regex=True)
            df[k] = pd.to_numeric(s, errors="coerce")
    return df

def drop_missing_keys(table: str, df: pd.DataFrame) -> pd.DataFrame:
    req = [k for k in REQUIRED[table] if k in df.columns]
    before = len(df)
    if req:
        df = df.dropna(subset=req, how="any")
    dropped = before - len(df)
    if dropped > 0:
        print(f"    · {dropped} ligne(s) ignorées (clés manquantes: {', '.join(req)})")
    return df

def read_csv_all(csv_path: str) -> pd.DataFrame:
    """Lit un CSV en texte brut.

    index_col=False est indispensable : dans races.csv, les lignes ont plus de
    colonnes que l'en-tête. Sans cette option, pandas prend les premières
    colonnes pour un index et décale tout le reste.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", pd.errors.ParserWarning)
        df = pd.read_csv(
            csv_path,
            dtype=str,
            na_values=["\\N"],
            encoding="utf-8-sig",
            sep=detect_separator(csv_path),
            index_col=False,
        )
    df.columns = [str(c).strip() for c in df.columns]
    return df


def align_columns(table: str, df: pd.DataFrame) -> pd.DataFrame:
    """Mappe les colonnes attendues vers les colonnes réelles via clé canonique."""
    expected = EXPECTED[table]
    real_by_canon = {}
    for c in df.columns:
        cc = canon(c)
        if cc:
            real_by_canon.setdefault(cc, c)
    data = {}
    for want in expected:
        key = canon(want)
        if key in real_by_canon:
            data[want] = df[ real_by_canon[key] ]
        else:
            data[want] = None
    return pd.DataFrame(data)[expected]

def load_csv_to_table(csv_path: str, table: str, db: str = "f1_staging", chunksize: int = 5000, truncate: bool = True):
    raw = read_csv_all(csv_path)
    df = align_columns(table, raw)

    df = normalize_values(df)

    df = coerce_required_keys_numeric(df, table)
    df = drop_missing_keys(table, df)
    
    if table == "races":
        df = sanitize_races_types(df)


    df = to_numeric_safe(df, table)


    cols = EXPECTED[table]
    col_list = ", ".join(f"`{c}`" for c in cols)
    placeholders = ", ".join(["%s"] * len(cols))
    insert_sql = f"INSERT INTO `{table}` ({col_list}) VALUES ({placeholders})"

    conn = get_connection(db)
    try:
        with conn.cursor() as cur:
            if truncate:
                try:
                    cur.execute(f"TRUNCATE TABLE `{table}`")
                except Exception:
                    cur.execute(f"DELETE FROM `{table}`")
            for start in range(0, len(df), chunksize):
                batch = df.iloc[start:start+chunksize]
                rows = [tuple(to_builtin(batch[c].iloc[i]) for c in cols) for i in range(len(batch))]
                if rows:
                    cur.executemany(insert_sql, rows)
        conn.commit()
    finally:
        conn.close()

def ensure_databases():
    execute("CREATE DATABASE IF NOT EXISTS f1_staging")
    execute("CREATE DATABASE IF NOT EXISTS f1_dwh")

def main():
    load_env()
    ensure_databases()

    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    data_dir = os.path.join(root, "data")

    print("➡️  Création des tables STAGING (si besoin)…")
    ddl_path = Path(root) / "sql" / "01_staging_tables.sql"
    if ddl_path.exists():
        sql_text = ddl_path.read_text(encoding="utf-8")
        for stmt in [s.strip() for s in sql_text.split(";") if s.strip()]:
            up = stmt.upper()
            if up.startswith("CREATE DATABASE"):
                execute(stmt)
            else:
                execute(stmt, db_override="f1_staging")

    plan = [
        ("circuits.csv",     "circuits"),
        ("constructors.csv", "constructors"),
        ("drivers.csv",      "drivers"),
        ("races.csv",        "races"),
        ("results.csv",      "results"),
        ("qualifying.csv",   "qualifying"),
        ("pit_stops.csv",    "pit_stops"),
        ("status.csv",       "status"),
        ("lap_times.csv",    "lap_times"),
    ]

    print("➡️  Chargement CSV → f1_staging …")
    for filename, table in plan:
        path = os.path.join(data_dir, filename)
        if not os.path.exists(path):
            print(f"⚠️  SKIP {filename} (introuvable dans data/)")
            continue
        print(f"  - {filename} → {table}")
        load_csv_to_table(path, table, db="f1_staging")

    cnts = fetchall("SELECT table_name FROM information_schema.tables WHERE table_schema='f1_staging'")
    print("✅ Tables détectées dans f1_staging :")
    for r in cnts:
        print("  -", r.get("TABLE_NAME", r.get("table_name")))

if __name__ == "__main__":
    main()
