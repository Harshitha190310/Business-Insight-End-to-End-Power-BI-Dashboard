// Query: dim_market  (source: Excel)

let
    Source   = Excel.Workbook(File.Contents(DataFolder & "\raw\excel\dimensions.xlsx"), null, true),
    Sheet    = Source{[Item = "dim_market", Kind = "Sheet"]}[Data],
    Promoted = Table.PromoteHeaders(Sheet, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                   {"market", type text}, {"sub_zone", type text}, {"region", type text}}),
    Cleaned  = Table.TransformColumns(Typed, {
                   {"market", fnCleanText, type text},
                   {"sub_zone", fnCleanText, type text},
                   {"region", fnCleanText, type text}}),
    Distinct = Table.Distinct(Cleaned, {"market"})
in
    Distinct
