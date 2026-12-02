import pyodbc
from db import connect_db

conn = connect_db()
cursor = conn.cursor()

cursor.execute("""
IF OBJECT_ID('tempdb..#LabUsers') IS NOT NULL
    DROP TABLE #LabUsers;

CREATE TABLE #LabUsers (
    id INT,
    aty NVARCHAR(100),
    poshta NVARCHAR(100),
    kupiyaSoz NVARCHAR(100),
    rol NVARCHAR(50)
);
""")

users = [
    (16, "Асхат Омаров", "askhat1@gmail.com", "askhat123!", "Клиент"),
    (17, "Қайрат Серікбаев", "kairat2@gmail.com", "as456!", "Клиент"),
    (18, "Нұрлан Асхат", "nurlan3@mail.ru", "Nur456!", "Клиент"),
    (19, "Ержан Қайрат", "erzhan4@mail.ru", "Erja456!", "Жаттықтырушы"),
    (20, "Асхат Қайрат", "askhat5@gmail.com", "Aska123!", "Клиент")
]

cursor.executemany("""
INSERT INTO #LabUsers
(id, aty, poshta, kupiyaSoz, rol)
VALUES (?, ?, ?, ?, ?)
""", users)

login = input("Логин енгізіңіз: ")
password = input("Пароль енгізіңіз: ")

query = (
    "SELECT id, aty, rol FROM #LabUsers "
    "WHERE poshta = '" + login +
    "' AND kupiyaSoz = '" + password + "'"
)

print("\nSQL сұранысы:")
print(query)

try:
    cursor.execute(query)
    result = cursor.fetchone()

    if result:
        print("\nЖүйеге кіру сәтті орындалды!")
        print("Пайдаланушы:", result[1])
        print("Рөлі:", result[2])
    else:
        print("\nЛогин немесе пароль қате!")

except pyodbc.Error as error:
    print("SQL қатесі:", error)

conn.close()
