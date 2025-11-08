# build_and_compute.py
import sqlite3, json, pandas as pd, re, os, sys

SQL_FILE = "q-sql-correlation-github-pages.sql"
DB_FILE  = "retailpro.db"
OUT_JSON = "correlation_result.json"

# 1) Build (or rebuild) the DB from the .sql
if os.path.exists(DB_FILE):
    os.remove(DB_FILE)
conn = sqlite3.connect(DB_FILE)
with open(SQL_FILE, "r", encoding="utf-8") as f:
    sql = f.read()
conn.executescript(sql)

# 2) Detect the right table automatically
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]

target_cols = {"Returns","Promo_Spend","Net_Sales"}
candidate = None
for t in tables:
    cur.execute(f"PRAGMA table_info({t})")
    cols = {r[1] for r in cur.fetchall()}
    if target_cols.issubset(cols):
        candidate = t
        break

if not candidate:
    raise RuntimeError(
        f"Could not find a table with columns {sorted(target_cols)}. "
        f"Found tables: {tables}"
    )

# 3) Load data and compute correlations
df = pd.read_sql_query(f"SELECT Returns, Promo_Spend, Net_Sales FROM {candidate}", conn)
conn.close()

pairs = [("Returns","Promo_Spend"), ("Returns","Net_Sales"), ("Promo_Spend","Net_Sales")]
results = []
for a,b in pairs:
    corr = float(df[a].corr(df[b]))
    results.append({"pair": f"{a}-{b}", "correlation": round(corr, 6)})

strongest = max(results, key=lambda x: abs(x["correlation"]))

# 4) Write the JSON you must publish
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(strongest, f, ensure_ascii=False)
print("Wrote", OUT_JSON, "=>", strongest)
