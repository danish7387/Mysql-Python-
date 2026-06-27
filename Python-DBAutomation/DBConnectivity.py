import mysql.connector

conn = mysql.connector.connect(
    host="xx.xx4.xx7.98",
    user="xxxx_dba",
    password="xxxxx",
    database="xxxxx"
)

cursor = conn.cursor()
cursor.execute("SELECT VERSION()")
version = cursor.fetchone()
print("MySQL Version:", version[0])

cursor.close()
conn.close()


