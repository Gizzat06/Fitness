const express = require("express");
const { sql, pool, poolConnect } = require("./db");

const app = express();
app.use(express.json());

const tables = {
    paidalanushy: "Paidalanushy",
    abonement: "Abonement",
    trenazher: "Trenazher",
    virtualdykezek: "VirtualdyKezek",
    aqauotinimi: "AqauOtinimi",
    tolem: "Tolem",
    jattygusabagy: "JattyguSabagy",
    sabakkajazylu: "SabakkaJazylu"
};

async function getInfo(table) {
    const result = await pool.request()
        .input("tableName", sql.NVarChar, table)
        .query(`
            SELECT
                c.name,
                TYPE_NAME(c.user_type_id) AS type,
                c.is_identity,
                c.is_computed,
                c.is_nullable,
                c.max_length,
                c.precision,
                c.scale
            FROM sys.columns c
            WHERE c.object_id = OBJECT_ID(
                N'dbo.' + @tableName
            )
            ORDER BY c.column_id
        `);

    return result.recordset;
}

function getSqlType(col) {
    switch (col.type.toLowerCase()) {
        case "int":
            return sql.Int;
        case "bigint":
            return sql.BigInt;
        case "smallint":
            return sql.SmallInt;
        case "tinyint":
            return sql.TinyInt;
        case "bit":
            return sql.Bit;
        case "date":
            return sql.Date;
        case "datetime":
            return sql.DateTime;
        case "datetime2":
            return sql.DateTime2;
        case "datetimeoffset":
            return sql.DateTimeOffset;
        case "time":
            return sql.Time;
        case "float":
            return sql.Float;
        case "real":
            return sql.Real;
        case "decimal":
        case "numeric":
            return sql.Decimal(
                col.precision,
                col.scale
            );
        case "money":
            return sql.Money;
        case "smallmoney":
            return sql.SmallMoney;
        case "uniqueidentifier":
            return sql.UniqueIdentifier;
        case "varchar":
            return sql.VarChar(sql.MAX);
        case "char":
            return sql.Char(col.max_length);
        case "nvarchar":
            return sql.NVarChar(sql.MAX);
        default:
            return sql.NVarChar(sql.MAX);
    }
}

function validId(value) {
    const id = Number(value);
    return Number.isSafeInteger(id) &&
           id > 0 &&
           id <= 2147483647;
}

function handleError(res, error) {
    console.error(error);

    const number =
        error.originalError?.info?.number ||
        error.number;

    if ([2601, 2627].includes(number)) {
        return res.status(409).json({
            message: "Мұндай жазба бұрыннан бар"
        });
    }

    if (number === 547) {
        return res.status(409).json({
            message: "Басқа кестемен байланысқа байланысты операция орындалмады"
        });
    }

    if ([515, 2628, 8152].includes(number)) {
        return res.status(400).json({
            message: "Міндетті өріс немесе дерек ұзындығы дұрыс емес"
        });
    }

    res.status(500).json({
        message: "Сервер қатесі",
        code: number || null
    });
}

app.param("table", (req, res, next, value) => {
    const table = tables[value.toLowerCase()];

    if (!table) {
        return res.status(404).json({
            message: "Кесте табылмады"
        });
    }

    req.table = table;
    next();
});

app.get("/api", (req, res) => {
    res.json({
        message: "FitnessCenter REST API",
        tables: Object.keys(tables)
    });
});

app.get("/api/:table/columns", async (req, res) => {
    try {
        await poolConnect;

        const info = await getInfo(req.table);

        if (!info.length) {
            return res.status(404).json({
                message: "Кесте құрылымы табылмады"
            });
        }

        res.json(info);
    } catch (error) {
        handleError(res, error);
    }
});

app.get("/api/:table", async (req, res) => {
    try {
        await poolConnect;

        const result = await pool.request().query(
            `SELECT * FROM dbo.[${req.table}]`
        );

        res.json(result.recordset);
    } catch (error) {
        handleError(res, error);
    }
});

app.get("/api/:table/:id", async (req, res) => {
    try {
        if (!validId(req.params.id)) {
            return res.status(400).json({
                message: "ID дұрыс емес"
            });
        }

        await poolConnect;

        const result = await pool.request()
            .input(
                "recordId",
                sql.Int,
                Number(req.params.id)
            )
            .query(`
                SELECT *
                FROM dbo.[${req.table}]
                WHERE id = @recordId
            `);

        if (!result.recordset.length) {
            return res.status(404).json({
                message: "Жазба табылмады"
            });
        }

        res.json(result.recordset[0]);
    } catch (error) {
        handleError(res, error);
    }
});

app.post("/api/:table", async (req, res) => {
    try {
        await poolConnect;

        if (!req.body ||
            typeof req.body !== "object" ||
            Array.isArray(req.body)) {
            return res.status(400).json({
                message: "JSON объект жіберіңіз"
            });
        }

        const info = await getInfo(req.table);

        const columns = info.filter(col =>
            !col.is_identity &&
            !col.is_computed &&
            col.type !== "timestamp" &&
            col.type !== "rowversion" &&
            Object.hasOwn(req.body, col.name)
        );

        if (!columns.length) {
            return res.status(400).json({
                message: "Қосылатын бағандар жоқ"
            });
        }

        const request = pool.request();

        columns.forEach((col, i) => {
            request.input(
                `insertValue${i}`,
                getSqlType(col),
                req.body[col.name]
            );
        });

        const names = columns.map(col =>
            `[${col.name}]`
        ).join(", ");

        const values = columns.map((col, i) =>
            `@insertValue${i}`
        ).join(", ");

        const query = `
            INSERT INTO dbo.[${req.table}]
            (${names})
            OUTPUT INSERTED.*
            VALUES (${values})
        `;

        const result = await request.query(query);

        res.status(201).json({
            message: "Жазба қосылды",
            data: result.recordset[0]
        });
    } catch (error) {
        handleError(res, error);
    }
});

app.put("/api/:table/:id", async (req, res) => {
    try {
        if (!validId(req.params.id)) {
            return res.status(400).json({
                message: "ID дұрыс емес"
            });
        }

        await poolConnect;

        if (!req.body ||
            typeof req.body !== "object" ||
            Array.isArray(req.body)) {
            return res.status(400).json({
                message: "JSON объект жіберіңіз"
            });
        }

        const info = await getInfo(req.table);

        const columns = info.filter(col =>
            col.name !== "id" &&
            !col.is_identity &&
            !col.is_computed &&
            col.type !== "timestamp" &&
            col.type !== "rowversion" &&
            Object.hasOwn(req.body, col.name)
        );

        if (!columns.length) {
            return res.status(400).json({
                message: "Жаңартылатын бағандар жоқ"
            });
        }

        const request = pool.request()
            .input(
                "recordId",
                sql.Int,
                Number(req.params.id)
            );

        columns.forEach((col, i) => {
            request.input(
                `updateValue${i}`,
                getSqlType(col),
                req.body[col.name]
            );
        });

        const changes = columns.map((col, i) =>
            `[${col.name}] = @updateValue${i}`
        ).join(", ");

        const query = `
            UPDATE dbo.[${req.table}]
            SET ${changes}
            OUTPUT INSERTED.*
            WHERE id = @recordId
        `;

        const result = await request.query(query);

        if (!result.recordset.length) {
            return res.status(404).json({
                message: "Жазба табылмады"
            });
        }

        res.json({
            message: "Жазба жаңартылды",
            data: result.recordset[0]
        });
    } catch (error) {
        handleError(res, error);
    }
});

app.delete("/api/:table/:id", async (req, res) => {
    try {
        if (!validId(req.params.id)) {
            return res.status(400).json({
                message: "ID дұрыс емес"
            });
        }

        await poolConnect;

        const result = await pool.request()
            .input(
                "recordId",
                sql.Int,
                Number(req.params.id)
            )
            .query(`
                DELETE FROM dbo.[${req.table}]
                WHERE id = @recordId
            `);

        if (result.rowsAffected[0] === 0) {
            return res.status(404).json({
                message: "Жазба табылмады"
            });
        }

        res.json({
            message: "Жазба жойылды"
        });
    } catch (error) {
        handleError(res, error);
    }
});

app.listen(3000, () => {
    console.log(
        "FitnessCenter API: http://localhost:3000"
    );
});
