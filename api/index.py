from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

MAIN_API_URL = os.environ.get("MAIN_API_URL", "https://gen-ff.vercel.app/api/v1/accounts/generate")
DEFAULT_API_KEY = os.environ.get("MAIN_API_KEY", "adm_e58c8f79efc2413eb7885d79d1262885")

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
        api_key = body.get("key", DEFAULT_API_KEY)
    else:
        count = request.args.get("count", default=1, type=int)
        region = request.args.get("region", default="BD", type=str)
        name_prefix = request.args.get("name", default="api", type=str)
        pass_prefix = request.args.get("pass", default="FF", type=str)
        api_key = request.args.get("key", default=DEFAULT_API_KEY, type=str)

    try:
        count = int(count)
        if count < 1 or count > 10:
            return jsonify({"success": False, "message": "Count 1 se 10 ke beech rakhein"}), 400
    except ValueError:
        return jsonify({"success": False, "message": "Invalid count"}), 400

    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json",
        "Origin": "https://gen-ff.vercel.app",
        "Referer": "https://gen-ff.vercel.app/",
        "User-Agent": "Mozilla/5.0"
    }

    payload = {
        "total_count": count,
        "region_code": region.upper(),
        "name_prefix": name_prefix,
        "pass_prefix": pass_prefix
    }

    try:
        res = requests.post(MAIN_API_URL, headers=headers, json=payload, timeout=58)
        data = res.json()

        # Sirf clean accounts list + original data return karega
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
            "success": res.status_code == 200,
            "total": len(clean_list),
            "accounts": clean_list
        }), res.status_code

    except requests.exceptions.Timeout:
        return jsonify({"success": False, "error": "Timeout: Count kam karke try karein (e.g. count=2)"}), 504
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
        