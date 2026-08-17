const cfg = window.POC_CONFIG;
const $ = (id) => document.getElementById(id);

function token() {
  return sessionStorage.getItem("vpn_poc_pairing_token") || "";
}

function headers(withJson = false) {
  const h = {
    "X-Pairing-Token": token()
  };
  if (withJson) h["Content-Type"] = "application/json";
  return h;
}

function setStatus(ok, text, detail = "") {
  $("statusDot").className = ok ? "dot ok" : "dot bad";
  $("statusText").textContent = text;
  $("statusDetail").textContent = detail;
}

async function checkAgent() {
  try {
    const r = await fetch(`${cfg.agentBaseUrl}/health`, {
      method: "GET",
      targetAddressSpace: "local",
      headers: headers(false),
      cache: "no-store"
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`);

    setStatus(true, "Local Agent 已連線",
      `v${data.version} · credential API 不對外開放`);
    $("result").textContent = JSON.stringify(data, null, 2);

    const p = await fetch(`${cfg.agentBaseUrl}/profiles`, {
      headers: headers(false),
      targetAddressSpace: "local",
      cache: "no-store"
    });
    if (p.ok) {
      const profiles = await p.json();
      const sel = $("profileSelect");
      sel.innerHTML = "";
      profiles.profiles.forEach(x => {
        const o = document.createElement("option");
        o.value = x.id;
        o.textContent = `${x.id} — ${x.label}`;
        sel.appendChild(o);
      });
      if ([...sel.options].some(o => o.value === cfg.defaultProfile)) {
        sel.value = cfg.defaultProfile;
      }
    }
  } catch (e) {
    setStatus(false, "無法連線 Local Agent", e.message);
    $("result").textContent =
      "請確認：\n1. Windows Agent 已啟動\n2. 配對碼正確\n3. 瀏覽器已允許 Local Network Access\n\n" + e;
  }
}

async function loginVpn() {
  const profile = $("profileSelect").value;
  $("loginBtn").disabled = true;
  $("result").textContent = "送出登入指令…";
  try {
    const r = await fetch(`${cfg.agentBaseUrl}/vpn/login`, {
      method: "POST",
      targetAddressSpace: "local",
      headers: headers(true),
      body: JSON.stringify({ profile })
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`);
    $("result").textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    $("result").textContent = "登入動作失敗：\n" + e.message;
  } finally {
    $("loginBtn").disabled = false;
  }
}

$("saveTokenBtn").addEventListener("click", () => {
  sessionStorage.setItem("vpn_poc_pairing_token", $("pairingToken").value.trim());
  $("pairingToken").value = "";
  checkAgent();
});
$("checkBtn").addEventListener("click", checkAgent);
$("loginBtn").addEventListener("click", loginVpn);

window.addEventListener("load", checkAgent);
