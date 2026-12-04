// Query: dim_customer  (source: Excel)
// Cleaning: trim / collapse spaces in text, map market names case-insensitively
// onto dim_market ("india " -> "India"), drop duplicate customer codes.

let
    Source   = Excel.Workbook(File.Contents(DataFolder & "\raw\excel\dimensions.xlsx"), null, true),
    Sheet    = Source{[Item = "dim_customer", Kind = "Sheet"]}[Data],
    Promoted = Table.PromoteHeaders(Sheet, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"customer_code", Int64.Type}, {"customer", type text}, {"platform", type text},
                   {"channel", type text}, {"market", type text}}),
    Cleaned  = Table.TransformColumns(Typed, {
                   {"customer", fnCleanText, type text},
                   {"platform", fnCleanText, type text},
                   {"channel", fnCleanText, type text},
                   {"market", each Text.Lower(fnCleanText(_)), type text}}),

    // canonical market names from dim_market, keyed by lower case
    Markets  = Table.AddColumn(
                   Table.RenameColumns(Table.SelectColumns(dim_market, {"market"}), {{"market", "market_canonical"}}),
                   "market_key", each Text.Lower([market_canonical]), type text),
    Joined   = Table.NestedJoin(Cleaned, {"market"}, Markets, {"market_key"}, "m", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "m", {"market_canonical"}),
    Replaced = Table.RenameColumns(Table.RemoveColumns(Expanded, {"market"}), {{"market_canonical", "market"}}),
    Distinct = Table.Distinct(Replaced, {"customer_code"})
in
    Distinct
