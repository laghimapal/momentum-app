import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import httpx
import pandas as pd
import matplotlib.pyplot as plt
from lib.theme import apply_theme, topbar

apply_theme()
topbar()

API_BASE = "http://127.0.0.1:8000"

# ================================
# API Call Function
# ================================
def call_simulation(assets: dict, liabilities: dict):
    payload = {"assets": assets, "liabilities": liabilities}
    try:
        r = httpx.post(f"{API_BASE}/analyze_financial_profile", json=payload, timeout=30.0)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API Error: {e}")
        return None

# ================================
# Session Data / Defaults
# ================================
p = st.session_state.get("profile", {})

# ================================
# Assets Input
# ================================
st.title("📊 Your Financial Exposure")
st.caption("Personalized Macro Sensitivity Analysis")

st.subheader("Assets")
assets_fields = {
    "cash": float(p.get("cash", 20000.0)),
    "bonds": float(p.get("bonds", 50000.0)),
    "equities": float(p.get("equities", 100000.0)),
    "retirement_accounts": float(p.get("retirement", 80000.0))
}

asset_inputs = {}
cols = st.columns(len(assets_fields))
for i, (key, default) in enumerate(assets_fields.items()):
    asset_inputs[key] = cols[i].number_input(
        key.replace("_", " ").title() + " ($)",
        0.0,
        value=default,
        step=1000.0
    )

# ================================
# Liabilities Input
# ================================
st.subheader("Liabilities")
liabilities_fields = {
    "fixed_mortgage": float(p.get("mortgage", 200000.0)),
    "variable_debt": float(p.get("credit_card", 5000.0)),
    "student_loans": float(p.get("student_loans", 30000.0)),
    "remaining_years": 15,
    "mortgage_rate": 0.05,
    "variable_rate": 0.04,
    "student_loan_rate": 0.03
}

liability_inputs = {}
cols = st.columns(3)
for i, (key, default) in enumerate(liabilities_fields.items()):
    if "rate" in key:
        liability_inputs[key] = st.number_input(
            key.replace("_", " ").title() + " (%)",
            0.0,
            20.0,
            value=default*100
        ) / 100
    elif key == "remaining_years":
        liability_inputs[key] = st.number_input(
            "Remaining Years for Loans",
            1,
            40,
            value=default
        )
    else:
        col_idx = i % 3
        liability_inputs[key] = cols[col_idx].number_input(
            key.replace("_", " ").title() + " ($)",
            0.0,
            value=default,
            step=1000.0
        )

# ================================
# Run Simulation
# ================================
run = st.button("Analyze My Risk", use_container_width=True)

if run:
    with st.spinner("Analyzing your exposure to current economic conditions..."):
        result = call_simulation(asset_inputs, liability_inputs)

    if result:
        st.success("Analysis Complete")

        # Display key metrics
        c1, c2, c3 = st.columns(3)
        c1.metric("Nominal Net Worth Change", f"${result['financialImpact']['nominalNetWorthChange']:,.2f}")
        c2.metric("Monthly Payment Increase", f"${result['financialImpact']['monthlyPaymentIncrease']:,.2f}")
        c3.metric("Risk Level", result["riskAssessment"]["riskLevel"])

        st.subheader("📘 What This Means")

        # Extract backend values
        net_worth_change = result['financialImpact']['nominalNetWorthChange']
        monthly_increase = result['financialImpact']['monthlyPaymentIncrease']
        retirement_delta = result['financialImpact'].get('retirementImpact', 0)
        bond_delta = result['financialImpact'].get('bondDelta', 0)
        equity_delta = result['financialImpact'].get('equityDelta', 0)
        risk_level = result['riskAssessment']['riskLevel']

        # Dynamic explanation
        explanation = f"""
**Net Worth Change:** ${net_worth_change:,.2f}  

**Asset Contributions:**  
- Retirement Accounts: ${retirement_delta:,.2f}  
- Equities: ${equity_delta:,.2f}  
- Bonds: ${bond_delta:,.2f}  

**Liability Impact:** Monthly payments {"increased" if monthly_increase > 0 else "decreased"} by ${abs(monthly_increase):,.2f}  

**Risk Assessment:** {risk_level}  
{"You are well-positioned with low exposure to debt and market volatility." if risk_level=="Low" else ""}
{"You may feel some pressure if interest rates rise or markets fluctuate." if risk_level=="Moderate" else ""}
{"Your portfolio and liabilities make you sensitive to macroeconomic shifts; consider paying down high-interest debts or adjusting asset allocation." if risk_level=="High" else ""}

**Insights & Recommendations:**  
- Keep a diversified mix of cash, bonds, and equities.  
- Monitor variable-rate debt and student loans.  
- Plan for inflation and long-term interest trends.  
- Adjust asset allocation if certain assets dominate your net worth change.
"""
        st.markdown(explanation)

        # ================================
        # Dynamic Asset Chart
        # ================================
        asset_data = pd.DataFrame({
            "Asset": ["Retirement Accounts", "Equities", "Bonds"],
            "Contribution ($)": [retirement_delta, equity_delta, bond_delta]
        })
        st.subheader("📊 Asset Contributions to Net Worth Change")
        st.bar_chart(asset_data.set_index("Asset"))

        # ================================
        # Dynamic Liability Chart
        # ================================
        liability_data = pd.DataFrame({
            "Liability": ["Variable Debt + Student Loans"],
            "Impact ($)": [monthly_increase]
        })
        st.subheader("📊 Liability Impact on Monthly Payments")
        st.bar_chart(liability_data.set_index("Liability"))