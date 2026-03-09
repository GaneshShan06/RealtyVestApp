"""
excel_engine.tabs
=================
Excel tab builder functions.

Each module contains a single build_{tab_name}_tab(wb, ...) function that
writes one worksheet into the provided openpyxl Workbook. Tab builders
consume pre-calculated layer data and config; they do not perform financial
calculations themselves.

Tab build order (must match this sequence):
    1. tab_cover       — project identity, confidentiality notice
    2. tab_config      — all user assumptions (blue input cells)
    3. tab_phase       — monthly cash flows per phase (the core tab)
    4. tab_consolidated — cross-phase sum tab (green cross-sheet links)
    5. tab_waterfall   — LP/GP distribution waterfall
    6. tab_sensitivity — 5×5 sensitivity grid with conditional formatting
    7. tab_dashboard   — executive summary (pulls from all other tabs)
    8. tab_outputs     — checks tab (Sources = Uses, formula error audit)
"""
