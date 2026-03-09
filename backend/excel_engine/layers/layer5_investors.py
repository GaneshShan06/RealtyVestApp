"""
excel_engine.layers.layer5_investors
=====================================
Layer 5: Individual investor slices.

Public function:
    calculate_layer5(layer4, investor_config) -> dict

Splits LP and GP proceeds among individual investors by contribution percentage.

LP side:
    - Each LP co-investor receives (their_contribution / total_lp_equity) * lp_total
    - IRR and EM calculated per investor using their cash flow slice

GP side:
    - Developer receives developer_gp_pct * gp_total
    - JV partner (if applicable) receives jv_pct * gp_total
    - Each co-GP gets their pro-rata share of the GP promote

Returns:
    lp_investors    — list of {name, contribution, pct, distributions, irr, em}
    gp_investors    — list of {name, contribution, pct, distributions, irr, em}

Note: Layer 5 is optional for V1. If investor_config is None or empty,
this layer is a pass-through that returns Layer 4 totals unchanged.
"""
