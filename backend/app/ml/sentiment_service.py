import os
import joblib
import numpy as np
from fastapi import HTTPException, status
from app.ml.text_cleaner import clean_text

_LOCAL_MODEL_DIR = os.path.join(os.path.dirname(__file__), "saved_models")
_LEGACY_MODEL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../ml_models/saved_models"))
_MODEL_DIR = _LOCAL_MODEL_DIR if os.path.isdir(_LOCAL_MODEL_DIR) else _LEGACY_MODEL_DIR
MODEL_PATH = os.path.join(_MODEL_DIR, "sentiment_model.joblib")
VEC_PATH = os.path.join(_MODEL_DIR, "sentiment_vectorizer.joblib")
EXPECTED_CLASSES = {"positive", "neutral", "negative"}


class SentimentService:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.load_error = None
        self._load_model()

    def _load_model(self):
        try:
            if not (os.path.exists(MODEL_PATH) and os.path.exists(VEC_PATH)):
                self.load_error = "Trained sentiment model or vectorizer artifact not found."
                print(f"Error loading sentiment model: {self.load_error}")
                return

            model = joblib.load(MODEL_PATH)
            vectorizer = joblib.load(VEC_PATH)

            # Verify vectorizer and classifier feature dimensions & label mapping match
            test_vec = vectorizer.transform(["compatibility check"])
            if hasattr(model, "n_features_in_") and test_vec.shape[1] != model.n_features_in_:
                raise ValueError(
                    f"Feature dimension mismatch: vectorizer={test_vec.shape[1]}, model={model.n_features_in_}"
                )
            model_classes = {str(c).lower() for c in getattr(model, "classes_", [])}
            if not EXPECTED_CLASSES.issubset(model_classes):
                raise ValueError(f"Unexpected sentiment classes: {model_classes}")

            self.model = model
            self.vectorizer = vectorizer
            self.load_error = None
            print("Sentiment NLP model loaded successfully.")
        except Exception as e:
            self.model = None
            self.vectorizer = None
            self.load_error = f"{type(e).__name__}: {e}"
            print(f"Error loading sentiment model: {self.load_error}")

    def analyze(self, text: str) -> dict:
        if self.model is None or self.vectorizer is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Sentiment analysis model is unavailable on the server ({self.load_error or 'artifacts missing'}).",
            )

        cleaned = clean_text(text)
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter meaningful text containing alphanumeric words to analyze.",
            )

        vec = self.vectorizer.transform([cleaned])
        probs = self.model.predict_proba(vec)[0]
        classes = [str(c).lower() for c in self.model.classes_]
        prob_dict = {classes[i]: float(np.clip(probs[i], 0.0, 1.0)) for i in range(len(classes))}
        best_idx = int(np.argmax(probs))
        pred_class = classes[best_idx]
        confidence = float(np.clip(probs[best_idx], 0.0, 1.0))

        if pred_class not in EXPECTED_CLASSES:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Invalid sentiment label produced by model: {pred_class}",
            )

        if pred_class == "positive":
            summary = "Text exhibits encouraging, constructive, and uplifting emotional markers."
            suggestion = "Acknowledge progress and share positive reinforcement with your peers."
        elif pred_class == "negative":
            summary = "Elevated stress, frustration, or cognitive fatigue markers detected in text."
            suggestion = "Take a 10-minute offline breathing break before sending emotionally sensitive replies."
        else:
            summary = "Text maintains balanced, objective, and informational tone."
            suggestion = "Continue communicating with clarity and respect."

        return {
            "sentiment": pred_class,
            "confidence": round(confidence, 3),
            "summary": summary,
            "suggestion": suggestion,
            "scores": {k: round(v, 3) for k, v in prob_dict.items()},
        }


sentiment_service = SentimentService()
