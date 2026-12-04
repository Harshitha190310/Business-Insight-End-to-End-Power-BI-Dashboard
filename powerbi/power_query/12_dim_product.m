// Query: dim_product  (source: Excel)
// Cleaning: trim text, remove duplicate rows and duplicate product codes.

let
    Source   = Excel.Workbook(File.Contents(DataFolder & "\raw\excel\dimensions.xlsx"), null, true),
    Sheet    = Source{[Item = "dim_product", Kind = "Sheet"]}[Data],
    Promoted = Table.PromoteHeaders(Sheet, [PromoteAllScalars = true]),
    TextCols = {"product_code", "division", "segment", "category", "product", "variant"},
    Typed    = Table.TransformColumnTypes(Promoted, List.Transform(TextCols, each {_, type text})),
    Cleaned  = Table.TransformColumns(Typed, List.Transform(TextCols, each {_, fnCleanText, type text})),
    Distinct = Table.Distinct(Table.Distinct(Cleaned), {"product_code"})
in
    Distinct
