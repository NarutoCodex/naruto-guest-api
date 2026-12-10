from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

# Main API Configuration (Env variables se bhi override kar sakte hain)
MAIN_API_URL = os.environ.get("MAIN_API_URL", "https://gen-ff.vercel.app/api/v1/accounts/generate")
MAIN_API_KEY = os.environ.get("MAIN_API_KEY", "adm_d5bb9915ad944214b4f8cc0e8d9b8e18")

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "message": "Guest Account Generator Proxy API is running",
        "usage": "/api/generate?count=2&region=IND&name=naruto&pass=FF"
    })

@app.route("/api/generate", methods=["GET", "POST"])
def generate_guest():
    # GET parameters ya POST JSON dono support karega
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        count = body.get("count", 1)
        region = body.get("region", "IND")
        name_prefix = body.get("name", "api")
        pass_prefix = body.get("pass", "FF")
    else:
        count = request.args.get("count", default=1, type=int)
        region = request.args.get("region", default="IND", type=str)
        name_prefix = request.args.get("name", default="api", type=str)
        pass_prefix = request.args.get("pass", default="FF", type=str)

    # Safety limit taaki Vercel timeout na ho (max 10 ek baar mein)
    try:
        count = int(count)
        if count < 1 or count > 20:
            return jsonify({"status": "error", "message": "Count 1 se 20 ke beech rakhein"}), 400
    except ValueError:
        return jsonify({"status": "error", "message": "Invalid count number"}), 400

    headers = {
        "X-API-Key": MAIN_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "total_count": count,
        "region_code": region.upper(),
        "name_prefix": name_prefix,
        "pass_prefix": pass_prefix
    }

    try:
        res = requests.post(MAIN_API_URL, headers=headers, json=payload, timeout=55)
        data = res.json()
        return jsonify({
            "success": res.status_code == 200,
            "data": data
        }), res.status_code

    except requests.exceptions.Timeout:
        return jsonify({"success": False, "error": "Main API response timeout"}), 504
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
        