# Email Forge API

API de generación automática de emails usando modelos de lenguaje. Soporta proveedores locales vía Ollama y proveedores cloud (OpenAI, Anthropic, Groq). Implementa el patrón Strategy para que agregar un nuevo proveedor sea tan simple como crear una clase nueva.

---

## Características

- Generación de emails por tipo: **venta**, **soporte**, **seguimiento**, **bienvenida**
- Control de tono: **formal**, **casual**, **comercial**
- Multi-proveedor con selección dinámica en cada request
- Modelos locales sin API key vía [Ollama](https://ollama.com)
- Proveedores cloud: OpenAI, Anthropic, Groq
- Frontend incluido servido desde la misma API
- Swagger UI en `/docs`

---

## Requisitos

- Python 3.11+
- [Ollama](https://ollama.com) instalado localmente (opcional, para modelos locales)

---

## Instalación

```bash
git clone https://github.com/luisforni/email-forge-api.git
cd email-forge-api
pip install -r requirements.txt
```

---

## Configuración

Copiá el archivo de ejemplo y completá las keys que quieras usar:

```bash
cp .env.example .env
```

```env
# Ollama corre localmente, no necesita key
OLLAMA_BASE_URL=http://localhost:11434

# Completá solo los proveedores que uses
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GROQ_API_KEY=
```

Podés dejar vacías las keys de los proveedores que no uses. La API detecta automáticamente cuáles están disponibles.

---

## Levantar la aplicación

```bash
uvicorn app.main:app --reload
```

La API queda disponible en `http://localhost:8000`.

| URL | Descripción |
|-----|-------------|
| `http://localhost:8000` | Frontend web |
| `http://localhost:8000/docs` | Swagger UI interactivo |
| `http://localhost:8000/health` | Health check |
| `http://localhost:8000/api/v1/emails/providers` | Estado de providers |

---

## Con Docker

```bash
docker compose up --build
```

Docker Compose incluye un contenedor de Ollama. Para descargar un modelo:

```bash
docker exec -it ollama ollama pull llama3.2
```

---

## Uso de la API

### Listar proveedores disponibles

```http
GET /api/v1/emails/providers
```

Respuesta:

```json
{
  "providers": [
    {
      "name": "groq",
      "available": true,
      "default_model": "llama-3.3-70b-versatile",
      "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
      "description": "Groq cloud inference — very fast, generous free tier"
    }
  ]
}
```

### Generar un email

```http
POST /api/v1/emails/generate
Content-Type: application/json
```

```json
{
  "tipo": "venta",
  "producto": "software CRM",
  "cliente": "empresa tecnológica",
  "tono": "formal",
  "provider": "groq",
  "idioma": "español"
}
```

Respuesta:

```json
{
  "subject": "Optimice la gestión de sus clientes",
  "body": "Estimado equipo...",
  "provider_used": "groq",
  "model_used": "llama-3.3-70b-versatile",
  "tipo": "venta",
  "tono": "formal",
  "tokens_used": 701,
  "generation_time_ms": 1234.5
}
```

#### Parámetros del request

| Campo | Tipo | Requerido | Opciones | Default |
|-------|------|-----------|----------|---------|
| `tipo` | string | Sí | `venta`, `soporte`, `seguimiento`, `bienvenida` | — |
| `producto` | string | Sí | Texto libre | — |
| `cliente` | string | Sí | Texto libre | — |
| `tono` | string | No | `formal`, `casual`, `comercial` | `formal` |
| `provider` | string | No | `ollama`, `openai`, `anthropic`, `groq` | `ollama` |
| `model` | string | No | Cualquier modelo del provider | Default del provider |
| `idioma` | string | No | Texto libre | `español` |

---

## Modelos disponibles por proveedor

| Provider | Modelos | Requiere key |
|----------|---------|--------------|
| **Ollama** | Cualquier modelo descargado localmente | No |
| **Groq** | `llama-3.3-70b-versatile`, `llama-3.1-8b-instant`, `mixtral-8x7b-32768`, `gemma2-9b-it` | Sí |
| **OpenAI** | `gpt-4o-mini`, `gpt-4o`, `gpt-3.5-turbo` | Sí |
| **Anthropic** | `claude-haiku-4-5-20251001`, `claude-sonnet-4-6`, `claude-opus-4-6` | Sí |

---

## Ejecutar tests

```bash
pip install -r requirements-dev.txt
pytest
```

---

## Estructura del proyecto

```
email-forge-api/
├── app/
│   ├── api/v1/endpoints/
│   │   └── emails.py         # Endpoints HTTP
│   ├── core/
│   │   └── config.py         # Configuración vía variables de entorno
│   ├── providers/
│   │   ├── base.py           # Interfaz Strategy (ABC)
│   │   ├── ollama_provider.py
│   │   ├── openai_provider.py
│   │   ├── anthropic_provider.py
│   │   ├── groq_provider.py
│   │   └── registry.py       # Factory de providers
│   ├── schemas/
│   │   └── email.py          # Modelos Pydantic
│   ├── services/
│   │   ├── email_service.py  # Orquestador principal
│   │   └── prompt_builder.py # Construcción y parseo de prompts
│   └── main.py               # Aplicación FastAPI
├── static/
│   └── index.html            # Frontend web
├── tests/
├── docker-compose.yml
├── requirements.txt
└── .env.example
```
