# Setup Notes

## Making the Flutter project fully buildable

The `mobile/` folder contains the application source code. For the first-time local or CI build you should let Flutter generate the missing platform files:

```bash
cd mobile
flutter create . --project-name ai_sports_predictor --org com.aisports
flutter pub get
```

This keeps all the Dart code we wrote and adds the complete Android/iOS scaffolding.

Then the GitHub Actions workflow will successfully produce the debug APK.

## Backend test

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Visit http://localhost:8000/standings and http://localhost:8000/docs
