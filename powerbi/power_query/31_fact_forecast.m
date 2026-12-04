// Query: fact_forecast  (source: SQL, ~1.4M rows)
// Forecast vs actual quantity at customer x product x month grain.
// Errors are calculated per row BEFORE aggregation, so positive and negative
// errors do not cancel out in ABS Error.

let
    Keys = {"date", "fiscal_year", "product_code", "customer_code"},
    TypeKeys = (t as table) as table => Table.TransformColumnTypes(t, {
        {"date", type date}, {"fiscal_year", Int64.Type}, {"product_code", type text},
        {"customer_code", Int64.Type}}, "en-US"),

    Forecast = Table.TransformColumnTypes(TypeKeys(fnReadSqlExport("fact_forecast_monthly")),
                   {{"forecast_quantity", Int64.Type}}),
    Sales    = Table.TransformColumnTypes(TypeKeys(fnReadSqlExport("fact_sales_monthly")),
                   {{"sold_quantity", Int64.Type}}),

    Joined   = Table.NestedJoin(Forecast, Keys, Sales, Keys, "s", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "s", {"sold_quantity"}),
    NoNulls  = Table.ReplaceValue(Expanded, null, 0, Replacer.ReplaceValue, {"sold_quantity", "forecast_quantity"}),
    NetErr   = Table.AddColumn(NoNulls, "net_error", each [forecast_quantity] - [sold_quantity], Int64.Type),
    AbsErr   = Table.AddColumn(NetErr, "abs_error", each Number.Abs([net_error]), Int64.Type),
    WithMarket = Table.ExpandTableColumn(
        Table.NestedJoin(AbsErr, {"customer_code"}, Table.SelectColumns(dim_customer, {"customer_code", "market"}),
                         {"customer_code"}, "c", JoinKind.LeftOuter),
        "c", {"market"})
in
    WithMarket
