# AI Sports Predictor – NBA

From-scratch AI sports prediction app focused on the **NBA 2026-27** season.

- **Mobile**: Flutter (dark modern UI)
- **Backend**: FastAPI + `nba_api` (live standings & games from stats.nba.com)
- **Model**: Strength-based win probability (home-court adjusted). Easily swappable for XGBoost later.
- **CI**: GitHub Actions builds a **debug APK** you can download and install.

## Quick Start

### 1. Backend (Python)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

### 2. Mobile (Flutter)

```bash
cd mobile
flutter pub get
flutter run
```

The app falls back to realistic mock data if the backend is unreachable, so the APK always works.

### 3. Get the Debug APK from GitHub Actions

1. Push this repo to GitHub.
2. Go to the **Actions** tab → **Build Debug APK**.
3. Download the artifact named `ai-sports-predictor-debug`.
4. Transfer the `.apk` to your phone and install (enable “Install unknown apps”).

You can also trigger the workflow manually with **workflow_dispatch**.

## Project Structure

```
ai-sports-predictor/
├── .github/workflows/build-debug-apk.yml   ← produces the APK
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   └── services/
│   │       ├── nba_data.py     ← live NBA data
│   │       └── predictor.py    ← win probability model
│   └── requirements.txt
├── mobile/                     ← Flutter app
│   ├── lib/
│   │   ├── main.dart
│   │   ├── screens/
│   │   ├── services/
│   │   └── widgets/
│   └── pubspec.yaml
└── README.md
```

## Current Capabilities

- Live NBA standings (2026-27)
- Upcoming games fetch
- Win probability predictions with confidence
- Clean dark Material 3 UI
- Offline mock mode so the APK is always usable
- One-click debug APK from GitHub Actions

## Next Improvements

- Train a real XGBoost model on historical games
- Add player props / injury impact
- Deploy backend (Render / Railway / Fly)
- Point the Flutter app at the live backend URL
- Release signed APK / Play Store flow

---

Built from scratch. Data courtesy of the NBA stats endpoints via `nba_api`.
