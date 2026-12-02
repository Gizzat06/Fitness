from db import connect_db

conn = connect_db()
cursor = conn.cursor()

login = input("Логин енгізіңіз: ")
password = input("Пароль енгізіңіз: ")

query = """
SELECT id, aty, rol
FROM Paidalanushy
WHERE poshta = ? AND kupiyaSoz = ?
"""

cursor.execute(query, (login, password))
result = cursor.fetchone()

if result:
    print("\nЖүйеге кіру сәтті орындалды!")
    print("Пайдаланушы:", result[1])
    print("Рөлі:", result[2])
else:
    print("\nЛогин немесе пароль қате!")

conn.close()
