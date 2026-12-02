import pyodbc

def connect_db():
    return pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        r"SERVER=(localdb)\MSSQLLocalDB;"
        "DATABASE=FitnessCenter;"
        "Trusted_Connection=yes;"
    )
