import requests
import re
import time
import secrets
import string

BASE_URL = "https://chat-tempmail.com"
API_KEY = "CHAT_TEMPMAIL_API_KEY"


def _random_string(length=12):
    return "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(length))


def _get_headers():
    if API_KEY == "CHAT_TEMPMAIL_API_KEY":
        raise RuntimeError("请先将 openai_register.py 中的 API_KEY 替换为真实 ChatTempMail API key")
    return {"X-API-Key": API_KEY, "Content-Type": "application/json"}


def get_email_and_token():
    try:
        headers = _get_headers()

        # 1. Fetch available domains
        r = requests.get(f"{BASE_URL}/api/email/domains", headers=headers, timeout=30)
        r.raise_for_status()
        domains = r.json().get("domains", [])
        if not domains:
            print("[Error] ChatTempMail 没有可用域名")
            return None, None
        domain = domains[0]

        # 2. Generate a random email local part
        local_part = _random_string(10)

        # 3. Create the temporary mailbox
        r = requests.post(
            f"{BASE_URL}/api/emails/generate",
            headers=headers,
            json={"name": local_part, "expiryTime": 3600000, "domain": domain},
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        email_id = data.get("id")
        email = data.get("email")
        if not email_id or not email:
            print("[Error] ChatTempMail 创建邮箱失败")
            return None, None

        print(f"[*] 已获取临时邮箱: {email}")
        return email, email_id
    except Exception as e:
        print(f"[Error] 获取邮箱失败: {e}")
        return None, None


def _extract_code(subject, text, html_text=""):
    """Extract a verification code from email text, preferring xAI/common service formats."""
    text = text or ""
    html_text = html_text or ""
    subject = subject or ""
    full_text = f"{subject}\n{text}\n{html_text}"

    # 1. xAI subject-level verification code format: EB5-XJA xAI confirmation code
    m = re.search(r"\b([A-Z0-9]{3}-[A-Z0-9]{3})\b.*confirmation\s*code", subject, re.IGNORECASE)
    if m:
        return m.group(1).upper()

    # 2. General xAI/OpenAI verification code formats (mixed letters and digits)
    patterns = [
        # xAI body: code below to validate ... EB5-XJA
        r"code\s+below\s+to\s+validate.*?\n\s*([A-Z0-9]{3}-[A-Z0-9]{3})\s*\n",
        # General alphanumeric verification code: ABC-123, 123-ABC, A1B-2C3
        r"\b([A-Z0-9]{3}-[A-Z0-9]{3})\b",
        # verification code is 123456
        r"(?:verification\s*code|code\s*is)[:\s]+(\d{6})",
        # Chinese verification code
        r"(?:验证码|代码|确认码)[:\s为]+(\d{6})",
        # code: 123456
        r"(?:code|验证码)[:\s]+(\d{6})",
        # Six-digit number with context
        r"\b(\d{6})\b(?:\s*(?:is your|作为您的)\s*(?:verification\s*code|code|验证码))?",
    ]

    for pat in patterns:
        m = re.search(pat, full_text, re.IGNORECASE | re.DOTALL)
        if m:
            code = m.group(1)
            if code:
                return code.upper() if "-" in code else code

    # 3. Fallback: match six-digit numbers only in plain text, avoiding HTML color codes
    if text:
        for m in re.finditer(r"(?<!#)\b(\d{6})\b", text):
            code = m.group(1)
            if not code.startswith("20"):
                return code
    return None


def _is_verification_email(subject, sender):
    """Return whether the message looks like a verification email."""
    keywords = ["verification", "code", "验证码", "确认码", "xai", "x.ai", "openai", "grok"]
    text = f"{subject} {sender}".lower()
    return any(k in text for k in keywords)


def get_oai_code(email_id, email):
    try:
        headers = _get_headers()
        deadline = time.time() + 180  # Poll for up to 180 seconds

        while time.time() < deadline:
            r = requests.get(f"{BASE_URL}/api/emails/{email_id}", headers=headers, timeout=30)
            r.raise_for_status()
            messages = r.json().get("messages", [])

            # Sort newest-first by received time.
            messages.sort(key=lambda m: m.get("received_at", 0), reverse=True)

            # Check messages that look like verification emails first.
            verification_msgs = [m for m in messages if _is_verification_email(m.get("subject", ""), m.get("from_address", ""))]
            other_msgs = [m for m in messages if m not in verification_msgs]
            ordered_msgs = verification_msgs + other_msgs

            for msg in ordered_msgs:
                msg_id = msg.get("id")
                if not msg_id:
                    continue

                # Fetch message details
                r = requests.get(f"{BASE_URL}/api/emails/{email_id}/{msg_id}", headers=headers, timeout=30)
                r.raise_for_status()
                detail = r.json().get("message", {})

                subject = detail.get("subject", "")
                text = detail.get("content", "")
                html_content = detail.get("html", "") or ""
                sender = detail.get("from_address", "")

                code = _extract_code(subject, text, html_content)
                if code:
                    # xAI codes use WVB-8OE format; OTP fields usually need six alphanumeric characters, so remove the hyphen.
                    if "-" in code:
                        code = code.replace("-", "")
                    print(f"[*] 获取到验证码: {code}")
                    # Delete the processed message to avoid extracting it again.
                    try:
                        requests.delete(f"{BASE_URL}/api/emails/{email_id}/{msg_id}", headers=headers, timeout=10)
                    except Exception:
                        pass
                    return code
            time.sleep(3)

        print("[Error] 轮询超时，未获取到验证码")
        return None
    except Exception as e:
        print(f"[Error] 获取验证码失败: {e}")
        return None
