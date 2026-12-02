from db import connect_db

conn = connect_db()
cursor = conn.cursor()

cursor.execute("""
SELECT id, aty, poshta, rol
FROM Paidalanushy
""")

for user in cursor.fetchall():
    print(user)

conn.close()
