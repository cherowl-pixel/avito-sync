from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, JSONResponse
import requests
import os
import secrets

app = FastAPI()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI")

SCOPES = (
    "autoload:reports "
    "items:apply_vas "
    "items:info "
    "messenger:read "
    "messenger:write "
    "stats:read "
    "user:read "
    "user_balance:read "
    "user_operations:read"
)

# временное хранилище только для локального теста
oauth_state_store = set()


@app.get("/")
def login():
    state = secrets.token_urlsafe(24)
    oauth_state_store.add(state)

    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
    }

    req = requests.Request("GET", "https://avito.ru/oauth", params=params).prepare()

    return RedirectResponse(req.url)


@app.get("/callback")
def callback(request: Request):
    code = request.query_params.get("code")
    state = request.query_params.get("state")
    error = request.query_params.get("error")

    if error:
        return JSONResponse(
            {
                "stage": "oauth_callback",
                "error": error,
                "details": dict(request.query_params),
            },
            status_code=400,
        )

    if not code:
        return JSONResponse(
            {
                "stage": "oauth_callback",
                "error": "missing_code",
                "details": dict(request.query_params),
            },
            status_code=400,
        )

    if not state or state not in oauth_state_store:
        return JSONResponse(
            {
                "stage": "oauth_callback",
                "error": "invalid_state",
            },
            status_code=400,
        )

    oauth_state_store.remove(state)

    response = requests.post(
        "https://api.avito.ru/token",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
        },
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
        },
        timeout=15,
    )

    try:
        payload = response.json()
    except Exception:
        payload = {"raw": response.text}

    return JSONResponse(
        {
            "stage": "token_exchange",
            "status_code": response.status_code,
            "response": payload,
        }
    )
