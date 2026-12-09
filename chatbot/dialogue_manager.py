import re

from chatbot.entity_extractor import extract_entities
from services import appointment_service as appt
from services.appointment_service import AppointmentError
from retrieval.knowledge_base import retrieve_hospital_info


class DialogueManager:
    """Multi-turn dialogue manager for the CityCare clinic chatbot."""

    def __init__(self, db_path=None):
        self.db_path = db_path

    def initial_state(self):
        return {
            "flow": None,
            "booking": {},
            "pending": None,
            "appointment_id": None,
            "cancel_candidate": None,
            "reschedule": {},
        }

    @staticmethod
    def _extract_time(value):
        """Parse common time formats and return HH:MM (24-hour)."""
        value = (value or "").strip().lower()

        # 24-hour time, e.g. 09:00 or 17:30.
        match = re.search(r"(?<!\d)([01]?\d|2[0-3]):([0-5]\d)(?!\d)", value)
        if match:
            return f"{int(match.group(1)):02d}:{match.group(2)}"

        # 12-hour time with minutes, e.g. 9:00 AM or 2:30 pm.
        match = re.search(
            r"(?<!\d)(1[0-2]|0?[1-9]):([0-5]\d)\s*(am|pm)\b", value
        )
        if match:
            hour, minute, suffix = int(match.group(1)), match.group(2), match.group(3)
            if suffix == "am":
                hour = 0 if hour == 12 else hour
            else:
                hour = 12 if hour == 12 else hour + 12
            return f"{hour:02d}:{minute}"

        # 12-hour time without minutes, e.g. 9 AM.
        match = re.search(r"\b(1[0-2]|0?[1-9])\s*(am|pm)\b", value)
        if match:
            hour, suffix = int(match.group(1)), match.group(2)
            if suffix == "am":
                hour = 0 if hour == 12 else hour
            else:
                hour = 12 if hour == 12 else hour + 12
            return f"{hour:02d}:00"

        return None

    def _get_time(self, text, entities):
        parsed = self._extract_time(text)
        if parsed:
            return parsed
        entity_time = entities.get("time")
        if entity_time:
            return self._extract_time(str(entity_time)) or str(entity_time).strip()
        return None

    @staticmethod
    def _is_yes(value):
        return value in {
            "yes", "y", "confirm", "confirmed", "yes confirm",
            "book it", "please book", "yes book it",
        }

    @staticmethod
    def _is_no(value):
        return value in {
            "no", "n", "cancel", "no thanks", "keep it",
            "don't book", "do not book",
        }

    def handle(self, text, intent_result, state):
        text = (text or "").strip()
        low = text.lower()
        state = state or self.initial_state()

        # Support session states created by an earlier version of this file.
        state.setdefault("flow", None)
        state.setdefault("booking", {})
        state.setdefault("cancel_candidate", None)
        state.setdefault("reschedule", {})

        intent = intent_result.get("intent", "fallback")
        entities = extract_entities(text) or {}
        selected_time = self._get_time(text, entities)

        # Information requests do not destroy an in-progress booking.
        information_intents = {
            "hospital_location", "hospital_directions", "hospital_hours",
            "pharmacy_availability", "pharmacy_hours",
            "pharmacy_sunday_hours", "appointment_requirements",
        }
        if intent in information_intents:
            return self._format_info(retrieve_hospital_info(intent)), state

        if intent == "list_specialties":
            return "Available specialties: " + ", ".join(
                appt.list_specialties(self.db_path)
            ), state

        if intent == "find_doctor":
            specialties = appt.list_specialties(self.db_path)
            specialty = next((s for s in specialties if s.lower() in low), None)
            if not specialty:
                return "Please mention a specialty. Available specialties: " + ", ".join(
                    specialties
                ), state
            doctors = appt.list_doctors(specialty, self.db_path)
            if not doctors:
                return f"I couldn't find doctors for {specialty}.", state
            return "Doctors available in " + specialty + ": " + ", ".join(
                f"{d['name']} ({d['specialty']})" for d in doctors
            ), state

        if intent == "greet":
            return (
                "Hello! Welcome to CityCare Clinic (demo). I can help you book, "
                "check, reschedule or cancel appointments, and answer hospital "
                "or pharmacy questions."
            ), state
        if intent == "thanks":
            return "You're welcome! Is there anything else I can help you with?", state
        if intent == "goodbye":
            return "Thank you for contacting CityCare Clinic. Take care!", state
        if intent == "out_of_scope":
            from retrieval.knowledge_base import load_hospital
            info = load_hospital()
            return (
                "I'm designed to help with clinic appointments and hospital "
                "information. For other assistance, contact reception at "
                f"{info.get('support_phone', 'the clinic reception')} or "
                f"{info.get('support_email', 'the clinic email')}."
            ), state

        if intent == "fallback" and not state.get("flow"):
            return (
                "I'm not sure I understood. I can help with appointments, doctors, "
                "hospital location, working hours and pharmacy information. "
                "Could you rephrase?"
            ), state

        # Start a new booking.
        if intent in ("book_appointment", "family_booking"):
            state["flow"] = "booking"
            state["booking"] = {
                "patient_name": None,
                "patient_contact": None,
                "specialty": None,
                "doctor_id": None,
                "date": None,
                "time": None,
                "beneficiary": (
                    "family member" if intent == "family_booking" else "patient"
                ),
            }
            return (
                "Certainly. Which medical specialty do you need? Available "
                "specialties: " + ", ".join(appt.list_specialties(self.db_path))
            ), state

        # Appointment status.
        if intent == "appointment_status":
            appointment_id = self._extract_id(text)
            if not appointment_id:
                state["flow"] = "status"
                return "Please enter your appointment ID.", state
            return self._format_appointment(
                appt.get_appointment(appointment_id, self.db_path)
            ), state

        # Start cancellation.
        if intent == "cancel_appointment":
            appointment_id = self._extract_id(text)
            if not appointment_id:
                state["flow"] = "cancel_id"
                return "Please provide the appointment ID you want to cancel.", state
            record = appt.get_appointment(appointment_id, self.db_path)
            if not record or record["status"] != "Confirmed":
                return "I couldn't find an active confirmed appointment with that ID.", state
            state["cancel_candidate"] = appointment_id
            state["flow"] = "cancel_confirm"
            return (
                f"Please confirm cancellation of appointment {appointment_id} "
                f"with {record['doctor']} on {record['appointment_date']} at "
                f"{record['appointment_time']}. Reply YES to cancel or NO to keep it."
            ), state

        # Start rescheduling.
        if intent == "reschedule_appointment":
            state["flow"] = "reschedule_id"
            state["reschedule"] = {}
            return "I can help reschedule. Please provide your existing appointment ID.", state

        # Cancellation conversation.
        if state.get("flow") == "cancel_id":
            appointment_id = self._extract_id(text) or text
            record = appt.get_appointment(appointment_id, self.db_path)
            if not record or record["status"] != "Confirmed":
                return (
                    "I couldn't find an active confirmed appointment with that ID. "
                    "Please check it and try again."
                ), state
            state["cancel_candidate"] = appointment_id
            state["flow"] = "cancel_confirm"
            return (
                f"Cancel appointment {appointment_id} with {record['doctor']} "
                f"on {record['appointment_date']} at {record['appointment_time']}? "
                "Reply YES or NO."
            ), state

        if state.get("flow") == "cancel_confirm":
            if self._is_yes(low):
                try:
                    record = appt.cancel_appointment(
                        state["cancel_candidate"], self.db_path
                    )
                    state["flow"] = None
                    state["cancel_candidate"] = None
                    return (
                        f"Your appointment {record['appointment_id']} has been "
                        "cancelled. The slot is released."
                    ), state
                except AppointmentError as exc:
                    state["flow"] = None
                    state["cancel_candidate"] = None
                    return str(exc), state
            if self._is_no(low):
                state["flow"] = None
                state["cancel_candidate"] = None
                return "No changes made. Your appointment remains active.", state
            return "Please reply YES to confirm cancellation or NO to keep your appointment.", state

        # Appointment status conversation.
        if state.get("flow") == "status":
            appointment_id = self._extract_id(text) or text
            record = appt.get_appointment(appointment_id, self.db_path)
            state["flow"] = None
            return self._format_appointment(record), state

        # Rescheduling conversation.
        if state.get("flow") == "reschedule_id":
            appointment_id = self._extract_id(text) or text
            record = appt.get_appointment(appointment_id, self.db_path)
            if not record or record["status"] != "Confirmed":
                return (
                    "I couldn't find an active appointment with that ID. "
                    "Please check it and try again."
                ), state
            state["reschedule"] = {
                "appointment_id": appointment_id,
                "doctor_id": record["doctor_id"],
            }
            state["flow"] = "reschedule_date"
            return (
                f"Your current appointment is {record['appointment_date']} at "
                f"{record['appointment_time']} with {record['doctor']}. "
                "What new date would you prefer (YYYY-MM-DD, today or tomorrow)?"
            ), state

        if state.get("flow") == "reschedule_date":
            date_text = entities.get("date") or text
            try:
                slots = appt.available_slots(
                    state["reschedule"]["doctor_id"], date_text, self.db_path
                )
            except AppointmentError as exc:
                return str(exc) + " Please provide another date.", state
            if not slots:
                return "There are no available slots on that date. Please choose another date.", state
            state["reschedule"]["date"] = date_text
            state["reschedule"]["slots"] = slots
            state["flow"] = "reschedule_time"
            return "Available times: " + ", ".join(slots) + ". Which time would you prefer?", state

        if state.get("flow") == "reschedule_time":
            if not selected_time:
                return "Please enter a time such as 09:00 or 10:30.", state
            slots = state["reschedule"].get("slots", [])
            if selected_time not in slots:
                return (
                    f"{selected_time} is not available. Please choose one of: "
                    + ", ".join(slots)
                ), state
            state["reschedule"]["time"] = selected_time
            state["flow"] = "reschedule_confirm"
            return (
                f"Please confirm moving appointment "
                f"{state['reschedule']['appointment_id']} to "
                f"{state['reschedule']['date']} at {selected_time}. Reply YES or NO."
            ), state

        if state.get("flow") == "reschedule_confirm":
            if self._is_yes(low):
                try:
                    r = state["reschedule"]
                    record = appt.reschedule_appointment(
                        r["appointment_id"], r["date"], r["time"], self.db_path
                    )
                    state["flow"] = None
                    state["reschedule"] = {}
                    return (
                        "Your appointment has been rescheduled. Existing "
                        f"appointment ID retained: {record['appointment_id']}. "
                        f"New date: {record['appointment_date']}, "
                        f"time: {record['appointment_time']}."
                    ), state
                except (AppointmentError, ValueError) as exc:
                    state["flow"] = "reschedule_date"
                    state["reschedule"].pop("time", None)
                    return (
                        str(exc) + " Your previous booking remains unchanged. "
                        "Please choose another date."
                    ), state
            if self._is_no(low):
                state["flow"] = None
                state["reschedule"] = {}
                return "No changes made to your existing appointment.", state
            return "Please reply YES to confirm the new slot or NO to keep the existing booking.", state

        # Booking conversation.
        if state.get("flow") == "booking":
            booking = state["booking"]

            # Capture a phone number only when a valid 10-digit Indian number is found.
            contact = entities.get("contact")
            if not contact:
                # Fallback for a plain 10-digit mobile number if NLP misses it.
                phone_match = re.search(r"(?<!\d)(?:\+91[-\s]?)?([6-9]\d{9})(?!\d)", text)
                if phone_match:
                    contact = phone_match.group(1)

            if contact:
                digits = re.sub(r"\D", "", str(contact))
                if len(digits) == 10:
                    booking["patient_contact"] = digits
                elif len(digits) == 12 and digits.startswith("91"):
                    booking["patient_contact"] = digits[-10:]

            if entities.get("date"):
                booking["date"] = str(entities["date"]).strip()
            if selected_time:
                booking["time"] = selected_time

            specialties = appt.list_specialties(self.db_path)
            specialty = next((s for s in specialties if s.lower() in low), None)
            if specialty and specialty != booking.get("specialty"):
                booking["specialty"] = specialty
                booking["doctor_id"] = None
                booking["time"] = None

            # Identify the selected doctor.
            if booking.get("specialty") and not booking.get("doctor_id"):
                doctors = appt.list_doctors(booking["specialty"], self.db_path)
                selected_doctor = None
                for doctor in doctors:
                    full = doctor["name"].lower()
                    short = full.replace("dr. ", "").replace("dr ", "")
                    if full in low or short in low:
                        selected_doctor = doctor
                        break

                if selected_doctor:
                    booking["doctor_id"] = selected_doctor["id"]
                elif len(doctors) == 1:
                    booking["doctor_id"] = doctors[0]["id"]
                elif doctors:
                    choices = ", ".join(
                        f"{d['id']}: {d['name']}" for d in doctors
                    )
                    return (
                        f"Available {booking['specialty']} doctors: {choices}. "
                        "Which doctor would you prefer?"
                    ), state

            if not booking.get("specialty"):
                return "Which medical specialty would you like? Available: " + ", ".join(
                    specialties
                ), state

            if not booking.get("doctor_id"):
                return (
                    f"I couldn't identify the doctor for {booking['specialty']}. "
                    "Please enter the doctor's name from the list."
                ), state

            if not booking.get("date"):
                return (
                    "What date would you prefer? Please use YYYY-MM-DD, "
                    "or say today/tomorrow."
                ), state

            try:
                available_slots = appt.available_slots(
                    booking["doctor_id"], booking["date"], self.db_path
                )
            except AppointmentError as exc:
                booking["date"] = None
                booking["time"] = None
                return str(exc) + " Please provide another date.", state

            if not available_slots:
                booking["date"] = None
                booking["time"] = None
                return (
                    "That doctor has no available slots on this date. "
                    "Please choose another date."
                ), state

            if not booking.get("time"):
                return (
                    "Available appointment times: " + ", ".join(available_slots)
                    + ". Which time would you prefer? (Example: 09:00)"
                ), state

            if booking["time"] not in available_slots:
                booking["time"] = None
                return (
                    "That time is not available. Please select one of: "
                    + ", ".join(available_slots)
                ), state

            # Crucial fix: a time-only reply is not accepted as a patient name.
            if not booking.get("patient_name"):
                if (
                    not selected_time
                    and not entities.get("contact")
                    and not entities.get("date")
                    and low not in {"yes", "no", "confirm", "cancel"}
                    and not re.search(r"\d", text)
                ):
                    booking["patient_name"] = text
                if not booking.get("patient_name"):
                    return "May I have the patient's full name?", state

            if not booking.get("patient_contact"):
                return "Please provide a valid 10-digit Indian mobile number for the booking.", state

            doctors = appt.list_doctors(booking["specialty"], self.db_path)
            doctor = next(
                (d for d in doctors if d["id"] == booking["doctor_id"]), None
            )
            if not doctor:
                booking["doctor_id"] = None
                booking["time"] = None
                return "I couldn't verify the selected doctor. Please select the doctor again.", state

            state["flow"] = "booking_confirm"
            return (
                "Please review your appointment:\n"
                f"Patient: {booking['patient_name']}\n"
                f"Contact: {booking['patient_contact']}\n"
                f"Specialty: {booking['specialty']}\n"
                f"Doctor: {doctor['name']}\n"
                f"Date: {booking['date']}\n"
                f"Time: {booking['time']}\n"
                "Reply YES to confirm booking or NO to discard."
            ), state

        # Final booking confirmation.
        if state.get("flow") == "booking_confirm":
            if self._is_yes(low):
                booking = state["booking"]
                try:
                    record = appt.book_appointment(
                        booking["patient_name"],
                        booking["patient_contact"],
                        booking["doctor_id"],
                        booking["date"],
                        booking["time"],
                        self.db_path,
                    )
                    state["flow"] = None
                    state["appointment_id"] = record["appointment_id"]
                    state["booking"] = {}
                    booked_date = record.get("date", record.get("appointment_date"))
                    booked_time = record.get("time", record.get("appointment_time"))
                    return (
                        "Booking confirmed!\n"
                        f"Appointment ID: {record['appointment_id']}\n"
                        f"Doctor: {record['doctor']}\n"
                        f"Date: {booked_date}\n"
                        f"Time: {booked_time}\n"
                        "Please save your appointment ID."
                    ), state
                except AppointmentError as exc:
                    state["flow"] = "booking"
                    booking["time"] = None
                    return str(exc) + " Please choose another available slot.", state

            if self._is_no(low):
                state["flow"] = None
                state["booking"] = {}
                return "The booking was not created. You can start again whenever you're ready.", state

            return "Please reply YES to confirm or NO to discard this booking.", state

        if intent == "check_availability":
            return (
                "To check availability, please tell me the doctor's name "
                "and preferred date (YYYY-MM-DD)."
            ), state
        if intent == "doctor_schedule":
            return "Please tell me the doctor's name or ID so I can retrieve the consultation schedule.", state

        return "I can help with clinic appointments and hospital information. What would you like to do?", state

    @staticmethod
    def _extract_id(text):
        match = re.search(
            r"\b[A-F0-9]{8}-[A-F0-9-]{20,}\b", text or "", re.IGNORECASE
        )
        return match.group(0) if match else None

    @staticmethod
    def _format_appointment(record):
        if not record:
            return "I couldn't find an appointment with that ID."
        return (
            "Appointment details:\n"
            f"ID: {record['appointment_id']}\n"
            f"Patient: {record['patient_name']}\n"
            f"Doctor: {record['doctor']}\n"
            f"Specialty: {record['specialty']}\n"
            f"Date: {record['appointment_date']}\n"
            f"Time: {record['appointment_time']}\n"
            f"Status: {record['status']}"
        )

    @staticmethod
    def _format_info(info):
        if not info:
            return "I couldn't find that information in the hospital knowledge base."
        return "\n".join(
            f"{key.replace('_', ' ').title()}: {value}"
            for key, value in info.items()
        )
