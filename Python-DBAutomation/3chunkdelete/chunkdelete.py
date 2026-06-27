import mysql.connector
import time

# ── 1. Connect ─────────────────────────────────────────────────
conn = mysql.connector.connect(
   host="xx.xx4.xx7.98",
    user="xxxx_dba",
    password="xxxxx",
    database="xxxxx"
)
cursor = conn.cursor()

# ── 2. Settings ────────────────────────────────────────────────
chunk_size    = 50                       # rows to delete per chunk
cutoff_date   = "2023-01-01 00:00:00"      # delete rows older than this
total_deleted = 0
chunk_number  = 0

# ── 3. Count how many rows match (optional, for reporting) ─────
cursor.execute(
    "SELECT COUNT(*) FROM chunkInsert_new WHERE ProcessDate < %s",
    (cutoff_date,)
)
to_delete = cursor.fetchone()[0]
print(f"Rows matching delete condition: {to_delete}")

# ── 4. Chunked delete loop ─────────────────────────────────────
start_time = time.time()

while True:
    chunk_number += 1

    sql = """
        DELETE FROM chunkInsert_new
        WHERE ProcessDate < %s
        LIMIT %s
    """
    cursor.execute(sql, (cutoff_date, chunk_size))
    deleted = cursor.rowcount      # how many rows this chunk actually deleted
    conn.commit()                  # commit THIS chunk

    total_deleted += deleted
    print(f"  Chunk {chunk_number}: deleted {deleted} rows "
          f"(total: {total_deleted})")

    # When a chunk deletes 0 rows, there's nothing left to delete
    if deleted == 0:
        break

    time.sleep(1)   # pause between chunks — eases replication/lock pressure

elapsed = time.time() - start_time

# ── 5. Verify ──────────────────────────────────────────────────
cursor.execute(
    "SELECT COUNT(*) FROM chunkInsert_new WHERE ProcessDate < %s",
    (cutoff_date,)
)
remaining = cursor.fetchone()[0]

print(f"\nDone in {elapsed:.1f} seconds.")
print(f"Total deleted: {total_deleted}")
print(f"Rows still matching condition (should be 0): {remaining}")

cursor.close()
conn.close()