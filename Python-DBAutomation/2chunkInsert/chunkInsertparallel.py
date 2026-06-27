import mysql.connector
import pandas as pd
import numpy as np
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── Connection settings (reused by every worker) ───────────────
DB_CONFIG = {
    "host":"4ccccc98",
    "user":"dxxxxxdba",
    "password":"xxxW",
    "database":"DBxxxxxxxma"
}

INSERT_SQL = """
    INSERT INTO chunkInsert_new
        (LogId, MemberId, SiteId, Process, Response, Details, ProcessDate)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
"""

# ── 1. Read data from CSV ──────────────────────────────────────
df = pd.read_csv("chunkinsertfile.csv")
print(f"Rows read from CSV: {len(df)}")
print(f"Columns found: {list(df.columns)}")

# ── 2. Convert NaN -> None so MySQL stores them as NULL ────────
df = df.replace({np.nan: None})

# ── 3. Validate NOT NULL columns ───────────────────────────────
not_null_cols = ["LogId", "Process", "Response"]
bad_rows = df[df[not_null_cols].isnull().any(axis=1)]
if len(bad_rows) > 0:
    print(f"\nWARNING: {len(bad_rows)} rows have NULL in NOT NULL columns — skipping them.")
    df = df.dropna(subset=not_null_cols)

# ── 4. Convert DataFrame into list of tuples ───────────────────
data = [
    (
        row["LogId"], row["MemberId"], row["SiteId"], row["Process"],
        row["Response"], row["Details"], row["ProcessDate"]
    )
    for _, row in df.iterrows()
]
total_rows = len(data)

# ── 5. Split data into chunks ──────────────────────────────────
chunk_size = 100
chunks = [data[i : i + chunk_size] for i in range(0, total_rows, chunk_size)]
print(f"Split into {len(chunks)} chunks of up to {chunk_size} rows each.")

# ── 6. Worker function — runs in each thread ───────────────────
def insert_chunk(chunk_id, batch):
    """Each worker opens its OWN connection, inserts, commits, closes."""
    conn = mysql.connector.connect(**DB_CONFIG)   # own connection per thread
    cursor = conn.cursor()
    try:
        cursor.execute("START TRANSACTION")
        cursor.executemany(INSERT_SQL, batch)
        conn.commit()
        return (chunk_id, len(batch), None)        # success
    except Exception as e:
        conn.rollback()
        return (chunk_id, 0, str(e))               # failure
    finally:
        cursor.close()
        conn.close()

# ── 7. Run chunks in parallel ──────────────────────────────────
MAX_WORKERS = 3                 # how many chunks insert at the same time
total_inserted = 0
failures = []

start_time = time.time()

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    # Submit every chunk as a separate task
    futures = {
        executor.submit(insert_chunk, idx + 1, batch): idx + 1
        for idx, batch in enumerate(chunks)
    }

    # Collect results as each chunk finishes
    for future in as_completed(futures):
        chunk_id, inserted, error = future.result()
        if error:
            failures.append((chunk_id, error))
            print(f"  Chunk {chunk_id}: FAILED — {error}")
        else:
            total_inserted += inserted
            print(f"  Chunk {chunk_id}: inserted {inserted} rows "
                  f"(running total: {total_inserted})")

elapsed = time.time() - start_time

# ── 8. Verify ──────────────────────────────────────────────────
verify_conn = mysql.connector.connect(**DB_CONFIG)
vcur = verify_conn.cursor()
vcur.execute("SELECT COUNT(*) FROM chunkInsert_new")
row_count = vcur.fetchone()[0]
vcur.close()
verify_conn.close()

print(f"\nDone in {elapsed:.1f} seconds using {MAX_WORKERS} parallel workers.")
print(f"Successfully inserted: {total_inserted}")
print(f"Failed chunks: {len(failures)}")
print(f"Total rows now in chunkInsert_new: {row_count}")