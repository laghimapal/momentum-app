from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx
from datetime import datetime, timedelta

print("🔥 NEW BACKEND FILE IS RUNNING 🔥")
app = FastAPI()

# ==============================
# CONFIG
# ==============================
FRED_API_KEY = "b9649ce597b9202462273da88645ca65"
FRED_URL = "https://api.stlouisfed.org/fred/series/observations"

# ==============================
# DATA MODELS
# ==============================
class AssetData(BaseModel):
    cash: float
    bonds: float
    equities: float
    retirement_accounts: float

class LiabilityData(BaseModel):
    fixed_mortgage: float
    variable_debt: float
    student_loans: float
    remaining_years: int
    mortgage_rate: float
    variable_rate: float
    student_loan_rate: float

class FinancialProfile(BaseModel):
    assets: AssetData
    liabilities: LiabilityData

# ==============================
# FRED FETCH FUNCTIONS
# ==============================
async def fetch_fred_latest(series_id: str):
    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "sort_order": "desc",
        "limit": 10
    }
    async with httpx.AsyncClient() as client:
        response = await client.get(FRED_URL, params=params)
        if response.status_code != 200:
            raise HTTPException(status_code=502, detail=f"FRED error for {series_id}")
        data = response.json()
        for obs in data.get("observations", []):
            val = obs.get("value")
            if val and val != ".":
                return float(val) / 100
    raise HTTPException(status_code=500, detail=f"No valid data for {series_id}")

async def fetch_fred_1y_ago(series_id: str):
    one_year_ago = (datetime.today() - timedelta(days=365)).strftime("%Y-%m-%d")
    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "observation_start": one_year_ago,
        "sort_order": "asc",
        "limit": 5
    }
    async with httpx.AsyncClient() as client:
        response = await client.get(FRED_URL, params=params)
        if response.status_code != 200:
            raise HTTPException(status_code=502, detail=f"FRED historical error {series_id}")
        data = response.json()
        for obs in data.get("observations", []):
            val = obs.get("value")
            if val and val != ".":
                return float(val) / 100
    raise HTTPException(status_code=500, detail=f"No historical data for {series_id}")

# ==============================
# FINANCIAL CALCULATIONS
# ==============================
def mortgage_payment(principal, annual_rate, years):
    if principal <= 0:
        return 0
    r = annual_rate / 12
    n = years * 12
    if r == 0:
        return principal / n
    return principal * (r * (1 + r)**n) / ((1 + r)**n - 1)

def bond_price_change(duration, convexity, rate_change):
    return -duration * rate_change + 0.5 * convexity * (rate_change ** 2)

# ==============================
# MAIN ENDPOINT
# ==============================
@app.post("/analyze_financial_profile")
async def analyze(profile: FinancialProfile):

    # 1️⃣ Fetch Macro Data
    try:
        ten_year_now = await fetch_fred_latest("DGS10")
        ten_year_1y = await fetch_fred_1y_ago("DGS10")
        fed_now = await fetch_fred_latest("FEDFUNDS")
        fed_1y = await fetch_fred_1y_ago("FEDFUNDS")
        inflation_now = await fetch_fred_latest("CPIAUCSL")
        unemployment = await fetch_fred_latest("UNRATE")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    rate_shift = ten_year_now - ten_year_1y
    fed_shift = fed_now - fed_1y

    # 2️⃣ Asset Impact
    bond_impact_pct = bond_price_change(6, 30, rate_shift)
    equity_impact_pct = -4 * rate_shift

    bond_delta = profile.assets.bonds * bond_impact_pct
    equity_delta = profile.assets.equities * equity_impact_pct
    retirement_delta = profile.assets.retirement_accounts * equity_impact_pct

    total_assets = (
        profile.assets.cash +
        profile.assets.bonds +
        profile.assets.equities +
        profile.assets.retirement_accounts
    )
    asset_delta = bond_delta + equity_delta + retirement_delta

    # 3️⃣ Liability Impact
    old_variable_payment = mortgage_payment(
        profile.liabilities.variable_debt,
        profile.liabilities.variable_rate,
        profile.liabilities.remaining_years
    )
    new_variable_payment = mortgage_payment(
        profile.liabilities.variable_debt,
        profile.liabilities.variable_rate + fed_shift,
        profile.liabilities.remaining_years
    )
    variable_payment_increase = new_variable_payment - old_variable_payment

    old_student_payment = mortgage_payment(
        profile.liabilities.student_loans,
        profile.liabilities.student_loan_rate,
        profile.liabilities.remaining_years
    )
    new_student_payment = mortgage_payment(
        profile.liabilities.student_loans,
        profile.liabilities.student_loan_rate + fed_shift,
        profile.liabilities.remaining_years
    )
    student_payment_increase = new_student_payment - old_student_payment

    total_payment_increase = variable_payment_increase + student_payment_increase

    # 4️⃣ Inflation Adjustment
    real_asset_delta = asset_delta - (inflation_now * total_assets)

    # 5️⃣ Risk Score
    total_liabilities = (
        profile.liabilities.fixed_mortgage +
        profile.liabilities.variable_debt +
        profile.liabilities.student_loans
    )
    debt_ratio = total_liabilities / total_assets if total_assets > 0 else 0
    macro_stress = abs(rate_shift) * 10
    labor_risk = unemployment
    risk_score = min(100, (debt_ratio * 40) + (macro_stress * 30) + (labor_risk * 30))
    if risk_score > 70:
        risk_level = "High"
    elif risk_score > 40:
        risk_level = "Moderate"
    else:
        risk_level = "Low"

    # 6️⃣ Return Results (with individual deltas for frontend charts)
    return {
        "macroEnvironment": {
            "tenYearNow": round(ten_year_now * 100, 2),
            "tenYearOneYearAgo": round(ten_year_1y * 100, 2),
            "rateShiftPercent": round(rate_shift * 100, 2),
            "fedFundsNow": round(fed_now * 100, 2),
            "inflationIndex": inflation_now * 100,
            "unemploymentRate": round(unemployment * 100, 2)
        },
        "financialImpact": {
            "nominalNetWorthChange": round(asset_delta - (total_payment_increase * 12), 2),
            "realNetWorthChange": round(real_asset_delta, 2),
            "monthlyPaymentIncrease": round(total_payment_increase, 2),
            "retirementImpact": round(retirement_delta, 2),
            "bondDelta": round(bond_delta, 2),
            "equityDelta": round(equity_delta, 2)
        },
        "riskAssessment": {
            "personalRiskScore": round(risk_score, 1),
            "riskLevel": risk_level
        }
    }