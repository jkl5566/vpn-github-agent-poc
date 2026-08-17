import json
import os
import secrets
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from vpn_adapter import execute_login, VpnAdapterError

VERSION = "0.1.0"
BASE = Path(__file__).resolve().parent
CONFIG_PATH = Path(os.environ.get("VPN_POC_CONFIG", BASE / "config.json"))

if not CONFIG_PATH.exists():
    raise RuntimeError(
        f"Missing {CONFIG_PATH}. Copy config.example.json to config.json and edit it."
    )

config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
profiles = {p["id"]: p for p in config["profiles"]}

# 每次 Agent 啟動產生新的配對碼；不寫入 GitHub、也不寫入瀏覽器程式碼。
PAIRING_TOKEN = os.environ.get("VPN_POC_PAIRING_TOKEN") or secrets.token_urlsafe(24)

app = FastAPI(title="VPN Local Agent PoC", version=VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config["allowed_origins"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Pairing-Token"],
)

def check_token(x_pairing_token: str | None):
    if not x_pairing_token or not secrets.compare_digest(x_pairing_token, PAIRING_TOKEN):
        raise HTTPException(status_code=401, detail="Invalid pairing token")

class LoginRequest(BaseModel):
    profile: str

@app.get("/health")
async def health(x_pairing_token: str | None = Header(default=None)):
    check_token(x_pairing_token)
    return {
        "ok": True,
        "version": VERSION,
        "bound_to": f'{config["listen_host"]}:{config["listen_port"]}',
        "secrets_exposed": False
    }

@app.get("/profiles")
async def list_profiles(x_pairing_token: str | None = Header(default=None)):
    check_token(x_pairing_token)
    return {
        "profiles": [
            {"id": p["id"], "label": p.get("label", p["id"]), "adapter": p.get("adapter", "demo")}
            for p in profiles.values()
        ]
    }

@app.post("/vpn/login")
async def vpn_login(body: LoginRequest, request: Request,
                    x_pairing_token: str | None = Header(default=None)):
    check_token(x_pairing_token)

    # CORS 是瀏覽器層保護；這裡再做一次 server-side Origin allowlist。
    origin = request.headers.get("origin")
    if origin and origin not in set(config["allowed_origins"]):
        raise HTTPException(status_code=403, detail="Origin not allowed")

    profile = profiles.get(body.profile)
    if not profile:
        raise HTTPException(status_code=404, detail="Unknown profile")

    try:
        return await execute_login(profile)
    except VpnAdapterError as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    print("=" * 68)
    print("VPN Local Agent PoC")
    print(f"Pairing token:\n{PAIRING_TOKEN}")
    print("將上方配對碼貼到 GitHub Pages；此碼只在本次 Agent 執行期間有效。")
    print("=" * 68)
    uvicorn.run(
        app,
        host=config["listen_host"],
        port=int(config["listen_port"]),
        log_level="info"
    )
