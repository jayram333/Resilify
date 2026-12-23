import re

_CONTRACTIONS = (
    (r"\bdon't\b", "do not"),
    (r"\bdidn't\b", "did not"),
    (r"\bdoesn't\b", "does not"),
    (r"\bwon't\b", "will not"),
    (r"\bcan't\b", "cannot"),
    (r"\bcannot\b", "cannot"),
    (r"\bcouldn't\b", "could not"),
    (r"\bshouldn't\b", "should not"),
    (r"\bwouldn't\b", "would not"),
    (r"\bisn't\b", "is not"),
    (r"\baren't\b", "are not"),
    (r"\bwasn't\b", "was not"),
    (r"\bweren't\b", "were not"),
    (r"\bhaven't\b", "have not"),
    (r"\bhasn't\b", "has not"),
    (r"\bhadn't\b", "had not"),
    (r"\bi'm\b", "i am"),
    (r"\byou're\b", "you are"),
    (r"\bthey're\b", "they are"),
    (r"\bwe're\b", "we are"),
    (r"\bi've\b", "i have"),
    (r"\bi'll\b", "i will"),
)


def clean_text(text: str) -> str:
    """
    Context-preserving NLP preprocessing pipeline:
    - Lowercases and removes URLs, HTML tags, and @mentions while retaining #hashtag words
    - Expands negative contractions ("don't" -> "do not") so negations stay intact
    - Preserves negation tokens ("not", "never", "no", "cannot") and emotional context
    """
    if not text or not isinstance(text, str):
        return ""

    text = text.lower()
    text = text.replace("’", "'").replace("‘", "'")
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"<.*?>+", " ", text)
    text = re.sub(r"@\w+", " ", text)
    text = re.sub(r"#(\w+)", r"\1", text)

    for pattern, repl in _CONTRACTIONS:
        text = re.sub(pattern, repl, text)

    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text
