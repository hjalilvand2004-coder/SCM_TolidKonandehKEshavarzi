# -*- coding: utf-8 -*-
"""کمک‌آزمون — TOTP استاندارد برای ورود دومرحله‌ای مدیر در تست‌ها."""
import base64
import hashlib
import hmac
import struct
import time

DEMO_TOTP_SECRET = "JBSWY3DPEHPK3PXP"


def totp(secret: str = DEMO_TOTP_SECRET, step: int = 30, t: int = None) -> str:
    key = base64.b32decode(secret, casefold=True)
    counter = int(t if t is not None else time.time()) // step
    msg = struct.pack(">Q", counter)
    dig = hmac.new(key, msg, hashlib.sha1).digest()
    off = dig[-1] & 0x0F
    return str((struct.unpack(">I", dig[off:off + 4])[0] & 0x7FFFFFFF) % 10 ** 6).zfill(6)


def login_payload(username: str, password: str, role: str = "") -> dict:
    """بدنه لاگین — برای نقش admin کد دومرحله‌ای ضمیمه می‌شود."""
    body = {"username": username, "password": password}
    if role == "admin" or username == "admin":
        body["totp_code"] = totp()
    return body
