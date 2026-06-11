import re
import string


URGENT_WORDS = [
    'urgent', 'immediately', 'suspended', 'verify', 'confirm', 'action required',
    'expires', 'limited time', 'warning', 'alert', 'click here', 'act now',
    'your account', 'will be closed', 'will be deleted', 'within 24 hours',
    'within 48 hours', 'unusual activity', 'unauthorized', 'compromised',
    'validate', 'reactivate', 'restore', 'update your', 'important notice',
]


def clean_email_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'https?://\S+|www\.\S+', ' SUSPICIOUSURL ', text)
    text = re.sub(r'\S+@\S+\.\S+', ' EMAIL ', text)
    text = text.lower()
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def extract_email_features(text: str) -> dict:
    if not isinstance(text, str):
        text = ""
    lower = text.lower()
    return {
        'length': len(text),
        'url_count': len(re.findall(r'https?://\S+|www\.\S+', text, re.I)),
        'urgent_word_count': sum(1 for w in URGENT_WORDS if w in lower),
        'caps_word_count': len(re.findall(r'\b[A-Z]{3,}\b', text)),
        'exclamation_count': text.count('!'),
        'question_count': text.count('?'),
        'html_present': int(bool(re.search(r'<[a-z][\s\S]*?>', text, re.I))),
        'special_char_ratio': sum(1 for c in text if c in string.punctuation) / max(len(text), 1),
        'digit_ratio': sum(1 for c in text if c.isdigit()) / max(len(text), 1),
        'generic_greeting': int(bool(re.search(
            r'\b(dear customer|dear user|dear member|dear account holder|hello valued)\b', lower
        ))),
        'dollar_sign_count': text.count('$'),
        'avg_word_length': (
            sum(len(w) for w in text.split()) / max(len(text.split()), 1)
        ),
    }
