# Demo Guide — FogGuard (AWS Winter Hacks 2026)

## 1. Starting Locally
**Backend (FastAPI):**
```powershell
cd FogGuard\backend
python -m uvicorn app.main:app --reload --port 8000
```
**Frontend (Vite + React):**
```powershell
cd FogGuard\frontend
npm run dev
```
Open `http://localhost:5173`.

## 2. Recommended Judge Walkthrough
1. **Landing Page:** Click **Try Demo Journey** (or open **Planner** to view all 6 synthetic scenarios).
2. **Scenario B (Tight Connection):** Observe `MODERATE` / `HIGH` risk, nominal vs. conservative buffer, transfer timeline, and Open-Meteo/fixture visibility.
3. **Simulate Delay Update:** Click **Simulate Delay Update** to advance the incoming train delay and watch risk escalate to `HIGH` / `CRITICAL` and generate an alert.
4. **Alternative Journeys:** Review ranked schedule-based alternatives with explicit *"availability not verified"* labels and IRCTC links.
5. **Scenario D (Stale Data) & Scenario E (Weather Unavailable):** Demonstrate how FogGuard separates stale/missing data from connection risk without false reassurance.
6. **Scenario F (Midnight Crossing):** Verify `23:40 IST` → `00:55 IST` next-day buffer calculation.
