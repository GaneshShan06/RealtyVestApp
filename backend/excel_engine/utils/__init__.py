"""
excel_engine.utils
==================
Pure utility functions used across the calculation layers.

modules:
    irr         — IRR, equity multiple, and profit margin calculations
                  (wraps numpy-financial with edge-case handling)
    draw_curves — construction cost draw curve generators
                  (S-curve, linear, front-loaded, back-loaded, manual)
    date_utils  — date arithmetic helpers for building monthly time axes
                  (month_index, add_months, generate_month_labels, etc.)
"""
