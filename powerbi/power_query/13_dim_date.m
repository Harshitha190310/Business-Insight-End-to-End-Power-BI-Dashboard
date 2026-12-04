// Query: dim_date  (generated - one row per month)
// Fiscal year runs September -> August: Sep-2021 belongs to FY2022.

let
    StartDate = #date(2018, 9, 1),
    EndDate   = #date(2022, 8, 1),
    Months    = List.Generate(() => StartDate, each _ <= EndDate, each Date.AddMonths(_, 1)),
    Base      = Table.FromList(Months, Splitter.SplitByNothing(), {"date"}),
    Typed     = Table.TransformColumnTypes(Base, {{"date", type date}}),
    FY        = Table.AddColumn(Typed, "fiscal_year",
                    each Date.Year([date]) + (if Date.Month([date]) >= 9 then 1 else 0), Int64.Type),
    FYLabel   = Table.AddColumn(FY, "fy_label", each "FY" & Text.From([fiscal_year]), type text),
    FMonth    = Table.AddColumn(FYLabel, "fiscal_month_no",
                    each Number.Mod(Date.Month([date]) - 9 + 12, 12) + 1, Int64.Type),
    FQuarter  = Table.AddColumn(FMonth, "fiscal_quarter",
                    each "Q" & Text.From(Number.IntegerDivide([fiscal_month_no] - 1, 3) + 1), type text),
    MonthName = Table.AddColumn(FQuarter, "month_name", each Date.ToText([date], "MMM", "en-US"), type text)
in
    MonthName
