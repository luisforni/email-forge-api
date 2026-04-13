import json
import re
from app.schemas.email import EmailTipo, EmailTono


_TONO_INSTRUCCIONES = {
    EmailTono.FORMAL: (
        "Usa un tono profesional, respetuoso y formal. "
        "Evita contracciones y lenguaje coloquial. "
        "Estructura el email con apertura, desarrollo y cierre corporativo."
    ),
    EmailTono.CASUAL: (
        "Usa un tono cercano, amigable y conversacional. "
        "Puedes usar un lenguaje más relajado y directo. "
        "El email debe sentirse como si viniera de un colega, no de un vendedor."
    ),
    EmailTono.COMERCIAL: (
        "Usa un tono persuasivo y orientado a la acción. "
        "Destaca el valor y los beneficios concretos. "
        "Incluye un call-to-action (CTA) claro al final. "
        "Usa técnicas de copywriting: urgencia, beneficio, prueba social."
    ),
}

_TIPO_CONTEXTO = {
    EmailTipo.VENTA: (
        "Es un email de prospección/venta inicial. "
        "Objetivo: despertar interés y conseguir una reunión o demo. "
        "Incluye: propuesta de valor única, problema que resuelve, CTA para agendar."
    ),
    EmailTipo.SOPORTE: (
        "Es un email de soporte o atención al cliente. "
        "Objetivo: resolver dudas y transmitir confianza. "
        "Incluye: empatía, solución clara, oferta de seguimiento."
    ),
    EmailTipo.SEGUIMIENTO: (
        "Es un email de follow-up tras un contacto previo. "
        "Objetivo: retomar la conversación y avanzar en el proceso. "
        "Incluye: referencia al contacto anterior, nuevo valor aportado, CTA específico."
    ),
    EmailTipo.BIENVENIDA: (
        "Es un email de bienvenida para un nuevo cliente o suscriptor. "
        "Objetivo: generar una primera impresión excelente y onboardear. "
        "Incluye: bienvenida calurosa, próximos pasos, recursos útiles."
    ),
}


def build_prompt(
    tipo: EmailTipo,
    producto: str,
    cliente: str,
    tono: EmailTono,
    idioma: str = "español"
) -> str:
    """Assemble the full LLM prompt for a given email type, tone, product, and audience.

    Combines the tone instruction and type context from the lookup tables above
    and wraps them in a structured prompt that instructs the model to return
    a JSON object with ``subject`` and ``body`` keys only.
    """
    tono_instruccion = _TONO_INSTRUCCIONES[tono]
    tipo_contexto = _TIPO_CONTEXTO[tipo]

    return f"""Eres un experto en email marketing y comunicación empresarial B2B.

TAREA: Genera un email profesional con las siguientes características.

CONTEXTO DEL EMAIL:
- Tipo: {tipo.value}
- {tipo_contexto}

PRODUCTO/SERVICIO: {producto}
CLIENTE OBJETIVO: {cliente}
IDIOMA: {idioma}

TONO A USAR: {tono.value}
- {tono_instruccion}

FORMATO DE RESPUESTA (responde SOLO con este JSON, sin markdown, sin explicaciones):
{{
  "subject": "asunto del email aquí",
  "body": "cuerpo completo del email aquí, con saltos de línea reales usando \\n"
}}

REGLAS:
- El subject debe ser atractivo y específico (máx 60 caracteres)
- El body debe tener entre 150 y 300 palabras
- Personaliza el contenido para el cliente "{cliente}"
- Menciona "{producto}" de forma natural
- No uses placeholders como [NOMBRE] o [EMPRESA], usa referencias genéricas apropiadas
- Responde ÚNICAMENTE con el JSON, nada más"""


def parse_email_response(raw_text: str) -> dict:
    """Parse the raw LLM output into a ``{subject, body}`` dict.

    Attempts three strategies in order:
    1. Direct ``json.loads`` on the stripped text.
    2. Regex extraction of the first JSON object containing both keys.
    3. Individual regex capture of ``subject`` and ``body`` values.

    Falls back to returning the raw text as ``body`` with a generic subject
    if all strategies fail.
    """
    text = raw_text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r'\{[^{}]*"subject"[^{}]*"body"[^{}]*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    subject_match = re.search(r'"subject"\s*:\s*"([^"]+)"', text)
    body_match = re.search(r'"body"\s*:\s*"(.*?)(?:"\s*\}|\Z)', text, re.DOTALL)

    if subject_match and body_match:
        return {
            "subject": subject_match.group(1),
            "body": body_match.group(1).replace('\\n', '\n')
        }

    return {
        "subject": "Email generado",
        "body": text
    }
