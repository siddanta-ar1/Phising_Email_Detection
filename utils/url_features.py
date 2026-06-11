import re
import math
from urllib.parse import urlparse


SUSPICIOUS_KEYWORDS = [
    'login', 'verify', 'account', 'secure', 'bank', 'update', 'confirm',
    'password', 'signin', 'wallet', 'suspend', 'alert', 'validate', 'recover',
]

KNOWN_BRANDS = [
    'paypal', 'amazon', 'apple', 'microsoft', 'google', 'facebook', 'netflix',
    'ebay', 'bankofamerica', 'chase', 'wellsfargo', 'citibank', 'instagram',
]

SUSPICIOUS_TLDS = {'tk', 'ml', 'ga', 'cf', 'gq', 'xyz', 'top', 'win', 'info', 'biz'}


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for c in s:
        freq[c] = freq.get(c, 0) + 1
    n = len(s)
    return -sum((v / n) * math.log2(v / n) for v in freq.values())


def extract_url_features(url: str) -> dict:
    try:
        parsed = urlparse(url if '://' in url else 'http://' + url)
    except Exception:
        parsed = urlparse('http://invalid')

    domain = (parsed.netloc or '').split(':')[0]
    path = parsed.path or ''
    query = parsed.query or ''
    parts = domain.split('.')
    tld = parts[-1].lower() if len(parts) > 1 else ''

    # Check for IP address in domain
    is_ip = bool(re.match(r'^\d{1,3}(\.\d{1,3}){3}$', domain))

    # Brand impersonation: brand keyword in domain but domain isn't the brand
    brand_in_domain = any(b in domain.lower() for b in KNOWN_BRANDS)
    is_brand_domain = any(domain.lower() in [f'www.{b}.com', f'{b}.com'] for b in KNOWN_BRANDS)
    brand_impersonation = int(brand_in_domain and not is_brand_domain)

    return {
        'url_length': len(url),
        'domain_length': len(domain),
        'path_length': len(path),
        'query_length': len(query),
        'num_dots': url.count('.'),
        'num_hyphens': url.count('-'),
        'num_underscores': url.count('_'),
        'num_slashes': url.count('/'),
        'num_at': url.count('@'),
        'num_percent': url.count('%'),
        'num_equals': url.count('='),
        'num_ampersand': url.count('&'),
        'num_question': url.count('?'),
        'has_https': int(parsed.scheme == 'https'),
        'has_ip': int(is_ip),
        'has_at_symbol': int('@' in url),
        'has_double_slash_in_path': int('//' in path),
        'num_subdomains': max(0, len(parts) - 2),
        'num_path_segments': len([p for p in path.split('/') if p]),
        'suspicious_keyword_count': sum(1 for kw in SUSPICIOUS_KEYWORDS if kw in url.lower()),
        'brand_impersonation': brand_impersonation,
        'suspicious_tld': int(tld in SUSPICIOUS_TLDS),
        'url_entropy': _entropy(url),
        'domain_entropy': _entropy(domain),
        'digit_ratio': sum(1 for c in url if c.isdigit()) / max(len(url), 1),
        'letter_ratio': sum(1 for c in url if c.isalpha()) / max(len(url), 1),
        'special_char_ratio': sum(1 for c in url if not c.isalnum()) / max(len(url), 1),
        'num_params': len(query.split('&')) if query else 0,
        'token_count': len(re.split(r'[/.\-_?=&]', url)),
    }


def extract_urls_from_email(text: str) -> list:
    pattern = r'https?://[^\s<>"\']+'
    urls = re.findall(pattern, text, re.IGNORECASE)
    # Also catch bare www. URLs
    bare = re.findall(r'(?<!\S)www\.[^\s<>"\']+', text, re.IGNORECASE)
    return list(set(urls + bare))
