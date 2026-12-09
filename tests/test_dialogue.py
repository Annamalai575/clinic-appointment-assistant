from chatbot.dialogue_manager import DialogueManager
from chatbot.intent_classifier import IntentClassifier

def test_multi_turn_greeting_and_specialties(db_path):
    manager = DialogueManager(db_path)
    state = manager.initial_state()
    classifier = IntentClassifier()
    answer,state = manager.handle("hello",classifier.predict("hello"),state)
    assert "Welcome" in answer
    answer,state = manager.handle("what specialties do you have",classifier.predict("what specialties do you have"),state)
    assert "Cardiology" in answer

def test_out_of_scope(db_path):
    manager = DialogueManager(db_path)
    state = manager.initial_state()
    classifier = IntentClassifier()
    result = classifier.predict("what is the weather today")
    answer,state = manager.handle("what is the weather today",result,state)
    assert "designed for clinic" in answer.lower()
