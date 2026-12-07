import hashlib, hmac, json, os, sqlite3, sys, time

from flask import Flask, request

SECRET = os.environ.get("WEBHOOK_SECRET", "whsec_demo_secret").encode()
TOLERANCE = 300  
DB_PATH = os.environ.get("DB_PATH", "webhook.db")
FAIL_FIRST = os.environ.get("FAIL_FIRST") == "1"

app = Flask(__name__)
_failed_once = set() 


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("CREATE TABLE IF NOT EXISTS processed_events (event_id TEXT PRIMARY KEY)")
    return db


def sign(ts: str, raw_body: bytes) -> str:
    return hmac.new(SECRET, ts.encode() + b"." + raw_body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes) -> bool:
    try:
        parts = dict(p.split("=", 1) for p in request.headers["X-Webhook-Signature"].split(","))
        ts, sig = parts["t"], parts["v1"]
        if abs(time.time() - int(ts)) > TOLERANCE:
            return False
    except (KeyError, ValueError):
        return False
    return hmac.compare_digest(sign(ts, raw_body), sig)


def process(event: dict):
    print(f"XU LY: {event['type']} order={event['data']['order_id']}", flush=True)


@app.post("/webhooks/payment")
def payment_webhook():
    raw = request.get_data()
    if not verify_signature(raw):
        return {"error": "invalid signature"}, 401

    event = json.loads(raw)
    attempt = request.headers.get("X-Webhook-Delivery-Attempt", "1")
    print(f"nhan {event['id']} (lan thu {attempt})", flush=True)

    if FAIL_FIRST and event["id"] not in _failed_once:
        _failed_once.add(event["id"])
        return {"error": "demo: loi gia lap"}, 500

    db = get_db()
    try:
       
        with db:
            db.execute("INSERT INTO processed_events VALUES (?)", (event["id"],))
            process(event)
    except sqlite3.IntegrityError:
        print(f"BO QUA {event['id']} (da xu ly)", flush=True)
        return {"status": "duplicate_ignored"}, 200
    except Exception:
        return {"error": "processing failed"}, 500
    finally:
        db.close()
    return {"status": "ok"}, 200


def self_test():
    global DB_PATH
    import tempfile
    DB_PATH = os.path.join(tempfile.mkdtemp(), "t.db")
    body = open("a_payload_payment_paid.json", "rb").read()
    ts = str(int(time.time()))
    good = {"X-Webhook-Signature": f"t={ts},v1={sign(ts, body)}"}
    bad = {"X-Webhook-Signature": f"t={ts},v1=sai"}
    c = app.test_client()
    for name, h in [("lan 1", good), ("gui trung", good), ("sai chu ky", bad)]:
        r = c.post("/webhooks/payment", data=body, headers=h, content_type="application/json")
        print(name, "->", r.status_code, r.get_json())


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        self_test()
    else:
        app.run(port=5000, debug=False)
