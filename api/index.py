from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

BASE_URL = "https://gen-ff.vercel.app"
LOGIN_URL = f"{BASE_URL}/login"
ADMIN_USER = os.environ.get("FF_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("FF_ADMIN_PASS", "Admin321")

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
        "Accept": "application/json, text/html, */*",
        "Origin": BASE_URL,
        "Referer": LOGIN_URL,
        "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
    })

    if custom_key:
        session.headers.update({"X-API-Key": custom_key})
    else:
        # Pehle /login page GET karein (agar koi CSRF cookie/token ho to session mein aa jaye)
        try:
            session.get(LOGIN_URL, timeout=10)
        except Exception:
            pass

        # Pehle Form Data (application/x-www-form-urlencoded) se login try karein
        login_res = session.post(
            LOGIN_URL,
            data={"username": ADMIN_USER, "password": ADMIN_PASS},
            timeout=10,
            allow_redirects=True
        )

        # Agar cookies nahi mili to JSON body se login try karein
        if not session.cookies.get_dict():
            login_res = session.post(
                LOGIN_URL,
                json={"username": ADMIN_USER, "password": ADMIN_PASS},
                timeout=10,
                allow_redirects=True
            )

        # Agar response JSON mein token ya api_key aaya hai to header mein set karein
        try:
            d = login_res.json()
            key = d.get("api_key") or (d.get("user") or {}).get("api_key")
            token = d.get("token") or d.get("access_token")
            if key:
                session.headers.update({"X-API-Key": key})
            if token:
                session.headers.update({"Authorization": f"Bearer {token}"})
        except Exception:
            pass

        if not session.cookies.get_dict() and "X-API-Key" not in session.headers and "Authorization" not in session.headers:
            return jsonify({
                "success": False,
                "error": "Login failed at /login",
                "status": login_res.status_code,
                "response_preview": login_res.text[:250]
            }), 401

    # Step 2: Guest Accounts Generate Karein
    payload = {
        "total_count": int(count),
        "region_code": region.upper(),
        "name_prefix": name_prefix,
        "pass_prefix": pass_prefix
    }

    try:
        res = session.post(
            f"{BASE_URL}/api/v1/accounts/generate",
            headers={"Content-Type": "application/json"},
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
        