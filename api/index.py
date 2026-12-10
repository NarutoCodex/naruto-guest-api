from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

BASE_URL = "https://gen-ff.vercel.app"
ADMIN_USER = os.environ.get("FF_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("FF_ADMIN_PASS", "admin321")

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "usage": "/api/generate?count=2&region=BD&name=api&pass=FF"
    })

@app.route("/api/generate", methods=["GET", "POST"])
def generate_guest():
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        count = body.get("count", 1)
        region = body.get("region", "BD")
        name_prefix = body.get("name", "api")
        pass_prefix = body.get("pass", "FF")
        custom_key = body.get("key")
    else:
        count = request.args.get("count", default=1, type=int)
        region = request.args.get("region", default="BD", type=str)
        name_prefix = request.args.get("name", default="api", type=str)
        pass_prefix = request.args.get("pass", default="FF", type=str)
        custom_key = request.args.get("key")

    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": BASE_URL,
        "Referer": f"{BASE_URL}/",
        "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
    })

    if custom_key:
        session.headers.update({"X-API-Key": custom_key})
    else:
        logged_in = False
        last_login_debug = {}
        for path in ["/api/login", "/login", "/api/auth/login"]:
            try:
                r = session.post(
                    f"{BASE_URL}{path}",
                    json={"username": ADMIN_USER, "password": ADMIN_PASS},
                    timeout=10
                )
                if r.status_code == 200:
                    logged_in = True
                    try:
                        d = r.json()
                        token = d.get("token") or d.get("access_token")
                        key = d.get("api_key") or (d.get("user") or {}).get("api_key")
                        if key:
                            session.headers.update({"X-API-Key": key})
                        if token:
                            session.headers.update({"Authorization": f"Bearer {token}"})
                    except Exception:
                        pass
                    break
                else:
                    last_login_debug = {"path": path, "status": r.status_code, "body": r.text[:200]}
            except Exception as e:
                last_login_debug = {"path": path, "error": str(e)}

        if not logged_in:
            return jsonify({
                "success": False,
                "error": "Auto-login failed",
                "debug": last_login_debug
            }), 401

    payload = {
        "total_count": int(count),
        "region_code": region.upper(),
        "name_prefix": name_prefix,
        "pass_prefix": pass_prefix
    }

    try:
        res = session.post(f"{BASE_URL}/api/v1/accounts/generate", json=payload, timeout=55)
        data = res.json() if "application/json" in res.headers.get("Content-Type", "") else {"raw": res.text}

        if res.status_code != 200:
            return jsonify({
                "success": False,
                "upstream_status": res.status_code,
                "upstream_response": data
            }), res.status_code

        accounts = data.get("accounts", [])
        clean_list = [
            {
                "uid": acc.get("uid"),
                "password": acc.get("password"),
                "nickname": acc.get("nickname"),
                "region": acc.get("region"),
                "jwt": acc.get("jwt")
            }
            for acc in accounts
        ]
        return jsonify({
            "success": True,
            "total": len(clean_list),
            "accounts": clean_list
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
        