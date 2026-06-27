import mysql.connector

conn = mysql.connector.connect(
     host="xx.xx4.xx7.98",
    user="xxxx_dba",
    password="xxxxx",
    database="xxxxx"    # mysql system database has the user table
)

cursor = conn.cursor()

# ── 1. Show all users ──────────────────────────────────────────
print("\n--- All MySQL Users ---")
cursor.execute("SELECT user, host FROM mysql.user")
for row in cursor.fetchall():
    print(f"  User: {row[0]}   Host: {row[1]}")

# ── 2. Show currently logged in user ──────────────────────────
print("\n--- Current User ---")
cursor.execute("SELECT CURRENT_USER()")
print(" ", cursor.fetchone()[0])



# ── 3. Show users with their account status ───────────────────
print("\n--- User Account Status ---")
cursor.execute("SELECT user, host, account_locked, password_expired FROM mysql.user")
for row in cursor.fetchall():
    print(f"  {row[0]}@{row[1]}  Locked: {row[2]}  PwdExpired: {row[3]}")



cursor.close()
conn.close()