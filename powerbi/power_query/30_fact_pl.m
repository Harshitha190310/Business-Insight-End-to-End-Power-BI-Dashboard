// Query: fact_pl  (source: SQL, ~1.4M rows)
// Monthly sales enriched with price, cost and deductions, plus every P&L line as a column.
// The DAX measures then only need to SUM these columns.

let
    Source = fnReadSqlExport("fact_sales_monthly"),
    Typed  = Table.TransformColumnTypes(Source, {
                 {"date", type date}, {"fiscal_year", Int64.Type}, {"product_code", type text},
                 {"customer_code", Int64.Type}, {"sold_quantity", Int64.Type}}, "en-US"),

    // market comes from the customer
    WithMarket = Table.ExpandTableColumn(
        Table.NestedJoin(Typed, {"customer_code"}, Table.SelectColumns(dim_customer, {"customer_code", "market"}),
                         {"customer_code"}, "c", JoinKind.LeftOuter),
        "c", {"market"}),

    Merge = (tbl as table, lookup as table, keys as list, cols as list) as table =>
        Table.ExpandTableColumn(Table.NestedJoin(tbl, keys, lookup, keys, "x", JoinKind.LeftOuter), "x", cols),

    M1 = Merge(WithMarket, gross_price,             {"product_code", "fiscal_year"},  {"gross_price"}),
    M2 = Merge(M1,         manufacturing_cost,      {"product_code", "fiscal_year"},  {"manufacturing_cost"}),
    M3 = Merge(M2,         pre_invoice_deductions,  {"customer_code", "fiscal_year"}, {"pre_invoice_discount_pct"}),
    M4 = Merge(M3,         post_invoice_deductions, {"customer_code", "fiscal_year"}, {"discounts_pct", "other_deductions_pct"}),
    M5 = Merge(M4,         freight_cost,            {"market", "fiscal_year"},        {"freight_pct", "other_cost_pct"}),
    M6 = Merge(M5,         operational_expenses,    {"market", "fiscal_year"},        {"ads_promotions_pct", "other_operational_expense_pct"}),

    // P&L chain, one record per row (same formulas as pipeline/etl.py and sql/02_views.sql)
    PL = Table.AddColumn(M6, "pl", each
        let
            gs   = [sold_quantity] * [gross_price],
            pre  = gs * [pre_invoice_discount_pct],
            nis  = gs - pre,
            post = nis * ([discounts_pct] + [other_deductions_pct]),
            ns   = nis - post,
            mfg  = [sold_quantity] * [manufacturing_cost],
            frt  = ns * [freight_pct],
            oth  = ns * [other_cost_pct],
            cogs = mfg + frt + oth,
            gm   = ns - cogs,
            ads  = ns * [ads_promotions_pct],
            oox  = ns * [other_operational_expense_pct]
        in
            [gross_sales = gs, pre_invoice_deduction = pre, net_invoice_sales = nis,
             post_invoice_deduction = post, net_sales = ns, manufacturing_cost_amt = mfg,
             freight_cost_amt = frt, other_cost_amt = oth, cogs = cogs, gross_margin = gm,
             ads_promotions = ads, other_operational_expense = oox, operational_expense = ads + oox,
             net_profit = gm - ads - oox]),
    PLCols   = {"gross_sales", "pre_invoice_deduction", "net_invoice_sales", "post_invoice_deduction",
                "net_sales", "manufacturing_cost_amt", "freight_cost_amt", "other_cost_amt", "cogs",
                "gross_margin", "ads_promotions", "other_operational_expense", "operational_expense", "net_profit"},
    Expanded = Table.ExpandRecordColumn(PL, "pl", PLCols),
    Final    = Table.SelectColumns(Expanded,
                   {"date", "fiscal_year", "customer_code", "product_code", "market", "sold_quantity"} & PLCols),
    TypedPL  = Table.TransformColumnTypes(Final, List.Transform(PLCols, each {_, Currency.Type}))
in
    TypedPL
