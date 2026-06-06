import os
from typing import Any
from dotenv import load_dotenv
import httpx
from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from openai import OpenAI
from pydantic import BaseModel, Field


load_dotenv()

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-nano")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "").strip()

app = FastAPI(title="Clinic CRM Consultant Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000", "null"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

latest_catalog: list[dict[str, str]] = []

DEFAULT_PROCEDURES = [
    {"id": "d1", "category": "face", "name": "Skin consultation", "price": "25", "duration": "20"},
    {"id": "d2", "category": "face", "name": "Express facial", "price": "55", "duration": "30"},
    {"id": "d3", "category": "face", "name": "Classic facial", "price": "85", "duration": "60"},
    {"id": "d4", "category": "face", "name": "Deep cleansing facial", "price": "95", "duration": "75"},
    {"id": "d6", "category": "face", "name": "Enzyme peel", "price": "75", "duration": "45"},
    {"id": "d7", "category": "face", "name": "AHA / BHA peel", "price": "95", "duration": "45"},
    {"id": "d8", "category": "face", "name": "Microdermabrasion", "price": "110", "duration": "50"},
    {"id": "d9", "category": "face", "name": "LED therapy session", "price": "40", "duration": "30"},
    {"id": "d11", "category": "body", "name": "Relaxing back massage", "price": "70", "duration": "45"},
    {"id": "d15", "category": "nails", "name": "Manicure - classic", "price": "35", "duration": "45"},
    {"id": "d16", "category": "nails", "name": "Manicure - gel", "price": "50", "duration": "60"},
    {"id": "d18", "category": "nails", "name": "Pedicure - classic", "price": "45", "duration": "50"},
    {"id": "d19", "category": "nails", "name": "Pedicure - gel", "price": "65", "duration": "70"},
    {"id": "d21", "category": "wax", "name": "Upper lip wax", "price": "12", "duration": "15"},
    {"id": "d22", "category": "wax", "name": "Full leg wax", "price": "55", "duration": "60"},
    {"id": "d23", "category": "wax", "name": "Underarm wax", "price": "18", "duration": "20"},
    {"id": "d24", "category": "wax", "name": "Bikini line wax", "price": "28", "duration": "25"},
    {"id": "d26", "category": "brows", "name": "Brow shaping", "price": "18", "duration": "25"},
    {"id": "d27", "category": "brows", "name": "Brow tint", "price": "15", "duration": "15"},
    {"id": "d28", "category": "brows", "name": "Lash lift", "price": "55", "duration": "50"},
    {"id": "d29", "category": "brows", "name": "Classic lash extensions", "price": "75", "duration": "90"},
    {"id": "d30", "category": "inject", "name": "Consultation - injectable", "price": "35", "duration": "30"},
    {"id": "d31", "category": "inject", "name": "Mesotherapy session", "price": "120", "duration": "45"},
    {"id": "d32", "category": "inject", "name": "Biorevitalization", "price": "145", "duration": "45"},
]


class Procedure(BaseModel):
    id: str | None = ""
    category: str | None = "other"
    name: str = ""
    price: str | int | float | None = ""
    duration: str | int | float | None = ""


class ConsultantRequest(BaseModel):
    message: str = Field(default="", max_length=3000)
    procedures: list[Procedure] = Field(default_factory=list)


class Appointment(BaseModel):
    id: str
    clientName: str = Field(min_length=1, max_length=160)
    phone: str = Field(default="", max_length=80)
    procedureId: str | None = None
    service: str = Field(default="", max_length=240)
    date: str
    time: str
    notes: str = Field(default="", max_length=3000)


class ClinicData(BaseModel):
    procedures: list[Procedure] = Field(default_factory=list, max_length=500)
    appointments: list[Appointment] = Field(default_factory=list, max_length=5000)


def supabase_configured() -> bool:
    return bool(SUPABASE_URL and SUPABASE_SECRET_KEY)


def supabase_headers(prefer: str | None = None) -> dict[str, str]:
    headers = {
        "apikey": SUPABASE_SECRET_KEY,
        "Authorization": f"Bearer {SUPABASE_SECRET_KEY}",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    return headers


async def supabase_request(
    method: str,
    path: str,
    *,
    params: dict[str, str] | None = None,
    json: Any = None,
    prefer: str | None = None,
) -> httpx.Response:
    if not supabase_configured():
        raise RuntimeError("Supabase is not configured.")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.request(
            method,
            f"{SUPABASE_URL}/rest/v1/{path}",
            params=params,
            json=json,
            headers=supabase_headers(prefer),
        )
    response.raise_for_status()
    return response


def procedure_row(item: Procedure, sort_order: int) -> dict[str, Any]:
    return {
        "id": str(item.id or "").strip(),
        "category": str(item.category or "other").strip(),
        "name": item.name.strip(),
        "price": str(item.price if item.price is not None else ""),
        "duration": str(item.duration if item.duration is not None else ""),
        "sort_order": sort_order,
    }


def appointment_row(item: Appointment, procedure_ids: set[str]) -> dict[str, Any]:
    return {
        "id": item.id,
        "procedure_id": item.procedureId if item.procedureId in procedure_ids else None,
        "client_name": item.clientName.strip(),
        "phone": item.phone,
        "service": item.service,
        "appointment_date": item.date,
        "appointment_time": item.time,
        "notes": item.notes,
    }


@app.get("/api/data")
async def get_clinic_data():
    if not supabase_configured():
        return JSONResponse(
            status_code=503,
            content={"error": "Supabase is not configured on the server."},
        )
    try:
        procedures_response = await supabase_request(
            "GET",
            "procedures",
            params={
                "select": "id,category,name,price,duration",
                "order": "sort_order.asc,created_at.asc",
            },
        )
        appointments_response = await supabase_request(
            "GET",
            "appointments",
            params={
                "select": (
                    "id,procedure_id,client_name,phone,service,"
                    "appointment_date,appointment_time,notes"
                ),
                "order": "appointment_date.asc,appointment_time.asc",
            },
        )
    except (httpx.HTTPError, RuntimeError) as exc:
        print(exc)
        return JSONResponse(status_code=502, content={"error": "Could not load clinic data."})

    procedures = procedures_response.json()
    appointments = [
        {
            "id": row["id"],
            "clientName": row["client_name"],
            "phone": row["phone"],
            "procedureId": row["procedure_id"],
            "service": row["service"],
            "date": row["appointment_date"],
            "time": str(row["appointment_time"])[:5],
            "notes": row["notes"],
        }
        for row in appointments_response.json()
    ]
    return {"procedures": procedures, "appointments": appointments}


@app.put("/api/data")
async def replace_clinic_data(payload: ClinicData):
    procedure_rows = [
        procedure_row(item, index)
        for index, item in enumerate(payload.procedures)
        if item.id and item.name.strip()
    ]
    procedure_ids = {row["id"] for row in procedure_rows}
    appointment_rows = [
        appointment_row(item, procedure_ids)
        for item in payload.appointments
    ]

    try:
        await supabase_request("DELETE", "appointments", params={"id": "not.is.null"})
        await supabase_request("DELETE", "procedures", params={"id": "not.is.null"})
        if procedure_rows:
            await supabase_request(
                "POST",
                "procedures",
                json=procedure_rows,
                prefer="return=minimal",
            )
        if appointment_rows:
            await supabase_request(
                "POST",
                "appointments",
                json=appointment_rows,
                prefer="return=minimal",
            )
    except (httpx.HTTPError, RuntimeError) as exc:
        print(exc)
        return JSONResponse(status_code=502, content={"error": "Could not save clinic data."})

    return {
        "ok": True,
        "procedures": len(procedure_rows),
        "appointments": len(appointment_rows),
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "supabase_configured": supabase_configured(),
    }


def normalize_procedures(procedures: list[Procedure]) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for item in procedures[:200]:
        name = str(item.name or "").strip()[:120]
        if not name:
            continue
        normalized.append(
            {
                "id": str(item.id or ""),
                "category": str(item.category or "other")[:40],
                "name": name,
                "price": str(item.price if item.price is not None else "")[:40],
                "duration": str(item.duration if item.duration is not None else "")[:40],
            }
        )
    return normalized


def build_catalog_summary(procedures: list[dict[str, str]]) -> str:
    if not procedures:
        return "No procedures are currently configured."
    return "\n".join(
        (
            f"{p['name']} | category: {p['category']} | "
            f"price: {p['price'] or 'not set'} | "
            f"duration: {p['duration'] or 'not set'}"
        )
        for p in procedures
    )


def get_client() -> OpenAI | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    return OpenAI(api_key=api_key)


def ask_consultant(message: str, procedures: list[dict[str, str]]) -> tuple[str | None, str | None]:
    client = get_client()
    if client is None:
        return None, "OPENAI_API_KEY is missing. Add it to .env or your hosting environment."
    catalog_summary = build_catalog_summary(procedures)

    instructions = (
        "You are Consultant, an expert treatment consultant inside a cosmetology clinic CRM. "
        "Use the supplied live clinic catalog as your source for treatment names, prices, and durations. "
        "Recommend only treatments that exist in the supplied clinic catalog unless you clearly say the clinic should add a missing service. "
        "When recommending, explain why the treatment fits, what it usually includes in this clinic context, the listed price, and duration. "
        "Ask one concise follow-up question if the client's problem is too vague or could involve contraindications. "
        "Do not diagnose medical conditions. For symptoms that sound medical, urgent, infectious, allergic, or injection-related risk, "
        "advise a licensed clinician consultation before booking. "
        "Keep answers practical and suitable for a receptionist or clinic owner using the CRM."
    )
    input_text = (
        f"Current clinic catalog:\n{catalog_summary}\n\n"
        f"Client or staff question:\n{message}"
    )

    try:
        response = client.responses.create(
            model=OPENAI_MODEL,
            instructions=instructions,
            input=input_text,
        )
    except Exception as exc:
        print(exc)
        return None, "The consultant could not answer right now."

    answer = getattr(response, "output_text", "") or "I could not produce an answer."
    return answer, None


@app.post("/api/clinic-agent", response_model=None)
def clinic_agent(payload: ConsultantRequest):
    global latest_catalog

    message = payload.message.strip()
    if not message:
        return JSONResponse(status_code=400, content={"error": "Message is required."})

    procedures = normalize_procedures(payload.procedures)
    if procedures:
        latest_catalog = procedures

    answer, error = ask_consultant(message, procedures or latest_catalog or DEFAULT_PROCEDURES)
    if error:
        return JSONResponse(
            status_code=500,
            content={"error": error},
        )
    return {"answer": answer}


def telegram_text(update: dict) -> tuple[int | None, str]:
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = str(message.get("text") or "").strip()
    return chat_id, text


async def send_telegram_message(chat_id: int, text: str) -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing.")
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text[:4000],
                "disable_web_page_preview": True,
            },
        )
        response.raise_for_status()


@app.post("/api/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    if TELEGRAM_WEBHOOK_SECRET and x_telegram_bot_api_secret_token != TELEGRAM_WEBHOOK_SECRET:
        return JSONResponse(status_code=403, content={"ok": False, "error": "Forbidden"})

    update = await request.json()
    chat_id, text = telegram_text(update)
    if not chat_id or not text:
        return {"ok": True}

    if text.startswith("/start"):
        await send_telegram_message(
            chat_id,
            "Hi, I am your clinic consultant. Tell me the client's concern and I will suggest suitable treatments.",
        )
        return {"ok": True}

    answer, error = ask_consultant(text, latest_catalog or DEFAULT_PROCEDURES)
    await send_telegram_message(chat_id, answer or error or "The consultant could not answer right now.")
    return {"ok": True}
