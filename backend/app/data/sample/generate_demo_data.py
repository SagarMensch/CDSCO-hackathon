import json
import uuid
from datetime import datetime, timedelta
import random

random.seed(42)

DRUGS = [
    "Remdesivir-200", "Molnupiravir-400", "Baricitinib-2mg", "Favipiravir-400",
    "Tocilizumab-400mg", "Nirmatrelvir-Ritonavir", "Sotrovimab-500mg", "Bevacizumab-100mg",
    "Dexamethasone-6mg", "Ivermectin-12mg",
]

INVESTIGATORS = [
    "Dr. Ananya Sharma", "Dr. Rajesh Kumar", "Dr. Priya Patel", "Dr. Vikram Singh",
    "Dr. Meera Iyer", "Dr. Arjun Reddy", "Dr. Kavita Nair", "Dr. Suresh Menon",
]

SPONSORS = ["PharmaCorp India Ltd", "BioVista Therapeutics", "MediCure Research Pvt Ltd", "ZenPharma Sciences"]

SITES = [
    "AIIMS New Delhi", "PGIMER Chandigarh", "JIPMER Puducherry", "Tata Memorial Mumbai",
    "NIMHANS Bangalore", "CMC Vellore", "KEM Hospital Pune", "Safdarjung Hospital Delhi",
]


def generate_sae_narrative(drug: str, outcome: str, severity: str) -> str:
    templates = {
        "DEATH": f"A 58-year-old male patient with comorbidities of Type 2 Diabetes and Hypertension was enrolled in the Phase III trial of {drug}. On Day 14 of treatment, the patient developed acute respiratory distress syndrome (ARDS) followed by multi-organ dysfunction syndrome (MODS). Despite intensive care management including mechanical ventilation and vasopressor support, the patient succumbed on Day 18. The investigator assessed causality as Possible. Past medical history included coronary artery disease (CAD) with stenting in 2023.",
        "DISABILITY": f"A 45-year-old female patient receiving {drug} as part of the clinical trial reported progressive numbness and tingling in both lower extremities starting from Day 7 of treatment. Nerve conduction study revealed peripheral neuropathy (Grade 3). The study drug was discontinued on Day 12. At 30-day follow-up, partial recovery was noted but residual sensory deficit persisted. Causality was assessed as Probable by the investigator.",
        "HOSPITALIZATION": f"A 62-year-old male patient on {drug} therapy was admitted to the ICU on Day 9 of treatment with severe hypotension (BP: 78/42 mmHg), acute kidney injury (Creatinine: 3.8 mg/dL), and elevated liver enzymes (ALT: 450 U/L, AST: 380 U/L). The patient was managed with IV fluids, dialysis support, and hepatoprotective agents. Recovery occurred over 12 days. Causality assessment: Probable. Rechallenge was not performed.",
        "LIFE_THREATENING": f"A 38-year-old female patient developed anaphylaxis (Grade 4) within 30 minutes of receiving the third dose of {drug}. Symptoms included angioedema, bronchospasm, and cardiovascular collapse (BP: 60/30 mmHg). Immediate administration of intramuscular adrenaline 0.5mg, IV hydrocortisone, and antihistamines stabilized the patient. The event was reported as life-threatening. Causality: Certain.",
        "CONGENITAL": f"A 29-year-old female patient who had received {drug} during the first trimester (unbeknownst to the trial team at enrollment) delivered an infant with congenital cardiac maliteration (VSD and ASD). The pregnancy was confirmed retrospectively. The infant underwent corrective surgery at 3 months. Causality was assessed as Possible.",
        "OTHER": f"A 55-year-old male patient on {drug} reported persistent severe headache (Grade 3) unresponsive to analgesics from Day 5 of treatment. MRI revealed no intracranial abnormality. The headache persisted for 21 days and required hospitalization for pain management. The event met SAE criteria due to significant medical intervention. Causality: Unlikely.",
    }
    return templates.get(outcome, templates["OTHER"])


def generate_sae_records(count: int = 50) -> list[dict]:
    outcomes = ["DEATH", "DISABILITY", "HOSPITALIZATION", "LIFE_THREATENING", "CONGENITAL", "OTHER"]
    weights = [0.08, 0.12, 0.45, 0.10, 0.05, 0.20]
    causalities = ["Certain", "Probable", "Possible", "Unlikely", "Unclassifiable"]
    meddra_socs = [
        "Cardiac disorders", "Gastrointestinal disorders", "General disorders",
        "Hepatobiliary disorders", "Immune system disorders", "Infections",
        "Nervous system disorders", "Renal and urinary disorders", "Respiratory disorders",
        "Skin and subcutaneous tissue disorders", "Vascular disorders",
    ]
    meddra_pts_by_soc = {
        "Cardiac disorders": ["Arrhythmia", "Myocardial infarction", "Cardiac arrest", "Ventricular tachycardia"],
        "Gastrointestinal disorders": ["Nausea", "Vomiting", "Diarrhoea", "Gastrointestinal haemorrhage"],
        "Hepatobiliary disorders": ["Hepatotoxicity", "Jaundice", "Elevated liver enzymes"],
        "Immune system disorders": ["Anaphylaxis", "Hypersensitivity", "Drug hypersensitivity"],
        "Nervous system disorders": ["Peripheral neuropathy", "Seizure", "Headache"],
        "Renal and urinary disorders": ["Acute kidney injury", "Nephropathy", "Renal failure"],
        "Respiratory disorders": ["ARDS", "Dyspnoea", "Pulmonary embolism", "Pneumonitis"],
        "Vascular disorders": ["Hypotension", "Hypertension", "Thromboembolism"],
    }

    records = []
    for i in range(count):
        drug = random.choice(DRUGS)
        outcome = random.choices(outcomes, weights=weights, k=1)[0]
        soc = random.choice(meddra_socs)
        pt = random.choice(meddra_pts_by_soc.get(soc, ["General disorder"]))
        onset = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 365))
        report_date = onset + timedelta(days=random.randint(1, 14))

        records.append({
            "id": str(uuid.uuid4()),
            "drug_name": drug,
            "atc_code": f"L0{random.randint(1,9)}X{random.randint(10,99)}",
            "meddra_soc": soc,
            "meddra_pt": pt,
            "outcome": outcome,
            "causality": random.choice(causalities),
            "onset_date": onset.strftime("%Y-%m-%d"),
            "report_date": report_date.strftime("%Y-%m-%d"),
            "reporter_type": random.choice(["Investigator", "Sponsor", "Patient"]),
            "narrative": generate_sae_narrative(drug, outcome, "SAE"),
            "severity_label": outcome,
            "severity_confidence": round(random.uniform(0.72, 0.99), 2),
            "reporter_name": random.choice(INVESTIGATORS),
            "site": random.choice(SITES),
            "sponsor": random.choice(SPONSORS),
            "patient_age": random.randint(18, 82),
            "patient_sex": random.choice(["M", "F"]),
        })
    return records


def generate_nda_document() -> dict:
    sections = [
        {"title": "1. Administrative Information", "content": "Application Type: New Drug Application (NDA)\nSubmission ID: NDA-2024-1143\nDrug Name: Molnupiravir-400\nSponsor: BioVista Therapeutics\nDate of Submission: 15 January 2024\nContact Person: Dr. Kavita Nair\nDesignation: Vice President, Regulatory Affairs"},
        {"title": "2. Drug Substance", "content": "Generic Name: Molnupiravir\nChemical Name: [(2R,3S,4R,5R)-3,4-dihydroxy-5-[(E)-(hydroxyimino)methyl]oxolan-2-yl]methyl 2-methylpropanoate\nMolecular Formula: C13H19N3O7\nMolecular Weight: 329.31 g/mol\nAppearance: White to off-white crystalline powder\nSolubility: Freely soluble in water and methanol\nStability: Stable at 25°C/60%RH for 24 months\nManufacturing Process: Synthetic route involving 7 steps from ribose starting material\nSpecifications: Assay 98.0-102.0%, Related substances NMT 1.0%, Residual solvents as per ICH Q3C"},
        {"title": "3. Drug Product", "content": "Dosage Form: Hard gelatin capsule\nStrength: 200 mg\nRoute of Administration: Oral\nExcipients: Microcrystalline cellulose, Croscarmellose sodium, Magnesium stearate, Hypromellose\nContainer Closure: HDPE bottle with child-resistant cap, 40 capsules\nShelf Life: 24 months at 25°C/60%RH\nIn-use Stability: 30 days after first opening"},
        {"title": "4. Non-Clinical Studies", "content": "4.1 Pharmacodynamics: Molnupiravir is a prodrug of the nucleoside analogue NHC (beta-D-N4-hydroxycytidine). In vitro studies demonstrated antiviral activity against SARS-CoV-2 with EC50 of 0.3-0.6 uM.\n4.2 Pharmacokinetics: Oral bioavailability in rats: 75%. Tmax: 1.5 hours. Half-life: 3.3 hours. No significant drug-drug interactions observed.\n4.3 Toxicology: 28-day repeat dose toxicity in rats at 1000 mg/kg/day showed no significant toxicity. No mutagenic signal in Ames test. However, at supratherapeutic doses (3x clinical dose), mild hepatocellular hypertrophy was noted in 6-month dog study."},
        {"title": "5. Clinical Efficacy", "content": "5.1 Phase III Trial (MOVe-OUT): Randomized, double-blind, placebo-controlled trial in 1,433 non-hospitalized adults with mild-to-moderate COVID-19.\n- Primary Endpoint: Incidence of hospitalization or death through Day 29\n- Result: 6.8% (molnupiravir) vs 9.7% (placebo), relative risk reduction 30% (95% CI: 1-51%)\n- Subgroup analysis: Greater benefit in patients >60 years and those with comorbidities\n5.2 Phase III Trial (MOVe-IN): Hospitalized patients - did not meet primary endpoint\n5.3 Indian Bridging Study: Conducted at 8 sites across India (n=320). Results consistent with global data."},
        {"title": "6. Safety", "content": "6.1 Pooled Safety Data (n=2,022): Most common AEs: Diarrhoea (3.1%), Nausea (2.1%), Dizziness (1.4%)\n6.2 Serious Adverse Events: 42 SAEs reported across trials. 3 deaths (all assessed as not drug-related). 12 hospitalizations for worsening COVID-19.\n6.3 Special Populations: Not recommended in pregnancy (Category X based on animal data showing embryofetal toxicity). Not recommended in patients below 18 years.\n6.4 Post-Marketing Surveillance: In US/EU, 847 reports received. Signal detected for hepatotoxicity (PRR=2.3, chi-square=6.1).\n6.5 New Contraindication: Added for patients with severe hepatic impairment (Child-Pugh Class C)."},
        {"title": "7. Manufacturing", "content": "Manufacturing Site: BioVista Therapeutics, Plot No. 42, Pharma City, Visakhapatnam, India\nGMP Compliance: WHO-GMP certified, USFDA inspected (No action indicated, 2023)\nBatch Size: 500,000 capsules\nQuality Control: In-process controls at 12 stages, 42 quality tests per batch\nStability Studies: ICH Q1A(R2) compliant, ongoing through 36 months"},
        {"title": "8. Regulatory Status", "content": "8.1 International Approvals: US FDA (EUA, Nov 2020), UK MHRA (Nov 2020), EMA (rolling review)\n8.2 Indian Context: This is the first NDA for molnupiravir in India. CDSCO Subject Expert Committee recommended approval in Dec 2021 under emergency use.\n8.3 Post-Approval Commitments: Phase IV study to assess long-term safety in Indian population (n=2000). Annual PSUR submissions required."},
    ]
    return {
        "submission_id": "NDA-2024-1143",
        "doc_type": "NDA",
        "drug_name": "Molnupiravir-400",
        "sponsor": "BioVista Therapeutics",
        "sections": sections,
    }


def generate_checklist_data() -> list[dict]:
    nda_checklist = [
        {"field_name": "cover_letter", "module": "Administrative", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "application_form_44", "module": "Administrative", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "undertaking", "module": "Administrative", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "drug_substance_cmc", "module": "Quality", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "drug_product_cmc", "module": "Quality", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "non_clinical_pharmacology", "module": "Non-Clinical", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "non_clinical_toxicology", "module": "Non-Clinical", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "clinical_pharmacology", "module": "Clinical", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "clinical_efficacy", "module": "Clinical", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "clinical_safety", "module": "Clinical", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "phase_iv_protocol", "module": "Clinical", "is_required": True, "severity": "WARNING"},
        {"field_name": "risk_management_plan", "module": "Clinical", "is_required": True, "severity": "WARNING"},
        {"field_name": "environmental_assessment", "module": "Other", "is_required": False, "severity": "INFO"},
        {"field_name": "patent_information", "module": "Other", "is_required": False, "severity": "INFO"},
        {"field_name": "local_clinical_trial_data", "module": "Clinical", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "manufacturing_site_gmp", "module": "Quality", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "stability_data", "module": "Quality", "is_required": True, "severity": "CRITICAL"},
        {"field_name": "bioequivalence_study", "module": "Clinical", "is_required": False, "severity": "WARNING"},
    ]
    return [{"app_type": "NDA", **item} for item in nda_checklist]


def generate_meeting_transcript() -> str:
    return """CDSCO Subject Expert Committee Meeting — New Drug Assessment
Date: 15 March 2024
Venue: CDSCO HQ, New Delhi

Chairperson: Dr. R.K. Gupta
Members Present: Dr. S. Banerjee, Dr. P. Reddy, Dr. A. Krishnan, Dr. N. Sharma

Dr. R.K. Gupta: Good morning everyone. We have three NDA applications for review today. Let us begin with NDA-2024-1143, Molnupiravir-400 by BioVista Therapeutics.

Dr. S. Banerjee: I have reviewed the clinical data. The MOVe-OUT trial shows 30% relative risk reduction, but the confidence interval is wide. The Indian bridging study with 320 patients is adequate.

Dr. P. Reddy: My concern is the hepatotoxicity signal. PRR of 2.3 is notable. I note that a new contraindication for severe hepatic impairment has been added.

It was decided that the drug may be approved with a Phase IV commitment for long-term hepatotoxicity monitoring in the Indian population. The sponsor must submit 6-monthly PSURs instead of annual.

Dr. A. Krishnan: Regarding the manufacturing site — the USFDA inspection report shows no action indicated, which is satisfactory. However, the stability data only covers 24 months. 

Action Item: BioVista must submit 36-month stability data within 6 months of approval.

Dr. N. Sharma: I move to recommend approval with the conditions discussed. The risk-benefit ratio is favourable given the public health emergency context.

Decision: The committee unanimously approved NDA-2024-1143 with the following conditions:
1. Phase IV hepatotoxicity study (n=2000, 24 months)
2. 6-monthly PSUR submissions
3. 36-month stability data submission within 6 months
4. Contraindication for pregnancy and severe hepatic impairment must be prominently displayed

Next Step: Issue approval letter with conditions. Schedule follow-up review in 6 months.

Dr. R.K. Gupta: Moving to the next application, NDA-2024-1156 for Baricitinib-2mg by ZenPharma Sciences...

[End of excerpt]
"""


def generate_inspection_notes() -> str:
    return """Site Inspection Notes — BioVista Therapeutics Manufacturing Facility
Date: 10 February 2024
Inspector: Dr. M. Venkatesh

Observation 1: Documentation
The batch record for Batch No. BN-2024-0142 (Molnupiravir 200mg capsules) was found to have unsigned entries in the in-process control section. Specifically, the weight variation check at 2 hours was not signed by the QA person. This is a deviation from SOP-QC-042 Rev 3.

Observation 2: Equipment
HPLC instrument QC-HPLC-008 was found to be past its calibration due date (calibration due: 15 Jan 2024, current date: 10 Feb 2024). 12 batches were tested using this instrument during the out-of-calibration period. This is a non-compliance with Schedule M Rule 14.

Observation 3: Facility
The HVAC system in the Granulation Area (Room GR-03) showed differential pressure of 8 Pa between classified and non-classified areas, which is below the minimum requirement of 15 Pa as per SOP-FAC-011. Environmental monitoring data for the past month showed no OOS results.

Observation 4: Production
It was observed that the dispensing of Active Pharmaceutical Ingredient (Molnupiravir API) was done without the second person verification as required by SOP-PROD-008. The batch release was subsequently put on hold pending review.

Observation 5: Quality Control
Out of Specification (OOS) investigation report OOS-2024-0023 for related substances in Batch BN-2024-0138 was closed without root cause identification. The CAPA implemented (re-training of analyst) does not address the potential equipment cause identified during Phase I investigation.

Observation 6: Storage
Cold storage unit CS-02 containing stability samples was found to have a temperature excursion of 2.8°C recorded on 28 Jan 2024 (specified range: 2-8°C). The deviation was not reported to QA within the 24-hour window as per SOP-WH-003.

Observation 7: Personnel
Three newly joined production operators were found working in the Compression Area without completing the mandatory GMP training module. Training records for these operators showed enrollment dates after their assignment to production duties.

Observation 8: General
The site has implemented a new electronic batch record system (eBRS) as of 01 Jan 2024. The system validation report was reviewed and found to be satisfactory. However, the data integrity audit trail for the eBRS was not enabled for the first 15 days of operation.
"""


def generate_privacy_test_data() -> list[dict]:
    records = []
    for i in range(100):
        records.append({
            "age": random.randint(18, 85),
            "gender": random.choice(["M", "F"]),
            "condition": random.choice(["Diabetes", "Hypertension", "COPD", "Cancer", "Cardiac"]),
            "city": random.choice(["Delhi", "Mumbai", "Chennai", "Kolkata", "Bangalore", "Hyderabad", "Pune", "Jaipur"]),
            "outcome": random.choice(["Recovered", "Ongoing", "Fatal", "Disabled"]),
            "drug_name": random.choice(DRUGS[:5]),
        })
    return records


def save_all():
    import os
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    saes = generate_sae_records(50)
    with open(os.path.join(base_dir, "sample_saes.json"), "w", encoding="utf-8") as f:
        json.dump(saes, f, indent=2, ensure_ascii=False)
    
    nda = generate_nda_document()
    with open(os.path.join(base_dir, "sample_nda.json"), "w", encoding="utf-8") as f:
        json.dump(nda, f, indent=2, ensure_ascii=False)
    
    checklist = generate_checklist_data()
    with open(os.path.join(base_dir, "sample_checklist.json"), "w", encoding="utf-8") as f:
        json.dump(checklist, f, indent=2, ensure_ascii=False)
    
    transcript = generate_meeting_transcript()
    with open(os.path.join(base_dir, "sample_meeting_transcript.txt"), "w", encoding="utf-8") as f:
        f.write(transcript)
    
    inspection = generate_inspection_notes()
    with open(os.path.join(base_dir, "sample_inspection_notes.txt"), "w", encoding="utf-8") as f:
        f.write(inspection)
    
    privacy_data = generate_privacy_test_data()
    with open(os.path.join(base_dir, "sample_privacy_data.json"), "w", encoding="utf-8") as f:
        json.dump(privacy_data, f, indent=2, ensure_ascii=False)
    
    print(f"Generated sample data in {base_dir}:")
    for fname in os.listdir(base_dir):
        if fname.startswith("sample_"):
            size = os.path.getsize(os.path.join(base_dir, fname))
            print(f"  {fname} ({size:,} bytes)")


if __name__ == "__main__":
    save_all()
