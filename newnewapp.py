# newnewapp.py

import streamlit as st
import pandas as pd
import mysql.connector
from datetime import date, datetime, time as dt_time
import smtplib
from email.message import EmailMessage
import os
import re

def is_valid_name(name):
    return bool(re.fullmatch(r"[A-Za-z ]{2,}", name.strip()))

def is_valid_email(email):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email))

def is_valid_phone(phone):
    return phone.isdigit() and len(phone) == 10

def is_valid_password(password):
    return len(password) >= 6

def is_valid_age(age):
    return 0 <= age <= 120

def not_future_date(d):
    return d <= date.today()


# ---------- CONFIG ----------
DB_HOST = "localhost"
DB_USER = "root"
DB_PASS = "scrabby"          
DB_NAME = "patient_records"

# Multiple doctors + slots
DOCTORS = {
    "doctor1": {
        "username": "doctor1",
        "password": "doc123",
        "display": "Dr. Meera Sharma",
        "slots": ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30"],
    },
    "doctor2": {
        "username": "doctor2",
        "password": "doc234",
        "display": "Dr. Arjun Rao",
        "slots": ["11:30", "12:00", "12:30", "14:00", "14:30", "15:00"],
    },
    "doctor3": {
        "username": "doctor3",
        "password": "doc345",
        "display": "Dr. Neha Singh",
        "slots": ["08:30", "09:00", "09:30", "15:00", "15:30", "16:00"],
    },
    "doctor4": {
        "username": "doctor4",
        "password": "doc456",
        "display": "Dr. Rohan Menon",
        "slots": ["10:00", "10:30", "11:00", "16:00", "16:30", "17:00"],
    },
    "doctor5": {
        "username": "doctor5",
        "password": "doc567",
        "display": "Dr. Zoya Ali",
        "slots": ["12:00", "12:30", "13:00", "13:30", "14:00", "14:30"],
    },
}

# EMAIL (demo – only used if you configure)
EMAIL_FROM = os.getenv("DEMO_EMAIL_FROM", "youraddress@gmail.com")
EMAIL_PASSWORD = os.getenv("DEMO_EMAIL_PASS", "your-app-password")
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587


# ---------- DATABASE HELPERS ----------
def raw_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        auth_plugin="mysql_native_password"
    )


def get_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        auth_plugin="mysql_native_password"
    )


def create_database():
    conn = raw_connection()
    c = conn.cursor()
    c.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    conn.commit()
    c.close()
    conn.close()


def create_tables():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(255),
        age INT,
        gender VARCHAR(20),
        address TEXT,
        contact VARCHAR(100),
        email VARCHAR(255),
        login_password VARCHAR(255),
        emergency_contact VARCHAR(100),
        blood_group VARCHAR(10),
        allergies TEXT,
        medical_history TEXT,
        current_diagnosis TEXT,
        past_medications TEXT,
        treatment_records TEXT,
        last_visit DATE,
        doctor VARCHAR(255)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS medication_reminders (
        id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT,
        patient_name VARCHAR(255),
        med_name VARCHAR(255),
        dosage VARCHAR(255),
        timings VARCHAR(255),
        start_date DATE,
        end_date DATE,
        notes TEXT,
        email VARCHAR(255),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS doctor_recommendations (
        id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT,
        patient_name VARCHAR(255),
        doctor_name VARCHAR(255),
        diagnosis TEXT,
        prescription TEXT,
        serious TINYINT(1),
        suggested_meet_date DATE,
        suggested_meet_time TIME,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS appointments (
        id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT,
        patient_name VARCHAR(255),
        doctor_name VARCHAR(255),
        appointment_date DATE,
        appointment_time TIME,
        reason TEXT,
        status VARCHAR(50),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS patient_record_history (
        id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT,
        edited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        medical_history TEXT,
        current_diagnosis TEXT,
        allergies TEXT,
        notes TEXT
    )
    """)

    conn.commit()
    c.close()
    conn.close()


def seed_demo_patients():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM patients")
    if cur.fetchone()[0] > 0:
        conn.close()
        return  # already seeded

    demo = [
        ("Neha Iyer", 67, "Female", "Bangalore", "9876543210", "neha.iyer@example.com", "neha123",
         "Rohan Iyer", "B+", "Penicillin", "Hypertension", "BP follow-up", "Metformin",
         "BP monitoring", "2024-05-15", "doctor1"),

        ("Arjun Mehta", 72, "Male", "Mumbai", "9811112222", "arjun.mehta@example.com", "arjun123",
         "Priya Mehta", "O+", "", "Heart disease", "Chest pain", "Aspirin",
         "ECG", "2024-04-10", "doctor1"),
    ]

    cur.executemany("""
    INSERT INTO patients
    (name, age, gender, address, contact, email, login_password,
     emergency_contact, blood_group, allergies, medical_history,
     current_diagnosis, past_medications, treatment_records,
     last_visit, doctor)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, demo)

    conn.commit()
    cur.close()
    conn.close()


def seed_demo_patients():
    demo_patients = [
        {
            "name": "Neha Iyer",
            "age": 67,
            "gender": "Female",
            "address": "Bangalore, Karnataka",
            "contact": "9876543210",
            "email": "neha.iyer@example.com",
            "password": "neha123",
            "emergency": "Rohan Iyer - 9876500011",
            "blood": "B+",
            "allergies": "Penicillin",
            "history": "Hypertension, Type 2 Diabetes",
            "current": "Blood pressure follow-up",
            "past_meds": "Metformin, Amlodipine",
            "treatment": "Regular BP monitoring",
            "last_visit": date(2024, 5, 15),
            "doctor": "doctor1",
        },
        {
            "name": "Arjun Mehta",
            "age": 72,
            "gender": "Male",
            "address": "Mumbai, Maharashtra",
            "contact": "9811112222",
            "email": "arjun.mehta@example.com",
            "password": "arjun123",
            "emergency": "Priya Mehta - 9811199999",
            "blood": "O+",
            "allergies": "",
            "history": "Ischemic heart disease",
            "current": "Chest pain on exertion",
            "past_meds": "Aspirin, Atorvastatin",
            "treatment": "ECG, lifestyle modification",
            "last_visit": date(2024, 4, 10),
            "doctor": "doctor1",
        },
        {
            "name": "Sita Rao",
            "age": 70,
            "gender": "Female",
            "address": "Hyderabad, Telangana",
            "contact": "9000012345",
            "email": "sita.rao@example.com",
            "password": "sita123",
            "emergency": "Anand Rao - 9000045678",
            "blood": "A+",
            "allergies": "Seafood",
            "history": "Osteoarthritis of knees",
            "current": "Pain while walking",
            "past_meds": "Paracetamol, Calcium",
            "treatment": "Physiotherapy, knee exercises",
            "last_visit": date(2024, 3, 5),
            "doctor": "doctor1",
        },
        {
            "name": "Raghav Verma",
            "age": 65,
            "gender": "Male",
            "address": "Chennai, Tamil Nadu",
            "contact": "9898989898",
            "email": "raghav.verma@example.com",
            "password": "raghav123",
            "emergency": "Sneha Verma - 9898977777",
            "blood": "AB+",
            "allergies": "",
            "history": "Chronic obstructive pulmonary disease",
            "current": "Shortness of breath on climbing stairs",
            "past_meds": "Inhalers",
            "treatment": "Pulmonary rehab",
            "last_visit": date(2024, 2, 20),
            "doctor": "doctor1",
        },
        {
            "name": "Lata Kulkarni",
            "age": 69,
            "gender": "Female",
            "address": "Pune, Maharashtra",
            "contact": "9822334455",
            "email": "lata.kulkarni@example.com",
            "password": "lata123",
            "emergency": "Vikas Kulkarni - 9822300000",
            "blood": "O-",
            "allergies": "Dust",
            "history": "Asthma",
            "current": "Cough and wheeze at night",
            "past_meds": "Salbutamol inhaler",
            "treatment": "Inhaled steroids",
            "last_visit": date(2024, 1, 12),
            "doctor": "doctor1",
        },
        {
            "name": "Mohammed Ali",
            "age": 74,
            "gender": "Male",
            "address": "Delhi",
            "contact": "9818877665",
            "email": "mohammed.ali@example.com",
            "password": "ali123",
            "emergency": "Sara Ali - 9818800001",
            "blood": "B-",
            "allergies": "",
            "history": "Chronic kidney disease",
            "current": "Swelling in legs",
            "past_meds": "ACE inhibitors",
            "treatment": "Fluid restriction, regular tests",
            "last_visit": date(2023, 12, 1),
            "doctor": "doctor1",
        },
        {
            "name": "Grace Fernandes",
            "age": 68,
            "gender": "Female",
            "address": "Goa",
            "contact": "9988776655",
            "email": "grace.fernandes@example.com",
            "password": "grace123",
            "emergency": "Peter Fernandes - 9988700000",
            "blood": "A-",
            "allergies": "",
            "history": "Hypothyroidism",
            "current": "Weight gain, tiredness",
            "past_meds": "Thyroxine",
            "treatment": "Thyroid dose adjustment",
            "last_visit": date(2024, 6, 1),
            "doctor": "doctor1",
        },
        {
            "name": "Ritu Sharma",
            "age": 66,
            "gender": "Female",
            "address": "Jaipur, Rajasthan",
            "contact": "7000011122",
            "email": "ritu.sharma@example.com",
            "password": "ritu123",
            "emergency": "Kunal Sharma - 7000099999",
            "blood": "B+",
            "allergies": "",
            "history": "Rheumatoid arthritis",
            "current": "Joint pain and morning stiffness",
            "past_meds": "NSAIDs",
            "treatment": "DMARDs started",
            "last_visit": date(2024, 5, 25),
            "doctor": "doctor1",
        },
        {
            "name": "Vijay Kumar",
            "age": 71,
            "gender": "Male",
            "address": "Kolkata, West Bengal",
            "contact": "9123456780",
            "email": "vijay.kumar@example.com",
            "password": "vijay123",
            "emergency": "Anita Kumar - 9123400000",
            "blood": "O+",
            "allergies": "",
            "history": "Parkinson's disease",
            "current": "Tremors, slowness",
            "past_meds": "Levodopa",
            "treatment": "Medication titration",
            "last_visit": date(2024, 4, 18),
            "doctor": "doctor1",
        },
        {
            "name": "Kiran Das",
            "age": 69,
            "gender": "Male",
            "address": "Guwahati, Assam",
            "contact": "9090909090",
            "email": "kiran.das@example.com",
            "password": "kiran123",
            "emergency": "Maya Das - 9090900000",
            "blood": "A+",
            "allergies": "Peanuts",
            "history": "Hyperlipidemia",
            "current": "High cholesterol follow-up",
            "past_meds": "Statins",
            "treatment": "Diet + exercise counselling",
            "last_visit": date(2024, 3, 30),
            "doctor": "doctor1",
        },
    ]

    conn = get_connection()
    cur = conn.cursor()

    for p in demo_patients:
        cur.execute("SELECT id FROM patients WHERE email=%s", (p["email"],))
        if not cur.fetchone():
            cur.execute(
                '''
                INSERT INTO patients
                (name, age, gender, address, contact, email, login_password,
                 emergency_contact, blood_group, allergies, medical_history,
                 current_diagnosis, past_medications, treatment_records,
                 last_visit, doctor)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ''',
                (
                    p["name"], p["age"], p["gender"], p["address"], p["contact"],
                    p["email"], p["password"], p["emergency"], p["blood"],
                    p["allergies"], p["history"], p["current"], p["past_meds"],
                    p["treatment"], p["last_visit"], p["doctor"]
                )
            )

    conn.commit()
    cur.close()
    conn.close()


# create DB objects on startup
create_tables()
seed_demo_patients()


# ---------- Symptom knowledge base ----------
SYMPTOM_KB = {
    # respiratory
    "cough": ["Common cold", "Flu", "Bronchitis", "COVID-19", "Asthma exacerbation", "Allergic cough", "Tuberculosis"],
    "shortness of breath": ["Asthma", "COPD", "Pneumonia", "Heart failure", "Anxiety/panic attack", "Pulmonary embolism"],
    "wheezing": ["Asthma", "Allergic bronchitis", "COPD"],
    "chest tightness": ["Asthma", "Anxiety", "Angina", "Heart attack"],
    "runny nose": ["Common cold", "Allergic rhinitis"],
    "blocked nose": ["Sinusitis", "Common cold", "Allergy"],
    "sore throat": ["Common cold", "Strep throat", "Flu", "Allergic pharyngitis"],
    "sneezing": ["Allergic rhinitis", "Common cold"],

    # general / feverish
    "fever": ["Viral infection", "Flu", "Typhoid", "COVID-19", "Urinary tract infection", "Dengue"],
    "chills": ["Malaria", "Flu", "Sepsis (serious)"],
    "fatigue": ["Anemia", "Hypothyroidism", "Chronic fatigue", "Depression", "Diabetes"],
    "night sweats": ["Tuberculosis", "Lymphoma", "Chronic infection"],

    # head / neuro / eye
    "headache": ["Tension headache", "Migraine", "Sinusitis", "Hypertension", "Eye strain", "Cluster headache"],
    "dizziness": ["Low blood pressure", "Anemia", "Dehydration", "Vertigo", "Inner ear disorder"],
    "blurred vision": ["Refractive error", "Diabetes", "Hypertension", "Migraine aura"],
    "eye pain": ["Conjunctivitis", "Dry eyes", "Glaucoma", "Migraine"],

    # chest / heart
    "chest pain": ["Angina", "Heart attack", "Gastric reflux", "Musculoskeletal chest pain", "Panic attack"],
    "palpitations": ["Anxiety", "Arrhythmia", "Thyroid disease", "Anemia"],

    # GI
    "nausea": ["Gastritis", "Food poisoning", "Pregnancy", "Migraine", "Medication side effect"],
    "vomiting": ["Gastroenteritis", "Food poisoning", "Migraine", "Acid reflux", "Obstruction"],
    "diarrhea": ["Infectious diarrhea", "Food poisoning", "Irritable bowel syndrome"],
    "constipation": ["Low fiber diet", "Dehydration", "Medication side effect", "Hypothyroidism"],
    "abdominal pain": ["Gastritis", "Appendicitis", "Gallstones", "Irritable bowel syndrome",
                       "Pancreatitis", "Kidney stones", "Post-cholecystectomy pain"],
    "bloating": ["Irritable bowel syndrome", "Lactose intolerance", "Gas"],
    "heartburn": ["Acid reflux", "Gastritis", "Hiatus hernia"],

    # joints / bones
    "joint pain": ["Osteoarthritis", "Rheumatoid arthritis", "Viral fever", "Injury/sprain", "Gout"],
    "back pain": ["Muscle strain", "Poor posture", "Disc prolapse", "Osteoporosis"],
    "neck pain": ["Muscle strain", "Cervical spondylosis", "Posture related"],

    # urinary
    "burning urination": ["Urinary tract infection", "Kidney stones"],
    "frequent urination": ["Urinary tract infection", "Diabetes", "Overactive bladder"],

    # skin
    "rash": ["Allergic reaction", "Infection", "Drug reaction", "Eczema", "Psoriasis"],
    "itching": ["Allergy", "Eczema", "Scabies", "Dry skin"],

    # swelling
    "swelling of legs": ["Heart failure", "Kidney disease", "Venous insufficiency"],
    "leg cramps": ["Electrolyte imbalance", "Peripheral artery disease", "Dehydration"],

    # weight / metabolism
    "weight loss": ["Uncontrolled diabetes", "Hyperthyroidism", "Malabsorption", "Malignancy"],
    "weight gain": ["Hypothyroidism", "Sedentary lifestyle", "Medication side effect"],

    # others / elderly
    "memory loss": ["Dementia", "Alzheimer's disease", "Vitamin B12 deficiency", "Depression"],
    "tremors": ["Parkinson's disease", "Essential tremor", "Anxiety"],
    "swollen joints": ["Rheumatoid arthritis", "Osteoarthritis", "Gout"],
    "tingling in feet": ["Peripheral neuropathy", "Diabetes", "Vitamin B12 deficiency"],
    "heel pain": ["Plantar fasciitis", "Heel spur"],
    "shoulder pain": ["Frozen shoulder", "Rotator cuff injury", "Arthritis"],
}

ASSOCIATED_SYMPTOMS = sorted(list(SYMPTOM_KB.keys()))


# ---------- EMAIL / NOTIFICATIONS ----------
def send_email_reminder(to_email, subject, body):
    if not EMAIL_FROM or not EMAIL_PASSWORD or EMAIL_FROM == "youraddress@gmail.com":
        st.warning("Email not configured. Please set DEMO_EMAIL_FROM and DEMO_EMAIL_PASS or edit the code.")
        return False, "Email not configured"

    try:
        msg = EmailMessage()
        msg["From"] = EMAIL_FROM
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_FROM, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True, "Sent"
    except Exception as e:
        return False, str(e)


# ---------- SESSION / AUTH ----------
def init_session():
    if "role" not in st.session_state:
        st.session_state.role = None
    if "doctor_logged_in" not in st.session_state:
        st.session_state.doctor_logged_in = False
    if "patient_logged_in" not in st.session_state:
        st.session_state.patient_logged_in = False
    if "patient_id" not in st.session_state:
        st.session_state.patient_id = None
    if "patient_name" not in st.session_state:
        st.session_state.patient_name = None
    if "just_registered" not in st.session_state:
        st.session_state.just_registered = False
    if "doctor_username" not in st.session_state:
        st.session_state.doctor_username = None
    if "doctor_display" not in st.session_state:
        st.session_state.doctor_display = None


def do_logout():
    st.session_state.role = None
    st.session_state.doctor_logged_in = False
    st.session_state.patient_logged_in = False    
    st.session_state.patient_id = None
    st.session_state.patient_name = None
    st.session_state.just_registered = False
    st.session_state.doctor_username = None
    st.session_state.doctor_display = None
    st.experimental_rerun()


def doctor_login():
    st.sidebar.subheader("👨‍⚕️ Doctor Login")
    username = st.sidebar.text_input("Username", key="doc_user")
    password = st.sidebar.text_input("Password", type="password", key="doc_pass")

    if st.sidebar.button("Login as Doctor"):
        for key, doc in DOCTORS.items():
            if username == doc["username"] and password == doc["password"]:
                st.session_state.doctor_logged_in = True
                st.session_state.role = "doctor"
                st.session_state.doctor_username = doc["username"]
                st.session_state.doctor_display = doc["display"]
                st.success(f"Logged in as {doc['display']}.")
                return True
        st.sidebar.error("Invalid doctor credentials.")

    return st.session_state.get("doctor_logged_in", False)


def patient_login():
    st.sidebar.subheader("🧑‍🦳 Patient Login / Register")
    mode = st.sidebar.radio("Mode", ["Login", "Register"], key="pat_mode")

    if mode == "Login":
        email = st.sidebar.text_input("Email", key="pat_email_login")
        password = st.sidebar.text_input("Password", type="password", key="pat_pass_login")
        if st.sidebar.button("Login as Patient"):
            if not email or not password:
                st.sidebar.error("Please enter both email and password.")
            else:
                conn = get_connection()
                df = pd.read_sql(
                    "SELECT * FROM patients WHERE email=%s AND login_password=%s",
                    conn,
                    params=[email, password]
                )
                conn.close()
                if df.empty:
                    st.sidebar.error("No account with this email/password. Use Register.")
                else:
                    row = df.iloc[0]
                    st.session_state.patient_logged_in = True
                    st.session_state.role = "patient"
                    st.session_state.patient_id = int(row["id"])
                    st.session_state.patient_name = row["name"]
                    st.session_state.just_registered = False
                    st.success(f"Logged in as {row['name']}.")
    else:
        with st.sidebar.form("patient_register"):
            name = st.text_input("Full name", key="pat_reg_name")
            email = st.text_input("Email", key="pat_reg_email")
            password = st.text_input("Password", type="password", key="pat_reg_pass1")
            password2 = st.text_input("Confirm Password", type="password", key="pat_reg_pass2")
            age = st.number_input("Age", min_value=0, max_value=120, step=1, key="pat_reg_age")
            gender = st.selectbox("Gender", ["Male", "Female", "Other"], key="pat_reg_gender")
            submitted = st.form_submit_button("Create Account")

        if submitted:
          if not name.strip():
            st.sidebar.error("❌ Name is required.")
          elif not is_valid_email(email):
            st.sidebar.error("❌ Enter a valid email.")
          elif not password or len(password) < 6:
            st.sidebar.error("❌ Password must be at least 6 characters.")

          elif password != password2:
            st.sidebar.error("❌ Passwords do not match.")

          else:
            conn = get_connection()
            cur = conn.cursor()

            cur.execute("SELECT id FROM patients WHERE email=%s", (email,))
            if cur.fetchone():
              st.sidebar.error("❌ An account with this email already exists.")
              conn.close()
            else:
                cur.execute(
                    '''
                    INSERT INTO patients
                    (name, age, gender, address, contact, email, login_password,
                    emergency_contact, blood_group, allergies, medical_history,
                    current_diagnosis, past_medications, treatment_records,
                    last_visit, doctor)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ''',
                   (
                       name, age, gender, "", "", email, password,
                       "", "", "", "", "", "", "",
                       date.today(), ""
                   )
                ) 
                conn.commit()
                conn.close()

            st.session_state.patient_logged_in = True
            st.session_state.role = "patient"
            st.session_state.patient_name = name
            st.session_state.just_registered = True
            st.success("✅ Account created successfully!")


    return st.session_state.patient_logged_in


# ---------- DOCTOR: add/view/delete patients ----------
def add_patient():
    st.subheader("➕ Add New Patient Record (Doctor only)")
    with st.form("patient_form", clear_on_submit=True):
        name = st.text_input("Name")
        age = st.number_input("Age", min_value=0, step=1)
        gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        address = st.text_area("Address")
        contact = st.text_input("Contact Number (optional)")
        email = st.text_input("Email (for patient login)")
        login_password = st.text_input("Login password for patient (optional)")
        emergency_contact = st.text_input("Emergency Contact (optional)")
        blood_group = st.text_input("Blood Group")
        allergies = st.text_input("Allergies (comma separated)")
        medical_history = st.text_area("Medical History")
        current_diagnosis = st.text_area("Current Diagnosis (if any)")
        past_medications = st.text_area("Past Medications")
        treatment_records = st.text_area("Treatment Records")
        doctor_name = st.text_input("Doctor Name", value=st.session_state.get("doctor_username", "doctor1"))
        last_visit = st.date_input("Last Visit Date", date.today())
        submitted = st.form_submit_button("Save Record")

        if submitted:
            if not name or not email:
                st.error("Name and Email are mandatory.")
            elif not is_valid_age(age):
                st.error("❌ Age must be between 0 and 120.")
            elif not address.strip():
                st.error("❌ Address cannot be empty.")
            elif contact and not is_valid_phone(contact):
                st.error("❌ Contact number must be 10 digits.")
            elif not is_valid_email(email):
                st.error("❌ Enter a valid email address.")
            elif login_password and not is_valid_password(login_password):
                st.error("❌ Password must be at least 6 characters.")
            elif not not_future_date(last_visit):
                st.error("❌ Last visit date cannot be in the future.")

            else:
                conn = get_connection()
                c = conn.cursor()
                c.execute('''
                    INSERT INTO patients (name, age, gender, address, contact, email, login_password,
                    emergency_contact, blood_group, allergies, medical_history, current_diagnosis,
                    past_medications, treatment_records, last_visit, doctor)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ''', (name, age, gender, address, contact, email, login_password,
                      emergency_contact, blood_group, allergies, medical_history,
                      current_diagnosis, past_medications, treatment_records,
                      last_visit, doctor_name))
                conn.commit()
                conn.close()
                st.success(f"✅ Patient record for {name} added.")


def view_patients():
    st.subheader("📋 View All Patient Records (Doctor)")
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM patients", conn)
    conn.close()
    if df.empty:
        st.info("No patients yet.")
        return
    st.dataframe(df)


def delete_patient():
    st.subheader("🗑️ Delete a Patient Record (Doctor)")
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM patients", conn)
    conn.close()

    if df.empty:
        st.warning("No patients found.")
        return

    patient_list = df['name'] + " (id:" + df['id'].astype(str) + ")"
    selected = st.selectbox("Select Patient to Delete", patient_list)

    if st.button("Delete"):
        pid = int(selected.split("id:")[1].rstrip(")"))
        conn = get_connection()
        c = conn.cursor()
        c.execute("DELETE FROM patients WHERE id=%s", (pid,))
        conn.commit()
        conn.close()
        st.success(f"Record deleted (id {pid}).")


# ---------- SYMPTOM CHATBOT ----------
def symptom_chatbot(logged_in_patient_id=None):
    st.title("🩺 Symptom Checker — Friendly Assistant")

    conn = get_connection()
    patients_df = pd.read_sql("SELECT id, name, medical_history, allergies, age FROM patients", conn)
    conn.close()

    selected_patient_name = "Anonymous"
    medhist = ""
    allergies = ""
    age = 0

    if logged_in_patient_id:
        row = patients_df[patients_df["id"] == logged_in_patient_id]
        if not row.empty:
            r = row.iloc[0]
            selected_patient_name = r["name"]
            medhist = str(r["medical_history"]).lower()
            allergies = str(r["allergies"]).lower()
            age = int(r["age"] or 0)
            st.info(f"Checking for patient: **{selected_patient_name}**")
    else:
        options = ["Anonymous"]
        if not patients_df.empty:
            options += patients_df["name"].tolist()
        selected_patient_name = st.selectbox("Select patient (for personalised result)", options)
        if selected_patient_name != "Anonymous":
            row = patients_df[patients_df["name"] == selected_patient_name]
            if not row.empty:
                r = row.iloc[0]
                medhist = str(r["medical_history"]).lower()
                allergies = str(r["allergies"]).lower()
                age = int(r["age"] or 0)

    st.markdown("#### Step 1: Select all symptoms you have")
    selected_symptoms = st.multiselect("Choose as many as apply", sorted(SYMPTOM_KB.keys()))
    extra_symptoms = st.text_input("Anything else you want to mention? (optional)")

    duration = st.selectbox("How long have these symptoms been present?", ["< 24 hours", "1–3 days", "4–7 days", "> 1 week"])
    severity = st.select_slider("How bad does it feel?", options=["Mild", "Moderate", "Severe"])

    if st.button("🔍 Check possible causes"):
        if not selected_symptoms and not extra_symptoms.strip():
            st.error("Please select at least one symptom or type something.")
            return

        # GENERAL LOGIC
        extra_text = extra_symptoms.lower()
        condition_scores = {}
        for s in selected_symptoms:
            for cond in SYMPTOM_KB.get(s, []):
                condition_scores[cond] = condition_scores.get(cond, 0) + 1
        for s, conds in SYMPTOM_KB.items():
            if s in extra_text:
                for cond in conds:
                    condition_scores[cond] = condition_scores.get(cond, 0) + 1

        # gall bladder removed => don't suggest gallstones
        gall_removed = ("gall bladder removed" in medhist) or ("gallbladder removed" in medhist) or ("cholecystectomy" in medhist)
        if gall_removed:
            for bad in ["Gallstones", "Cholelithiasis"]:
                if bad in condition_scores:
                    del condition_scores[bad]

        if condition_scores:
            general_sorted = sorted(condition_scores.items(), key=lambda x: (-x[1], x[0]))
            general_top = [f"{name} (matched {score} symptom/s)" for name, score in general_sorted[:8]]
        else:
            general_top = ["No strong match in the demo knowledge base."]

        # PERSONAL LOGIC
        personal = []
        if selected_patient_name != "Anonymous":
            if "asthma" in medhist and any(s in ("cough", "shortness of breath", "wheezing", "chest tightness") for s in selected_symptoms):
                personal.append("Asthma flare-up is likely because asthma is in the history.")
            if "diabetes" in medhist and ("wound" in extra_text or "infection" in extra_text or "frequent urination" in selected_symptoms):
                personal.append("Infections / slow healing are more likely because of diabetes.")
            if "heart" in medhist and ("chest pain" in selected_symptoms or "shortness of breath" in selected_symptoms):
                personal.append("Heart-related cause is possible (past heart disease recorded).")
            if gall_removed and "abdominal pain" in selected_symptoms:
                personal.append("Gallstones are unlikely because the gall bladder was removed. Pain may be from other abdominal causes.")
            if allergies and ("rash" in selected_symptoms or "itching" in selected_symptoms or "sneezing" in selected_symptoms):
                personal.append("Allergic reaction is possible because allergies are in the file.")
            if age >= 65 and severity == "Severe":
                personal.append("Because this patient is elderly and symptoms are severe, urgent review is recommended.")
            if not personal:
                personal.append("No very strong personal match, but the general suggestions still apply.")
        else:
            personal.append("No personal history loaded (Anonymous mode).")

        # DISPLAY
        st.markdown("### 🤖 Friendly assistant says:")
        st.markdown("**1️⃣ Personalised based on your medical history:**")
        for p in personal:
            st.info(p)

        st.markdown("**2️⃣ Most likely general causes (based on all symptoms):**")
        for g in general_top:
            st.success(g)

        st.markdown("**3️⃣ Safety note:**")
        if severity == "Severe" or duration == "> 1 week" or "chest pain" in selected_symptoms or "shortness of breath" in selected_symptoms:
            st.error("This pattern can be serious. Please seek medical care urgently.")
        else:
            st.info("If symptoms worsen or do not improve, please see a doctor.")

        st.caption("This is a simple rule-based demo, not a real diagnostic tool.")


# ---------- DOCTOR RECOMMENDATIONS ----------
def doctor_recommendations_page():
    st.title("🧑‍⚕️ Doctor Panel: Diagnosis & Prescriptions")
    current_doc = st.session_state.get("doctor_username", "doctor1")

    conn = get_connection()
    patients_df = pd.read_sql("SELECT id, name FROM patients", conn)
    conn.close()

    if patients_df.empty:
        st.info("No patients yet.")
        return

    choice = st.selectbox(
        "Select patient",
        patients_df['name'] + " (id:" + patients_df['id'].astype(str) + ")"
    )
    selected_id = int(choice.split("id:")[1].rstrip(")"))

    with st.form("doc_reco_form", clear_on_submit=True):
        diagnosis = st.text_area("Diagnosis")
        prescription = st.text_area("Prescription")
        serious = st.checkbox("Mark as serious (needs meetup)?")
        suggested_meet_date = st.date_input("Suggested meetup date", date.today())
        suggested_meet_time = st.time_input("Suggested meetup time", value=dt_time(10, 0))
        submitted = st.form_submit_button("Save Recommendation")

        if submitted:
            row = patients_df[patients_df["id"] == selected_id].iloc[0]
            patient_name = row["name"]
            conn = get_connection()
            c = conn.cursor()
            c.execute('''
            INSERT INTO doctor_recommendations
            (patient_id, patient_name, doctor_name, diagnosis, prescription, serious,
             suggested_meet_date, suggested_meet_time)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            ''', (selected_id, patient_name, current_doc, diagnosis, prescription,
                  1 if serious else 0,
                  suggested_meet_date if serious else None,
                  suggested_meet_time if serious else None))
            conn.commit()
            conn.close()
            st.success("Recommendation saved.")

    st.markdown("---")
    st.subheader("Previous recommendations for this patient")
    conn = get_connection()
    rec_df = pd.read_sql(
        "SELECT diagnosis, prescription, serious, suggested_meet_date, suggested_meet_time, created_at "
        "FROM doctor_recommendations WHERE patient_id=%s ORDER BY created_at DESC",
        conn,
        params=[selected_id]
    )
    conn.close()
    if rec_df.empty:
        st.info("No recommendations yet.")
    else:
        st.dataframe(rec_df)


def patient_view_recommendations(patient_id):
    st.title("📄 Doctor's Suggestions & Prescriptions")
    conn = get_connection()
    rec_df = pd.read_sql(
        "SELECT doctor_name, diagnosis, prescription, serious, suggested_meet_date, suggested_meet_time, created_at "
        "FROM doctor_recommendations WHERE patient_id=%s ORDER BY created_at DESC",
        conn,
        params=[patient_id]
    )
    conn.close()
    if rec_df.empty:
        st.info("No doctor suggestions yet.")
        return

    for _, r in rec_df.iterrows():
        st.markdown(f"### From {r['doctor_name']} on {r['created_at'].date()}")
        st.markdown(f"**Diagnosis:** {r['diagnosis']}")
        st.markdown(f"**Prescription:** {r['prescription']}")
        if r["serious"]:
            t = r["suggested_meet_time"]
            if pd.isna(t):
                t_str = "time not specified"
            else:
                if isinstance(t, pd.Timedelta):
                    t = (datetime.min + t).time()
                elif isinstance(t, str):
                    try:
                        t = datetime.strptime(t, "%H:%M:%S").time()
                    except Exception:
                        t = None
                t_str = t.strftime("%H:%M") if t else "time not specified"
            st.error(f"Marked as **serious**. Suggested meetup: {r['suggested_meet_date']} at {t_str}")
        else:
            st.info("Marked as not urgent.")


# ---------- MEDICATION REMINDERS ----------
def medication_reminder_page(role, patient_id=None, patient_name=None):
    st.title("💊 Medicine Reminder System")

    conn = get_connection()
    patients_df = pd.read_sql("SELECT id, name, email FROM patients", conn)
    conn.close()

    with st.form("reminder_form", clear_on_submit=True):
        if role == "doctor":
            patient_opt = ["(none)"]
            if not patients_df.empty:
                patient_opt += (patients_df['name'] + " (id:" + patients_df['id'].astype(str) + ")").tolist()
            selected_patient = st.selectbox("Patient (optional)", patient_opt)
            if selected_patient != "(none)":
                pid = int(selected_patient.split("id:")[1].rstrip(")"))
                prow = patients_df[patients_df["id"] == pid].iloc[0]
                form_patient_id = pid
                form_patient_name = prow["name"]
                default_email = prow["email"]
            else:
                form_patient_id = None
                form_patient_name = None
                default_email = ""
        else:
            form_patient_id = patient_id
            form_patient_name = patient_name
            p_row = patients_df[patients_df["id"] == patient_id].iloc[0]
            default_email = p_row["email"]
            st.info(f"Creating reminder for **{form_patient_name}**")

        med_name = st.text_input("Medicine name")
        dosage = st.text_input("Dosage (e.g., 500 mg)")
        timings = st.text_input("Timings (e.g., 08:00,20:00)")
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start date", date.today())
        with col2:
            end_date = st.date_input("End date", date.today())
        notes = st.text_area("Notes (optional)")
        email_for_reminder = st.text_input("Email to send reminder to", value=default_email)
        send_email_now = st.checkbox("Send confirmation email now", value=True)
        submitted = st.form_submit_button("Save Reminder")

        if submitted:
            if not med_name.strip():
                st.error("❌ Medicine name is required.")
            elif start_date > end_date:
                st.error("❌ End date must be after start date.")

            elif email_for_reminder and not is_valid_email(email_for_reminder):
                st.error("❌ Invalid email address.")
            else:
                conn = get_connection()
                c = conn.cursor()
                c.execute('''
                INSERT INTO medication_reminders
                (patient_id, patient_name, med_name, dosage, timings, start_date, end_date, notes, email)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ''', (form_patient_id, form_patient_name, med_name, dosage, timings,
                      start_date, end_date, notes, email_for_reminder))
                conn.commit()
                conn.close()
                st.success("Reminder saved.")

                if send_email_now and email_for_reminder:
                    subject = f"Medicine reminder set: {med_name}"
                    body = (
                        f"Reminder created for {form_patient_name or 'you'}:\n\n"
                        f"Medicine: {med_name}\nDosage: {dosage}\nTimings: {timings}\n"
                        f"Start: {start_date}\nEnd: {end_date}\nNotes: {notes}\n\n"
                        f"(This is an automated demo confirmation.)"
                    )
                    ok, msg = send_email_reminder(email_for_reminder, subject, body)
                    if ok:
                        st.success("Email confirmation sent.")
                    else:
                        st.error(f"Failed to send email: {msg}")

                # Demo WhatsApp / SMS / Messenger
                with st.expander("📱 Demo: Send via WhatsApp / SMS / Messenger"):
                    w_num = st.text_input("WhatsApp number (demo only)", key=f"w_{med_name}")
                    s_num = st.text_input("SMS number (demo only)", key=f"s_{med_name}")
                    m_id = st.text_input("Messenger ID (demo only)", key=f"m_{med_name}")

                    if st.button("Simulate WhatsApp", key=f"wb_{med_name}"):
                        if w_num:
                            st.success(f"(Demo) Would send WhatsApp reminder to {w_num}")
                        else:
                            st.warning("Enter a WhatsApp number first.")

                    if st.button("Simulate SMS", key=f"sb_{med_name}"):
                        if s_num:
                            st.success(f"(Demo) Would send SMS reminder to {s_num}")
                        else:
                            st.warning("Enter an SMS number first.")

                    if st.button("Simulate Messenger", key=f"mb_{med_name}"):
                        if m_id:
                            st.success(f"(Demo) Would send Messenger reminder to {m_id}")
                        else:
                            st.warning("Enter a Messenger ID first.")

    st.markdown("---")
    st.subheader("Saved reminders")
    conn = get_connection()
    if role == "doctor":
        reminders_df = pd.read_sql("SELECT * FROM medication_reminders ORDER BY created_at DESC", conn)
    else:
        reminders_df = pd.read_sql(
            "SELECT * FROM medication_reminders WHERE patient_id=%s ORDER BY created_at DESC",
            conn,
            params=[patient_id]
        )
    conn.close()

    if reminders_df.empty:
        st.info("No reminders found.")
    else:
        st.dataframe(reminders_df)


# ---------- PATIENT HEALTH RECORD ----------
def patient_my_record(patient_id):
    st.title("📂 My Health Record")

    conn = get_connection()
    df = pd.read_sql("SELECT * FROM patients WHERE id=%s", conn, params=[patient_id])
    conn.close()
    if df.empty:
        st.error("No record found.")
        return

    row = df.iloc[0]
    data = []
    for col in df.columns:
        if col in ("id", "login_password"):
            continue
        val = row[col]
        if pd.isna(val):
            val = ""
        data.append({"Field": col.replace("_", " ").title(), "Value": str(val)})
    table_df = pd.DataFrame(data)

    st.subheader("Current record")
    st.table(table_df)

    st.subheader("History of symptom / record updates")
    conn = get_connection()
    hist_df = pd.read_sql(
        "SELECT edited_at, medical_history, current_diagnosis, allergies, notes "
        "FROM patient_record_history WHERE patient_id=%s ORDER BY edited_at DESC",
        conn,
        params=[patient_id]
    )
    conn.close()
    if hist_df.empty:
        st.info("No previous edits recorded yet.")
    else:
        st.table(hist_df)


def patient_edit_record(patient_id, allow_skip=False):
    st.title("✏️ Edit / Update My Health Record")

    conn = get_connection()
    df = pd.read_sql("SELECT * FROM patients WHERE id=%s", conn, params=[patient_id])
    conn.close()
    if df.empty:
        st.error("No record found.")
        return

    row = df.iloc[0]

    with st.form("edit_record_form"):
        name = st.text_input("Name", value=row["name"] or "")
        age = st.number_input("Age", min_value=0, max_value=120, step=1, value=int(row["age"] or 0))
        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Other"],
            index=["Male", "Female", "Other"].index(row["gender"])
            if row["gender"] in ["Male", "Female", "Other"] else 0
        )
        address = st.text_area("Address", value=row["address"] or "")
        contact = st.text_input("Contact Number", value=row["contact"] or "")
        email = st.text_input("Email", value=row["email"] or "")
        emergency_contact = st.text_input("Emergency Contact", value=row["emergency_contact"] or "")
        blood_group = st.text_input("Blood Group", value=row["blood_group"] or "")
        allergies = st.text_input("Allergies", value=row["allergies"] or "")
        medical_history = st.text_area("Medical History", value=row["medical_history"] or "")
        current_diagnosis = st.text_area("Current Diagnosis", value=row["current_diagnosis"] or "")
        past_medications = st.text_area("Past Medications", value=row["past_medications"] or "")
        treatment_records = st.text_area("Treatment Records", value=row["treatment_records"] or "")
        last_visit = st.date_input(
            "Last Visit Date",
            value=row["last_visit"] if pd.notnull(row["last_visit"]) else date.today()
        )
        doctor_name = st.text_input("Doctor Name (if any)", value=row["doctor"] or "")
        notes = st.text_area("Notes about current symptoms (optional)")
        save_btn = st.form_submit_button("Save Changes")

    if save_btn:
        # -------- VALIDATION --------
        if not is_valid_name(name):
            st.error("❌ Name must contain only letters and spaces.")
            return
        if not is_valid_age(age):
            st.error("❌ Age must be between 0 and 120.")
            return
        if not address.strip():
            st.error("❌ Address cannot be empty.")
            return
        if contact and not is_valid_phone(contact):
            st.error("❌ Contact number must be exactly 10 digits.")
            return
        if not is_valid_email(email):
            st.error("❌ Invalid email address.")
            return
        if not not_future_date(last_visit):
            st.error("❌ Last visit date cannot be in the future.")
            return

        # -------- UPDATE DATABASE --------
        conn = get_connection()
        c = conn.cursor()

        c.execute(
            '''
            UPDATE patients
            SET name=%s, age=%s, gender=%s, address=%s, contact=%s, email=%s,
                emergency_contact=%s, blood_group=%s, allergies=%s, medical_history=%s,
                current_diagnosis=%s, past_medications=%s, treatment_records=%s,
                last_visit=%s, doctor=%s
            WHERE id=%s
            ''',
            (
                name, age, gender, address, contact, email,
                emergency_contact, blood_group, allergies, medical_history,
                current_diagnosis, past_medications, treatment_records,
                last_visit, doctor_name, patient_id
            )
        )

        c.execute(
            '''
            INSERT INTO patient_record_history
            (patient_id, medical_history, current_diagnosis, allergies, notes)
            VALUES (%s,%s,%s,%s,%s)
            ''',
            (patient_id, medical_history, current_diagnosis, allergies, notes)
        )

        conn.commit()
        conn.close()

        st.session_state.just_registered = False
        st.success("✅ Record updated successfully.")

    if allow_skip:
        if st.button("Skip for now"):
            st.session_state.just_registered = False
            st.info("You can edit your health record later from the menu.")



# ---------- APPOINTMENTS ----------
def book_appointment_page(patient_id, patient_name):
    st.title("📅 Book Appointment")

    doctor_keys = list(DOCTORS.keys())
    doctor_labels = [DOCTORS[k]["display"] for k in doctor_keys]
    d_label = st.selectbox("Choose doctor", doctor_labels)
    d_index = doctor_labels.index(d_label)
    selected_doc = doctor_keys[d_index]

    appointment_date = st.date_input("Preferred date", date.today())
    reason = st.text_area("Reason for visit")

    # available slots for that doctor & date
    all_slots = DOCTORS[selected_doc]["slots"]
    conn = get_connection()
    taken_df = pd.read_sql(
        "SELECT appointment_time FROM appointments WHERE doctor_name=%s AND appointment_date=%s AND status!='Cancelled'",
        conn,
        params=[selected_doc, appointment_date]
    )
    conn.close()

    taken_set = set()
    for t in taken_df["appointment_time"]:
        if pd.isna(t):
            continue
        if isinstance(t, pd.Timedelta):
            t = (datetime.min + t).time()
        elif isinstance(t, str):
            try:
                t = datetime.strptime(t, "%H:%M:%S").time()
            except Exception:
                continue
        taken_set.add(t.strftime("%H:%M"))

    free_slots = [s for s in all_slots if s not in taken_set]
    if not free_slots:
        st.warning("All slots are full for this doctor on this date. Please choose another date or doctor.")
        return

    slot_choice = st.selectbox("Choose a time slot", free_slots)

    if st.button("Request Appointment"):
        if appointment_date < date.today():
            st.error("Appointment date cannot be in the past.")
            return

        t_obj = datetime.strptime(slot_choice, "%H:%M").time()
        conn = get_connection()
        c = conn.cursor()
        c.execute('''
        INSERT INTO appointments
        (patient_id, patient_name, doctor_name, appointment_date, appointment_time, reason, status)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        ''', (patient_id, patient_name, selected_doc, appointment_date, t_obj, reason, "Requested"))
        conn.commit()
        conn.close()
        st.success("Appointment requested.")


def patient_appointments_page(patient_id, patient_name):
    st.title("📅 My Appointments")
    tab1, tab2 = st.tabs(["📨 Appointments I booked", "📌 Doctor suggested meet-ups"])

    with tab1:
        conn = get_connection()
        df = pd.read_sql(
            "SELECT appointment_date, appointment_time, doctor_name, reason, status, created_at "
            "FROM appointments WHERE patient_id=%s ORDER BY appointment_date, appointment_time",
            conn,
            params=[patient_id]
        )
        conn.close()
        if df.empty:
            st.info("You have not booked any appointments yet.")
        else:
            def fmt(t):
                if pd.isna(t):
                    return "—"
                if isinstance(t, pd.Timedelta):
                    t = (datetime.min + t).time()
                elif isinstance(t, str):
                    try:
                        t = datetime.strptime(t, "%H:%M:%S").time()
                    except Exception:
                        return t
                return t.strftime("%H:%M")

            df["time"] = df["appointment_time"].apply(fmt)
            df_disp = df[["appointment_date", "time", "doctor_name", "reason", "status", "created_at"]]
            st.table(df_disp.rename(columns={
                "appointment_date": "Date",
                "time": "Time",
                "doctor_name": "Doctor",
                "reason": "Reason",
                "status": "Status",
                "created_at": "Requested on"
            }))

    with tab2:
        conn = get_connection()
        df2 = pd.read_sql(
            "SELECT doctor_name, suggested_meet_date, suggested_meet_time, diagnosis, created_at "
            "FROM doctor_recommendations WHERE patient_id=%s AND serious=1 ORDER BY suggested_meet_date",
            conn,
            params=[patient_id]
        )
        conn.close()
        if df2.empty:
            st.info("No doctor-suggested meet-ups yet.")
        else:
            def fmt2(t):
                if pd.isna(t):
                    return "—"
                if isinstance(t, pd.Timedelta):
                    t = (datetime.min + t).time()
                elif isinstance(t, str):
                    try:
                        t = datetime.strptime(t, "%H:%M:%S").time()
                    except Exception:
                        return t
                return t.strftime("%H:%M")

            df2["time"] = df2["suggested_meet_time"].apply(fmt2)
            df2_disp = df2[["suggested_meet_date", "time", "doctor_name", "diagnosis", "created_at"]]
            st.table(df2_disp.rename(columns={
                "suggested_meet_date": "Suggested Date",
                "time": "Suggested Time",
                "doctor_name": "Doctor",
                "diagnosis": "Reason (diagnosis)",
                "created_at": "Recorded on"
            }))


def doctor_appointments_page():
    st.title("📅 Appointment Centre")
    current_doc = st.session_state.get("doctor_username", "doctor1")
    now = datetime.now()

    tab1, tab2 = st.tabs(["📨 Requested by patients", "📌 Suggested by me"])

    with tab1:
        conn = get_connection()
        df = pd.read_sql(
            "SELECT * FROM appointments WHERE doctor_name=%s ORDER BY appointment_date, appointment_time",
            conn,
            params=[current_doc]
        )
        conn.close()

        if df.empty:
            st.info("No appointment requests yet.")
        else:
            st.subheader("Appointments list")
            for _, r in df.iterrows():
                appt_id = r["id"]
                patient_name = r["patient_name"]
                appt_date = r["appointment_date"]
                appt_time = r["appointment_time"]
                status = r["status"]
                reason = r["reason"]

                if pd.isna(appt_time):
                    appt_dt = datetime.combine(appt_date, dt_time(0, 0))
                    time_str = "—"
                else:
                    if isinstance(appt_time, pd.Timedelta):
                        appt_time = (datetime.min + appt_time).time()
                    elif isinstance(appt_time, str):
                        try:
                            appt_time = datetime.strptime(appt_time, "%H:%M:%S").time()
                        except Exception:
                            appt_time = dt_time(0, 0)
                    appt_dt = datetime.combine(appt_date, appt_time)
                    time_str = appt_time.strftime("%H:%M")

                overdue = (appt_dt < now) and (status != "Completed")
                box = f"#{appt_id} | {appt_date} {time_str} | {patient_name} | Status: {status}\nReason: {reason}"

                if overdue:
                    st.error(box)
                else:
                    st.info(box)

                c1, c2, _ = st.columns(3)
                with c1:
                    if st.button("Mark Completed", key=f"done_{appt_id}"):
                        conn = get_connection()
                        c = conn.cursor()
                        c.execute("UPDATE appointments SET status='Completed' WHERE id=%s", (appt_id,))
                        conn.commit()
                        conn.close()
                        st.success(f"Appointment #{appt_id} marked as Completed.")
                with c2:
                    if st.button("Mark Cancelled", key=f"cancel_{appt_id}"):
                        conn = get_connection()
                        c = conn.cursor()
                        c.execute("UPDATE appointments SET status='Cancelled' WHERE id=%s", (appt_id,))
                        conn.commit()
                        conn.close()
                        st.warning(f"Appointment #{appt_id} marked as Cancelled.")

            st.markdown("---")
            st.dataframe(df)

    with tab2:
        conn = get_connection()
        df2 = pd.read_sql(
            "SELECT patient_name, suggested_meet_date, suggested_meet_time, diagnosis, created_at "
            "FROM doctor_recommendations WHERE doctor_name=%s AND serious=1 "
            "ORDER BY suggested_meet_date, suggested_meet_time",
            conn,
            params=[current_doc]
        )
        conn.close()
        if df2.empty:
            st.info("You have not suggested any meet-ups yet.")
        else:
            def fmt_t(t):
                if pd.isna(t):
                    return "—"
                if isinstance(t, pd.Timedelta):
                    t = (datetime.min + t).time()
                elif isinstance(t, str):
                    try:
                        t = datetime.strptime(t, "%H:%M:%S").time()
                    except Exception:
                        return t
                return t.strftime("%H:%M")

            df2["time"] = df2["suggested_meet_time"].apply(fmt_t)
            df2_disp = df2[["patient_name", "suggested_meet_date", "time", "diagnosis", "created_at"]]
            st.table(df2_disp.rename(columns={
                "patient_name": "Patient",
                "suggested_meet_date": "Meet Date",
                "time": "Meet Time",
                "diagnosis": "Reason (diagnosis)",
                "created_at": "Recorded on"
            }))


# ---------- MAIN APP ----------
st.set_page_config(page_title="Patient Health Record Manager", layout="wide")

# elder-friendly global font
st.markdown("""
<style>
html, body, [class*="css"]  {
    font-size: 18px;
}
</style>
""", unsafe_allow_html=True)

st.title("🏥 Patient Health Record Management System")

init_session()

role_choice = st.sidebar.radio("You are a:", ["Patient", "Doctor"])

if role_choice == "Doctor":
    logged_in = doctor_login()
    if logged_in:
        st.sidebar.markdown(f"**Logged in as:** {st.session_state.get('doctor_display','')}")
        menu = ["Add Patient", "View Records", "Delete Patient",
                "Symptom Chatbot", "Medicine Reminder",
                "Doctor Recommendations", "Appointments"]
        choice = st.sidebar.radio("Doctor Menu", menu)

        if choice == "Add Patient":
            add_patient()
        elif choice == "View Records":
            view_patients()
        elif choice == "Delete Patient":
            delete_patient()
        elif choice == "Symptom Chatbot":
            symptom_chatbot()
        elif choice == "Medicine Reminder":
            medication_reminder_page(role="doctor")
        elif choice == "Doctor Recommendations":
            doctor_recommendations_page()
        elif choice == "Appointments":
            doctor_appointments_page()

        if st.sidebar.button("Logout"):
            do_logout()
    else:
        st.info("Please log in as doctor from the sidebar.")

else:  # Patient
    logged_in = patient_login()
    if logged_in and st.session_state.patient_id:
        pid = st.session_state.patient_id
        pname = st.session_state.patient_name

        if st.session_state.just_registered:
            st.info("Please review or complete your health record. You can skip for now.")
            patient_edit_record(pid, allow_skip=True)
        else:
            menu = ["My Health Record (View)", "Edit My Health Record",
                    "Symptom Checker", "My Medicine Reminders",
                    "Doctor's Suggestions", "Appointments", "Book Appointment"]
            choice = st.sidebar.radio("Patient Menu", menu)

            if choice == "My Health Record (View)":
                patient_my_record(pid)
            elif choice == "Edit My Health Record":
                patient_edit_record(pid, allow_skip=False)
            elif choice == "Symptom Checker":
                symptom_chatbot(logged_in_patient_id=pid)
            elif choice == "My Medicine Reminders":
                medication_reminder_page(role="patient", patient_id=pid, patient_name=pname)
            elif choice == "Doctor's Suggestions":
                patient_view_recommendations(pid)
            elif choice == "Appointments":
                patient_appointments_page(pid, pname)
            elif choice == "Book Appointment":
                book_appointment_page(pid, pname)

        if st.sidebar.button("Logout"):
            do_logout()
    else:
        st.info("Please use the sidebar to Login or Register as a patient.")
