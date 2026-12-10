from flask import Flask, request, jsonify
import requests
import re
import os

app = Flask(__name__)

BASE_URL = "https://gen-ff.vercel.app"
LOGIN_URL = f"{BASE_URL}/login"
ADMIN_USER = os.environ.get("FF_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("FF_ADMIN_PASS", "Admin321")

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "online", "usage": "/api/generate?count=2&region=BD"})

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
        # /login page ka HTML fetch karke JS ke andar ka asli API route nikalenge
        page = session.get(LOGIN_URL, timeout=10)
        html = page.text

        # JS fetch('/api/...') ya form action='...' dhoondhein
        endpoints = re.findall(r'(?:fetch|axios\.post|action)\s*[\(=]\s*["\']([^"\']+)["\']', html)
        api_paths = [e for e in endpoints if "login" in e.lower() or "auth" in e.lower() or "/api/" in e.lower()]

        # Common v1 paths bhi list mein rakhein
        for fallback in ["/api/v1/auth/login", "/api/v1/login", "/api/v1/session", "/api/auth"]:
            if fallback not in api_paths:
                api_paths.append(fallback)

        logged_in = False
        for ep in api_paths:
            target = ep if ep.startswith("http") else f"{BASE_URL}{ep if ep.startswith('/') else '/' + ep}"
            try:
                r = session.post(target, json={"username": ADMIN_USER, "password": ADMIN_PASS}, timeout=8)
                if r.status_code == 200 and (session.cookies.get_dict() or "token" in r.text or "api_key" in r.text or "success" in r.text):
                    logged_in = True
                    try:
                        d = r.json()
                        key = d.get("api_key") or (d.get("user") or {}).get("api_key")
                        token = d.get("token") or d.get("access_token")
                        if key:
                            session.headers.update({"X-API-Key": key})
                        if token:
                            session.headers.update({"Authorization": f"Bearer {token}"})
                    except Exception:
                        pass
                    break
            except Exception:
                pass

        if not logged_in:
            # Agar login na ho to /login page ka script part dikhayega taaki exact route pata chale
            script_match = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
            return jsonify({
                "success": False,
                "error": "Could not detect login endpoint",
                "found_endpoints": api_paths,
                "login_script_snippet": "".join(script_match)[-600:]
            }), 401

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
            return jsonify({"success": False, "upstream_status": res.status_code, "upstream_response": data}), res.status_code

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
        return jsonify({"success": True, "total": len(clean_list), "accounts": clean_list}), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
        