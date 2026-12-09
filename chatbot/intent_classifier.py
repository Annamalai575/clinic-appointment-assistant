
import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


INTENTS_PATH = Path(__file__).resolve().parents[1] / "data" / "intents.json"


class IntentClassifier:

    def __init__(self, threshold=0.25, intents_path=INTENTS_PATH):
        self.threshold = float(threshold)

        data = json.loads(
            Path(intents_path).read_text(encoding="utf-8")
        )

        texts = []
        labels = []

        for label, examples in data.items():
            for example in examples:
                texts.append(example)
                labels.append(label)

        self.model = Pipeline([
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    lowercase=True,
                    strip_accents="unicode",
                    sublinear_tf=True
                )
            ),
            (
                "clf",
                LogisticRegression(
                    max_iter=1500,
                    class_weight="balanced"
                )
            )
        ])

        self.model.fit(texts, labels)

    def predict(self, text):

        normalized = re.sub(
            r"\s+", " ", text.lower().strip()
        )

        # Rule-based high-confidence intent detection
        rules = [
            (
                "greet",
                r"^(hi|hello|hey|good morning|good afternoon|good evening)[!. ]*$"
            ),
            (
                "book_appointment",
                r"\b(book|schedule|make|want to book|need to book)\b.*\b(appointment|doctor|consultation|visit)\b"
            ),
            (
                "pharmacy_sunday_hours",
                r"\b(pharmacy|chemist|medical shop)\b.*\b(sunday|weekend)\b|\b(sunday|weekend)\b.*\b(pharmacy|chemist|medical shop)\b"
            ),
            (
                "pharmacy_hours",
                r"\b(pharmacy|chemist|medical shop)\b.*\b(hours|timings|open|close|closing)\b|\b(when does|what time does)\b.*\b(pharmacy|chemist)\b"
            ),
            (
                "pharmacy_availability",
                r"\b(pharmacy|chemist|medical shop)\b.*\b(available|availability|located|where)\b|\b(where is|does .* have)\b.*\b(pharmacy|chemist)\b"
            ),
            (
                "hospital_directions",
                r"\b(directions?|how do i reach|how can i reach|route to|way to)\b.*\b(hospital|clinic)\b|\bhow do i get to\b.*\b(hospital|clinic)\b"
            ),
            (
                "hospital_location",
                r"\b(where is|where's|location|address|located)\b.*\b(hospital|clinic)\b|\b(hospital|clinic)\b.*\b(address|location)\b"
            ),
            (
                "hospital_hours",
                r"\b(hospital|clinic)\b.*\b(hours|timings|open|close)\b|\b(when does|what time does)\b.*\b(hospital|clinic)\b"
            ),
            (
                "appointment_requirements",
                r"\b(documents?|id proof)\b.*\b(bring|carry|need|required)\b|\bwhat should i bring\b|\bwhat do i need for my appointment\b"
            ),
            (
                "list_specialties",
                r"\b(specialties|specialities|departments)\b"
            ),
            (
                "thanks",
                r"^(thanks|thank you|thank you very much)[!. ]*$"
            ),
            (
                "goodbye",
                r"^(bye|goodbye|see you later)[!. ]*$"
            )
        ]

        for intent, pattern in rules:
            if re.search(pattern, normalized):
                return {
                    "intent": intent,
                    "predicted_intent": intent,
                    "confidence": 1.0,
                    "needs_clarification": False
                }

        # ML-based classification for remaining queries
        probabilities = self.model.predict_proba([text])[0]

        index = probabilities.argmax()
        label = self.model.classes_[index]
        confidence = float(probabilities[index])

        if confidence < self.threshold:
            return {
                "intent": "fallback",
                "predicted_intent": label,
                "confidence": confidence,
                "needs_clarification": True
            }

        return {
            "intent": label,
            "predicted_intent": label,
            "confidence": confidence,
            "needs_clarification": False
        }
