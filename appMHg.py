# app.py
# Microhematuria (MH) Evaluation Helper — AUA/SUFU 2025 Guideline
#
# References:
# 1. AUA/SUFU Microhematuria Diagnostic Algorithm
# 2. AUA/SUFU Guideline Table 3 (Risk Factors)
# 3. AUA/SUFU Guideline Table 4 (Risk Stratification)

import streamlit as st
from dataclasses import dataclass
from typing import List, Tuple

# Attempt to import graphviz; handle gracefully if missing
try:
    import graphviz
    HAS_GRAPHVIZ = True
except ImportError:
    HAS_GRAPHVIZ = False

# --- CONFIGURATION ---
APP_TITLE = "AUA/SUFU 2025 Microhematuria Evaluation"
APP_VERSION = "1.6.0 (Stable)"
DESIGNER_NAME = "Dr. Mahziar Khazaali"

# Risk Factors from Guideline Table 3
ADDITIONAL_UC_RISK_FACTORS = [
    "Irritative lower urinary tract symptoms (LUTS)",
    "Prior pelvic radiation therapy",
    "Prior cyclophosphamide/ifosfamide chemotherapy",
    "Family history of urothelial cancer or Lynch syndrome",
    "Occupational exposure to benzene or aromatic amines",
    "Chronic indwelling foreign body in the urinary tract",
]

@dataclass
class PatientProfile:
    age: int
    sex: str
    rbc: int
    pack_years: float
    gross_hematuria: bool
    additional_risks: List[str]
    is_repeat_ua: bool
    # Contextual flags
    suspected_uti: bool
    suspected_gyne: bool
    medical_renal: bool
    pregnant: bool
    # Genetic flags
    fam_hist_rcc_lynch: bool
    # Imaging contraindications
    ct_contra: bool
    mri_contra: bool

def categorize_risk(p: PatientProfile) -> Tuple[str, List[str], str]:
    """
    Implements logic from Table 4: AUA/SUFU Microhematuria Risk Stratification System 2025.
    """
    triggers = []
    
    # 1. Check HIGH Risk Criteria (One or more triggers High)
    high_risk = False
    
    # Age/Sex: Men >= 60 are High. Women are NOT High based on age alone.
    if p.sex == "Male" and p.age >= 60:
        high_risk = True
        triggers.append(f"Male age ≥ 60")

    # Smoking: > 30 pack-years
    if p.pack_years > 30:
        high_risk = True
        triggers.append("Smoking > 30 pack-years")

    # RBC: > 25 RBC/HPF
    if p.rbc > 25:
        high_risk = True
        triggers.append("> 25 RBC/HPF")

    # Gross Hematuria
    if p.gross_hematuria:
        high_risk = True
        triggers.append("History of Gross Hematuria")

    if high_risk:
        return "High", triggers, "1.3% – 6.3%"

    # 2. Check INTERMEDIATE Risk Criteria (One or more triggers Intermediate)
    int_risk = False
    
    # Age: Women >= 60, Men 40-59
    if p.sex == "Female" and p.age >= 60:
        int_risk = True
        triggers.append("Female age ≥ 60")
    if p.sex == "Male" and (40 <= p.age <= 59):
        int_risk = True
        triggers.append("Male age 40–59")

    # Smoking: 10-30 pack-years
    if 10 <= p.pack_years <= 30:
        int_risk = True
        triggers.append("Smoking 10–30 pack-years")

    # RBC: 11-25 RBC/HPF
    if 11 <= p.rbc <= 25:
        int_risk = True
        triggers.append("11–25 RBC/HPF")

    # Additional Risk Factors: Any presence triggers Intermediate
    if len(p.additional_risks) > 0:
        int_risk = True
        triggers.append(f"Presence of {len(p.additional_risks)} additional risk factor(s)")

    # Special Case: Previously Low/Negligible, now persistent 3-25 RBC on repeat
    if p.is_repeat_ua and (3 <= p.rbc <= 25):
        int_risk = True
        triggers.append("Persistent MH (3–25 RBC/HPF) on repeat UA after prior low-risk")

    if int_risk:
        return "Intermediate", triggers, "0.2% – 3.1%"

    # 3. Check LOW/NEGLIGIBLE Risk Criteria (Must meet ALL)
    
    is_low_age = (p.sex == "Female" and p.age < 60) or (p.sex == "Male" and p.age < 40)
    is_low_smoke = p.pack_years < 10
    is_low_rbc = 3 <= p.rbc <= 10
    no_add_risk = len(p.additional_risks) == 0
    no_gross = not p.gross_hematuria
    
    if is_low_age and is_low_smoke and is_low_rbc and no_add_risk and no_gross:
        triggers.append("Meets all Low/Negligible criteria (Age, Smoking, RBC count)")
        return "Low/Negligible", triggers, "0% – 0.4%"

    # Fallback
    return "Intermediate", ["Does not meet strict Low criteria but lacks specific High features"], "0.2% – 3.1%"

def get_imaging_recommendation(risk_cat: str, p: PatientProfile) -> str:
    """
    Determines imaging based on Statement 15 and Statement 18 logic.
    """
    # Statement 18 Override: Genetic/Family History
    if p.fam_hist_rcc_lynch:
        base_msg = "**Upper Tract Imaging Required** (Statement 18 Override: Family Hx of RCC or Lynch).\n"
    else:
        base_msg = ""

    if risk_cat == "High" or p.fam_hist_rcc_lynch:
        if p.pregnant:
            return base_msg + "Pregnancy: Start with **Renal Ultrasound**. Consider CT/MR Urography after delivery."
        
        if not p.ct_contra:
            return base_msg + "Preferred: **Multiphasic CT Urography** [Statement 15a]."
        elif not p.mri_contra:
            return base_msg + "Alternative: **MR Urography** (CT contraindicated) [Statement 15b]."
        else:
            return base_msg + "Alternative: **Retrograde Pyelography (RPG)** + Non-contrast Axial Imaging OR Renal Ultrasound [Statement 15c]."
    
    if risk_cat == "Intermediate":
        return "**Renal Ultrasound** [Statement 12]. (CT Urography not routinely indicated)."

    if risk_cat == "Low/Negligible":
        return "No imaging indicated at this time [Statement 10]."
    
    return "Clinical judgement required."

def draw_algorithm():
    """
    Draws the AUA 2025 Diagnostic Algorithm using Graphviz.
    Returns the dot object.
    """
    if not HAS_GRAPHVIZ:
        return None

    dot = graphviz.Digraph(comment='AUA 2025 MH Algorithm')
    dot.attr(rankdir='TB', size='10', ratio='fill')
    dot.attr('node', shape='box', style='filled', color='black', fillcolor='#f0f2f6', fontname='Sans')
    
    # Nodes
    dot.node('Start', 'Patient with Microhematuria\n(≥3 RBC/HPF)', shape='oval', fillcolor='#d1e7dd')
    dot.node('InitEval', 'Initial Evaluation\n(Hx, BP, Creatinine, Risk Factors)', shape='box')
    
    # Benign Causes
    dot.node('BenignSuspect', 'Suspected UTI or\nBenign/Gyn Source?', shape='diamond', fillcolor='#fff3cd')
    dot.node('Treat', 'Treat/Manage Cause\nRepeat UA', shape='box')
    dot.node('Resolved', 'MH Resolved?', shape='diamond', fillcolor='#fff3cd')
    dot.node('Discharge', 'Discharge / SDM', shape='oval', fillcolor='#d1e7dd')
    
    # Risk Strat
    dot.node('RiskStrat', 'Risk Stratification', shape='box', fillcolor='#cfe2ff')
    dot.node('Low', 'Low/Negligible Risk\n(0-0.4% Risk)', shape='box', fillcolor='#d1e7dd')
    dot.node('Int', 'Intermediate Risk\n(0.2-3.1% Risk)', shape='box', fillcolor='#fff3cd')
    dot.node('High', 'High Risk\n(1.3-6.3% Risk)', shape='box', fillcolor='#f8d7da')
    
    # Actions
    dot.node('RepeatUA', 'Repeat UA in 6mo', shape='box')
    dot.node('CystoUS', 'Cystoscopy + Renal US', shape='box')
    dot.node('CystoCT', 'Cystoscopy + CT Urography', shape='box')
    
    # Edges
    dot.edge('Start', 'InitEval')
    dot.edge('InitEval', 'BenignSuspect')
    dot.edge('BenignSuspect', 'Treat', label='Yes')
    dot.edge('Treat', 'Resolved')
    dot.edge('Resolved', 'Discharge', label='Yes')
    dot.edge('Resolved', 'RiskStrat', label='No (Persistent)')
    dot.edge('BenignSuspect', 'RiskStrat', label='No')
    dot.edge('RiskStrat', 'Low')
    dot.edge('RiskStrat', 'Int')
    dot.edge('RiskStrat', 'High')
    dot.edge('Low', 'RepeatUA')
    dot.edge('Int', 'CystoUS')
    dot.edge('High', 'CystoCT')
    
    return dot

def reset_app():
    """Clears all session state variables safely."""
    # Create a list of keys to avoid RuntimeError (dictionary changed size during iteration)
    keys = list(st.session_state.keys())
    for key in keys:
        del st.session_state[key]

def main():
    st.set_page_config(page_title=APP_TITLE, page_icon="🩸", layout="wide")

    # --- SIDEBAR (About & Info) ---
    with st.sidebar:
        st.header("About")
        st.markdown(f"**Designed by:** {DESIGNER_NAME}")
        st.markdown(f"**Version:** {APP_VERSION}")
        
        st.divider()
        st.header("📘 Quick Reference")
        st.info("**MH Definition:**\n\n≥3 RBC/HPF on microscopy of a single specimen.")
        
        st.markdown("### Risk Strata Summary")
        with st.expander("🟢 Low/Negligible Risk"):
             st.markdown("""
             * Women <60; Men <40
             * <10 pack-years
             * 3–10 RBC/HPF
             * No other risk factors
             """)
        
        with st.expander("🟠 Intermediate Risk"):
             st.markdown("""
             * Women ≥60; Men 40–59
             * 10–30 pack-years
             * 11–25 RBC/HPF
             * Any additional risk factor
             """)

        with st.expander("🔴 High Risk"):
             st.markdown("""
             * Men ≥60
             * >30 pack-years
             * >25 RBC/HPF
             * Gross Hematuria
             """)
        
        st.divider()
        # Reset button with fixed logic
        st.button("🔄 Reset Form", on_click=reset_app, type="secondary", help="Clear all fields and restart.")
        st.caption("Disclaimer: Educational decision support only. Not medical advice.")
        st.caption("© 2026")

    # --- MAIN CONTENT ---
    st.title("🩺 " + APP_TITLE)
    
    # --- VISUAL AIDS (Algorithm & Tables) ---
    with st.expander("📖 View Diagnostic Algorithm & Risk Tables", expanded=False):
        tab1, tab2, tab3 = st.tabs(["Diagnostic Algorithm", "Risk Stratification (Table 4)", "Risk Factors (Table 3)"])
        
        with tab1:
            st.subheader("Diagnostic Algorithm")
            st.caption("Based on AUA/SUFU 2025 Pathway")
            
            if HAS_GRAPHVIZ:
                try:
                    graph = draw_algorithm()
                    if graph:
                        st.graphviz_chart(graph)
                except Exception as e:
                    st.warning("Could not render flowchart (System Graphviz binary missing).")
                    st.text("Pathway: Evaluation -> Risk Stratification -> Imaging/Cystoscopy")
            else:
                st.warning("Graphviz library not installed. Please install 'graphviz' to view the flowchart.")
                st.info("Steps: 1. History/PE -> 2. Rule out Benign Causes -> 3. Risk Stratification -> 4. Action")
            
        with tab2:
            st.subheader("Table 4: Risk Stratification System 2025")
            st.markdown("""
            | Criteria | **Low/Negligible** | **Intermediate** | **High** |
            | :--- | :--- | :--- | :--- |
            | **Risk of Malignancy** | 0% – 0.4% | 0.2% – 3.1% | 1.3% – 6.3% |
            | **Women Age** | < 60 years | ≥ 60 years | (Not High based on age alone) |
            | **Men Age** | < 40 years | 40–59 years | ≥ 60 years |
            | **Smoking** | < 10 pack-years | 10–30 pack-years | > 30 pack-years |
            | **RBC / HPF** | 3–10 | 11–25 | > 25 |
            | **Gross Hematuria** | No | No | **Yes** |
            | **Add'l Risk Factors**| None | One or more | (One or more + High feature) |
            """)
            
        with tab3:
            st.subheader("Table 3: Additional Urothelial Cancer Risk Factors")
            for factor in ADDITIONAL_UC_RISK_FACTORS:
                st.write(f"- {factor}")

    st.markdown("---")
    st.markdown("### Patient Evaluation Form")
    
    # --- MAIN FORM ---
    with st.form("main_form"):
        # 1. Demographics & History
        st.subheader("1. Patient Demographics & History")
        c1, c2, c3 = st.columns(3)
        with c1:
            age = st.number_input("Age", min_value=18, max_value=120, value=50, key='age')
        with c2:
            sex = st.selectbox("Sex Assigned at Birth", ["Female", "Male"], key='sex')
        with c3:
            pack_years = st.number_input("Smoking (Pack-Years)", min_value=0.0, value=0.0, step=1.0, key='pack_years')
            
        # 2. Urinalysis
        st.subheader("2. Urinalysis Findings")
        c4, c5, c6 = st.columns(3)
        with c4:
            rbc = st.number_input("RBC per HPF", min_value=0, value=5, help="Microscopy result only.", key='rbc')
        with c5:
            gross_hematuria = st.checkbox("History of Gross Hematuria", key='gross')
        with c6:
            is_repeat_ua = st.checkbox("Is this a Repeat UA?", help="Use if prior low-risk eval was negative and MH persists.", key='repeat')

        # 3. Clinical Context & Risk Factors
        st.subheader("3. Clinical Context & Risk Factors")
        
        # Clinical flags in columns
        cc1, cc2, cc3, cc4 = st.columns(4)
        with cc1:
            suspected_uti = st.checkbox("Suspected UTI", key='uti')
        with cc2:
            suspected_gyne = st.checkbox("Gyn Source", key='gyne')
        with cc3:
            medical_renal = st.checkbox("Medical Renal Disease", key='renal')
        with cc4:
            pregnant = st.checkbox("Pregnant", key='preg')

        # Genetic Risk
        st.markdown("**Genetic Risk**")
        fam_hist_rcc_lynch = st.checkbox("Family Hx of RCC or Lynch Syndrome (Requires Upper Tract Imaging)", value=False, key='fam_hist')

        # Additional Risk Factors
        add_risks_selected = st.multiselect("Additional Urothelial Cancer Risk Factors (Table 3)", ADDITIONAL_UC_RISK_FACTORS, key='add_risks')

        # Contraindications
        with st.expander("Imaging Contraindications (Optional)"):
            c_ct, c_mr = st.columns(2)
            with c_ct:
                ct_contra = st.checkbox("Contraindication to CT (e.g., CKD, Allergy)", key='ct_contra')
            with c_mr:
                mri_contra = st.checkbox("Contraindication to MRI", key='mr_contra')

        # Submit Button
        submitted = st.form_submit_button("Calculate Risk & Recommendations", type="primary")

    # --- OUTPUT SECTION ---
    if submitted:
        # Create Patient Object
        p = PatientProfile(
            age=age, sex=sex, rbc=rbc, pack_years=pack_years,
            gross_hematuria=gross_hematuria, additional_risks=add_risks_selected,
            is_repeat_ua=is_repeat_ua, suspected_uti=suspected_uti,
            suspected_gyne=suspected_gyne, medical_renal=medical_renal,
            pregnant=pregnant, fam_hist_rcc_lynch=fam_hist_rcc_lynch,
            ct_contra=ct_contra, mri_contra=mri_contra
        )

        # Pre-checks
        if p.rbc < 3:
            st.warning("⚠️ **Definition Not Met:** Microhematuria is defined as ≥3 RBC/HPF [Statement 1].")
            st.stop()
        
        # Warnings for benign causes
        if p.suspected_uti:
            st.info("⚠️ **Suspected UTI:** Guidelines recommend treating infection and repeating UA. Only evaluate if MH persists [Statement 7].")
        if p.suspected_gyne:
            st.info("⚠️ **Gyn/Non-malignant Source:** Rule out benign causes. Repeat UA after resolution [Statement 6].")

        # 1. Calculate Risk
        risk_category, triggers, malignancy_risk = categorize_risk(p)
        
        # 2. Display Result Header
        st.divider()
        st.subheader("Evaluation Results")
        
        # Dynamic color box for result
        if risk_category == "Low/Negligible":
            st.success(f"### Risk Category: {risk_category}\nEst. Malignancy Risk: {malignancy_risk}")
        elif risk_category == "Intermediate":
            st.warning(f"### Risk Category: {risk_category}\nEst. Malignancy Risk: {malignancy_risk}")
        else:
            st.error(f"### Risk Category: {risk_category}\nEst. Malignancy Risk: {malignancy_risk}")

        # 3. Two-Column Layout for Plan
        col_why, col_plan = st.columns([1, 2])
        
        with col_why:
            st.markdown("#### 🔍 Why?")
            for t in triggers:
                st.write(f"• {t}")
                
        with col_plan:
            st.markdown("#### 📋 Action Plan")
            
            # Imaging
            imaging_msg = get_imaging_recommendation(risk_category, p)
            st.markdown(f"**Imaging:**\n\n{imaging_msg}")
            
            # Cystoscopy
            if risk_category == "High":
                st.markdown("**Cystoscopy:**\n\nREQUIRED (White Light Cystoscopy) [Statement 15, 16].")
            elif risk_category == "Intermediate":
                st.markdown("**Cystoscopy:**\n\nRECOMMENDED [Statement 12].")
                st.caption("Shared Decision Making: May use urine markers (UBTMs) or cytology to help decide. If marker negative and no cystoscopy -> Repeat UA in 12 mo [Statement 13, 14].")
            else:
                st.markdown("**Cystoscopy:**\n\nNOT ROUTINELY INDICATED. Repeat UA in 6 months [Statement 10].")

            # Renal Referral
            if p.medical_renal:
                st.markdown("---")
                st.markdown("**Nephrology:** Refer for medical renal evaluation, but do not delay urologic workup [Statement 8].")

        # 4. Copyable Summary Text
        st.divider()
        with st.expander("📝 Copy Summary for Medical Record"):
            summary_text = f"""Microhematuria Evaluation (AUA 2025)
Pt Age/Sex: {p.age} {p.sex} | RBC: {p.rbc} | Smoke: {p.pack_years} PY
Risk Category: {risk_category} ({malignancy_risk})
Triggers: {", ".join(triggers)}
Plan:
- Imaging: {imaging_msg.replace('**','')}
- Cystoscopy: {'Recommended' if risk_category == 'Intermediate' else ('Required' if risk_category == 'High' else 'Not indicated')}
"""
            st.text_area("Summary", value=summary_text, height=150)

if __name__ == "__main__":
    main()