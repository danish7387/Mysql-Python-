import pandas as pd
import numpy as np
import time
from sqlalchemy import create_engine

# ── 1. Create the SQLAlchemy engine ────────────────────────────
# Format: mysql+pymysql://user:password@host/database
engine = create_engine(
    "mysql+pymysql://dbuser:password@IP/DBtestschema"
)

# ── 2. Read data from CSV ──────────────────────────────────────
df = pd.read_csv("chunkinsertfile.csv")
print(f"Rows read from CSV: {len(df)}")
print(f"Columns found: {list(df.columns)}")

# ── 3. Convert NaN -> None so MySQL stores them as NULL ────────
df = df.replace({np.nan: None})

# ── 4. Validate NOT NULL columns (LogId, Process, Response) ────
not_null_cols = ["LogId", "Process", "Response"]
bad_rows = df[df[not_null_cols].isnull().any(axis=1)]
if len(bad_rows) > 0:
    print(f"WARNING: {len(bad_rows)} rows have NULL in NOT NULL columns.")
    df = df.dropna(subset=not_null_cols)

total_rows = len(df)

# ── 5. Chunked insert using to_sql ─────────────────────────────
chunk_size = 100

start_time = time.time()

df.to_sql(
    name="chunkInsert_new",     # target table
    con=engine,              # the SQLAlchemy engine
    if_exists="append",      # add rows, do not drop the table
    index=False,             # do not write the DataFrame index as a column
    chunksize=chunk_size,    # insert in batches of 10,000
    method="multi"           # send many rows per INSERT statement
)

elapsed = time.time() - start_time

# ── 6. Verify ──────────────────────────────────────────────────
result = pd.read_sql("SELECT COUNT(*) AS cnt FROM chunkInsert_new", engine)
row_count = result["cnt"].iloc[0]

print(f"Done in {elapsed:.1f} seconds.")
print(f"Inserted (approx): {total_rows}")
print(f"Total rows in chunkInsert_new: {row_count}")