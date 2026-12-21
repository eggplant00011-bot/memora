# Memora – Student Learning & Knowledge Support

Flask · MySQL (SQLite for quick start) · scikit-learn · HTML/CSS/JavaScript

## Run
    pip install -r requirements.txt
    flask --app app seed-demo      # optional: demo@memora.app / demo123
    python app.py                  # http://127.0.0.1:5000

## Structure
- `app.py` – student registration/login, dashboard, topics, study log, quizzes and risk prediction, revision schedule, reminders and progress
- `ml_model.py` – forgetting-risk prediction model
- `question_bank.py` – quiz questions by topic
- `templates/`, `static/style.css` – application pages and styling

## Workflow
Register or log in -> add subjects and topics -> record study sessions -> take topic quizzes ->
review forgetting risk -> follow the revision timetable -> mark revisions done (predictions update).

## MySQL
Create a database named `memora`, then set this before running:
    DATABASE_URL=mysql+pymysql://user:password@localhost/memora

## Forgot password
    flask --app app reset-password student@example.com
