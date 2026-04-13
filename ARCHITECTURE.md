# Arquitectura — Email Forge API

Este documento describe el flujo completo del código desde que el usuario hace click en "Generar email" hasta que recibe la respuesta, y explica el rol de cada archivo, clase y función del proyecto.

---

## Flujo completo de una generación

```
Usuario hace click en "Generar email"
          │
          ▼
[static/index.html]
  fetch POST /api/v1/emails/generate
          │
          ▼
[app/main.py]
  FastAPI recibe el request y lo enruta
          │
          ▼
[app/api/v1/endpoints/emails.py]
  generate_email(request: EmailRequest)
          │
          ▼
[app/services/email_service.py]
  EmailGenerationService.generate_email()
    │
    ├─► [app/providers/registry.py]
    │     get_provider(name) → instancia del provider
    │
    ├─► [provider].is_available()
    │     verifica si el provider está listo
    │
    ├─► [app/services/prompt_builder.py]
    │     build_prompt() → string del prompt
    │
    ├─► [provider].generate(prompt)
    │     llama a la API externa o a Ollama local
    │     devuelve GenerationResult(text, model, tokens)
    │
    └─► [app/services/prompt_builder.py]
          parse_email_response(text) → {subject, body}
          │
          ▼
  Construye EmailResponse y lo retorna
          │
          ▼
[app/api/v1/endpoints/emails.py]
  Serializa a JSON y responde HTTP 200
          │
          ▼
[static/index.html]
  Muestra subject, body, metadata en pantalla
```

---

## Archivos y su responsabilidad

### `app/main.py`

Punto de entrada de la aplicación. Crea la instancia de `FastAPI`, registra los middlewares (CORS), monta el router de emails bajo el prefijo `/api/v1/emails`, y sirve el frontend estático desde `/static`. Define también el endpoint `/health` y la ruta raíz `/` que devuelve el `index.html`.

---

### `app/core/config.py`

#### Clase `Settings`

Lee todas las variables de configuración desde el archivo `.env` y desde las variables de entorno del sistema usando `pydantic-settings`. Centraliza en un solo lugar las URLs base y las API keys de todos los proveedores. La opción `extra = "ignore"` permite que el `.env` tenga campos adicionales sin romper la validación.

#### Función `get_settings()`

Función decorada con `@lru_cache` que garantiza que `Settings` se instancie una sola vez durante toda la vida de la aplicación. Cualquier módulo que importe `settings` recibe siempre el mismo objeto.

---

### `app/schemas/email.py`

Define los contratos de datos que viajan entre el cliente, la API y los servicios internos.

#### `EmailTipo`

Enum con los cuatro tipos de email soportados: `venta`, `soporte`, `seguimiento`, `bienvenida`. Cada valor se mapea a un contexto de prompt diferente en `prompt_builder.py`.

#### `EmailTono`

Enum con los tres tonos disponibles: `formal`, `casual`, `comercial`. Controla el estilo de redacción que el LLM debe aplicar.

#### `ProviderName`

Enum con los identificadores de los proveedores registrados: `ollama`, `openai`, `anthropic`, `groq`. Se usa como clave en el registry.

#### `EmailRequest`

Modelo Pydantic que valida el cuerpo del request de generación. Incluye validaciones de longitud para `producto` y `cliente`, y valores por defecto para `tono`, `provider` e `idioma`.

#### `EmailResponse`

Modelo Pydantic que define la estructura de la respuesta. Incluye el email generado (`subject`, `body`) y metadatos de la generación (`provider_used`, `model_used`, `tokens_used`, `generation_time_ms`).

#### `ProviderStatus`

Snapshot del estado de un provider en un momento dado: nombre, disponibilidad, modelo por defecto, lista de modelos y descripción.

#### `ProvidersResponse`

Wrapper que agrupa una lista de `ProviderStatus`. Es la respuesta del endpoint `GET /api/v1/emails/providers`.

---

### `app/providers/base.py`

Define la interfaz del patrón Strategy que todos los providers deben cumplir.

#### `GenerationResult`

Dataclass que encapsula la salida cruda de cualquier LLM: el texto generado, el nombre del modelo usado y el conteo de tokens (opcional, ya que Ollama no siempre lo reporta de la misma manera).

#### `BaseEmailProvider`

Clase abstracta (ABC) que actúa como contrato del patrón Strategy. Todo provider concreto debe:
- Declarar los atributos de clase `name`, `default_model`, `available_models` y `description`.
- Implementar `generate()`: envía el prompt al LLM y devuelve un `GenerationResult`.
- Implementar `is_available()`: determina si el provider está operativo.

La clase también provee `get_model()`, un método concreto que devuelve el modelo indicado en el request o el modelo por defecto del provider cuando no se especifica ninguno.

---

### `app/providers/ollama_provider.py`

#### `OllamaProvider`

Provider para modelos locales. Se comunica con una instancia de Ollama corriendo en la misma máquina (o en la red local) a través de su API HTTP. No requiere ninguna API key.

- `generate()`: hace un POST a `/api/generate` de Ollama con `stream: false` para recibir toda la respuesta en un solo JSON. Lee el campo `response` y, cuando está disponible, el campo `eval_count` como conteo de tokens.
- `is_available()`: hace un GET a `/api/tags` con timeout de 5 segundos. Si Ollama no está corriendo, esta llamada falla silenciosamente y retorna `False`.

---

### `app/providers/openai_provider.py`

#### `OpenAIProvider`

Provider para los modelos GPT de OpenAI. Se comunica con la API oficial mediante la autenticación por Bearer token.

- `generate()`: hace un POST a `/v1/chat/completions` con el rol `user` y parámetros de temperatura y tokens máximos. Extrae el contenido del primer `choice` y los tokens totales del campo `usage`.
- `is_available()`: retorna `True` si `OPENAI_API_KEY` tiene un valor no vacío. No hace ninguna llamada de red en este paso para no agregar latencia al endpoint de providers.

---

### `app/providers/anthropic_provider.py`

#### `AnthropicProvider`

Provider para los modelos Claude de Anthropic. Usa la API de Messages con el header `anthropic-version: 2023-06-01`.

- `generate()`: hace un POST a `/v1/messages`. La respuesta de Anthropic usa `content[0].text` para el texto y tiene conteos separados de tokens de entrada y salida que se suman.
- `is_available()`: retorna `True` si `ANTHROPIC_API_KEY` tiene un valor no vacío.

---

### `app/providers/groq_provider.py`

#### `GroqProvider`

Provider para la inferencia cloud de Groq. Groq expone una API compatible con el formato de OpenAI, por lo que la estructura del request y la respuesta son idénticas a `OpenAIProvider`.

- `generate()`: hace un POST a `/openai/v1/chat/completions` de Groq con autenticación Bearer. El timeout es de 30 segundos (más bajo que los otros cloud providers porque Groq es significativamente más rápido).
- `is_available()`: retorna `True` si `GROQ_API_KEY` tiene un valor no vacío.

---

### `app/providers/registry.py`

Implementa el patrón Factory sobre los providers.

Al importarse, instancia un provider de cada tipo y los almacena en el diccionario `_registry`, indexado por `ProviderName`. Esto significa que cada provider es un singleton: se crea una sola vez al arrancar la aplicación.

#### `get_provider(name)`

Busca el provider por nombre en `_registry` y lanza `ValueError` si no existe. Es el punto de entrada que usa el service para obtener el provider correcto según el request del usuario.

#### `get_all_providers()`

Retorna todos los providers registrados. Lo usa `EmailGenerationService.get_providers_status()` para consultar la disponibilidad de todos en paralelo.

---

### `app/services/prompt_builder.py`

Responsable de construir el prompt que se envía al LLM y de parsear la respuesta.

#### Diccionarios `_TONO_INSTRUCCIONES` y `_TIPO_CONTEXTO`

Tablas de lookup que mapean cada enum (`EmailTono`, `EmailTipo`) a una instrucción de texto en español. Estos textos se inyectan directamente en el prompt para guiar al modelo.

#### `build_prompt(tipo, producto, cliente, tono, idioma)`

Arma el prompt completo combinando el contexto del tipo de email, las instrucciones de tono, los datos del producto y cliente, y el idioma deseado. El prompt instruye explícitamente al LLM a responder **únicamente** con un JSON con dos campos: `subject` y `body`.

#### `parse_email_response(raw_text)`

Los LLMs, especialmente los modelos locales pequeños, no siempre respetan el formato JSON solicitado. Esta función implementa tres niveles de fallback:

1. **Parse directo**: intenta `json.loads()` sobre el texto completo.
2. **Extracción por regex**: busca un bloque `{...}` que contenga las claves `subject` y `body`.
3. **Extracción individual**: captura `subject` y `body` por separado con regex más permisivos.
4. **Último recurso**: devuelve el texto crudo como `body` con un subject genérico.

---

### `app/services/email_service.py`

#### `EmailGenerationService`

Orquestador central que coordina todos los componentes del sistema para producir un email. No conoce los detalles de ningún provider específico — trabaja exclusivamente con la interfaz `BaseEmailProvider`.

#### `generate_email(request)`

Flujo completo de generación:
1. Obtiene la instancia del provider desde el registry.
2. Verifica disponibilidad del provider; lanza `RuntimeError` si no está disponible.
3. Construye el prompt con `build_prompt()`.
4. Registra logs de inicio con provider, tipo y tono.
5. Llama a `provider.generate()` y mide el tiempo de ejecución.
6. Registra logs de finalización con modelo, tiempo y tokens.
7. Parsea la respuesta con `parse_email_response()`.
8. Construye y retorna el `EmailResponse` final.

#### `get_providers_status()`

Itera sobre todos los providers registrados, consulta su disponibilidad y construye una lista de `ProviderStatus`. Lo usa el endpoint `GET /providers`.

#### `email_service`

Instancia singleton de `EmailGenerationService` creada al importar el módulo. Los endpoints la inyectan directamente.

---

### `app/api/v1/endpoints/emails.py`

Capa de transporte HTTP. Es responsable de recibir requests, delegar en el service y traducir errores del dominio a respuestas HTTP.

#### `generate_email(request)`

Endpoint `POST /api/v1/emails/generate`. Recibe un `EmailRequest` validado por Pydantic, lo pasa al `email_service`, y retorna el `EmailResponse`. Convierte `RuntimeError` (provider no disponible) en HTTP 503, y cualquier otra excepción en HTTP 500.

#### `list_providers()`

Endpoint `GET /api/v1/emails/providers`. Devuelve el estado actual de todos los providers registrados en formato `ProvidersResponse`.

---

### `static/index.html`

Interfaz web de una sola página (vanilla HTML + CSS + JavaScript). No tiene dependencias externas ni framework.

Al cargar, llama a `GET /api/v1/emails/providers` y renderiza dinámicamente las tarjetas de providers con su estado de disponibilidad (punto verde/rojo). El usuario puede seleccionar tipo, tono, provider, completar producto y cliente, y hacer click en "Generar email". El formulario llama a `POST /api/v1/emails/generate` y muestra el resultado con subject, body y metadata. También soporta `Ctrl+Enter` como atajo de teclado.

---

## Patrón Strategy aplicado

El patrón Strategy permite que `EmailGenerationService` trabaje con cualquier provider sin conocer sus detalles de implementación. Agregar un nuevo provider (por ejemplo, Cohere) requiere solo:

1. Crear `app/providers/cohere_provider.py` con una clase que herede de `BaseEmailProvider`.
2. Implementar `generate()` e `is_available()`.
3. Agregar una entrada en `ProviderName` (enum en `schemas/email.py`).
4. Registrar la nueva instancia en `_registry` dentro de `registry.py`.

No hay que modificar ningún otro archivo.

```
BaseEmailProvider (ABC)
       │
       ├── OllamaProvider      → POST http://localhost:11434/api/generate
       ├── OpenAIProvider      → POST https://api.openai.com/v1/chat/completions
       ├── AnthropicProvider   → POST https://api.anthropic.com/v1/messages
       └── GroqProvider        → POST https://api.groq.com/openai/v1/chat/completions
```
