// Function: fnReadSqlExport
// Reads one table exported from the SQL database (data\raw\sql_export\<name>.csv).
// To read straight from MySQL instead, replace the body with:
//     MySQL.Database("localhost", "bi360", [ReturnSingleDatabase = true]){[Schema = "bi360", Item = name]}[Data]
// (requires the MySQL Connector/NET driver and the database built with sql\mysql\load_data.sql)

(name as text) as table =>
let
    Source   = Csv.Document(
                   File.Contents(DataFolder & "\raw\sql_export\" & name & ".csv"),
                   [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
               ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true])
in
    Promoted
