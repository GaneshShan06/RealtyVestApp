"""
excel_engine.layers
===================
Financial model calculation layers (0–5).

Each layer is a pure Python function that accepts a project configuration
and the outputs of the layer(s) below it, then returns a dict of monthly
cash flow arrays. No Excel writing happens here.

Layer order (strict — never skip or reorder):
    Layer 0: Unlevered project cash flows (asset level)
    Layer 1: Unlevered return metrics (IRR, EM, profit margin)
    Layer 2: Senior debt (land loan + construction loan)
    Layer 3: Mezzanine / preferred equity (optional)
    Layer 4: LP/GP equity waterfall
    Layer 5: Individual investor slices
"""
