from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

# Vercel Settings > Environment Variables mein UPSTREAM_URL set kar sakte hain
BASE_URL = os.environ.get("UPSTREAM_URL", "https://gen-ff.vercel.app")
ADMIN_USER = os.environ.get("FF_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("FF_ADMIN_PASS", "Admin321")

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "service": "Naruto Guest Account API",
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

    try:
        count = int(count)
        if count < 1 or count > 10:
            return jsonify({"success": False, "error": "Count must be between 1 and 10"}), 400
    except ValueError:
        return jsonify({"success": False, "error": "Invalid count value"}), 400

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
            login_data = login_res.json() if "application/json" in login_res.headers.get("Content-Type", "") else {}

            if login_res.status_code != 200 or login_data.get("status") != "success":
                return jsonify({
                    "success": False,
                    "error": "Authentication failed. Please try again."
                }), 401

        except requests.exceptions.Timeout:
            return jsonify({"success": False, "error": "Gateway timeout. Please retry."}), 504
        except Exception:
            return jsonify({"success": False, "error": "Service temporarily unavailable."}), 502

    payload = {
        "total_count": count,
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
        data = res.json() if "application/json" in res.headers.get("Content-Type", "") else {}

        if res.status_code != 200:
            return jsonify({
                "success": False,
                "error": "Failed to generate accounts. Please try again."
            }), 502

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

    except requests.exceptions.Timeout:
        return jsonify({
            "success": False,
            "error": "Request timed out. Try lowering the count (e.g., count=1 or 2)."
        }), 504
    except Exception:
        return jsonify({
            "success": False,
            "error": "Internal server error. Please try again later."
        }), 500
        