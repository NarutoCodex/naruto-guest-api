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
        "Referer": f"{BASE_URL}/login",
        "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
    })

    if custom_key:
        session.headers.update({"X-API-Key": custom_key})
    else:
        # Step 1: Exact endpoint POST /api/v1/auth/login with remember=True
        try:
            login_res = session.post(
                f"{BASE_URL}/api/v1/auth/login",
                json={
                    "username": ADMIN_USER,
                    "password": ADMIN_PASS,
                    "remember": True
                },
                timeout=12
            )
            login_data = login_res.json() if "application/json" in login_res.headers.get("Content-Type", "") else {"raw": login_res.text}

            if login_res.status_code != 200 or login_data.get("status") != "success":
                return jsonify({
                    "success": False,
                    "error": "Login failed at /api/v1/auth/login",
                    "login_status": login_res.status_code,
                    "login_response": login_data
                }), 401

        except Exception as e:
            return jsonify({"success": False, "error": f"Login error: {str(e)}"}), 500

    # Step 2: Generate Guest Accounts using active session
    payload = {
        "total_count": int(count),
        "region_code": region.upper(),
        "name_prefix": name_prefix,
        "pass_prefix": pass_prefix
    }

    try:
        res = session.post(
            f"{BASE_URL}/api/v1/accounts/generate",
            json=payload,
            timeout=55
        )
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
        