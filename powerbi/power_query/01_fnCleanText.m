// Function: fnCleanText
// Trims, removes non-printable characters and collapses repeated spaces.
// "  Apex  Electronics " -> "Apex Electronics"

(value as nullable text) as nullable text =>
    if value = null then
        null
    else
        Text.Combine(
            List.Select(Text.Split(Text.Trim(Text.Clean(value)), " "), each _ <> ""),
            " "
        )
