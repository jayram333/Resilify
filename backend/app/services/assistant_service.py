import asyncio
from typing import Optional

from app.core.config import is_placeholder_value, settings


class AssistantService:
    """
    Academic Digital Wellness & Social Media Resilience Assistant.
    Uses official Google Gen AI SDK (`google-genai`) strictly on the backend when a valid
    GEMINI_API_KEY is configured, and gracefully falls back to an evidence-based rule engine
    without exposing API keys or breaking chat reliability.
    """

    def __init__(self) -> None:
        self._last_error_reason: Optional[str] = None
        self._last_call_status: str = "idle"

    def _get_effective_key(self) -> str:
        # Read dynamically from settings so tests/runtime updates take effect safely
        return (getattr(settings, "LLM_API_KEY", "") or "").strip()

    def _is_sdk_installed(self) -> bool:
        try:
            from google import genai  # noqa: F401
            return True
        except ImportError:
            return False

    def is_gemini_configured(self) -> bool:
        api_key = self._get_effective_key()
        return bool(api_key) and not is_placeholder_value(api_key)

    def get_configuration_status(self) -> dict:
        configured = self.is_gemini_configured()
        sdk_ok = self._is_sdk_installed()
        model = (getattr(settings, "GEMINI_MODEL", "") or "gemini-2.5-flash").strip()
        if not configured:
            status = "not_configured_fallback_active"
        elif not sdk_ok:
            status = "sdk_missing_fallback_active"
        else:
            status = "configured"
        return {
            "configured": configured,
            "sdkInstalled": sdk_ok,
            "model": model,
            "status": status,
            "fallbackEnabled": True,
            "lastCallStatus": self._last_call_status,
            "lastErrorReason": self._last_error_reason,
        }

    def _classify_gemini_error(self, exc: Exception) -> str:
        msg = str(exc).upper()
        if "API_KEY_INVALID" in msg or "API KEY NOT VALID" in msg or "INVALID ARGUMENT" in msg or "401" in msg or "403" in msg or "PERMISSION_DENIED" in msg:
            return "invalid_api_key"
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "QUOTA" in msg or "RATE" in msg:
            return "quota_exceeded"
        if "404" in msg or "NOT_FOUND" in msg or "NOT SUPPORTED" in msg or "UNAVAILABLE" in msg:
            return "model_unavailable"
        if "TIMEOUT" in msg or "DEADLINE" in msg or "CONNECT" in msg or "NETWORK" in msg:
            return "network_or_timeout"
        return f"api_error_{type(exc).__name__}"

    def _invoke_gemini_sync(self, prompt: str, api_key: str, model_name: str) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=10_000),
        )
        candidate_models = [model_name]
        if model_name != "gemini-2.0-flash":
            candidate_models.append("gemini-2.0-flash")

        last_exc: Optional[Exception] = None
        for idx, candidate in enumerate(candidate_models):
            try:
                response = client.models.generate_content(
                    model=candidate,
                    contents=prompt,
                )
                text = (getattr(response, "text", None) or "").strip()
                if text:
                    return text
            except Exception as exc:
                last_exc = exc
                reason = self._classify_gemini_error(exc)
                # Only retry alternate model if model was unavailable; stop immediately on invalid key/quota
                if reason == "model_unavailable" and idx == 0:
                    continue
                raise
        if last_exc:
            raise last_exc
        raise RuntimeError("Empty Gemini response")

    async def get_reply(self, message: str) -> dict:
        q = message.lower().strip()
        api_key = self._get_effective_key()

        if api_key and not is_placeholder_value(api_key) and self._is_sdk_installed():
            model_name = (getattr(settings, "GEMINI_MODEL", "") or "gemini-2.5-flash").strip()
            prompt = (
                "You are Resilify, an AI Digital Wellness & Social Media Resilience Assistant for general users "
                "(including students, working professionals, and everyday internet users). "
                "Offer supportive, evidence-based, non-diagnostic actionable guidance on screen time balance, "
                "responding calmly to online harassment, preventing burnout, and cultivating focus. "
                "Keep your response concise, structured, empathetic, and clear.\n\n"
                f"User: {message}\nResilify Assistant:"
            )
            try:
                ai_text = await asyncio.to_thread(self._invoke_gemini_sync, prompt, api_key, model_name)
                self._last_call_status = "success"
                self._last_error_reason = None
                return {"reply": ai_text, "mode": "LLM Generative Wellness Intelligence"}
            except Exception as exc:
                reason = self._classify_gemini_error(exc)
                self._last_call_status = "fallback"
                self._last_error_reason = reason
                # Safe log without exposing API keys
                print(f"[Assistant] Gemini fallback triggered ({reason}).")
        elif api_key and is_placeholder_value(api_key):
            self._last_call_status = "fallback"
            self._last_error_reason = "placeholder_api_key"
        elif not api_key:
            self._last_call_status = "fallback"
            self._last_error_reason = "api_key_missing"

        # High-Fidelity Rule-Based Academic Resilience Knowledge Base
        if any(w in q for w in ["insult", "bully", "harass", "threat", "hate", "toxic", "troll"]):
            reply = (
                "When encountering abusive, harassing, or toxic comments online:\n"
                "1. Pause and do not react emotionally: Hostility thrives on provocation.\n"
                "2. Document evidence: Take clear, timestamped screenshots of the comments and handles.\n"
                "3. Enforce boundaries: Block, mute, and report the account to the platform moderators.\n"
                "4. Seek formal support: For severe threats, contact local authorities, workplace/campus welfare teams, or the National Cybercrime Portal (dial 1930).\n"
                "5. Remember: Online attacks reflect the sender's dysregulation, not your personal worth."
            )
            mode = "Cyberbullying Protocol Knowledge Base"

        elif any(w in q for w in ["20-20-20", "eye", "strain", "headache", "screen fatigue"]):
            reply = (
                "The 20-20-20 Rule is an optometrist-verified technique to prevent digital eye strain:\n"
                "â€¢ Every 20 minutes of continuous screen viewing,\n"
                "â€¢ Shift your eyes to look at an object at least 20 feet (6 meters) away,\n"
                "â€¢ Hold your gaze for a minimum of 20 seconds.\n"
                "This relaxes the ciliary muscles in your eyes and prevents dry-eye syndrome during long work or study blocks."
            )
            mode = "Ergonomic Wellness Protocol"

        elif any(w in q for w in ["sleep", "night", "bed", "doomscroll", "insomnia"]):
            reply = (
                "To curb late-night doomscrolling and improve healthy sleep quality:\n"
                "1. Implement a 'Digital Curfew' 45â€“60 minutes prior to your target sleep time.\n"
                "2. Charge your mobile phone outside arm's reach or in another corner of the room.\n"
                "3. Enable monochrome / grayscale display mode after 9:30 PM â€” removing vibrant colors significantly lowers dopamine stimulation.\n"
                "4. Replace phone scrolling with a physical book or relaxing breathing routine."
            )
            mode = "Sleep Hygiene & Habit Strategy"

        elif any(w in q for w in ["focus", "study", "concentrat", "distraction", "exam"]):
            reply = (
                "To sustain deep cognitive focus during work or study periods:\n"
                "1. Use Focus Sprints: 50 minutes of deep concentration + 10 minutes of complete offline break.\n"
                "2. Activate 'Do Not Disturb' focus mode on all mobile and desktop devices.\n"
                "3. Single-tasking: Research shows task-switching between social media and focused tasks reduces retention by up to 40%.\n"
                "4. Prepare your workspace with physical pen and paper to minimize open browser tabs."
            )
            mode = "Academic Focus Optimization"

        elif any(w in q for w in ["burnout", "overwhelm", "stress", "anxious", "exhaust"]):
            reply = (
                "Recognizing and mitigating digital burnout:\n"
                "â€¢ Symptoms: Persistent fatigue, irritability upon receiving notifications, inability to focus on deep work.\n"
                "â€¢ Micro-Detox: Schedule half-day digital sabbaticals on weekends without checking messaging channels.\n"
                "â€¢ Connect offline: Meet friends or colleagues for an in-person coffee or walk rather than endless group chat threads.\n"
                "â€¢ Confidential support: Trained mental health and wellbeing professionals are available through Tele-MANAS (14416) or local healthcare providers."
            )
            mode = "Cognitive Resilience Strategy"

        else:
            reply = (
                "Digital wellbeing is about intentional technology use rather than passive consumption.\n"
                "â€¢ Monitor your daily hours with the Usage Tracker.\n"
                "â€¢ Check message tonality with the AI Sentiment and Cyberbullying Shield.\n"
                "â€¢ Follow your custom recommendations to maintain a healthy digital-life balance.\n\n"
                "Feel free to ask specific questions about dealing with toxic online comments, eye strain, or sleep habits!"
            )
            mode = "Evidence-Based Resilience Knowledge Base"

        return {"reply": reply, "mode": mode}


assistant_service = AssistantService()
