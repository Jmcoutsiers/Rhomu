"""
Cliente liviano para disparar la revalidación on-demand de Next.js (POST /api/revalidate)
desde el botón "Publicar cambios en la web".
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class RevalidateResult:
    ok: bool
    status_code: int | None
    message: str


def trigger_web_revalidation(web_url: str, secret: str, timeout: float = 10.0) -> RevalidateResult:
    base = (web_url or "").strip().rstrip("/")
    if not base:
        return RevalidateResult(
            ok=False,
            status_code=None,
            message="No está configurada la URL del sitio web. Configurala en 'Configuración'.",
        )
    if not (secret or "").strip():
        return RevalidateResult(
            ok=False,
            status_code=None,
            message="Falta el secreto de revalidación (REVALIDATE_SECRET). Configuralo en 'Configuración'.",
        )

    endpoint = f"{base}/api/revalidate"
    req = urllib.request.Request(
        endpoint,
        data=b"{}",
        method="POST",
        headers={
            "Authorization": f"Bearer {secret.strip()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read().decode("utf-8", errors="replace")
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                data = {}
            if status == 200 and data.get("revalidated"):
                ts = data.get("timestamp", "")
                return RevalidateResult(
                    ok=True,
                    status_code=status,
                    message=f"Web actualizada correctamente ({base}). Caché invalidado ({ts}).",
                )
            return RevalidateResult(
                ok=True,
                status_code=status,
                message=f"Respuesta recibida ({status}): {body[:200]}",
            )
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        if exc.code == 401:
            return RevalidateResult(
                ok=False,
                status_code=401,
                message="La web rechazó el secreto de revalidación (HTTP 401). Verificá REVALIDATE_SECRET en Configuración.",
            )
        return RevalidateResult(
            ok=False,
            status_code=exc.code,
            message=f"La web respondió HTTP {exc.code}: {body[:200]}",
        )
    except urllib.error.URLError as exc:
        return RevalidateResult(
            ok=False,
            status_code=None,
            message=(
                f"No se pudo conectar con {endpoint}. "
                f"Si estás probando en local, verificá que la web esté iniciada ('npm run dev' en Rhomu). "
                f"Detalle: {exc.reason}"
            ),
        )
    except Exception as exc:  # pragma: no cover
        return RevalidateResult(
            ok=False,
            status_code=None,
            message=f"Error inesperado al actualizar la web: {exc}",
        )
