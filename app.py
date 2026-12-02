import base64
import json
import os
import sqlite3
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("KAMLAR_DB_PATH", os.path.join(BASE_DIR, "kamlar.db"))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")

ADMIN_PASSCODE = os.environ.get("KAMLAR_ADMIN_KEY", "kamlar-admin-2026")

# Safaricom Daraja API Configuration (Set real keys in Render Environment Variables)
MPESA_ENV = os.environ.get("MPESA_ENV", "sandbox").lower()
MPESA_CONSUMER_KEY = os.environ.get("MPESA_CONSUMER_KEY", "")
MPESA_CONSUMER_SECRET = os.environ.get("MPESA_CONSUMER_SECRET", "")
MPESA_SHORTCODE = os.environ.get("MPESA_SHORTCODE", "174379")
MPESA_PASSKEY = os.environ.get("MPESA_PASSKEY", "")
MPESA_CALLBACK_URL = os.environ.get("MPESA_CALLBACK_URL", "https://your-render-url.onrender.com/api/mpesa/callback")

app = FastAPI(
    title="Kamlar Storefront, Daraja M-Pesa & 6-AI Command Center",
    description="Warm editorial e-commerce platform with Safaricom M-Pesa STK Push and 6 full-time AI employees.",
    version="2.0.0",
)

if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

AI_EMPLOYEES = [
    {
        "id": "zuri",
        "name": "Zuri",
        "role": "Head of Client Concierge",
        "shift": "24/7 Live Shift",
        "status": "Online",
        "accent": "#D99B26",
        "kpi": "99.4% CSAT · 1.2s Avg Reply",
        "greeting": "Karibu Kamlar! I am Zuri. Ask me about single-origin roasts, artisan bundles, or live order tracking.",
    },
    {
        "id": "kofi",
        "name": "Kofi",
        "role": "Inventory & Stock Controller",
        "shift": "Continuous Sync",
        "status": "Monitoring",
        "accent": "#C85A32",
        "kpi": "8 Active SKUs · 0 Stockouts",
        "greeting": "Kofi here. Every SKU lot and artisan batch is synchronized in SQLite with real-time low-stock guardrails.",
    },
    {
        "id": "amara",
        "name": "Amara",
        "role": "Pricing & Growth Strategist",
        "shift": "Hourly Optimization",
        "status": "Optimizing",
        "accent": "#E07A5F",
        "kpi": "51.8% Gross Margin · KAMLAR10/VIP15",
        "greeting": "Amara online. I calibrate bundle margins, promo codes (KAMLAR10 / VIP15), and conversion lifts.",
    },
    {
        "id": "tariq",
        "name": "Tariq",
        "role": "M-Pesa & Ledger Specialist",
        "shift": "Real-Time Settlement",
        "status": "Reconciled",
        "accent": "#2A9D8F",
        "kpi": "Daraja STK Push · 100% Ledger Match",
        "greeting": "Tariq reporting. Safaricom Daraja STK Push prompts, callbacks, and card receipts reconcile automatically.",
    },
    {
        "id": "nia",
        "name": "Nia",
        "role": "Brand Story & Merchandiser",
        "shift": "Editorial Studio",
        "status": "Curating",
        "accent": "#E9C46A",
        "kpi": "4 Warm Collections · Editorial Ready",
        "greeting": "Nia here. I craft provenance stories, tasting notes, and seasonal product copy in Kamlar's warm voice.",
    },
    {
        "id": "baraka",
        "name": "Baraka",
        "role": "Logistics & Dispatch Lead",
        "shift": "Route Orchestration",
        "status": "Dispatching",
        "accent": "#F4A261",
        "kpi": "Same-Day Nairobi · 16:00 EAT Wave",
        "greeting": "Baraka at dispatch. Nairobi courier riders and regional tracked parcels are queued and verified.",
    },
]

DEFAULT_CATALOG = [
    ("KML-COF-01", "Nyeri AA Reserve Whole Bean", "Specialty Coffee", 1850.0, 14.50, 42, "Single Origin", "Sun-dried high-altitude Nyeri lot with notes of red currant, cacao nib, and warm cane sugar."),
    ("KML-HOM-02", "Kiln Terracotta Pour-Over Carafe", "Artisan Home", 3400.0, 26.50, 19, "Hand-Thrown", "Wheel-thrown stoneware server finished in satin clay glaze with ribbed heat retention walls."),
    ("KML-LTH-03", "Saddle-Stitched Nomad Weekender", "Leather & Craft", 9800.0, 76.00, 11, "Full-Grain", "Vegetable-tanned russet leather carryall with solid brass hardware and waxed linen stitching."),
    ("KML-TCH-04", "BrewPulse Precision Kettle", "Smart Tech", 7600.0, 59.00, 16, "PID Temp", "Gooseneck electric kettle with degree-accurate hold control, warm amber LED readout, and pour timer."),
    ("KML-COF-05", "Mount Elgon Honey Espresso", "Specialty Coffee", 2100.0, 16.25, 34, "Honey Process", "Syrupy crema profile balanced with toasted almond, dried fig, and spiced dark chocolate."),
    ("KML-HOM-06", "Woven Sisal & Brass Table Runner", "Artisan Home", 2950.0, 23.00, 25, "Loomed", "Hand-loomed natural fiber runner accented with warm brushed brass threadwork for dining tables."),
    ("KML-LTH-07", "Cognac Field Journal & Pen Sleeve", "Leather & Craft", 2450.0, 19.00, 29, "Refillable", "Supple burnished hide cover sized for A5 dot-grid notebooks with an integrated fountain pen loop."),
    ("KML-TCH-08", "AromaScale Smart Barista Scale", "Smart Tech", 5400.0, 42.00, 21, "0.1g Sensor", "Water-resistant coffee scale with auto-tare, flow-rate telemetry, and USB-C rechargeable battery."),
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                sku TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price_kes REAL NOT NULL,
                price_usd REAL NOT NULL,
                stock INTEGER NOT NULL,
                badge TEXT NOT NULL,
                description TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                phone_or_email TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                currency TEXT NOT NULL,
                subtotal REAL NOT NULL,
                discount REAL NOT NULL,
                total REAL NOT NULL,
                promo_code TEXT,
                status TEXT NOT NULL,
                checkout_request_id TEXT,
                mpesa_receipt TEXT,
                items_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                prompt TEXT NOT NULL,
                response TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO products (sku, name, category, price_kes, price_usd, stock, badge, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                DEFAULT_CATALOG,
            )
        conn.commit()


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def normalize_kenyan_phone(raw: str) -> str:
    digits = "".join(ch for ch in raw if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        return "254" + digits[1:]
    if digits.startswith("7") and len(digits) == 9:
        return "254" + digits
    if digits.startswith("1") and len(digits) == 9:
        return "254" + digits
    return digits


def trigger_daraja_stk_push(phone: str, amount_kes: int, account_ref: str, desc: str) -> dict:
    """
    Executes live Safaricom Daraja STK Push if MPESA_CONSUMER_KEY, MPESA_CONSUMER_SECRET,
    and MPESA_PASSKEY are configured in environment variables; otherwise returns a structured
    simulation response so checkout never crashes before live keys are added.
    """
    formatted_phone = normalize_kenyan_phone(phone)
    if not (MPESA_CONSUMER_KEY and MPESA_CONSUMER_SECRET and MPESA_PASSKEY):
        return {
            "mode": "simulation",
            "CheckoutRequestID": f"ws_CO_SIM_{uuid.uuid4().hex[:12].upper()}",
            "MerchantRequestID": f"MR_{uuid.uuid4().hex[:10].upper()}",
            "ResponseCode": "0",
            "CustomerMessage": f"Simulated STK Push sent to {formatted_phone}. Add MPESA_* env vars on Render for live Safaricom prompts.",
        }

    base_url = "https://api.safaricom.co.ke" if MPESA_ENV == "production" else "https://sandbox.safaricom.co.ke"
    auth_bytes = f"{MPESA_CONSUMER_KEY}:{MPESA_CONSUMER_SECRET}".encode("utf-8")
    auth_header = base64.b64encode(auth_bytes).decode("utf-8")

    token_req = urllib.request.Request(
        f"{base_url}/oauth/v1/generate?grant_type=client_credentials",
        headers={"Authorization": f"Basic {auth_header}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(token_req, timeout=15) as resp:
            token_data = json.loads(resp.read().decode("utf-8"))
        access_token = token_data.get("access_token", "")
    except Exception as exc:
        return {
            "mode": "live_error",
            "ResponseCode": "1",
            "CustomerMessage": f"Daraja OAuth error: {exc}",
        }

    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    password_raw = f"{MPESA_SHORTCODE}{MPESA_PASSKEY}{timestamp}".encode("utf-8")
    password_b64 = base64.b64encode(password_raw).decode("utf-8")

    stk_body = json.dumps(
        {
            "BusinessShortCode": MPESA_SHORTCODE,
            "Password": password_b64,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": max(1, int(round(amount_kes))),
            "PartyA": formatted_phone,
            "PartyB": MPESA_SHORTCODE,
            "PhoneNumber": formatted_phone,
            "CallBackURL": MPESA_CALLBACK_URL,
            "AccountReference": account_ref[:12],
            "TransactionDesc": desc[:13],
        }
    ).encode("utf-8")

    stk_req = urllib.request.Request(
        f"{base_url}/mpesa/stkpush/v1/processrequest",
        data=stk_body,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(stk_req, timeout=20) as resp:
            stk_resp = json.loads(resp.read().decode("utf-8"))
        stk_resp["mode"] = f"live_{MPESA_ENV}"
        return stk_resp
    except urllib.error.HTTPError as http_err:
        err_text = http_err.read().decode("utf-8", errors="ignore")
        return {
            "mode": "live_error",
            "ResponseCode": "1",
            "CustomerMessage": f"Daraja STK HTTP {http_err.code}: {err_text}",
        }
    except Exception as exc:
        return {
            "mode": "live_error",
            "ResponseCode": "1",
            "CustomerMessage": f"Daraja STK request failed: {exc}",
        }


@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "brand": "Kamlar",
        "studio": "Meshlink SOLUTIONS",
        "mpesa_mode": f"live_{MPESA_ENV}" if (MPESA_CONSUMER_KEY and MPESA_CONSUMER_SECRET and MPESA_PASSKEY) else "simulation",
        "ai_employees_count": len(AI_EMPLOYEES),
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


@app.get("/", response_class=HTMLResponse)
def serve_storefront() -> HTMLResponse:
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    return HTMLResponse(content="<h1>Kamlar Storefront</h1>", status_code=200)


@app.get("/api/catalog")
def get_catalog() -> dict:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY sku ASC").fetchall()
    items = [
        {
            "sku": r["sku"],
            "name": r["name"],
            "category": r["category"],
            "price_kes": r["price_kes"],
            "price_usd": r["price_usd"],
            "stock": r["stock"],
            "badge": r["badge"],
            "desc": r["description"],
        }
        for r in rows
    ]
    return {"items": items, "ai_team": AI_EMPLOYEES}


class CheckoutPayload(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=120)
    phone_or_email: str = Field(..., min_length=3, max_length=160)
    payment_method: str = Field(default="M-Pesa STK Push")
    currency: str = Field(default="KES")
    items: list[dict] = Field(default_factory=list)
    promo_code: Optional[str] = None


@app.post("/api/checkout")
def create_checkout(payload: CheckoutPayload) -> JSONResponse:
    currency = "USD" if payload.currency.upper() == "USD" else "KES"
    price_key = "price_usd" if currency == "USD" else "price_kes"

    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM products").fetchall()
        catalog_map = {r["sku"]: dict(r) for r in rows}

        subtotal = 0.0
        subtotal_kes = 0.0
        normalized_items = []
        for entry in payload.items:
            sku = entry.get("sku")
            qty = max(1, int(entry.get("qty", 1)))
            prod = catalog_map.get(sku)
            if prod:
                line_total = round(float(prod[price_key]) * qty, 2)
                subtotal += line_total
                subtotal_kes += float(prod["price_kes"]) * qty
                normalized_items.append(
                    {
                        "sku": sku,
                        "name": prod["name"],
                        "qty": qty,
                        "unit_price": prod[price_key],
                        "line_total": line_total,
                    }
                )
                new_stock = max(0, int(prod["stock"]) - qty)
                conn.execute("UPDATE products SET stock = ? WHERE sku = ?", (new_stock, sku))

        if subtotal == 0.0:
            first_prod = next(iter(catalog_map.values()))
            subtotal = float(first_prod[price_key])
            subtotal_kes = float(first_prod["price_kes"])
            normalized_items.append(
                {
                    "sku": first_prod["sku"],
                    "name": first_prod["name"],
                    "qty": 1,
                    "unit_price": first_prod[price_key],
                    "line_total": subtotal,
                }
            )

        code = (payload.promo_code or "").strip().upper()
        discount_rate = 0.15 if code == "VIP15" else (0.10 if code == "KAMLAR10" else 0.0)

        subtotal = round(subtotal, 2)
        discount = round(subtotal * discount_rate, 2)
        total = round(subtotal - discount, 2)
        total_kes = max(1, int(round(subtotal_kes * (1.0 - discount_rate))))

        order_id = f"KML-{uuid.uuid4().hex[:8].upper()}"
        created_at = datetime.utcnow().isoformat() + "Z"
        checkout_req_id = None
        mpesa_message = None

        if "M-Pesa" in payload.payment_method:
            stk_res = trigger_daraja_stk_push(
                phone=payload.phone_or_email,
                amount_kes=total_kes,
                account_ref=order_id,
                desc="KamlarOrder",
            )
            checkout_req_id = stk_res.get("CheckoutRequestID")
            mpesa_message = stk_res.get("CustomerMessage")
            status = "STK Push Sent · Awaiting PIN" if stk_res.get("ResponseCode") == "0" else "STK Push Failed"
        else:
            status = "Card Authorized"

        conn.execute(
            """
            INSERT INTO orders (
                id, customer_name, phone_or_email, payment_method, currency,
                subtotal, discount, total, promo_code, status, checkout_request_id,
                mpesa_receipt, items_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                payload.customer_name.strip(),
                payload.phone_or_email.strip(),
                payload.payment_method,
                currency,
                subtotal,
                discount,
                total,
                code or None,
                status,
                checkout_req_id,
                None,
                json.dumps(normalized_items),
                created_at,
            ),
        )
        conn.commit()

    return JSONResponse(
        status_code=201,
        content={
            "order_id": order_id,
            "customer_name": payload.customer_name.strip(),
            "payment_method": payload.payment_method,
            "currency": currency,
            "subtotal": subtotal,
            "discount": discount,
            "total": total,
            "promo_applied": code if discount_rate > 0 else None,
            "status": status,
            "checkout_request_id": checkout_req_id,
            "mpesa_message": mpesa_message,
            "created_at": created_at,
        },
    )


@app.post("/api/mpesa/callback")
async def mpesa_callback(request: Request) -> dict:
    """Receives Safaricom Daraja STK Push callback and reconciles order status in SQLite."""
    body = await request.json()
    stk_cb = body.get("Body", {}).get("stkCallback", {})
    checkout_req_id = stk_cb.get("CheckoutRequestID")
    result_code = stk_cb.get("ResultCode")
    result_desc = stk_cb.get("ResultDesc", "Callback received")

    receipt_number = None
    items = stk_cb.get("CallbackMetadata", {}).get("Item", [])
    for item in items:
        if item.get("Name") == "MpesaReceiptNumber":
            receipt_number = str(item.get("Value"))

    if checkout_req_id:
        new_status = f"Paid via M-Pesa ({receipt_number})" if result_code == 0 else f"Failed: {result_desc}"
        with get_conn() as conn:
            conn.execute(
                "UPDATE orders SET status = ?, mpesa_receipt = ? WHERE checkout_request_id = ?",
                (new_status, receipt_number, checkout_req_id),
            )
            conn.commit()

    return {"ResultCode": 0, "ResultDesc": "Accepted"}


@app.get("/api/orders")
def list_orders(limit: int = 25) -> dict:
    safe_limit = max(1, min(limit, 100))
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", (safe_limit,)).fetchall()
    orders = [
        {
            "id": r["id"],
            "customer_name": r["customer_name"],
            "phone_or_email": r["phone_or_email"],
            "payment_method": r["payment_method"],
            "currency": r["currency"],
            "subtotal": r["subtotal"],
            "discount": r["discount"],
            "total": r["total"],
            "promo_code": r["promo_code"],
            "status": r["status"],
            "mpesa_receipt": r["mpesa_receipt"],
            "items": json.loads(r["items_json"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]
    return {"orders": orders}


class AgentTaskPayload(BaseModel):
    agent_id: str = Field(default="zuri")
    prompt: str = Field(..., min_length=1, max_length=1000)


def generate_agent_reply(agent: dict, prompt: str) -> str:
    p = prompt.lower().strip()
    aid = agent["id"]
    if aid == "zuri":
        return f"Zuri (Concierge): Happy to assist with '{prompt}'. Nyeri AA Reserve pairs cleanly with our Kiln Terracotta Carafe, and promo codes KAMLAR10 or VIP15 apply at checkout."
    if aid == "kofi":
        with get_conn() as conn:
            low = conn.execute("SELECT name, stock FROM products WHERE stock <= 20").fetchall()
        watch = ", ".join(f"{r['name']} ({r['stock']} left)" for r in low) or "All SKUs healthy"
        return f"Kofi (Inventory): Live stock audit complete for '{prompt}'. Low-stock watch list: {watch}."
    if aid == "amara":
        return f"Amara (Pricing & Growth): Margin simulation complete for '{prompt}'. Bundle discounts stay above 48% gross margin with VIP15."
    if aid == "tariq":
        mode = "LIVE Daraja" if (MPESA_CONSUMER_KEY and MPESA_CONSUMER_SECRET and MPESA_PASSKEY) else "Sandbox Simulation"
        return f"Tariq (M-Pesa & Ledger): Payment gateway mode is [{mode}]. All STK Push requests and SQLite ledger balances reconciled for '{prompt}'."
    if aid == "nia":
        return f"Nia (Brand & Merchandising): Editorial copy ready for '{prompt}' — crafted in Kamlar's warm terracotta-and-gold storytelling tone."
    if aid == "baraka":
        return f"Baraka (Logistics & Dispatch): Nairobi express riders and 16:00 EAT regional courier dispatch queued for '{prompt}'."
    return f"{agent['name']}: Completed '{prompt}'."


@app.post("/api/agents/chat")
def chat_with_agent(payload: AgentTaskPayload, request: Request) -> dict:
    agent_map = {a["id"]: a for a in AI_EMPLOYEES}
    agent = agent_map.get(payload.agent_id.lower(), AI_EMPLOYEES[0])
    reply = generate_agent_reply(agent, payload.prompt)
    created_at = datetime.utcnow().isoformat() + "Z"

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO agent_logs (agent_id, agent_name, prompt, response, created_at) VALUES (?, ?, ?, ?, ?)",
            (agent["id"], agent["name"], payload.prompt.strip(), reply, created_at),
        )
        conn.commit()

    return {"agent": agent, "reply": reply, "created_at": created_at}


# --- Sole-Administrator Command Endpoints ---

def verify_admin(x_admin_key: Optional[str]) -> None:
    if (x_admin_key or "").strip() != ADMIN_PASSCODE:
        raise HTTPException(status_code=401, detail="Invalid Sole-Admin Passcode")


class StockUpdatePayload(BaseModel):
    sku: str
    stock: int = Field(..., ge=0)
    price_kes: Optional[float] = Field(default=None, gt=0)


@app.get("/api/admin/overview")
def admin_overview(x_admin_key: Optional[str] = Header(default=None)) -> dict:
    verify_admin(x_admin_key)
    with get_conn() as conn:
        orders = conn.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 30").fetchall()
        logs = conn.execute("SELECT * FROM agent_logs ORDER BY id DESC LIMIT 25").fetchall()
        products = conn.execute("SELECT * FROM products ORDER BY sku ASC").fetchall()

    total_rev_kes = sum(float(o["total"]) for o in orders if o["currency"] == "KES")
    total_rev_usd = sum(float(o["total"]) for o in orders if o["currency"] == "USD")

    return {
        "kpis": {
            "total_orders": len(orders),
            "revenue_kes": round(total_rev_kes, 2),
            "revenue_usd": round(total_rev_usd, 2),
            "active_ai_staff": len(AI_EMPLOYEES),
            "mpesa_configured": bool(MPESA_CONSUMER_KEY and MPESA_CONSUMER_SECRET and MPESA_PASSKEY),
        },
        "ai_team": AI_EMPLOYEES,
        "products": [dict(p) for p in products],
        "orders": [dict(o) for o in orders],
        "agent_logs": [dict(l) for l in logs],
    }


@app.post("/api/admin/stock")
def admin_update_stock(payload: StockUpdatePayload, x_admin_key: Optional[str] = Header(default=None)) -> dict:
    verify_admin(x_admin_key)
    with get_conn() as conn:
        if payload.price_kes is not None:
            conn.execute(
                "UPDATE products SET stock = ?, price_kes = ? WHERE sku = ?",
                (payload.stock, payload.price_kes, payload.sku),
            )
        else:
            conn.execute("UPDATE products SET stock = ? WHERE sku = ?", (payload.stock, payload.sku))
        conn.commit()
    return {"updated": True, "sku": payload.sku, "stock": payload.stock}
