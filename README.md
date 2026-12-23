# BauLeistungsPlan

Dauerhaft kostenlose Bau-App mit Server & SQLite-Datenbank.

## Features
- 7 Tage offen, danach Registrierung (Handy + E-Mail + PIN x2)
- Rollen: Firma, selbstständig, Einzelperson, Arbeiter, Bauleiter, Azubi, Subunternehmer
- Bottom-Tabs: Rechner, Baustelle, Material, Rechnung, Profil, Einstellungen
- Rechner: Gewerke & Tätigkeiten, Materialkosten (nie 0), Arbeitszeit, beste Teamgröße
- Stundenlohn in Einstellungen
- BaustellenBuddy (aufklappbar)
- Foto-Kostenrechner (Google Gemini)
- Chat, Facebook-ähnliche Profile
- Schwarz-gelbes Logo

## Starten
```bash
pip install flask flask-cors bcrypt
python server.py
```
Öffne http://localhost:5000

## Gemini
Setze GEMINI_API_KEY als Umgebungsvariable für den Foto-Rechner.
