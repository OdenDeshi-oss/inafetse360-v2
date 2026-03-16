"""
Utilidades de seguridad para rutas publicas y autenticacion.

- Rate limiting simple en memoria
- Honeypot y tiempo minimo de llenado
- Verificacion opcional con reCAPTCHA v3
- Tokens firmados para flujos publicos
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass

import requests
from flask import current_app, request
from itsdangerous import URLSafeTimedSerializer, BadTimeSignature, BadSignature, SignatureExpired


_RATE_LIMIT_STATE: dict[str, list[float]] = {}
_RATE_LIMIT_LOCK = threading.Lock()


class SecurityError(Exception):
    """Error controlado de seguridad."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after: int


def get_client_ip() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        first = forwarded.split(",", 1)[0].strip()
        if first:
            return first
    return request.remote_addr or "127.0.0.1"


def _normalize_action(value: str) -> str:
    cleaned = []
    for char in str(value or ""):
        if char.isalnum() or char in ("-", "_", ":"):
            cleaned.append(char)
        else:
            cleaned.append("_")
    return "".join(cleaned).strip("_") or "action"


def check_rate_limit(key: str, limit: int, window_seconds: int) -> RateLimitResult:
    now = time.time()
    safe_key = _normalize_action(key)

    with _RATE_LIMIT_LOCK:
        timestamps = _RATE_LIMIT_STATE.get(safe_key, [])
        valid_after = now - window_seconds
        timestamps = [ts for ts in timestamps if ts > valid_after]

        if len(timestamps) >= limit:
            retry_after = max(1, int(window_seconds - (now - timestamps[0])))
            _RATE_LIMIT_STATE[safe_key] = timestamps
            return RateLimitResult(False, 0, retry_after)

        timestamps.append(now)
        _RATE_LIMIT_STATE[safe_key] = timestamps
        return RateLimitResult(True, max(0, limit - len(timestamps)), 0)


def enforce_rate_limit(key: str, limit: int, window_seconds: int):
    result = check_rate_limit(key, limit, window_seconds)
    if not result.allowed:
        raise SecurityError(
            f"Demasiadas solicitudes. Intente nuevamente en {result.retry_after} segundos.",
            status_code=429,
        )


def build_rate_key(scope: str, *parts: object) -> str:
    values = [_normalize_action(scope), _normalize_action(get_client_ip())]
    for part in parts:
        if part is None:
            continue
        values.append(_normalize_action(str(part)))
    return ":".join(values)


def recaptcha_enabled() -> bool:
    return bool(
        current_app.config.get("RECAPTCHA_V3_SITE_KEY")
        and current_app.config.get("RECAPTCHA_V3_SECRET_KEY")
    )


def verify_recaptcha_v3(token: str, *, action: str, remote_ip: str | None = None):
    if not recaptcha_enabled():
        return

    if not token:
        raise SecurityError("No se pudo validar la solicitud. Recargue la pagina e intente otra vez.", 422)

    secret = current_app.config.get("RECAPTCHA_V3_SECRET_KEY")
    threshold = float(current_app.config.get("RECAPTCHA_V3_THRESHOLD", 0.5))

    payload = {
        "secret": secret,
        "response": token,
    }
    if remote_ip:
        payload["remoteip"] = remote_ip

    try:
        resp = requests.post(
            "https://www.google.com/recaptcha/api/siteverify",
            data=payload,
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        raise SecurityError(f"No fue posible verificar la solicitud en este momento: {exc}", 503) from exc

    if not data.get("success"):
        raise SecurityError("La verificacion de seguridad no fue valida.", 422)

    score = float(data.get("score", 0.0) or 0.0)
    action_value = str(data.get("action") or "")

    if action_value and action_value != action:
        raise SecurityError("La verificacion de seguridad no coincide con la accion esperada.", 422)

    if score < threshold:
        raise SecurityError("La solicitud fue marcada como sospechosa. Intente nuevamente.", 422)


def enforce_public_request_guard(
    payload: dict | None,
    *,
    action: str,
    captcha_required: bool = True,
    min_seconds: int | None = None,
):
    payload = payload or {}
    honeypot_field = str(current_app.config.get("BOT_HONEYPOT_FIELD", "website"))
    honeypot_value = str(payload.get(honeypot_field) or "").strip()
    if honeypot_value:
        raise SecurityError("Solicitud invalida.", 422)

    started_at = payload.get("form_started_at")
    min_seconds = int(min_seconds if min_seconds is not None else current_app.config.get("PUBLIC_FORM_MIN_SECONDS", 4))
    if started_at not in (None, ""):
        try:
            started_ms = int(started_at)
            elapsed = (time.time() * 1000 - started_ms) / 1000
            if elapsed < min_seconds:
                raise SecurityError("La solicitud fue demasiado rapida. Revise sus datos e intente nuevamente.", 422)
        except (ValueError, TypeError):
            raise SecurityError("No se pudo validar el tiempo de llenado.", 422)

    if captcha_required and recaptcha_enabled():
        verify_recaptcha_v3(
            str(payload.get("captcha_token") or ""),
            action=action,
            remote_ip=get_client_ip(),
        )


def _get_serializer() -> URLSafeTimedSerializer:
    secret = current_app.config.get("SECRET_KEY", "")
    return URLSafeTimedSerializer(secret_key=secret, salt="inafetse-public-security")


def create_signed_token(purpose: str, data: dict) -> str:
    serializer = _get_serializer()
    return serializer.dumps({
        "purpose": purpose,
        "data": data,
    })


def verify_signed_token(token: str, *, purpose: str, max_age_seconds: int) -> dict:
    serializer = _get_serializer()
    try:
        payload = serializer.loads(token, max_age=max_age_seconds)
    except SignatureExpired as exc:
        raise SecurityError("La verificacion expiro. Vuelva a intentarlo.", 422) from exc
    except (BadSignature, BadTimeSignature) as exc:
        raise SecurityError("Token de verificacion invalido.", 422) from exc

    if payload.get("purpose") != purpose:
        raise SecurityError("Token de verificacion invalido.", 422)

    return payload.get("data") or {}
