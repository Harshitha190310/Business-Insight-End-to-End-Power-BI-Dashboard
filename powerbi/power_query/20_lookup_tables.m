// Six small lookup queries. Create one blank query per block, named as shown,
// and untick "Enable load" for each (they are only used by fact_pl).

// ---- Query: gross_price  (source: SQL)
let
    Source = fnReadSqlExport("gross_price"),
    Typed  = Table.TransformColumnTypes(Source, {
                 {"product_code", type text}, {"fiscal_year", Int64.Type}, {"gross_price", type number}}, "en-US")
in
    Table.Buffer(Typed)

// ---- Query: manufacturing_cost  (source: SQL)
let
    Source  = fnReadSqlExport("manufacturing_cost"),
    Typed   = Table.TransformColumnTypes(Source, {
                  {"product_code", type text}, {"cost_year", Int64.Type}, {"manufacturing_cost", type number}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"cost_year", "fiscal_year"}})
in
    Table.Buffer(Renamed)

// ---- Query: pre_invoice_deductions  (source: SQL)
let
    Source = fnReadSqlExport("pre_invoice_deductions"),
    Typed  = Table.TransformColumnTypes(Source, {
                 {"customer_code", Int64.Type}, {"fiscal_year", Int64.Type},
                 {"pre_invoice_discount_pct", type number}}, "en-US")
in
    Table.Buffer(Typed)

// ---- Query: post_invoice_deductions  (source: SQL)
let
    Source = fnReadSqlExport("post_invoice_deductions"),
    Typed  = Table.TransformColumnTypes(Source, {
                 {"customer_code", Int64.Type}, {"fiscal_year", Int64.Type},
                 {"discounts_pct", type number}, {"other_deductions_pct", type number}}, "en-US")
in
    Table.Buffer(Typed)

// ---- Query: freight_cost  (source: SQL)
let
    Source = fnReadSqlExport("freight_cost"),
    Typed  = Table.TransformColumnTypes(Source, {
                 {"market", type text}, {"fiscal_year", Int64.Type},
                 {"freight_pct", type number}, {"other_cost_pct", type number}}, "en-US")
in
    Table.Buffer(Typed)

// ---- Query: operational_expenses  (source: Excel)
let
    Source   = Excel.Workbook(File.Contents(DataFolder & "\raw\excel\operational_expenses.xlsx"), null, true),
    Sheet    = Source{[Item = "operational_expenses", Kind = "Sheet"]}[Data],
    Promoted = Table.PromoteHeaders(Sheet, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"market", type text}, {"fiscal_year", Int64.Type},
                   {"ads_promotions_pct", type number}, {"other_operational_expense_pct", type number}}),
    Cleaned  = Table.TransformColumns(Typed, {{"market", fnCleanText, type text}})
in
    Table.Buffer(Cleaned)
