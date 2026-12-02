import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="EMI Collection & Bounce Risk Prioritizer", page_icon="📊", layout="wide")

st.title("📊 EMI Collection & Bounce Risk Prioritizer")
st.caption("Retail Lending Portfolio Risk Scoring • DPD Bucket Segmentation • Automated Collection Action Engine")

# Sample overdue borrower dataset
sample_data = """Loan_ID,Borrower_Name,Product_Type,EMI_Amount,DPD,Past_Bounces,Auto_Debit_Status
LN-1042,Ramesh Sharma,Two-Wheeler Loan,4200,32,2,NACH Failed
LN-1089,Priya Verma,Consumer Durable EMI,2850,5,0,Active
LN-1104,Vikram Rathore,Personal Loan,14500,48,3,Mandate Revoked
LN-1127,Sunita Meena,Home Appliance EMI,1900,12,1,NACH Failed
LN-1156,Ankit Gupta,Personal Loan,18200,65,4,NACH Failed
LN-1190,Deepak Joshi,Two-Wheeler Loan,3600,2,0,Active
LN-1205,Kavita Nair,Consumer Durable EMI,5100,21,1,Active
LN-1231,Suresh Yadav,Business Micro-Loan,9800,38,2,NACH Failed"""

# Top controls: 1-click demo or custom CSV upload
col_a, col_b = st.columns([1, 2])
with col_a:
    use_demo = st.button("⚡ Load Sample Portfolio (1-Click Demo)", type="primary")
    st.download_button("📥 Download Sample CSV", sample_data, "overdue_portfolio.csv", "text/csv")
with col_b:
    uploaded_file = st.file_uploader("Or Upload Overdue Loan Portfolio (CSV)", type=["csv"])

df = None
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
elif use_demo or "demo_loaded" in st.session_state:
    st.session_state["demo_loaded"] = True
    df = pd.read_csv(io.StringIO(sample_data))

if df is not None:
    # Deterministic Risk Scoring Engine
    def evaluate_risk(row):
        score = 0
        # Days Past Due (DPD) weight
        if row["DPD"] > 30:
            score += 50
        elif row["DPD"] >= 10:
            score += 30
        else:
            score += 10

        # Bounce history weight
        score += min(row["Past_Bounces"] * 12, 36)

        # EMI exposure & mandate weight
        if row["EMI_Amount"] >= 10000:
            score += 15
        if str(row["Auto_Debit_Status"]).lower() != "active":
            score += 10

        score = min(score, 100)

        if score >= 70:
            tier = "🔴 High Risk (Field / Legal Escalation)"
            action = "Assign Field Agent Visit + Send Final Demand Notice"
        elif score >= 40:
            tier = "🟡 Medium Risk (Tele-Calling Queue)"
            action = "Priority Tele-Calling + Send UPI Payment Link"
        else:
            tier = "🟢 Low Risk (Automated Digital Nudge)"
            action = "Trigger Automated WhatsApp / SMS Soft Reminder"

        return pd.Series([score, tier, action])

    df[["Risk_Score", "Priority_Bucket", "Recommended_Action"]] = df.apply(evaluate_risk, axis=1)
    df = df.sort_values(by=["Risk_Score", "EMI_Amount"], ascending=False)

    st.divider()

    # Portfolio KPI Summary
    total_at_risk = df["EMI_Amount"].sum()
    high_risk_df = df[df["Risk_Score"] >= 70]
    med_risk_df = df[(df["Risk_Score"] >= 40) & (df["Risk_Score"] < 70)]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Overdue Exposure", f"₹{total_at_risk:,.0f}")
    k2.metric("🔴 High Risk Accounts", f"{len(high_risk_df)} ({len(high_risk_df)/len(df)*100:.0f}%)")
    k3.metric("🟡 Medium Risk Accounts", f"{len(med_risk_df)}")
    k4.metric("High-Risk Value at Stake", f"₹{high_risk_df['EMI_Amount'].sum():,.0f}")

    # Filter by Risk Bucket
    st.subheader("🎯 Prioritized Collection Action Queue")
    bucket_filter = st.selectbox(
        "Filter by Priority Bucket:",
        ["All Accounts", "🔴 High Risk (Field / Legal Escalation)", "🟡 Medium Risk (Tele-Calling Queue)", "🟢 Low Risk (Automated Digital Nudge)"]
    )

    filtered_df = df if bucket_filter == "All Accounts" else df[df["Priority_Bucket"] == bucket_filter]
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

    # Automated Collection Message Generator
    st.subheader("💬 Instant Borrower Collection Script Generator")
    selected_borrower = st.selectbox("Select Borrower to Generate Outreach Message:", filtered_df["Borrower_Name"].tolist())
    b_row = filtered_df[filtered_df["Borrower_Name"] == selected_borrower].iloc[0]

    if b_row["Risk_Score"] >= 70:
        msg = f"URGENT NOTICE ({b_row['Loan_ID']}): Dear {b_row['Borrower_Name']}, your {b_row['Product_Type']} EMI of ₹{b_row['EMI_Amount']:,.0f} is overdue by {b_row['DPD']} days with NACH return flags. Clear immediately via UPI to avoid field visit and credit bureau reporting."
    elif b_row["Risk_Score"] >= 40:
        msg = f"Payment Reminder ({b_row['Loan_ID']}): Hi {b_row['Borrower_Name']}, your EMI of ₹{b_row['EMI_Amount']:,.0f} is {b_row['DPD']} days past due. Please pay today via our instant UPI link to avoid late penalties."
    else:
        msg = f"Friendly Reminder ({b_row['Loan_ID']}): Hi {b_row['Borrower_Name']}, your {b_row['Product_Type']} EMI of ₹{b_row['EMI_Amount']:,.0f} is due ({b_row['DPD']} DPD). Pay seamlessly using UPI."

    st.text_area("Copy-Paste WhatsApp / SMS Template:", msg, height=90)
    st.download_button("📥 Export Prioritized Call List (CSV)", filtered_df.to_csv(index=False), "prioritized_collection_queue.csv", "text/csv")
