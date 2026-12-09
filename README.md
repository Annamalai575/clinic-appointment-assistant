# Hybrid AI-Powered Clinic Appointment Booking Assistant

A modular Streamlit clinic chatbot using TF-IDF + Logistic Regression intent classification, spaCy-assisted entity extraction, a dialogue manager, SQLite transactional appointment services, JSON hospital knowledge, and optional OpenAI response phrasing.

## 1. Features
- Doctor and specialty discovery
- Multi-turn appointment booking with explicit confirmation and UUID appointment ID
- Availability checking and prevention of double booking
- Appointment status, rescheduling and cancellation
- Hospital location, directions, hours, pharmacy and preparation information
- Intent confidence threshold and deterministic fallback
- Pytest test suite

## 2. Project setup (VS Code / Windows PowerShell)

```powershell
cd clinic_appointment_chatbot
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Optional spaCy English model (the app has a fallback if it is not installed):
```powershell
python -m spacy download en_core_web_sm
```

Create your environment file:
```powershell
copy .env.example .env
```
Add your OpenAI API key to `.env` only if you want optional LLM phrasing. The chatbot works without it.

Initialize and launch:
```powershell
python -c "from database.seed import seed_database; seed_database()"
streamlit run app.py
```

## 3. Run tests
```powershell
pytest -q
```

## 4. Streamlit Community Cloud deployment
1. Push the complete project folder to a GitHub repository.
2. In Streamlit Community Cloud, select the repository and `app.py`.
3. Add optional `OPENAI_API_KEY` and other variables in App Settings > Secrets.
4. Deploy.

The SQLite database is suitable for an assignment demo. Streamlit Community Cloud local storage may be ephemeral; use a managed database for persistent multi-user production deployments.

## 5. Configuration
- `OPENAI_API_KEY`: optional; without it deterministic responses are used.
- `OPENAI_MODEL`: defaults to `gpt-4o-mini`.
- `HOSPITAL_DB_PATH`: defaults to `clinic.db`.
- `INTENT_THRESHOLD`: defaults to `0.35`.

Replace the synthetic values in `data/hospital.json` and `data/doctors.json` before presenting real-world information. Support phone/email are placeholders.

## 6. Architecture and data flow
Streamlit input -> TF-IDF/Logistic Regression -> dialogue manager -> retrieval / appointment service -> verified response -> optional LLM wording -> Streamlit.

The database service is the source of truth for all appointment transactions. The LLM does not write to the database or confirm transactions.

## 7. Database tables
`specialties`, `doctors`, `doctor_availability`, `appointments`, `hospital_information`, and `pharmacy_information`. Foreign keys are enabled. Appointment slots are protected by a unique constraint and `BEGIN IMMEDIATE` transaction.

## 8. Model justification
TF-IDF with unigrams and bigrams captures useful word and phrase patterns for a compact intent dataset. Logistic Regression is fast, interpretable enough for a coursework prototype, supports class probabilities, and works offline. spaCy is used for NLP entity extraction when its English model is installed; regular-expression/date rules provide a lightweight fallback.

## 9. 25 manual test scenarios
1. **Initiate booking** — User: “I want to book an appointment” Expected: Ask for specialty and list available specialties.
2. **Select specialty** — User: “Cardiology” Expected: List cardiology doctors.
3. **Select doctor** — User: “Dr Ananya Rao” Expected: Continue by asking for date.
4. **Check doctor availability** — User: “Check Dr Ananya Rao availability on a future Monday” Expected: Return available slots after doctor/date are provided.
5. **Select appointment time** — User: “10:00” Expected: Capture time if it is an offered slot.
6. **Confirm booking** — User: “YES” Expected: Create a database record and return UUID appointment ID.
7. **List specialties** — User: “What specialties do you have?” Expected: Return specialties from SQLite.
8. **Find doctors** — User: “Find a dermatologist” Expected: Return doctors in Dermatology.
9. **Doctor schedule** — User: “What are Dr Ananya Rao's hours?” Expected: Return configured weekday/time schedule.
10. **Appointment status** — User: “Check appointment status” Expected: Ask for appointment ID, then retrieve status.
11. **Initiate rescheduling** — User: “I need to reschedule my appointment” Expected: Ask for existing appointment ID.
12. **Change appointment date** — User: “2026-12-21” Expected: Check schedule and return available times.
13. **Cancel appointment** — User: “Cancel my appointment” Expected: Ask for appointment ID and explicit confirmation.
14. **Verify confirmation** — User: “Check booking confirmation” Expected: Retrieve appointment by ID and show status.
15. **Hospital location** — User: “Where is the hospital?” Expected: Return configured demo address.
16. **Hospital directions** — User: “How do I reach the hospital?” Expected: Return directions and nearby placeholder landmarks.
17. **Hospital hours** — User: “What are hospital working hours?” Expected: Return configured demo hours.
18. **Pharmacy availability** — User: “Does the hospital have a pharmacy?” Expected: Return pharmacy availability and location.
19. **Pharmacy hours** — User: “What are pharmacy operating hours?” Expected: Return configured pharmacy hours.
20. **Pharmacy Sunday** — User: “Is the pharmacy open on Sunday?” Expected: Return configured Sunday status and hours.
21. **Family booking** — User: “Book an appointment for my mother” Expected: Start booking flow; clarify beneficiary/patient name.
22. **Preparation instructions** — User: “What documents should I bring?” Expected: Return configured preparation checklist.
23. **Irrelevant query** — User: “Tell me about stock markets” Expected: Explain supported scope and provide configured support contacts.
24. **Insurance query** — User: “Can you process my insurance claim?” Expected: Explain unsupported insurance assistance and redirect to support.
25. **Unknown query** — User: “asdfgh” Expected: Ask the user to rephrase; do not invent an answer.

## 10. Limitations and production hardening
- Demo hospital address, landmarks, hours and contact details are placeholders.
- Doctor schedule is synthetic. Update JSON data and reseed the database when changing doctors.
- The intent training set is a starter dataset; add utterance variations from your evaluation set and retrain.
- The app uses a local SQLite file. For production/multiple replicas, use a managed relational database and authentication.
- Add patient identity verification before allowing status lookup, rescheduling or cancellation in a real deployment.
- Do not collect medical history or sensitive health details in this administrative demo.
- This application is not a medical advice or emergency triage service.
