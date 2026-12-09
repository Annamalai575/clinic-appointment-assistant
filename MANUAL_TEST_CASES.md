# Manual chatbot test cases

## 1. Initiate booking
- **User:** I want to book an appointment
- **Expected:** Ask for specialty and list available specialties.

## 2. Select specialty
- **User:** Cardiology
- **Expected:** List cardiology doctors.

## 3. Select doctor
- **User:** Dr Ananya Rao
- **Expected:** Continue by asking for date.

## 4. Check doctor availability
- **User:** Check Dr Ananya Rao availability on a future Monday
- **Expected:** Return available slots after doctor/date are provided.

## 5. Select appointment time
- **User:** 10:00
- **Expected:** Capture time if it is an offered slot.

## 6. Confirm booking
- **User:** YES
- **Expected:** Create a database record and return UUID appointment ID.

## 7. List specialties
- **User:** What specialties do you have?
- **Expected:** Return specialties from SQLite.

## 8. Find doctors
- **User:** Find a dermatologist
- **Expected:** Return doctors in Dermatology.

## 9. Doctor schedule
- **User:** What are Dr Ananya Rao's hours?
- **Expected:** Return configured weekday/time schedule.

## 10. Appointment status
- **User:** Check appointment status
- **Expected:** Ask for appointment ID, then retrieve status.

## 11. Initiate rescheduling
- **User:** I need to reschedule my appointment
- **Expected:** Ask for existing appointment ID.

## 12. Change appointment date
- **User:** 2026-12-21
- **Expected:** Check schedule and return available times.

## 13. Cancel appointment
- **User:** Cancel my appointment
- **Expected:** Ask for appointment ID and explicit confirmation.

## 14. Verify confirmation
- **User:** Check booking confirmation
- **Expected:** Retrieve appointment by ID and show status.

## 15. Hospital location
- **User:** Where is the hospital?
- **Expected:** Return configured demo address.

## 16. Hospital directions
- **User:** How do I reach the hospital?
- **Expected:** Return directions and nearby placeholder landmarks.

## 17. Hospital hours
- **User:** What are hospital working hours?
- **Expected:** Return configured demo hours.

## 18. Pharmacy availability
- **User:** Does the hospital have a pharmacy?
- **Expected:** Return pharmacy availability and location.

## 19. Pharmacy hours
- **User:** What are pharmacy operating hours?
- **Expected:** Return configured pharmacy hours.

## 20. Pharmacy Sunday
- **User:** Is the pharmacy open on Sunday?
- **Expected:** Return configured Sunday status and hours.

## 21. Family booking
- **User:** Book an appointment for my mother
- **Expected:** Start booking flow; clarify beneficiary/patient name.

## 22. Preparation instructions
- **User:** What documents should I bring?
- **Expected:** Return configured preparation checklist.

## 23. Irrelevant query
- **User:** Tell me about stock markets
- **Expected:** Explain supported scope and provide configured support contacts.

## 24. Insurance query
- **User:** Can you process my insurance claim?
- **Expected:** Explain unsupported insurance assistance and redirect to support.

## 25. Unknown query
- **User:** asdfgh
- **Expected:** Ask the user to rephrase; do not invent an answer.
