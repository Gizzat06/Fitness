const sql = require("mssql/msnodesqlv8");

const config = {
    connectionString:
        "Driver={ODBC Driver 17 for SQL Server};" +
        "Server=(localdb)\\MSSQLLocalDB;" +
        "Database=FitnessCenter;" +
        "Trusted_Connection=Yes;"
};

const pool = new sql.ConnectionPool(config);
const poolConnect = pool.connect();

pool.on("error", err => console.error(err));

module.exports = { sql, pool, poolConnect };