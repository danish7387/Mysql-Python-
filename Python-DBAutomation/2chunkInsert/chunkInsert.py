import mysql.connector
import pandas as pd
import numpy as np
import time

# ── 1. Connect ─────────────────────────────────────────────────
conn = mysql.connector.connect(
    host="xx.xx4.xx7.98",
    user="xxxx_dba",
    password="xxxxx",
    database="xxxxx"
)
cursor = conn.cursor()

# ── 2. Read data from CSV ──────────────────────────────────────
df = pd.read_csv("./chunkinsertfile.csv")
print(f"Rows read from CSV: {len(df)}")
print(f"Columns found: {list(df.columns)}")

# ── 3. Convert NaN -> None so MySQL stores them as NULL ────────
df = df.replace({np.nan: None})

# ── 4. Validate NOT NULL columns (LogId, Process, Response) ────
not_null_cols = ["LogId", "Process", "Response"]
bad_rows = df[df[not_null_cols].isnull().any(axis=1)]
if len(bad_rows) > 0:
    print(f"\nWARNING: {len(bad_rows)} rows have NULL in NOT NULL columns.")
    print("These rows will be skipped:")
    print(bad_rows)
    df = df.dropna(subset=not_null_cols)   # remove invalid rows

# ── 5. Convert DataFrame into list of tuples ───────────────────
data = [
    (
        row["LogId"],
        row["MemberId"],
        row["SiteId"],
        row["Process"],
        row["Response"],
        row["Details"],
        row["ProcessDate"]
    )
    for _, row in df.iterrows()
]

total_rows = len(data)

# ── 6. Chunked insert ──────────────────────────────────────────
chunk_size     = 100
total_inserted = 0
chunk_number   = 0

sql = """
    INSERT INTO chunkInsert_new
        (LogId, MemberId, SiteId, Process, Response, Details, ProcessDate)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
"""

start_time = time.time()

for start in range(0, total_rows, chunk_size):
    chunk_number += 1
    batch = data[start : start + chunk_size]

    cursor.executemany(sql, batch)
    conn.commit()

    total_inserted += len(batch)
    print(f"  Chunk {chunk_number}: inserted {len(batch)} rows "
          f"(total: {total_inserted}/{total_rows})")

    time.sleep(0.2)

elapsed = time.time() - start_time

# ── 7. Verify ──────────────────────────────────────────────────
cursor.execute("SELECT COUNT(*) FROM chunkInsert_new")
row_count = cursor.fetchone()[0]

print(f"\nDone in {elapsed:.1f} seconds.")
print(f"Total rows in chunkInsert_new: {row_count}")

cursor.close()
conn.close()