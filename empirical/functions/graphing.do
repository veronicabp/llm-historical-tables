capture program drop export_pdfpng
program define export_pdfpng
    // Define the required parameters
    args graphname

    // Check if the graphname is provided
    if "`graphname'" == "" {
        display as error "Error: You must provide a graph name."
        exit 198
    }

    // Export to PNG
    graph export "`graphname'.png", as(png) replace
    display as text "Graph exported to `graphname'.png"

    // Export to PDF
    graph export "`graphname'.pdf", as(pdf) replace
    display as text "Graph exported to `graphname'.pdf"
end
