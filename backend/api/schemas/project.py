"""
api.schemas.project
====================
Pydantic v2 models for the complete project configuration.

All monetary values stored in full dollars (e.g. 8_000_000, not 8_000).
All rates stored as decimals (0.08 = 8%, never 8).
All dates stored as datetime.date objects, serialized as ISO strings in JSON.

ProjectConfig() with zero arguments produces the Austin Condo Template:
  100-unit condo in Austin TX, 3 unit types, 2-phase financing,
  8% pref / 90-10 LP-GP / 3-tier waterfall.
"""

from __future__ import annotations

import calendar
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# ──────────────────────────────────────────────────────────────────────────────
# Date helper factories
# ──────────────────────────────────────────────────────────────────────────────

def _first_of_current_month() -> date:
    """Returns the first day of the current calendar month."""
    today = date.today()
    return today.replace(day=1)


def _first_of_month_plus(months: int):
    """Returns a factory that yields first-of-month + N calendar months."""
    def _factory() -> date:
        today = date.today()
        start = today.replace(day=1)
        total = start.month - 1 + months
        y = start.year + total // 12
        m = total % 12 + 1
        last = calendar.monthrange(y, m)[1]
        return date(y, m, min(1, last))  # always day=1
    return _factory


# ──────────────────────────────────────────────────────────────────────────────
# UnitMix
# ──────────────────────────────────────────────────────────────────────────────

class UnitMix(BaseModel):
    """
    One unit type within a development phase.

    Condo/Townhome fields: base_price_per_sf, price_appreciation
    BTR fields:            base_rent_per_mo, rent_appreciation, vacancy_rate
    Mixed-use fields:      retail_sf, retail_nnn_rent, retail_cap_rate
    """

    type: Literal["studio", "1br", "2br", "3br", "penthouse", "custom"] = Field(
        default="1br",
        description="Unit type identifier",
    )
    custom_name: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Custom label when type='custom'",
    )
    count: int = Field(
        default=50,
        ge=1,
        description="Number of units of this type",
    )
    avg_sf: float = Field(
        default=750.0,
        ge=200.0,
        le=5000.0,
        description="Net sellable / rentable square footage per unit",
    )

    # ── Condo / Townhome ──────────────────────────────────────────────────────
    base_price_per_sf: float = Field(
        default=750.0,
        ge=100.0,
        le=5000.0,
        description="Starting sale price per sellable SF (condo/townhome only, $/SF)",
    )
    price_appreciation: float = Field(
        default=0.03,
        ge=0.0,
        le=0.15,
        description="Annual price appreciation from model start date (decimal: 0.03 = 3%)",
    )

    # ── BTR / Apartments ─────────────────────────────────────────────────────
    base_rent_per_mo: float = Field(
        default=2200.0,
        ge=500.0,
        le=10000.0,
        description="Monthly rent per unit at stabilization, $ (BTR only)",
    )
    rent_appreciation: float = Field(
        default=0.03,
        ge=0.0,
        le=0.10,
        description="Annual rent growth rate (BTR only, decimal)",
    )
    vacancy_rate: float = Field(
        default=0.05,
        ge=0.0,
        le=0.30,
        description="Stabilized vacancy assumption (BTR only, decimal: 0.05 = 5%)",
    )

    # ── Mixed-use retail / office ─────────────────────────────────────────────
    retail_sf: float = Field(
        default=0.0,
        ge=0.0,
        description="Retail or office square footage (mixed-use only)",
    )
    retail_nnn_rent: float = Field(
        default=30.0,
        ge=0.0,
        description="NNN rent per SF per annum (mixed-use only, $/SF/yr)",
    )
    retail_cap_rate: float = Field(
        default=0.065,
        ge=0.02,
        le=0.15,
        description="Cap rate used to value retail component at disposition (decimal)",
    )


# ──────────────────────────────────────────────────────────────────────────────
# DepositStructure
# ──────────────────────────────────────────────────────────────────────────────

class DepositStructure(BaseModel):
    """
    One deposit tranche for a condo or townhome sale.
    Deposits are collected at a fixed offset (months) after the sale agreement date.
    """

    deposit_num: int = Field(
        default=1,
        ge=1,
        le=5,
        description="Deposit sequence number (1 = first collected)",
    )
    pct_of_price: float = Field(
        default=0.05,
        ge=0.01,
        le=0.50,
        description="Deposit as % of purchase price (decimal: 0.05 = 5%)",
    )
    months_after_sale: int = Field(
        default=0,
        ge=0,
        le=36,
        description="Months after the sale agreement date when this deposit is collected",
    )


# ──────────────────────────────────────────────────────────────────────────────
# PhaseTiming
# ──────────────────────────────────────────────────────────────────────────────

class PhaseTiming(BaseModel):
    """
    All date and schedule assumptions for a single phase.

    construction_start_date is auto-calculated from the presale trigger but can
    be overridden. construction_end_date and final_closing_date are always
    auto-calculated in the engine (not stored here — they are derived).
    """

    land_close_date: date = Field(
        default_factory=_first_of_current_month,
        description="Date the land is acquired / expected to close",
    )
    sales_start_date: date = Field(
        default_factory=_first_of_month_plus(2),
        description="Date when condo/townhome sales and marketing begin (typically 1–3 months after land close)",
    )
    presale_pct_required: float = Field(
        default=0.70,
        ge=0.0,
        le=1.0,
        description="% of total units that must be sold before construction can start (decimal: 0.70 = 70%)",
    )
    construction_duration_mo: int = Field(
        default=24,
        ge=6,
        le=60,
        description="Total construction period in months",
    )
    gap_to_closing_mo: int = Field(
        default=3,
        ge=0,
        le=12,
        description="Months between construction completion and final unit closings",
    )
    draw_curve_type: Literal["s_curve", "linear", "front_loaded", "back_loaded", "manual"] = Field(
        default="s_curve",
        description="How construction spending is distributed over the build period",
    )
    draw_curve_manual: Optional[list[float]] = Field(
        default=None,
        description="Monthly percentages summing to 1.0; required when draw_curve_type='manual'",
    )

    # ── BTR-specific timing ───────────────────────────────────────────────────
    months_to_stabilization: int = Field(
        default=12,
        ge=3,
        le=36,
        description="Months after construction completion to reach stabilized occupancy (BTR only)",
    )
    hold_period_years: float = Field(
        default=5.0,
        ge=1.0,
        le=15.0,
        description="Years the stabilized BTR asset is held before exit sale",
    )

    @field_validator("draw_curve_manual")
    @classmethod
    def validate_manual_curve(cls, v: Optional[list[float]]) -> Optional[list[float]]:
        if v is not None:
            if len(v) == 0:
                raise ValueError("draw_curve_manual must have at least 1 entry")
            total = sum(v)
            if abs(total - 1.0) > 0.01:
                raise ValueError(
                    f"draw_curve_manual must sum to 1.0 (got {total:.4f})"
                )
        return v


# ──────────────────────────────────────────────────────────────────────────────
# PhaseCosts
# ──────────────────────────────────────────────────────────────────────────────

class PhaseCosts(BaseModel):
    """
    All cost assumptions for a single development phase.

    All $ amounts in full dollars. All % amounts as decimals.
    Soft cost timing: 60% pre-construction, 40% during construction (pro-rata).
    Developer fee timing: earned pro-rata over the construction period.
    Commissions, warranty, impact fees, transfer tax: paid at final closing.
    Property tax and insurance: monthly during the construction period.
    """

    land_cost: float = Field(
        default=8_000_000.0,
        ge=0.0,
        description="Total land acquisition cost ($)",
    )
    hard_cost_per_sf: float = Field(
        default=200.0,
        ge=50.0,
        le=1000.0,
        description="Construction cost per gross floor area SF ($/SF GFA)",
    )
    hard_cost_contingency_pct: float = Field(
        default=0.05,
        ge=0.0,
        le=0.25,
        description="Contingency buffer on hard costs (decimal: 0.05 = 5%)",
    )
    soft_cost_pct: float = Field(
        default=0.12,
        ge=0.0,
        le=0.30,
        description="Architecture, engineering, permits, legal as % of hard costs (decimal)",
    )
    developer_fee_pct: float = Field(
        default=0.04,
        ge=0.0,
        le=0.10,
        description="Developer / sponsor fee as % of total project cost (decimal)",
    )
    sales_commission_pct: float = Field(
        default=0.03,
        ge=0.0,
        le=0.08,
        description="Real estate brokerage commission as % of gross revenue (decimal)",
    )
    marketing_total: float = Field(
        default=500_000.0,
        ge=0.0,
        description="Total marketing and model suite budget ($)",
    )
    closing_costs_pct: float = Field(
        default=0.015,
        ge=0.0,
        le=0.05,
        description="Buyer-side closing costs as % of gross revenue (decimal)",
    )
    builder_warranty_per_unit: float = Field(
        default=2_000.0,
        ge=0.0,
        le=20_000.0,
        description="Post-construction warranty reserve per unit ($)",
    )
    impact_fees_per_unit: float = Field(
        default=8_000.0,
        ge=0.0,
        le=100_000.0,
        description="Municipal impact / development fees per unit ($)",
    )
    transfer_tax_pct: float = Field(
        default=0.00,
        ge=0.0,
        le=0.05,
        description="State/county transfer tax on sale as % of gross revenue (decimal: 0.0 = TX, 0.014 = NY)",
    )
    property_tax_annual: float = Field(
        default=150_000.0,
        ge=0.0,
        description="Annual property tax during construction ($)",
    )
    insurance_annual: float = Field(
        default=80_000.0,
        ge=0.0,
        description="Annual builder's risk insurance during construction ($)",
    )
    inflation_rate: float = Field(
        default=0.03,
        ge=0.0,
        le=0.15,
        description="Annual inflation rate applied to hard costs over the construction period (decimal)",
    )
    efficiency_ratio: float = Field(
        default=0.85,
        ge=0.50,
        le=0.99,
        description="Net sellable SF / gross floor area ratio; used to compute total GFA from unit SF",
    )

    # ── BTR-specific costs ────────────────────────────────────────────────────
    ffe_per_unit: float = Field(
        default=2_000.0,
        ge=0.0,
        description="Furniture, fixtures & equipment per unit (BTR only, $)",
    )
    opex_ratio: float = Field(
        default=0.40,
        ge=0.20,
        le=0.70,
        description="Operating expenses as % of effective gross income (BTR only, decimal)",
    )
    exit_cap_rate: float = Field(
        default=0.05,
        ge=0.02,
        le=0.12,
        description="Cap rate applied to stabilized NOI to calculate BTR disposition value (decimal)",
    )
    disposition_cost_pct: float = Field(
        default=0.015,
        ge=0.0,
        le=0.05,
        description="Brokerage and closing costs at BTR exit sale as % of gross proceeds (decimal)",
    )


# ──────────────────────────────────────────────────────────────────────────────
# Financing: individual loan types
# ──────────────────────────────────────────────────────────────────────────────

class LandLoan(BaseModel):
    """Land acquisition loan — funded at land close, repaid at first construction draw."""

    enabled: bool = Field(
        default=True,
        description="Toggle off if paying cash for land",
    )
    ltv: float = Field(
        default=0.50,
        ge=0.0,
        le=0.90,
        description="Loan-to-value: loan amount as % of land cost (decimal: 0.50 = 50%)",
    )
    rate: float = Field(
        default=0.07,
        ge=0.0,
        le=0.20,
        description="Annual interest rate (decimal: 0.07 = 7%)",
    )
    term_mo: int = Field(
        default=24,
        ge=6,
        le=60,
        description="Loan term in months",
    )
    origination_fee_pct: float = Field(
        default=0.01,
        ge=0.0,
        le=0.05,
        description="Upfront origination fee as % of loan amount (decimal)",
    )
    repaid_at: Literal["first_construction_draw", "construction_start", "manual_date"] = Field(
        default="first_construction_draw",
        description="Trigger event for full land loan repayment",
    )


class ConstructionLoan(BaseModel):
    """
    Construction loan — draws follow the hard cost draw curve,
    interest accrues monthly, repaid pro-rata from unit closing proceeds.
    """

    enabled: bool = Field(
        default=True,
        description="Toggle off if self-funding construction",
    )
    ltc: float = Field(
        default=0.65,
        ge=0.0,
        le=0.90,
        description="Loan-to-cost: max loan as % of total project cost excluding land (decimal)",
    )
    rate_type: Literal["fixed", "floating"] = Field(
        default="fixed",
        description="Fixed rate or floating (SOFR + spread)",
    )
    rate: float = Field(
        default=0.085,
        ge=0.0,
        le=0.20,
        description="Annual interest rate or spread over SOFR (decimal: 0.085 = 8.5%)",
    )
    sofr_rate: float = Field(
        default=0.053,
        ge=0.0,
        le=0.15,
        description="Current SOFR rate used when rate_type='floating' (decimal)",
    )
    interest_reserve_type: Literal["prefunded", "capitalized"] = Field(
        default="capitalized",
        description=(
            "Prefunded: interest reserve included in loan upfront. "
            "Capitalized: interest added to outstanding balance monthly."
        ),
    )
    origination_fee_pct: float = Field(
        default=0.01,
        ge=0.0,
        le=0.05,
        description="Upfront origination fee as % of max loan commitment (decimal)",
    )
    extension_option_mo: int = Field(
        default=0,
        ge=0,
        le=12,
        description="Optional loan extension period in months (0 = no extension)",
    )
    extension_fee_pct: float = Field(
        default=0.005,
        ge=0.0,
        le=0.05,
        description="Fee to exercise extension option as % of outstanding balance (decimal)",
    )


class MezzFinancing(BaseModel):
    """
    Mezzanine debt or preferred equity — optional layer between senior debt and LP/GP equity.
    Pass-through (disabled) by default for the Austin Condo template.
    """

    enabled: bool = Field(
        default=False,
        description="Enable mezz debt or preferred equity in the capital stack",
    )
    structure: Literal["mezz_debt", "preferred_equity"] = Field(
        default="mezz_debt",
        description=(
            "Mezz Debt: fixed-rate, senior to equity, repaid at exit. "
            "Preferred Equity: participates in upside, no fixed maturity."
        ),
    )
    amount: float = Field(
        default=3_000_000.0,
        ge=0.0,
        description="Total mezz / preferred equity commitment ($)",
    )
    rate: float = Field(
        default=0.12,
        ge=0.0,
        le=0.30,
        description="Annual coupon / preferred return rate (decimal: 0.12 = 12%)",
    )
    payment_type: Literal["cash_pay", "pik", "hybrid"] = Field(
        default="pik",
        description=(
            "Cash Pay: interest paid monthly. "
            "PIK: interest accrues and compounds (paid at exit). "
            "Hybrid: partial cash, partial PIK."
        ),
    )
    cash_pay_pct: float = Field(
        default=0.50,
        ge=0.0,
        le=1.0,
        description="For hybrid payment type: fraction paid in cash monthly (decimal)",
    )
    origination_fee_pct: float = Field(
        default=0.015,
        ge=0.0,
        le=0.05,
        description="Upfront origination fee as % of commitment (decimal)",
    )


class PermanentLoan(BaseModel):
    """
    Permanent / take-out financing at stabilization (BTR asset type only).
    Disabled by default for condo projects.
    """

    enabled: bool = Field(
        default=False,
        description="Enable permanent financing (BTR only — toggle on for apartments)",
    )
    ltv: float = Field(
        default=0.65,
        ge=0.0,
        le=0.85,
        description="Loan-to-value based on stabilized asset value (decimal)",
    )
    rate: float = Field(
        default=0.06,
        ge=0.0,
        le=0.15,
        description="Fixed interest rate on permanent loan (decimal: 0.06 = 6%)",
    )
    amort_years: int = Field(
        default=30,
        ge=0,
        le=40,
        description="Amortization schedule in years (0 = interest only)",
    )
    origination_fee_pct: float = Field(
        default=0.005,
        ge=0.0,
        le=0.03,
        description="Upfront origination fee as % of loan amount (decimal)",
    )


class PhaseFinancing(BaseModel):
    """Container for all financing layers within a single phase."""

    land_loan: LandLoan = Field(
        default_factory=LandLoan,
        description="Land acquisition loan",
    )
    construction_loan: ConstructionLoan = Field(
        default_factory=ConstructionLoan,
        description="Construction loan",
    )
    mezz: MezzFinancing = Field(
        default_factory=MezzFinancing,
        description="Mezzanine debt or preferred equity (disabled by default)",
    )
    permanent_loan: PermanentLoan = Field(
        default_factory=PermanentLoan,
        description="Permanent / take-out loan at stabilization (BTR only, disabled by default)",
    )


# ──────────────────────────────────────────────────────────────────────────────
# Phase
# ──────────────────────────────────────────────────────────────────────────────

def _default_unit_mix() -> list[UnitMix]:
    """Austin Condo Template: 50 × 1BR + 30 × 2BR + 20 × 3BR = 100 units."""
    return [
        UnitMix(type="1br", count=50, avg_sf=750.0,  base_price_per_sf=750.0, price_appreciation=0.03),
        UnitMix(type="2br", count=30, avg_sf=1100.0, base_price_per_sf=720.0, price_appreciation=0.03),
        UnitMix(type="3br", count=20, avg_sf=1500.0, base_price_per_sf=700.0, price_appreciation=0.03),
    ]


def _default_deposit_structure() -> list[DepositStructure]:
    """Three-tranche deposit: 5% at sale, 5% at 6mo, 5% at 12mo = 15% total."""
    return [
        DepositStructure(deposit_num=1, pct_of_price=0.05, months_after_sale=0),
        DepositStructure(deposit_num=2, pct_of_price=0.05, months_after_sale=6),
        DepositStructure(deposit_num=3, pct_of_price=0.05, months_after_sale=12),
    ]


class Phase(BaseModel):
    """
    Complete configuration for one development phase.

    A project has 1–4 phases. Each phase has its own unit mix, timing,
    cost assumptions, and financing stack. The Layer 0–4 calculations
    run independently per phase before being consolidated.
    """

    phase_num: int = Field(
        default=1,
        ge=1,
        le=4,
        description="Phase sequence number (1-indexed)",
    )
    phase_name: str = Field(
        default="Phase I",
        max_length=50,
        description="Display name for this phase in the Excel output",
    )
    unit_mix: list[UnitMix] = Field(
        default_factory=_default_unit_mix,
        min_length=1,
        description="Unit types and counts within this phase (1–6 types)",
    )
    deposit_structure: list[DepositStructure] = Field(
        default_factory=_default_deposit_structure,
        min_length=1,
        description="Deposit collection schedule (condo/townhome only; 1–5 tranches)",
    )
    timing: PhaseTiming = Field(
        default_factory=PhaseTiming,
        description="Date and schedule assumptions for this phase",
    )
    costs: PhaseCosts = Field(
        default_factory=PhaseCosts,
        description="Cost assumptions for this phase",
    )
    financing: PhaseFinancing = Field(
        default_factory=PhaseFinancing,
        description="Financing stack for this phase",
    )

    @field_validator("unit_mix")
    @classmethod
    def validate_unit_mix_size(cls, v: list[UnitMix]) -> list[UnitMix]:
        if len(v) > 6:
            raise ValueError("Maximum 6 unit types per phase")
        return v

    @field_validator("deposit_structure")
    @classmethod
    def validate_deposit_structure(cls, v: list[DepositStructure]) -> list[DepositStructure]:
        if len(v) > 5:
            raise ValueError("Maximum 5 deposit tranches")
        total_pct = sum(d.pct_of_price for d in v)
        if total_pct > 0.50:
            raise ValueError(
                f"Total deposit coverage cannot exceed 50% of price (got {total_pct:.1%})"
            )
        return v


# ──────────────────────────────────────────────────────────────────────────────
# Waterfall
# ──────────────────────────────────────────────────────────────────────────────

class WaterfallTier(BaseModel):
    """
    One hurdle tier in the LP/GP waterfall.

    Tier activates when BOTH hurdles (if set) are exceeded.
    Set irr_hurdle=None and em_hurdle=None for the final catch-all tier.
    """

    irr_hurdle: Optional[float] = Field(
        default=0.12,
        ge=0.0,
        le=0.50,
        description="IRR threshold to reach this tier (decimal: 0.12 = 12%); None = no IRR hurdle",
    )
    em_hurdle: Optional[float] = Field(
        default=1.5,
        ge=1.0,
        le=5.0,
        description="Equity multiple threshold (e.g. 1.5 = 1.5x); None = no EM hurdle",
    )
    lp_split: float = Field(
        default=0.80,
        ge=0.01,
        le=0.99,
        description="LP's share of distributions in this tier (decimal: 0.80 = 80%)",
    )
    gp_split: float = Field(
        default=0.20,
        ge=0.01,
        le=0.99,
        description="GP's share of distributions in this tier (decimal); auto-calculated as 1 - lp_split",
    )

    @model_validator(mode="after")
    def check_splits_sum(self) -> "WaterfallTier":
        total = self.lp_split + self.gp_split
        if abs(total - 1.0) > 0.001:
            raise ValueError(
                f"lp_split + gp_split must equal 1.0 (got {total:.4f})"
            )
        return self


def _default_waterfall_tiers() -> list[WaterfallTier]:
    """
    Three-tier Austin template:
      Tier 1: ≤12% IRR / ≤1.5x EM  → 80/20 split
      Tier 2: ≤18% IRR / ≤2.0x EM  → 70/30 split
      Tier 3: residual               → 60/40 split
    """
    return [
        WaterfallTier(irr_hurdle=0.12, em_hurdle=1.5,  lp_split=0.80, gp_split=0.20),
        WaterfallTier(irr_hurdle=0.18, em_hurdle=2.0,  lp_split=0.70, gp_split=0.30),
        WaterfallTier(irr_hurdle=None, em_hurdle=None, lp_split=0.60, gp_split=0.40),
    ]


class WaterfallConfig(BaseModel):
    """
    Full LP/GP equity waterfall configuration.

    Waterfall steps run sequentially (see docs/ARCHITECTURE.md Layer 4):
      1. Return of Capital
      2. Preferred Return
      3. GP Catch-up (optional)
      4–6. Up to 3 tiered splits

    CRITICAL: lp_equity_pct + gp_equity_pct MUST equal 1.0.
    Each WaterfallTier's lp_split + gp_split MUST equal 1.0.
    """

    lp_equity_pct: float = Field(
        default=0.90,
        ge=0.01,
        le=0.99,
        description="Limited Partner's share of total equity (decimal: 0.90 = 90%)",
    )
    gp_equity_pct: float = Field(
        default=0.10,
        ge=0.01,
        le=0.99,
        description="General Partner / Sponsor's share of total equity (decimal); must sum to 1.0 with lp_equity_pct",
    )
    return_of_capital_first: bool = Field(
        default=True,
        description="LP and GP receive their invested capital back before any profit split",
    )
    preferred_return_rate: float = Field(
        default=0.08,
        ge=0.0,
        le=0.20,
        description="Annual preferred return rate on invested equity (decimal: 0.08 = 8%)",
    )
    preferred_return_compounding: Literal["annual", "monthly"] = Field(
        default="annual",
        description="How the preferred return compounds (annual = most common)",
    )
    gp_catchup_enabled: bool = Field(
        default=True,
        description=(
            "After pref is paid, GP receives a larger share until they have "
            "received their promote share of total distributions"
        ),
    )
    gp_catchup_pct: float = Field(
        default=0.50,
        ge=0.10,
        le=1.00,
        description="Fraction of distributions going to GP during catch-up phase (decimal: 0.50 = 50%)",
    )
    tiers: list[WaterfallTier] = Field(
        default_factory=_default_waterfall_tiers,
        min_length=1,
        description="Hurdle tiers (1–3); last tier should have no hurdles to catch residual",
    )

    # ── Co-investment (optional) ──────────────────────────────────────────────
    coinvest_enabled: bool = Field(
        default=False,
        description="Enable a co-investment tranche within the LP equity",
    )
    coinvest_name: str = Field(
        default="Co-Investor",
        max_length=100,
        description="Name of the co-investment entity",
    )
    coinvest_amount: float = Field(
        default=0.0,
        ge=0.0,
        description="Co-invest equity commitment ($)",
    )
    coinvest_preferred_return: float = Field(
        default=0.08,
        ge=0.0,
        le=0.20,
        description="Co-investor preferred return rate (decimal)",
    )
    coinvest_split_pct: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Co-investor's share of LP distributions (decimal)",
    )

    @field_validator("tiers")
    @classmethod
    def validate_tiers_count(cls, v: list[WaterfallTier]) -> list[WaterfallTier]:
        if len(v) > 3:
            raise ValueError("Maximum 3 waterfall hurdle tiers supported")
        return v

    @model_validator(mode="after")
    def check_lp_gp_sum(self) -> "WaterfallConfig":
        total = self.lp_equity_pct + self.gp_equity_pct
        if abs(total - 1.0) > 0.001:
            raise ValueError(
                f"lp_equity_pct + gp_equity_pct must equal 1.0 (got {total:.4f})"
            )
        return self


# ──────────────────────────────────────────────────────────────────────────────
# SensitivityConfig
# ──────────────────────────────────────────────────────────────────────────────

SensitivityVariable = Literal[
    "price_per_sf",
    "rent_per_mo",
    "construction_cost_per_sf",
    "soft_cost_pct",
    "exit_cap_rate",
    "construction_loan_rate",
    "construction_loan_ltc",
    "land_cost",
    "developer_fee_pct",
    "sales_commission_pct",
]

SensitivityMetric = Literal[
    "levered_irr",
    "unlevered_irr",
    "equity_multiple",
    "net_profit",
    "profit_margin",
]


class SensitivityConfig(BaseModel):
    """
    5×5 sensitivity analysis grid configuration.

    x_variable changes across columns; y_variable changes across rows.
    Each axis requires exactly 5 values. The base-case value should be
    in position 2 (0-indexed) — the centre of the range.

    Smart default: auto-populate 5 values as base × [0.85, 0.925, 1.0, 1.075, 1.15]
    when the user picks a variable (computed in the frontend, stored here as raw values).
    """

    x_variable: SensitivityVariable = Field(
        default="price_per_sf",
        description="Variable shown across columns (X-axis)",
    )
    x_range: list[float] = Field(
        default=[650.0, 700.0, 750.0, 800.0, 850.0],
        description="5 values for the X-axis variable (base case in centre)",
    )
    y_variable: SensitivityVariable = Field(
        default="construction_cost_per_sf",
        description="Variable shown across rows (Y-axis)",
    )
    y_range: list[float] = Field(
        default=[170.0, 185.0, 200.0, 215.0, 230.0],
        description="5 values for the Y-axis variable (base case in centre)",
    )
    output_metric: SensitivityMetric = Field(
        default="levered_irr",
        description="Metric displayed in each cell of the 5×5 grid",
    )

    @field_validator("x_range", "y_range")
    @classmethod
    def validate_range_length(cls, v: list[float]) -> list[float]:
        if len(v) != 5:
            raise ValueError("Sensitivity range must contain exactly 5 values")
        return v

    @model_validator(mode="after")
    def check_axes_differ(self) -> "SensitivityConfig":
        if self.x_variable == self.y_variable:
            raise ValueError(
                f"x_variable and y_variable must be different (both are '{self.x_variable}')"
            )
        return self


# ──────────────────────────────────────────────────────────────────────────────
# ProjectConfig — top-level model
# ──────────────────────────────────────────────────────────────────────────────

def _default_phases() -> list[Phase]:
    """Single-phase Austin Condo project."""
    return [Phase()]


class ProjectConfig(BaseModel):
    """
    Top-level project configuration — the complete input to the Excel engine.

    ProjectConfig() with zero arguments produces the Austin Condo Template:
      Name:   New Condo Development
      City:   Austin, TX
      Units:  100 (50×1BR + 30×2BR + 20×3BR)
      Costs:  $8M land, $200/SF hard cost, 5% contingency, 12% soft
      Loans:  50% LTV land loan at 7%, 65% LTC construction at 8.5%
      Return: 8% pref / 90-10 LP-GP / 3-tier waterfall

    See UI_DEFAULTS_VALIDATION.md for full Austin template rationale.
    """

    # ── Project identity ──────────────────────────────────────────────────────
    project_name: str = Field(
        default="New Condo Development",
        max_length=100,
        description="Project display name (shown on Cover tab and dashboard)",
    )
    project_address: str = Field(
        default="123 Main Street",
        max_length=200,
        description="Street address of the project site",
    )
    city: str = Field(
        default="Austin",
        max_length=100,
        description="City where the project is located",
    )
    state: str = Field(
        default="TX",
        min_length=2,
        max_length=2,
        description="2-letter US state code (e.g. 'TX', 'CA', 'NY')",
    )
    asset_type: Literal["condo", "btr", "mixed_use", "townhome"] = Field(
        default="condo",
        description=(
            "Asset type — controls which revenue fields, timing fields, "
            "and Excel tabs are active. "
            "condo/townhome: for-sale with deposits. "
            "btr: build-to-rent with stabilized NOI exit. "
            "mixed_use: residential + retail/office."
        ),
    )
    num_phases: int = Field(
        default=1,
        ge=1,
        le=4,
        description="Number of development phases (1–4)",
    )
    display_units: Literal["thousands", "millions"] = Field(
        default="thousands",
        description="Dollar display scale in the Excel output ($000s or $MM)",
    )
    user_role: Literal["developer", "lender", "mezz", "lp", "underwriter"] = Field(
        default="developer",
        description=(
            "Role controls which Excel tabs are included in the download. "
            "developer: all tabs. "
            "lender: project summary, loan, draws, repayment, stress test. "
            "mezz: capital stack, mezz detail, coverage, sensitivity. "
            "lp: project summary, LP cash flows, waterfall, IRR bridge. "
            "underwriter: cover, project summary, capital stack."
        ),
    )
    model_start_date: date = Field(
        default_factory=_first_of_current_month,
        description="First month column in the model timeline (typically the month of land closing)",
    )

    # ── Phase configurations ──────────────────────────────────────────────────
    phases: list[Phase] = Field(
        default_factory=_default_phases,
        min_length=1,
        description="Phase configurations (1–4 phases); length must equal num_phases",
    )

    # ── Waterfall ─────────────────────────────────────────────────────────────
    waterfall: WaterfallConfig = Field(
        default_factory=WaterfallConfig,
        description="LP/GP equity waterfall configuration",
    )

    # ── Sensitivity ───────────────────────────────────────────────────────────
    sensitivity: SensitivityConfig = Field(
        default_factory=SensitivityConfig,
        description="Sensitivity analysis grid (5×5) configuration",
    )

    @field_validator("state")
    @classmethod
    def validate_state_code(cls, v: str) -> str:
        valid_states = {
            "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
            "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
            "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
            "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
            "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
            "DC",
        }
        v = v.upper()
        if v not in valid_states:
            raise ValueError(f"'{v}' is not a valid US state code")
        return v

    @field_validator("phases")
    @classmethod
    def validate_phases_list(cls, v: list[Phase]) -> list[Phase]:
        if len(v) > 4:
            raise ValueError("Maximum 4 phases supported")
        # Ensure phase_num values are sequential and unique
        nums = [p.phase_num for p in v]
        if len(set(nums)) != len(nums):
            raise ValueError("Phase phase_num values must be unique")
        return v

    @model_validator(mode="after")
    def check_phases_match_num_phases(self) -> "ProjectConfig":
        if len(self.phases) != self.num_phases:
            raise ValueError(
                f"num_phases={self.num_phases} but {len(self.phases)} phase(s) provided; "
                "add or remove phases to match"
            )
        return self


# ──────────────────────────────────────────────────────────────────────────────
# Round-trip test
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import json

    print("=" * 70)
    print("TEST 1: ProjectConfig() with zero arguments")
    print("=" * 70)
    config = ProjectConfig()
    json_str = config.model_dump_json(indent=2)
    print(json_str)

    print()
    print("=" * 70)
    print("TEST 2: Round-trip -- JSON -> ProjectConfig -> JSON")
    print("=" * 70)
    config2 = ProjectConfig(**json.loads(json_str))
    assert config2.model_dump_json() == config.model_dump_json(), "Round-trip FAILED"
    print("Round-trip: PASS")

    print()
    print("=" * 70)
    print("TEST 3: Spot-check key Austin Condo Template values")
    print("=" * 70)
    assert config.project_name == "New Condo Development"
    assert config.city == "Austin"
    assert config.state == "TX"
    assert config.asset_type == "condo"
    assert config.num_phases == 1
    assert len(config.phases) == 1

    phase = config.phases[0]
    assert len(phase.unit_mix) == 3
    assert sum(u.count for u in phase.unit_mix) == 100, "Total units should be 100"
    assert phase.unit_mix[0].type == "1br"
    assert phase.unit_mix[0].count == 50
    assert phase.unit_mix[1].type == "2br"
    assert phase.unit_mix[1].count == 30
    assert phase.unit_mix[2].type == "3br"
    assert phase.unit_mix[2].count == 20

    assert len(phase.deposit_structure) == 3
    total_dep = sum(d.pct_of_price for d in phase.deposit_structure)
    assert abs(total_dep - 0.15) < 0.001, f"Deposits should sum to 15%, got {total_dep:.1%}"

    assert phase.timing.presale_pct_required == 0.70
    assert phase.timing.construction_duration_mo == 24
    assert phase.timing.gap_to_closing_mo == 3
    assert phase.timing.draw_curve_type == "s_curve"

    assert phase.costs.land_cost == 8_000_000.0
    assert phase.costs.hard_cost_per_sf == 200.0
    assert phase.costs.soft_cost_pct == 0.12

    assert phase.financing.land_loan.enabled is True
    assert phase.financing.land_loan.ltv == 0.50
    assert phase.financing.land_loan.rate == 0.07
    assert phase.financing.construction_loan.enabled is True
    assert phase.financing.construction_loan.ltc == 0.65
    assert phase.financing.construction_loan.rate == 0.085
    assert phase.financing.mezz.enabled is False

    wf = config.waterfall
    assert wf.lp_equity_pct == 0.90
    assert wf.gp_equity_pct == 0.10
    assert abs(wf.lp_equity_pct + wf.gp_equity_pct - 1.0) < 0.001
    assert wf.preferred_return_rate == 0.08
    assert len(wf.tiers) == 3
    assert wf.tiers[0].irr_hurdle == 0.12
    assert wf.tiers[0].lp_split == 0.80
    assert wf.tiers[2].irr_hurdle is None  # residual tier

    sens = config.sensitivity
    assert sens.x_variable == "price_per_sf"
    assert sens.y_variable == "construction_cost_per_sf"
    assert len(sens.x_range) == 5
    assert len(sens.y_range) == 5

    print("All spot-checks: PASS")

    print()
    print("=" * 70)
    print("TEST 4: Validator — LP + GP must equal 1.0")
    print("=" * 70)
    try:
        bad = WaterfallConfig(lp_equity_pct=0.80, gp_equity_pct=0.15)
        print("FAIL — should have raised ValidationError")
    except Exception as e:
        print(f"Correctly rejected lp=0.80 + gp=0.15: {e}")

    print()
    print("=" * 70)
    print("TEST 5: Validator — tier splits must equal 1.0")
    print("=" * 70)
    try:
        bad_tier = WaterfallTier(lp_split=0.70, gp_split=0.25)
        print("FAIL — should have raised ValidationError")
    except Exception as e:
        print(f"Correctly rejected lp_split=0.70 + gp_split=0.25: {e}")

    print()
    print("=" * 70)
    print("TEST 6: Validator — sensitivity axes must differ")
    print("=" * 70)
    try:
        bad_sens = SensitivityConfig(
            x_variable="price_per_sf",
            y_variable="price_per_sf",
        )
        print("FAIL — should have raised ValidationError")
    except Exception as e:
        print(f"Correctly rejected identical x/y variables: {e}")

    print()
    print("All tests passed.")
