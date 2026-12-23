let currentUser = JSON.parse(localStorage.getItem('blp_user') || 'null');
let trialStart = localStorage.getItem('blp_trial') || Date.now();
if (!localStorage.getItem('blp_trial')) localStorage.setItem('blp_trial', trialStart);

const API = '';

async function api(path, opts = {}) {
  const res = await fetch(API + path, { headers: { 'Content-Type': 'application/json' }, ...opts });
  return res.json();
}

function showTab(tab) {
  document.querySelectorAll('.bottom-nav button').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  const c = document.getElementById('content');
  if (!currentUser && Date.now() - trialStart > 7 * 86400000) {
    c.innerHTML = `<div class="card"><h3>Registrierung erforderlich</h3><p class="small">Die ersten 7 Tage sind offen. Danach bitte registrieren.</p>
      <input id="reg-phone" placeholder="Handynummer"><input id="reg-email" placeholder="E-Mail">
      <input id="reg-pin" type="password" placeholder="PIN"><input id="reg-pin2" type="password" placeholder="PIN bestätigen">
      <select id="reg-role"><option value="firma">Firma</option><option value="selbststaendig">Selbstständig</option><option value="einzelperson">Einzelperson</option><option value="arbeiter">Arbeiter</option><option value="bauleiter">Bauleiter</option><option value="azubi">Azubi</option><option value="subunternehmer">Subunternehmer</option></select>
      <button class="action" onclick="register()">Registrieren</button></div>`;
    return;
  }
  if (tab === 'rechner') renderRechner();
  else if (tab === 'profil') renderProfil();
  else if (tab === 'einstellungen') renderEinstellungen();
  else c.innerHTML = `<div class="card"><h3>${tab.charAt(0).toUpperCase() + tab.slice(1)}</h3><p class="small">Bereich in Entwicklung – Struktur vorhanden.</p></div>`;
}

async function renderRechner() {
  const gewerke = await api('/api/gewerke');
  let html = `<div class="card"><img src="logo.jpg" class="logo"><h3>Rechner</h3>
    <select id="gewerk">${gewerke.map(g => `<option value="${g.id}">${g.name}</option>`).join('')}</select>
    <select id="taet"></select>
    <input id="menge" type="number" placeholder="Menge" value="10">
    <input id="team" type="number" placeholder="Teamgröße" value="2">
    <button class="action" onclick="calc()">Berechnen</button>
    <div id="result"></div>
    <h3 class="expandable" onclick="this.classList.toggle('open')">Foto-Kostenrechner (Gemini)</h3>
    <div class="details"><input type="file" accept="image/*" id="photo"><p class="small">Rote Umrisse + cm via Google Gemini (API-Key in Server setzen)</p></div>
  </div>`;
  document.getElementById('content').innerHTML = html;
  const sel = document.getElementById('gewerk');
  sel.onchange = () => updateTaet(gewerke);
  updateTaet(gewerke);
}

function updateTaet(gewerke) {
  const gid = +document.getElementById('gewerk').value;
  const g = gewerke.find(x => x.id === gid);
  document.getElementById('taet').innerHTML = g.taetigkeiten.map(t => `<option value="${t.id}">${t.name}</option>`).join('');
}

async function calc() {
  const res = await api('/api/calculate', { method: 'POST', body: JSON.stringify({
    gewerk_id: +document.getElementById('gewerk').value,
    taet_id: +document.getElementById('taet').value,
    menge: +document.getElementById('menge').value,
    team: +document.getElementById('team').value,
    wage: currentUser?.hourly_wage || 25
  })});
  document.getElementById('result').innerHTML = `<div class="small">
    Material: ${res.material_cost}€ (nie 0)<br>
    Arbeit: ${res.labor_cost}€ (${res.manhours} Std)<br>
    Gesamt: ${res.total}€<br>
    Beste Teamgröße: ${res.best_team}<br>
    ${res.materials.map(m => `${m.name}: ${m.total_menge} = ${m.total_cost}€`).join('<br>')}
  </div>`;
}

function renderProfil() {
  document.getElementById('content').innerHTML = `<div class="card"><h3>Profil</h3>
    <p>Name: ${currentUser?.name || 'Gast'}</p>
    <p class="small">Facebook-ähnlich: Foto, Alter, Geschlecht, Arbeit, Hobbys, Baustellen-Fotos, Liken & Kommentieren</p>
    <button class="action" onclick="showLogin()">Anmelden / Registrieren</button></div>`;
}

function renderEinstellungen() {
  document.getElementById('content').innerHTML = `<div class="card"><h3>Einstellungen</h3>
    <label>Stundenlohn (€)</label>
    <input id="wage" type="number" value="${currentUser?.hourly_wage || 25}">
    <button class="action" onclick="saveWage()">Speichern</button>
    <p class="small">Firmenfelder optional. Keine Pflichtfelder. Keine Preise/Zahlfunktionen.</p></div>`;
}

async function register() {
  const pin = document.getElementById('reg-pin').value;
  const pin2 = document.getElementById('reg-pin2').value;
  if (pin !== pin2) return alert('PIN stimmt nicht');
  const res = await api('/api/register', { method: 'POST', body: JSON.stringify({
    phone: document.getElementById('reg-phone').value,
    email: document.getElementById('reg-email').value,
    pin, pin2, role: document.getElementById('reg-role').value
  })});
  if (res.user_id) { alert('Registriert'); location.reload(); }
  else alert(res.error);
}

function showLogin() { /* similar form */ }

document.querySelectorAll('.bottom-nav button').forEach(b => b.onclick = () => showTab(b.dataset.tab));
document.getElementById('buddy').onclick = () => document.getElementById('buddy-panel').classList.toggle('hidden');
showTab('rechner');
