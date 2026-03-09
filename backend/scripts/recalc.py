"""
scripts.recalc
===============
Post-generation formula verification script.

Opens a generated .xlsx file using LibreOffice in headless mode (or openpyxl
data_only mode as a fallback), forces a full recalculation, and scans every
cell for formula errors.

Usage:
    python scripts/recalc.py path/to/model.xlsx

Returns JSON to stdout:
    {"status": "success", "total_errors": 0, "errors": []}
    {"status": "failure", "total_errors": N, "errors": [{"sheet": ..., "cell": ..., "value": ...}]}

Exit codes:
    0 — no formula errors found
    1 — one or more formula errors found

Error values detected:
    #REF!, #DIV/0!, #VALUE!, #NAME?, #NULL!, #NUM!, #N/A

Note: openpyxl cannot recalculate formulas natively. For a full recalc,
LibreOffice must be installed on the server:
    libreoffice --headless --calc --infilter="Calc MS Excel 2007 XML"
                --convert-to xlsx path/to/model.xlsx

If LibreOffice is not available, the script falls back to scanning for
formula error strings in cell values (catches errors from a prior save
but cannot force recalculation of new formulas).
"""
