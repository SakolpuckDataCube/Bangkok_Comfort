# -*- coding: utf-8 -*-
"""HTTPS context ที่ตรวจใบรับรองเสมอ

Python จาก python.org บน macOS ไม่มี CA bundle จนกว่าจะรัน "Install Certificates.command"
จึงหา CA bundle ที่มีอยู่จริงตามลำดับ: ค่า default ของ Python -> certifi -> ไฟล์ของระบบ
ไม่ปิดการตรวจใบรับรองในทุกกรณี
"""
import os
import ssl

_SYSTEM_BUNDLES = ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt",
                   "/etc/pki/tls/certs/ca-bundle.crt")
_CTX = None


def https_context():
    global _CTX
    if _CTX is not None:
        return _CTX
    ctx = ssl.create_default_context()
    if not ctx.get_ca_certs():
        cafile = None
        try:
            import certifi  # noqa: WPS433 (optional)
            cafile = certifi.where()
        except ImportError:
            cafile = next((p for p in _SYSTEM_BUNDLES if os.path.exists(p)), None)
        if cafile:
            ctx = ssl.create_default_context(cafile=cafile)
    _CTX = ctx
    return ctx
