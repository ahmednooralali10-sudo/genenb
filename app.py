# -*- coding: utf-8 -*-
"""
JXE BR RANK GLORY — Web Guest Account Generator (FIXED)
Uses the proven guest_generator.py module (dynamic platform_register_info).
"""

import os, sys, json, time, threading, random, string, uuid
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Optional, List, Any, Set

from flask import Flask, request, jsonify, render_template_string

# ==================== IMPORT THE WORKING GENERATOR ====================
# هذا هو المفتاح: نستخدم guest_generator.py الصحيح الذي يعمل عندك
from guest_generator import (
    AccountGenerator,
    build_login_and_data_payloads,
    REGIONAL_IPS,
    canonical_region,
    registration_lang,
    generate_password,
    _save_account_record,
)

# ==================== CONFIG ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")

app = Flask(__name__)


# ==================== UNIQUE NAME GENERATOR ====================
def generate_unique_name(base_name: str, used_names: Optional[Set[str]] = None) -> str:
    """
    توليد اسم فريد بصيغة Xxmahdi-1030 (أرقام 4 خانات عشوائية).
    - base_name : الاسم الذي يدخله المستخدم
    - used_names : مجموعة الأسماء المستخدمة لمنع التكرار
    """
    clean = (base_name or "User").strip().rstrip("_- ")
    if not clean:
        clean = "User"
    if used_names is None:
        used_names = set()
    for _ in range(300):
        num = random.randint(1000, 9999)
        candidate = f"{clean}-{num}"
        if candidate not in used_names:
            used_names.add(candidate)
            return candidate
    return f"{clean}-{random.randint(10000, 99999)}"


def _load_existing_names() -> Set[str]:
    names: Set[str] = set()
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    for acc in data:
                        if acc.get("name"):
                            names.add(acc["name"])
        except Exception:
            pass
    return names


# ==================== WRAPPER: generate with custom unique name ====================
def _create_one_with_name(
    base_name: str,
    preferred_name: str,
    region: str = "BD",
    active_mode: bool = True,
    callback=None,
) -> Optional[Dict[str, Any]]:
    """
    استدعاء AccountGenerator.create_one من guest_generator
    مع تمرير preferred_name لتوليد الاسم الفريد (Xxmahdi-1030).
    """
    try:
        # guest_generator.AccountGenerator.create_one يقبل preferred_name
        # إذا لم يقبله في نسختك، سنستخدم prefix = preferred_name كحل بديل
        try:
            return AccountGenerator.create_one(
                region=region,
                prefix=preferred_name,
                active_mode=active_mode,
                callback=callback,
                preferred_name=preferred_name,
            )
        except TypeError:
            # نسخة قديمة لا تقبل preferred_name -> نستخدم prefix
            return AccountGenerator.create_one(
                region=region,
                prefix=preferred_name,
                active_mode=active_mode,
                callback=callback,
            )
    except Exception as e:
        if callback:
            callback(f"[ERR] create_one exception: {e}")
        return None


# ==================== HTML (مدمج) ====================
INDEX_HTML = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>JXE — مولّد حسابات فري فاير</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: 'Segoe UI', Tahoma, sans-serif;
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    color: #e2e8f0; min-height: 100vh; padding: 20px;
  }
  .container { max-width: 900px; margin: 0 auto; }
  .header { text-align: center; padding: 30px 0; margin-bottom: 20px; }
  .header h1 {
    font-size: 2.2rem;
    background: linear-gradient(90deg, #f59e0b, #ef4444, #ec4899);
    -webkit-background-clip: text; background-clip: text;
    color: transparent; font-weight: 800;
  }
  .header p { color: #94a3b8; margin-top: 6px; font-size: 0.95rem; }
  .card {
    background: rgba(30, 41, 59, 0.8);
    border: 1px solid rgba(148, 163, 184, 0.15);
    border-radius: 16px; padding: 24px; margin-bottom: 20px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.3);
    backdrop-filter: blur(10px);
  }
  .card h2 {
    font-size: 1.1rem; color: #f59e0b; margin-bottom: 18px;
    display: flex; align-items: center; gap: 8px;
  }
  .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
  @media (max-width: 640px) { .form-row { grid-template-columns: 1fr; } }
  label { display: block; font-size: 0.85rem; color: #94a3b8; margin-bottom: 6px; font-weight: 600; }
  input[type="text"], input[type="number"], select {
    width: 100%; padding: 12px 14px;
    background: rgba(15, 23, 42, 0.8);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 10px; color: #e2e8f0; font-size: 1rem;
    transition: all 0.2s; outline: none;
  }
  input:focus, select:focus {
    border-color: #f59e0b;
    box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.15);
  }
  .toggle-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 14px; background: rgba(15, 23, 42, 0.5);
    border-radius: 10px; margin-bottom: 16px;
  }
  .switch { position: relative; width: 52px; height: 28px; }
  .switch input { display: none; }
  .slider {
    position: absolute; cursor: pointer; inset: 0;
    background: #334155; border-radius: 28px; transition: 0.3s;
  }
  .slider:before {
    content: ""; position: absolute; height: 22px; width: 22px;
    left: 3px; bottom: 3px; background: white; border-radius: 50%;
    transition: 0.3s;
  }
  .switch input:checked + .slider { background: linear-gradient(90deg, #f59e0b, #ef4444); }
  .switch input:checked + .slider:before { transform: translateX(24px); }
  .btn {
    width: 100%; padding: 14px;
    background: linear-gradient(90deg, #f59e0b, #ef4444);
    border: none; border-radius: 12px;
    color: white; font-weight: 700; font-size: 1.05rem;
    cursor: pointer; transition: all 0.2s;
    display: flex; align-items: center; justify-content: center; gap: 8px;
  }
  .btn:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 10px 20px rgba(239, 68, 68, 0.3); }
  .btn:disabled { opacity: 0.6; cursor: not-allowed; }
  .spinner {
    width: 18px; height: 18px; border: 2px solid rgba(255,255,255,0.3);
    border-top-color: white; border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }
  .logs {
    background: #0a0f1c; border-radius: 10px; padding: 14px;
    font-family: 'Courier New', monospace; font-size: 0.8rem;
    max-height: 260px; overflow-y: auto; direction: ltr; text-align: left;
    color: #94a3b8; line-height: 1.7; white-space: pre-wrap; word-break: break-all;
  }
  .logs::-webkit-scrollbar { width: 6px; }
  .logs::-webkit-scrollbar-thumb { background: #334155; border-radius: 3px; }
  .account-card {
    background: rgba(15, 23, 42, 0.7);
    border: 1px solid rgba(245, 158, 11, 0.2);
    border-radius: 12px; padding: 16px; margin-bottom: 12px;
    transition: all 0.2s;
  }
  .account-card:hover { border-color: rgba(245, 158, 11, 0.5); }
  .account-name {
    font-weight: 700; font-size: 1.15rem; color: #f59e0b;
    margin-bottom: 10px; direction: ltr; text-align: left;
    display: flex; align-items: center; gap: 8px;
  }
  .account-name span.badge {
    font-size: 0.7rem; padding: 3px 8px;
    border-radius: 6px; background: #16a34a; color: white; font-weight: 600;
  }
  .account-name span.badge.inactive { background: #64748b; }
  .field {
    display: flex; justify-content: space-between;
    padding: 6px 0; border-bottom: 1px dashed rgba(148,163,184,0.15);
    font-size: 0.9rem;
  }
  .field:last-child { border-bottom: none; }
  .field .k { color: #94a3b8; }
  .field .v {
    color: #e2e8f0; font-family: 'Courier New', monospace;
    direction: ltr; text-align: left; word-break: break-all;
    max-width: 65%;
  }
  .copy-btn {
    background: rgba(245,158,11,0.1); border: 1px solid rgba(245,158,11,0.3);
    color: #f59e0b; padding: 4px 10px; border-radius: 6px;
    cursor: pointer; font-size: 0.75rem; margin-right: 6px;
  }
  .copy-btn:hover { background: rgba(245,158,11,0.2); }
  .empty { text-align: center; padding: 30px; color: #64748b; }
  .stats { display: flex; gap: 12px; margin-bottom: 16px; }
  .stat {
    flex: 1; background: rgba(15,23,42,0.5); padding: 12px;
    border-radius: 10px; text-align: center;
  }
  .stat .num { font-size: 1.6rem; font-weight: 800; color: #f59e0b; }
  .stat .lbl { font-size: 0.75rem; color: #94a3b8; margin-top: 2px; }
</style>
</head>
<body>
<div class="container">

  <div class="header">
    <h1>🔥 JXE Account Generator</h1>
    <p>مولّد حسابات ضيوف فري فاير • أسماء فريدة تلقائياً</p>
  </div>

  <div class="card">
    <h2>⚙️ إعدادات التوليد</h2>

    <div class="form-row">
      <div>
        <label>الاسم الأساسي (Base Name)</label>
        <input type="text" id="name" placeholder="مثال: Xxmahdi" maxlength="20">
        <small style="color:#64748b;font-size:0.75rem;">سيتم إضافة أرقام مثل: Xxmahdi-1030</small>
      </div>
      <div>
        <label>عدد الحسابات</label>
        <input type="number" id="count" value="3" min="1" max="15">
      </div>
    </div>

    <div class="form-row">
      <div>
        <label>المنطقة</label>
        <select id="region">
          <option value="BD" selected>🇧🇩 Bangladesh</option>
          <option value="ME">🌍 Middle East</option>
          <option value="IND">🇮🇳 India</option>
          <option value="PK">🇵🇰 Pakistan</option>
          <option value="SG">🇸🇬 Singapore</option>
          <option value="ID">🇮🇩 Indonesia</option>
          <option value="TH">🇹🇭 Thailand</option>
          <option value="VN">🇻🇳 Vietnam</option>
          <option value="BR">🇧🇷 Brazil</option>
          <option value="US">🇺🇸 USA</option>
          <option value="EUROPE">🇪🇺 Europe</option>
          <option value="CIS">🇷🇺 CIS</option>
        </select>
      </div>
      <div>
        <label>الحالة</label>
        <div class="toggle-row" style="margin:0;">
          <span style="font-size:0.9rem;">تفعيل كامل (Active)</span>
          <label class="switch">
            <input type="checkbox" id="active" checked>
            <span class="slider"></span>
          </label>
        </div>
      </div>
    </div>

    <button class="btn" id="generateBtn" onclick="generate()">
      <span id="btnIcon">🚀</span>
      <span id="btnText">توليد الحسابات</span>
    </button>
  </div>

  <div class="card" id="resultsCard" style="display:none;">
    <h2>✅ الحسابات المُولّدة</h2>
    <div class="stats" id="stats"></div>
    <div id="accounts"></div>
  </div>

  <div class="card" id="logsCard" style="display:none;">
    <h2>📜 سجل العمليات</h2>
    <div class="logs" id="logs"></div>
  </div>

  <div class="card">
    <h2>💡 كيف يعمل؟</h2>
    <p style="color:#94a3b8;font-size:0.9rem;line-height:1.9;">
      • أدخل الاسم الذي تريده (مثل <code style="color:#f59e0b;">Xxmahdi</code>)<br>
      • النظام سيضيف أرقام عشوائية تلقائياً لمنع التكرار (مثال: <code style="color:#f59e0b;">Xxmahdi-4728</code>)<br>
      • اختر المنطقة وعدد الحسابات (الحد الأقصى 15)<br>
      • اضغط "توليد" وانتظر (كل حساب يستغرق 20-40 ثانية تقريباً)<br>
      • النتائج تُحفظ في <code style="color:#f59e0b;">accounts.json</code> تلقائياً
    </p>
  </div>

</div>

<script>
function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) {
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];
  });
}
function copyText(t, btn) {
  navigator.clipboard.writeText(t).then(function() {
    var old = btn.textContent;
    btn.textContent = '✓ تم';
    setTimeout(function() { btn.textContent = old; }, 1200);
  });
}
function renderAccounts(accounts) {
  var wrap = document.getElementById('accounts');
  if (!accounts || !accounts.length) {
    wrap.innerHTML = '<div class="empty">لم يتم توليد أي حساب 😔</div>';
    return;
  }
  wrap.innerHTML = accounts.map(function(acc) {
    var active = acc.status === 'ACTIVE';
    return '<div class="account-card">' +
      '<div class="account-name">' + esc(acc.name) +
      ' <span class="badge' + (active ? '' : ' inactive') + '">' +
      (active ? '✓ ACTIVE' : '○ NON-ACTIVE') + '</span></div>' +
      '<div class="field"><span class="k">UID</span><span class="v">' +
      esc(acc.uid) + ' <button class="copy-btn" onclick="copyText(\\'' + esc(acc.uid) + '\\', this)">📋 نسخ</button></span></div>' +
      '<div class="field"><span class="k">كلمة المرور</span><span class="v">' +
      esc(acc.password) + ' <button class="copy-btn" onclick="copyText(\\'' + esc(acc.password) + '\\', this)">📋 نسخ</button></span></div>' +
      '<div class="field"><span class="k">المنطقة</span><span class="v">' + esc(acc.region) + '</span></div>' +
      '<div class="field"><span class="k">المستوى</span><span class="v">' + esc(acc.level) + '</span></div>' +
      '<div class="field"><span class="k">التاريخ</span><span class="v">' + esc(acc.date_created) + '</span></div>' +
    '</div>';
  }).join('');
}

async function generate() {
  var name = document.getElementById('name').value.trim();
  var count = parseInt(document.getElementById('count').value);
  var region = document.getElementById('region').value;
  var active = document.getElementById('active').checked;

  if (!name) { alert('⚠️ الرجاء إدخال الاسم الأساسي'); return; }
  if (!count || count < 1 || count > 15) { alert('⚠️ العدد يجب أن يكون بين 1 و 15'); return; }

  var btn = document.getElementById('generateBtn');
  btn.disabled = true;
  document.getElementById('btnIcon').innerHTML = '<div class="spinner"></div>';
  document.getElementById('btnText').textContent = 'جاري التوليد (' + count + ' حساب)...';

  document.getElementById('logsCard').style.display = 'block';
  document.getElementById('logs').textContent = '⏳ بدء العملية...\\n';

  try {
    var resp = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: name, count: count, region: region, active: active })
    });
    var data = await resp.json();

    if (!data.success) {
      alert('❌ خطأ: ' + (data.error || 'غير معروف'));
      return;
    }

    var logsEl = document.getElementById('logs');
    logsEl.textContent = (data.logs || []).join('\\n');
    logsEl.scrollTop = logsEl.scrollHeight;

    document.getElementById('resultsCard').style.display = 'block';
    document.getElementById('stats').innerHTML =
      '<div class="stat"><div class="num">' + data.created + '</div><div class="lbl">تم الإنشاء</div></div>' +
      '<div class="stat"><div class="num">' + data.requested + '</div><div class="lbl">مطلوب</div></div>' +
      '<div class="stat"><div class="num">' + esc(region) + '</div><div class="lbl">المنطقة</div></div>';
    renderAccounts(data.accounts);

  } catch (e) {
    alert('❌ فشل الاتصال: ' + e.message);
    document.getElementById('logs').textContent += '\\n❌ ' + e.message;
  } finally {
    btn.disabled = false;
    document.getElementById('btnIcon').textContent = '🚀';
    document.getElementById('btnText').textContent = 'توليد الحسابات';
  }
}
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


@app.route("/api/generate", methods=["POST"])
def api_generate():
    try:
        payload = request.get_json(force=True) or {}
        base_name = (payload.get("name") or "").strip()
        count = int(payload.get("count") or 1)
        region = (payload.get("region") or "BD").strip().upper()
        active_mode = bool(payload.get("active", True))

        if not base_name:
            return jsonify({"success": False, "error": "الاسم مطلوب"}), 400
        if not (1 <= count <= 15):
            return jsonify({"success": False, "error": "العدد يجب أن يكون بين 1 و 15"}), 400

        # Pre-generate unique names: Xxmahdi-1030
        used_names = _load_existing_names()
        names_to_use = [generate_unique_name(base_name, used_names) for _ in range(count)]

        logs: List[str] = []
        log_lock = threading.Lock()

        def cb(msg):
            with log_lock:
                logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

        results: List[Dict[str, Any]] = []
        results_lock = threading.Lock()

        cb(f"Starting generation of {count} accounts | Region: {region} | Mode: {'ACTIVE' if active_mode else 'NON-ACTIVE'}")

        def worker(idx: int, nick: str):
            cb(f"[{idx}/{count}] Generating {nick} ...")
            acc = _create_one_with_name(
                base_name=base_name,
                preferred_name=nick,
                region=region,
                active_mode=active_mode,
                callback=cb,
            )
            if not acc:
                cb(f"[{idx}/{count}] Failed, retrying...")
                acc = _create_one_with_name(
                    base_name=base_name,
                    preferred_name=nick,
                    region=region,
                    active_mode=active_mode,
                    callback=cb,
                )
            if acc:
                with results_lock:
                    results.append(acc)
                cb(f"[OK] {acc.get('name')} | UID: {acc.get('uid')}")
            else:
                cb(f"[FAIL] Could not generate #{idx}")

        max_workers = min(count, 3)
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(worker, i + 1, names_to_use[i]) for i in range(count)]
            for f in as_completed(futures):
                try:
                    f.result()
                except Exception as e:
                    cb(f"[ERR] {e}")

        cb(f"Done: {len(results)}/{count} created")
        return jsonify({
            "success": True,
            "requested": count,
            "created": len(results),
            "accounts": results,
            "logs": logs,
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/accounts", methods=["GET"])
def api_accounts():
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return jsonify({"success": True, "accounts": data})
        except Exception:
            pass
    return jsonify({"success": True, "accounts": []})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("=" * 60)
    print("  🎮 JXE Guest Account Generator — Web (FIXED)")
    print(f"  🌐 Open: http://localhost:{port}")
    print("=" * 60)
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
