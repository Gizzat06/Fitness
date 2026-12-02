import pyodbc

def connect_db():
    conn = pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        r"SERVER=(localdb)\MSSQLLocalDB;"
        "DATABASE=FitnessCenter;"
        "Trusted_Connection=yes;"
    )
    return conn
