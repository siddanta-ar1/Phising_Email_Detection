import random
import pandas as pd
import numpy as np

random.seed(42)
np.random.seed(42)

# ---------------------------------------------------------------------------
# URL generators
# ---------------------------------------------------------------------------

def _rand_str(n, chars='abcdefghijklmnopqrstuvwxyz0123456789'):
    return ''.join(random.choices(chars, k=n))

def _rand_hex(n=16):
    return ''.join(random.choices('0123456789abcdef', k=n))

def _rand_ip():
    return '.'.join(str(random.randint(1, 254)) for _ in range(4))

BRANDS = ['paypal', 'amazon', 'apple', 'microsoft', 'netflix', 'ebay', 'bankofamerica', 'chase']
SUSPICIOUS_PATHS = ['login', 'verify', 'account', 'secure', 'update', 'confirm', 'signin', 'validate']
LEGIT_TLDS = ['com', 'org', 'net', 'edu', 'gov', 'io', 'co']
SUSP_TLDS = ['tk', 'ml', 'ga', 'xyz', 'top', 'win', 'info']

PHISHING_URL_GENERATORS = [
    # IP-based URL
    lambda: f"http://{_rand_ip()}/{random.choice(SUSPICIOUS_PATHS)}.php?token={_rand_hex()}",
    # Misspelled brand with suspicious TLD
    lambda: f"http://{_rand_str(8)}.{random.choice(SUSP_TLDS)}/{random.choice(SUSPICIOUS_PATHS)}?id={_rand_hex(8)}",
    # Brand name in subdomain of lookalike
    lambda: f"http://{random.choice(BRANDS)}-{random.choice(SUSPICIOUS_PATHS)}.{_rand_str(8)}.com/{random.choice(SUSPICIOUS_PATHS)}",
    # Brand name used to deceive: brand.com-something.com
    lambda: f"http://{random.choice(BRANDS)}.com-{random.choice(SUSPICIOUS_PATHS)}.{_rand_str(6)}.com/",
    # Long obfuscated URL with lots of params
    lambda: (
        f"https://secure-{random.choice(BRANDS)}.{_rand_str(6)}.com/{random.choice(SUSPICIOUS_PATHS)}"
        f"?userid={_rand_hex(8)}&token={_rand_hex(20)}&redirect=http%3A%2F%2F{_rand_str(6)}.com"
    ),
    # URL with @ symbol (redirects to IP)
    lambda: f"http://www.{random.choice(BRANDS)}.com@{_rand_ip()}/",
    # Excessive subdomains
    lambda: f"http://{random.choice(SUSPICIOUS_PATHS)}.{_rand_str(5)}.{random.choice(BRANDS)}.{_rand_str(5)}.com/signin",
    # Short domain with many params (credential harvesting pattern)
    lambda: (
        f"http://{_rand_str(5)}.{random.choice(SUSP_TLDS)}/p?"
        f"user={_rand_hex(6)}&pass={_rand_hex(6)}&src=email"
    ),
]

LEGITIMATE_URL_GENERATORS = [
    lambda: f"https://www.{random.choice(['amazon','google','facebook','twitter','linkedin','github','reddit','stackoverflow'])}.com/{random.choice(['', 'about', 'help', 'news', 'blog', 'products', 'contact'])}",
    lambda: f"https://{random.choice(['docs','support','help','blog','news','developer'])}.{random.choice(['microsoft','apple','google','amazon','github','mozilla'])}.com/{random.choice(['', 'article', 'guide', 'reference', 'tutorial'])}",
    lambda: f"https://www.{random.choice(['nytimes','bbc','cnn','reuters','theguardian','wired'])}.com/{random.choice(['news','world','technology','science','business'])}",
    lambda: f"https://{random.choice(['mail','drive','calendar','maps','photos'])}.google.com/",
    lambda: f"https://www.{random.choice(['python','nodejs','reactjs','vuejs','django','flask'])}.org/{random.choice(['docs', 'tutorial', 'guide', 'download', 'install'])}",
    lambda: f"https://{_rand_str(random.randint(4, 10), 'abcdefghijklmnopqrstuvwxyz')}.{random.choice(LEGIT_TLDS)}/{random.choice(['', 'about', 'contact', 'services', 'products'])}",
    lambda: f"https://en.wikipedia.org/wiki/{_rand_str(8, 'abcdefghijklmnopqrstuvwxyz').capitalize()}",
    lambda: f"https://www.youtube.com/watch?v={_rand_str(11, 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_')}",
]


def generate_url_dataset(n_samples: int = 4000) -> pd.DataFrame:
    urls, labels = [], []
    half = n_samples // 2
    for _ in range(half):
        urls.append(random.choice(PHISHING_URL_GENERATORS)())
        labels.append(1)
    for _ in range(half):
        urls.append(random.choice(LEGITIMATE_URL_GENERATORS)())
        labels.append(0)
    df = pd.DataFrame({'url': urls, 'label': labels})
    return df.sample(frac=1, random_state=42).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Email generators
# ---------------------------------------------------------------------------

FIRST_NAMES = ['John', 'Sarah', 'Michael', 'Emily', 'David', 'Jessica', 'Robert', 'Ashley', 'James', 'Jennifer', 'Daniel', 'Megan', 'Chris', 'Amanda', 'Brian']
LEGIT_BRANDS = ['Amazon', 'Google', 'Microsoft', 'GitHub', 'Shopify', 'Stripe', 'Notion', 'Slack', 'Zoom', 'Dropbox', 'Figma', 'Linear']
PRODUCTS = ['Wireless Headphones', 'Laptop Stand', 'USB-C Hub', 'Mechanical Keyboard', '4K Monitor', 'Webcam', 'SSD Drive', 'Smart Speaker']
MEETING_TOPICS = ['Q4 Planning', 'Product Roadmap Review', 'Sprint Retrospective', 'Team Check-in', 'Budget Review', 'Design Sync']
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def _phishing_url():
    return random.choice(PHISHING_URL_GENERATORS)()


PHISHING_TEMPLATES = [
    lambda: f"""Dear {random.choice(['Customer', 'User', 'Account Holder', 'Valued Member'])},

We have detected UNUSUAL ACTIVITY on your {random.choice(BRANDS)} account. Your account has been TEMPORARILY SUSPENDED for security reasons.

To restore access to your account, you must verify your identity IMMEDIATELY by clicking the link below:

{_phishing_url()}

IMPORTANT: If you do not verify your account within 24 HOURS, your account will be permanently deleted and all associated data will be lost.

This is your FINAL NOTICE.

{random.choice(BRANDS)} Security Team
Do not reply to this email.""",

    lambda: f"""URGENT ACTION REQUIRED

Hello,

We noticed your {random.choice(BRANDS)} payment information needs to be updated. Your account will be SUSPENDED unless you update your billing details immediately.

Click here to update now: {_phishing_url()}

You have {random.randint(12, 48)} hours before your account is closed.

Failure to update will result in:
- Loss of account access
- Cancellation of all services
- Loss of rewards points

Update your payment information: {_phishing_url()}

{random.choice(BRANDS)} Billing Department""",

    lambda: f"""Dear {random.choice(['Customer', 'User', 'Member'])},

Congratulations! You have been selected to receive a ${random.randint(50, 500)} reward from {random.choice(BRANDS)}.

To CLAIM YOUR REWARD before it expires, click the link below:

>> {_phishing_url()} <<

This offer expires in 24 hours! Do not miss out on your FREE reward.

Simply verify your account details to receive your reward instantly.

Claim now: {_phishing_url()}

{random.choice(BRANDS)} Rewards Program""",

    lambda: f"""SECURITY ALERT - Account Compromised

Dear Account Holder,

Our security systems have detected that your {random.choice(BRANDS)} account may have been compromised. Multiple failed login attempts were detected from {random.randint(2, 10)} unknown locations.

To PROTECT your account, you must reset your password IMMEDIATELY:

{_phishing_url()}

If you do not take action within 48 HOURS, we will be forced to permanently close your account.

WARNING: Do not ignore this message. Your personal and financial information may be at risk.

{random.choice(BRANDS)} Trust & Safety""",

    lambda: f"""Dear Valued Customer,

Your {random.choice(BRANDS)} account is due for mandatory verification. As part of our security update, all users must re-verify their accounts.

VERIFY NOW: {_phishing_url()}

Your account will be LIMITED until verification is complete. You will be unable to:
- Make transactions
- Access account features
- View account history

Verify your account NOW to avoid service interruption: {_phishing_url()}

This is an automated message. Please do not reply.

{random.choice(BRANDS)} Account Services""",
]


LEGITIMATE_TEMPLATES = [
    lambda: f"""Hi {random.choice(FIRST_NAMES)},

Thank you for your recent order! We're pleased to let you know that your order #{random.randint(100000, 999999)} has shipped.

Order Summary:
- Item: {random.choice(PRODUCTS)}
- Tracking Number: 1Z{random.randint(100000000, 999999999)}
- Estimated Delivery: {random.choice(MONTHS)} {random.randint(1, 28)}, 2024

Track your shipment anytime using the tracking number above at our website.

Questions about your order? Contact our support team at support@{random.choice(LEGIT_BRANDS).lower()}.com

Best regards,
The {random.choice(LEGIT_BRANDS)} Team

---
You received this email because you made a purchase. To manage notifications, visit your account settings.""",

    lambda: f"""Hello {random.choice(FIRST_NAMES)},

Welcome to {random.choice(LEGIT_BRANDS)}! We're thrilled to have you on board.

Your account has been successfully created. Here's how to get started:

1. Complete your profile
2. Explore the key features in your dashboard
3. Check out our getting started guide

Our support team is available Monday-Friday, 9am-6pm EST if you need any help.

Best,
The {random.choice(LEGIT_BRANDS)} Team""",

    lambda: f"""Hi {random.choice(FIRST_NAMES)},

This is a reminder about your upcoming meeting:

Meeting: {random.choice(MEETING_TOPICS)}
Date: {random.choice(MONTHS)} {random.randint(1, 28)}, 2024
Time: {random.randint(9, 17)}:{random.choice(['00', '30'])} {random.choice(['AM', 'PM'])} EST
Duration: {random.choice([30, 45, 60, 90])} minutes

Attendees: {random.randint(3, 12)} participants

A calendar invite has been sent to your email. Please accept or decline at your earliest convenience.

Best,
{random.choice(FIRST_NAMES)} from {random.choice(LEGIT_BRANDS)}""",

    lambda: f"""Dear {random.choice(FIRST_NAMES)},

Your {random.choice(MONTHS)} statement is now available.

Account Summary:
- Statement Period: {random.choice(MONTHS)} 1-{random.randint(28, 31)}, 2024
- Total Transactions: {random.randint(5, 50)}
- Closing Balance: ${random.randint(500, 9999)}.{random.randint(0, 99):02d}

No action is required. This is an informational statement only.

Log in to your account at {random.choice(LEGIT_BRANDS).lower()}.com to view your complete statement.

Thank you for being a valued customer.

{random.choice(LEGIT_BRANDS)} Finance Team

This is an automated notification. Please do not reply to this email.""",

    lambda: f"""Hi {random.choice(FIRST_NAMES)},

We've just released some exciting new features in {random.choice(LEGIT_BRANDS)}!

What's new this month:
- Improved performance and reliability
- New {random.choice(['dashboard', 'reporting', 'collaboration', 'integration'])} features
- Bug fixes and UI improvements

Check out the full release notes on our blog.

We'd love to hear what you think. Reply to this email with your feedback!

Happy to help,
The {random.choice(LEGIT_BRANDS)} Product Team

---
You're receiving this because you opted in to product updates. Unsubscribe at any time.""",
]


def generate_email_dataset(n_samples: int = 3000) -> pd.DataFrame:
    texts, labels = [], []
    half = n_samples // 2
    for _ in range(half):
        texts.append(random.choice(PHISHING_TEMPLATES)())
        labels.append(1)
    for _ in range(half):
        texts.append(random.choice(LEGITIMATE_TEMPLATES)())
        labels.append(0)
    df = pd.DataFrame({'text': texts, 'label': labels})
    return df.sample(frac=1, random_state=42).reset_index(drop=True)
