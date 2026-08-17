# VPN GitHub Pages + Windows Local Agent PoC

## 目標

在 **不修改既有 VPN / AD / SSO 伺服器端** 的前提下驗證：

`GitHub Pages → Browser → 127.0.0.1 Local Agent → Windows Credential Manager → VPN Web Login`

GitHub Pages **不保存、不取得、不回傳 AD 密碼**。

---

## 架構

```text
GitHub Pages (靜態 UI)
        |
        | POST /vpn/login { profile: "office-vpn" }
        | + one-session pairing token
        v
127.0.0.1:27831
Windows Local Agent
        |
        +-- Credential Manager / keyring
        |
        +-- Playwright (只在允許的 VPN host 填入帳密)
        v
Existing VPN / AD / SSO
```

## 第一階段：先驗證 Web ↔ Agent，不碰真實帳密

1. Windows PowerShell 進入 `agent`。
2. 執行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install.ps1
```

3. 複製後產生的 `config.json`，先保留：

```json
"adapter": "demo"
```

4. 把 `allowed_origins` 中的：

```text
https://YOUR_GITHUB_USERNAME.github.io
```

改成你的 GitHub Pages origin。

5. 雙擊 `start_agent.bat`，或：

```powershell
.\.venv\Scripts\python.exe .\app.py
```

6. Agent 視窗會顯示一次性的 **Pairing token**。
7. 將 `docs/` 部署到 GitHub Pages。
8. 開啟 Pages → 貼入 Pairing token → 按「檢查 Agent」。
9. 按「連線 VPN」。Demo 模式只驗證通訊鏈，不會讀取帳密。

> Chrome/Edge 新版會對公開網站連到 `127.0.0.1` 的 Local Network Access 進行權限管制。前端 fetch 已標記 `targetAddressSpace: "local"`；首次使用時如出現權限提示，請只對你自己的 Pages 網站允許。

---

## 第二階段：測試 Windows Credential Manager

在 `agent` 目錄：

```powershell
.\.venv\Scripts\python.exe .\save_credential.py --username YOUR_AD_USERNAME
```

密碼會以隱藏輸入方式輸入，程式不會把密碼寫進 GitHub repo 或 config.json。

---

## 第三階段：接真實 VPN Web Login

請先確認 VPN 登入頁的 URL 與三個 selector：

- username input
- password input
- submit button

把 `config.json` 的 profile 改成：

```json
"adapter": "web_form"
```

並設定：

```json
"login_url": "https://你的VPN網址/",
"allowed_hosts": ["你的VPN主機名稱"],
"selectors": {
  "username": "input[name='username']",
  "password": "input[name='password']",
  "submit": "button[type='submit']"
}
```

### 安全保護

在輸入帳密前，Agent 會檢查目前頁面的 hostname 是否存在 `allowed_hosts`。
如果 VPN/SSO 會 redirect 到另一個 AD/SSO hostname，必須明確把該 host 加入 allowlist，不能用 `*`。

---

## GitHub Pages

最簡單做法：

- 將 repo 的 Pages source 指向 `main /docs`
- `docs/index.html` 為入口
- `docs/config.js` 預設只呼叫：

```text
http://127.0.0.1:27831
```

不需要任何 GitHub 後端服務。

---

## PoC 邊界

此版本優先驗證：

1. GitHub Pages 可呼叫 Windows Local Agent。
2. Pairing token（前端僅存於 sessionStorage）能降低任意網頁直接觸發 Agent 的風險。
3. AD 密碼只存在本機 credential store。
4. Web 端無任何 API 可以讀回 password。
5. Agent 只對 allowlisted VPN host 輸入帳密。

若實際 VPN 使用特殊 SSO、MFA、CAPTCHA、Client Certificate 或原生 VPN Client，第三階段 adapter 需要依實際畫面再調整。
