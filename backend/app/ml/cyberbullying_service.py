import os
import joblib
import numpy as np
from fastapi import HTTPException, status
from app.ml.text_cleaner import clean_text

_LOCAL_MODEL_DIR = os.path.join(os.path.dirname(__file__), "saved_models")
_LEGACY_MODEL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../ml_models/saved_models"))
_MODEL_DIR = _LOCAL_MODEL_DIR if os.path.isdir(_LOCAL_MODEL_DIR) else _LEGACY_MODEL_DIR
MODEL_PATH = os.path.join(_MODEL_DIR, "cyberbullying_model.joblib")
VEC_PATH = os.path.join(_MODEL_DIR, "cyberbullying_vectorizer.joblib")

VALID_CATEGORIES = {
    "Non-bullying",
    "Insulting language",
    "Harassment",
    "Threatening language",
    "Hate-related language",
}

RISK_LEVEL_MAP = {
    "Threatening language": "Severe",
    "Hate-related language": "High",
    "Insulting language": "Medium",
    "Harassment": "Medium",
    "Non-bullying": "Low",
}


class CyberbullyingService:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.load_error = None
        self._load_model()

    def _load_model(self):
        try:
            if not (os.path.exists(MODEL_PATH) and os.path.exists(VEC_PATH)):
                self.load_error = "Trained cyberbullying model or vectorizer artifact not found."
                print(f"Error loading cyberbullying model: {self.load_error}")
                return

            model = joblib.load(MODEL_PATH)
            vectorizer = joblib.load(VEC_PATH)

            test_vec = vectorizer.transform(["compatibility check"])
            if hasattr(model, "n_features_in_") and test_vec.shape[1] != model.n_features_in_:
                raise ValueError(
                    f"Feature dimension mismatch: vectorizer={test_vec.shape[1]}, model={model.n_features_in_}"
                )
            model_classes = {str(c) for c in getattr(model, "classes_", [])}
            if not VALID_CATEGORIES.issubset(model_classes):
                raise ValueError(f"Unexpected cyberbullying classes: {model_classes}")

            self.model = model
            self.vectorizer = vectorizer
            self.load_error = None
            print("Cyberbullying classification model loaded successfully.")
        except Exception as e:
            self.model = None
            self.vectorizer = None
            self.load_error = f"{type(e).__name__}: {e}"
            print(f"Error loading cyberbullying model: {self.load_error}")

    def analyze(self, text: str) -> dict:
        if self.model is None or self.vectorizer is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Cyberbullying classification model is unavailable on the server ({self.load_error or 'artifacts missing'}).",
            )

        cleaned = clean_text(text)
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter meaningful text containing alphanumeric words to evaluate.",
            )

        vec = self.vectorizer.transform([cleaned])
        probs = self.model.predict_proba(vec)[0]
        classes = [str(c) for c in self.model.classes_]
        prob_dict = {classes[i]: float(np.clip(probs[i], 0.0, 1.0)) for i in range(len(classes))}
        best_idx = int(np.argmax(probs))
        pred_class = classes[best_idx]
        confidence = float(np.clip(probs[best_idx], 0.0, 1.0))

        if pred_class not in VALID_CATEGORIES:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Invalid cyberbullying category produced by model: {pred_class}",
            )

        risk_level = RISK_LEVEL_MAP[pred_class]

        if pred_class == "Threatening language":
            safe_response = "Do not reply. Screenshot the interaction with timestamps, block the individual, and report to local authorities or the National Cybercrime Portal (Helpline 1930)."
        elif pred_class == "Hate-related language":
            safe_response = "Flag the message to the platform moderators. Refrain from engaging, and seek support from trusted peers, HR/grievance teams, or counseling services."
        elif pred_class in ["Insulting language", "Harassment"]:
            safe_response = "Do not participate in escalatory retaliation. Restrict the sender's account, mute notifications, and focus on constructive peer interactions."
        else:
            safe_response = "The interaction appears benign. Maintain standard digital etiquette and boundaries."

        return {
            "category": pred_class,
            "confidence": round(confidence, 3),
            "riskLevel": risk_level,
            "safeResponse": safe_response,
            "limitations": "Predictions are probabilistic linguistic classifications and should not be treated as legal verdicts or automated user accusations.",
            "categoryBreakdown": {k: round(v, 3) for k, v in prob_dict.items()},
        }


cyberbullying_service = CyberbullyingService()
