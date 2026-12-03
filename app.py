import streamlit as st
import pandas as pd

st.set_page_config(page_title="Retail Loan Origination & FOIR Engine", page_icon="🏛️", layout="wide")

st.title("🏛️ Retail Loan Origination & FOIR Offer Engine")
st.caption("Instant Pre-Sanction Eligibility • Deterministic FOIR & EMI Schedule • Bureau Policy Guardrails")

# Sidebar / Input Form
st.subheader("1️⃣ Applicant & Loan Request Details")
col1, col2, col3 = st.columns(3)

with col1:
    applicant_name = st.text_input("Applicant Name", "Aarav Sharma")
    loan_type = st.selectbox("Loan Product", ["Personal Loan", "Consumer Durable EMI", "Two-Wheeler Loan", "Home / LAP Loan"])
    cibil_score = st.slider("CIBIL / Bureau Score", min_value=550, max_value=900, value=745)

with col2:
    net_monthly_income = st.number_input("Net Monthly Income (₹)", min_value=10000, max_value=1000000, value=65000, step=5000)
    existing_emis = st.number_input("Existing Monthly EMIs (₹)", min_value=0, max_value=500000, value=12000, step=1000)
    employment_type = st.selectbox("Employment Profile", ["Salaried (MNC / Govt)", "Salaried (Private / MSME)", "Self-Employed / Business"])

with col3:
    requested_amount = st.number_input("Requested Loan Amount (₹)", min_value=10000, max_value=10000000, value=500000, step=25000)
    tenure_months = st.selectbox("Requested Tenure (Months)", [12, 24, 36, 48, 60, 84, 120], index=2)
    annual_roi = st.number_input("Interest Rate (% p.a.)", min_value=7.0, max_value=36.0, value=13.5, step=0.5)

# Deterministic Origination Policy Engine
def calculate_emi(principal, annual_rate, months):
    if principal <= 0:
        return 0.0
    r = (annual_rate / 12) / 100
    return principal * r * ((1 + r) * months) / (((1 + r) * months) - 1)

def max_loan_from_emi(allowed_emi, annual_rate, months):
    if allowed_emi <= 0:
        return 0.0
    r = (annual_rate / 12) / 100
    return allowed_emi * (((1 + r) * months) - 1) / (r * ((1 + r) * months))

# Policy FOIR Cap based on CIBIL & Income
if cibil_score >= 750 and net_monthly_income >= 50000:
    max_foir_cap = 0.60  # 60% FOIR allowed for prime borrowers
elif cibil_score >= 680:
    max_foir_cap = 0.50  # 50% FOIR standard cap
else:
    max_foir_cap = 0.40  # 40% conservative cap

proposed_emi = calculate_emi(requested_amount, annual_roi, tenure_months)
total_post_loan_emi = existing_emis + proposed_emi
actual_foir = (total_post_loan_emi / net_monthly_income) * 100

max_total_emi_allowed = net_monthly_income * max_foir_cap
available_emi_capacity = max(max_total_emi_allowed - existing_emis, 0)
max_eligible_loan = max_loan_from_emi(available_emi_capacity, annual_roi, tenure_months)

st.divider()
st.subheader("2️⃣ Pre-Sanction Underwriting & FOIR Scorecard")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Proposed New EMI", f"₹{proposed_emi:,.0f}/mo")
m2.metric("Post-Loan FOIR", f"{actual_foir:.1f}%", delta=f"Policy Cap: {max_foir_cap*100:.0f}%", delta_color="inverse")
m3.metric("Max Eligible Loan", f"₹{max_eligible_loan:,.0f}")
m4.metric("CIBIL Policy Tier", "Prime (≥750)" if cibil_score >= 750 else ("Standard (680-749)" if cibil_score >= 680 else "Sub-Prime (<680)"))

# Automated Origination Decision & Counter-Offer
st.subheader("3️⃣ Automated Origination Decision")
if cibil_score < 650:
    st.error(f"*AUTO-DECLINE (Bureau Policy):* CIBIL score ({cibil_score}) is below minimum origination threshold of 650.")
elif actual_foir <= (max_foir_cap * 100):
    st.success(f"*INSTANT PRE-SANCTION APPROVED:* {applicant_name} qualifies for ₹{requested_amount:,.0f} at {annual_roi}% p.a. for {tenure_months} months (FOIR {actual_foir:.1f}% ≤ {max_foir_cap*100:.0f}% limit).")
elif max_eligible_loan >= 25000:
    st.warning(f"*COUNTER-OFFER GENERATED (FOIR Exceeded):* Requested ₹{requested_amount:,.0f} pushes FOIR to {actual_foir:.1f}%. System recommends counter-offer of *₹{max_eligible_loan:,.0f}* (EMI: ₹{available_emi_capacity:,.0f}/mo) to stay within the {max_foir_cap*100:.0f}% FOIR cap.")
else:
    st.error("*DECLINE (Insufficient Repayment Capacity):* Existing EMIs already consume available FOIR capacity.")

# Amortization Schedule Preview (First 12 Months)
st.subheader("📅 Repayment & Amortization Schedule (First 12 Months)")
active_principal = requested_amount if actual_foir <= (max_foir_cap * 100) else max_eligible_loan
active_emi = calculate_emi(active_principal, annual_roi, tenure_months)

if active_principal > 0:
    schedule = []
    balance = active_principal
    monthly_rate = (annual_roi / 12) / 100
    for month in range(1, min(tenure_months + 1, 13)):
        interest_part = balance * monthly_rate
        principal_part = active_emi - interest_part
        balance = max(balance - principal_part, 0)
        schedule.append({
            "Month": f"Month {month}",
            "Opening Balance (₹)": round(balance + principal_part, 2),
            "EMI (₹)": round(active_emi, 2),
            "Principal Component (₹)": round(principal_part, 2),
            "Interest Component (₹)": round(interest_part, 2),
            "Closing Balance (₹)": round(balance, 2)
        })
    st.dataframe(pd.DataFrame(schedule), use_container_width=True, hide_index=True)
