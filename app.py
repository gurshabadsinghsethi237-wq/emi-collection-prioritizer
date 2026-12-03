import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="EMI Collection & Bounce Risk Prioritizer", page_icon="📊", layout="wide")

st.title("📊 EMI Collection & Bounce Risk Prioritizer")
st.caption("Retail Lending Portfolio Risk Scoring • Visual Bucket Analytics • Bilingual Collection Engine")

sample_data = """Loan_ID,Borrower_Name,City,Product_Type,EMI_Amount,DPD,Past_Bounces,Auto_Debit_Status
LN-1042,Ramesh Sharma,Jaipur,Two-Wheeler Loan,4200,32,2,NACH Failed
LN-1089,Priya Verma,Kota,Consumer Durable EMI,2850,5,0,Active
LN-1104,Vikram Rathore,Jodhpur,Personal Loan,14500,48,3,Mandate Revoked
LN-1127,Sunita Meena,Jaipur,Home Appliance EMI,1900,12,1,NACH Failed
LN-1156,Ankit Gupta,Udaipur,Personal Loan,18200,65,4,NACH Failed
LN-1190,Deepak Joshi,Ajmer,Two-Wheeler Loan,3600,2,0,Active
LN-1205,Kavita Nair,Jaipur,Consumer Durable EMI,5100,21,1,Active
LN-1231,Suresh Yadav,Alwar,Business Micro-Loan,9800,38,2,NACH Failed"""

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
    def evaluate_risk(row):
        score = 0
        if row["DPD"] > 30:
            score += 50
        elif row["DPD"] >= 10:
            score += 30
        else:
            score += 10

        score += min(row["Past_Bounces"] * 12, 36)

        if row["EMI_Amount"] >= 10000:
            score += 15
        if str(row["Auto_Debit_Status"]).lower() != "active":
            score += 10

        score = min(score, 100)

        if score >= 70:
            tier = "🔴 High Risk (Field / Legal)"
            action = "Assign Field Agent Visit + Final Demand Notice"
        elif score >= 40:
            tier = "🟡 Medium Risk (Tele-Calling)"
            action = "Priority Tele-Calling + Send UPI Payment Link"
        else:
            tier = "🟢 Low Risk (Digital Nudge)"
            action = "Automated WhatsApp / SMS Soft Reminder"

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

    # Visual Exposure Chart by Risk Bucket
    st.subheader("📈 Overdue Exposure by Risk Bucket (₹)")
    chart_data = df.groupby("Priority_Bucket")["EMI_Amount"].sum()
    st.bar_chart(chart_data)

    # Filter & Action Queue
    st.subheader("🎯 Prioritized Collection Action Queue")
    bucket_filter = st.selectbox(
        "Filter by Priority Bucket:",
        ["All Accounts", "🔴 High Risk (Field / Legal)", "🟡 Medium Risk (Tele-Calling)", "🟢 Low Risk (Digital Nudge)"]
    )

    filtered_df = df if bucket_filter == "All Accounts" else df[df["Priority_Bucket"] == bucket_filter]
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

    # Bilingual Collection Message Generator
    st.subheader("💬 Bilingual Borrower Outreach Generator (English & Hindi)")
    col_b1, col_b2 = st.columns([2, 1])
    with col_b1:
        selected_borrower = st.selectbox("Select Borrower:", filtered_df["Borrower_Name"].tolist())
    with col_b2:
        lang = st.radio("Message Language:", ["English", "Hindi (हिंदी)"], horizontal=True)

    b_row = filtered_df[filtered_df["Borrower_Name"] == selected_borrower].iloc[0]

    if lang == "English":
        if b_row["Risk_Score"] >= 70:
            msg = f"URGENT NOTICE ({b_row['Loan_ID']}): Dear {b_row['Borrower_Name']}, your {b_row['Product_Type']} EMI of ₹{b_row['EMI_Amount']:,.0f} is overdue by {b_row['DPD']} days with NACH return flags. Pay immediately via UPI to avoid field visit and CIBIL impact."
        elif b_row["Risk_Score"] >= 40:
            msg = f"Payment Reminder ({b_row['Loan_ID']}): Hi {b_row['Borrower_Name']}, your EMI of ₹{b_row['EMI_Amount']:,.0f} is {b_row['DPD']} days past due. Clear today via our instant UPI link to avoid late charges."
        else:
            msg = f"Friendly Reminder ({b_row['Loan_ID']}): Hi {b_row['Borrower_Name']}, your {b_row['Product_Type']} EMI of ₹{b_row['EMI_Amount']:,.0f} is due ({b_row['DPD']} DPD). Pay seamlessly using UPI."
    else:
        if b_row["Risk_Score"] >= 70:
            msg = f"जरूरी सूचना ({b_row['Loan_ID']}): प्रिय {b_row['Borrower_Name']}, आपकी {b_row['Product_Type']} की ₹{b_row['EMI_Amount']:,.0f} की EMI {b_row['DPD']} दिनों से बकाया है और NACH बाउंस दर्ज हुआ है। फील्ड विजिट और CIBIL स्कोर पर असर से बचने के लिए तुरंत UPI से भुगतान करें।"
        elif b_row["Risk_Score"] >= 40:
            msg = f"भुगतान अनुस्मारक ({b_row['Loan_ID']}): नमस्ते {b_row['Borrower_Name']}, आपकी ₹{b_row['EMI_Amount']:,.0f} की EMI {b_row['DPD']} दिनों से बकाया है। लेट फीस से बचने के लिए आज ही UPI लिंक द्वारा भुगतान करें।"
        else:
            msg = f"अनुस्मारक ({b_row['Loan_ID']}): नमस्ते {b_row['Borrower_Name']}, आपकी {b_row['Product_Type']} की ₹{b_row['EMI_Amount']:,.0f} की EMI देय है ({b_row['DPD']} DPD)। कृपया UPI द्वारा समय पर भुगतान करें।"

    st.code(msg, language=None)
    st.download_button("📥 Export Prioritized Call List (CSV)", filtered_df.to_csv(index=False), "prioritized_collection_queue.csv", "text/csv")
