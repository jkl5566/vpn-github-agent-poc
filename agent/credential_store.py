import keyring

def save_credential(service: str, key: str, username: str, password: str) -> None:
    # 存成單一 JSON 字串，底層由 Windows Credential Manager 保管。
    import json
    keyring.set_password(service, key, json.dumps({
        "username": username,
        "password": password
    }))

def load_credential(service: str, key: str):
    import json
    raw = keyring.get_password(service, key)
    if not raw:
        return None
    data = json.loads(raw)
    return data["username"], data["password"]
