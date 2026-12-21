import os
from datetime import date, datetime, timedelta
from functools import wraps

import json

import click
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

from ml_model import FEATURES, predict_risk, risk_label
from ai_quiz import make_questions, make_topics
from question_bank import QUESTION_BANK, STARTER_TOPICS

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-change-me")
# MySQL: mysql+pymysql://user:password@localhost/memora   (defaults to SQLite for quick start)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///memora.db")
db = SQLAlchemy(app)

DIFF = {1: "Easy", 2: "Medium", 3: "Hard"}
RC = {"High": "red", "Medium": "amber", "Low": "green"}


# ---------- models ----------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    topics = db.relationship("Topic", backref="subject", order_by="Topic.id")


class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    difficulty = db.Column(db.Integer, default=2)  # 1 easy, 2 medium, 3 hard
    created_at = db.Column(db.DateTime, default=datetime.now)


class StudySession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    minutes = db.Column(db.Integer, nullable=False)
    studied_on = db.Column(db.Date, nullable=False)
    topic = db.relationship("Topic", backref=db.backref("sessions", order_by="StudySession.id"))


class QuizResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)  # percent
    taken_on = db.Column(db.DateTime, default=datetime.now)
    topic = db.relationship("Topic", backref=db.backref("quizzes", order_by="QuizResult.id"))




class Revision(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    done_on = db.Column(db.Date, nullable=False, default=date.today)
    topic = db.relationship("Topic", backref="revisions")


class GeneratedQuiz(db.Model):
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), primary_key=True)
    data = db.Column(db.Text, nullable=False)  # JSON list of questions


def questions_for(t):
    """Built-in questions, else saved ones, else generate now and save."""
    fixed = QUESTION_BANK.get(t.name.lower())
    if fixed:
        return fixed
    saved = db.session.get(GeneratedQuiz, t.id)
    if saved:
        return json.loads(saved.data)
    qs = make_questions(t.subject.name, t.name)
    if qs:
        db.session.add(GeneratedQuiz(topic_id=t.id, data=json.dumps(qs)))
        db.session.commit()
    return qs


# ---------- helpers ----------
def login_required(f):
    @wraps(f)
    def wrap(*a, **k):
        if "uid" not in session:
            return redirect(url_for("login"))
        return f(*a, **k)
    return wrap


@app.context_processor
def inject():
    u = db.session.get(User, session["uid"]) if "uid" in session else None
    return dict(user=u, RC=RC, DIFF=DIFF)


def user_topics():
    return (Topic.query.join(Subject).filter(Subject.user_id == session["uid"])
            .order_by(Subject.name, Topic.name).all())


def own_topic(tid):
    return (Topic.query.join(Subject)
            .filter(Topic.id == tid, Subject.user_id == session["uid"]).first_or_404())


def topic_features(t):
    today = date.today()
    touches = ([s.studied_on for s in t.sessions] + [r.done_on for r in t.revisions]
               + [q.taken_on.date() for q in t.quizzes])
    last = max(touches) if touches else t.created_at.date()
    quiz = t.quizzes[-1].score if t.quizzes else None
    return dict(days_since=max(0, (today - last).days),
                quiz_score=quiz / 100 if quiz is not None else 0.5,
                revisions=len(t.revisions),
                minutes=sum(s.minutes for s in t.sessions),
                difficulty=t.difficulty, last=last, quiz=quiz)


def analyse(uid=None):
    """Predict forgetting risk for every topic of the user, highest risk first."""
    topics = user_topics()
    feats = [topic_features(t) for t in topics]
    probs = predict_risk(feats) if feats else []
    out = [dict(topic=t, subject=t.subject.name, pct=round(float(p) * 100),
                risk=risk_label(p), last=f["last"], quiz=f["quiz"])
           for t, f, p in zip(topics, feats, probs)]
    return sorted(out, key=lambda r: -r["pct"])




def build_plan(items):
    """Five-day timetable from today. High risk: today and +2; Medium: tomorrow onwards; Low: last day."""
    today = date.today()
    days = [(today + timedelta(days=i), []) for i in range(5)]
    medium = 0
    for r in items:  # already sorted, highest risk first
        if r["risk"] == "High":
            slots = [0, 2]
        elif r["risk"] == "Medium":
            slots = [1 + medium % 3]
            medium += 1
        else:
            slots = [4]
        done = any(v.done_on == today for v in r["topic"].revisions)
        for i in slots:
            if not (i == 0 and done):
                days[i][1].append(r)
    return days


def reminder_list(days):
    seen, out = set(), []
    for i, (d, rows) in enumerate(days):
        for r in rows:
            if r["topic"].id not in seen and r["risk"] != "Low":
                seen.add(r["topic"].id)
                when = "due today" if i == 0 else "tomorrow" if i == 1 else d.strftime("%A")
                out.append(dict(r, when=when, today=i == 0))
    return out


def improvement(items):
    """(topic, first score, latest score) for topics with two or more quizzes."""
    return [(r["topic"].name, r["topic"].quizzes[0].score, r["topic"].quizzes[-1].score)
            for r in items if len(r["topic"].quizzes) > 1]


# ---------- auth ----------
@app.route("/")
def index():
    return redirect(url_for("dashboard" if "uid" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if u and check_password_hash(u.password_hash, request.form["password"]):
            session["uid"] = u.id
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return redirect(url_for("login"))
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    pw = request.form.get("password", "")
    if not (name and "@" in email and len(pw) >= 6):
        flash("Enter your name, a valid email and a password of at least 6 characters.", "error")
    elif User.query.filter_by(email=email).first():
        flash("An account with this email already exists. Log in instead.", "error")
    else:
        u = User(name=name, email=email, password_hash=generate_password_hash(pw))
        db.session.add(u)
        db.session.commit()
        session["uid"] = u.id
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- screens ----------
@app.route("/dashboard")
@login_required
def dashboard():
    today = date.today()
    items = analyse()
    days = build_plan(items)
    due = days[0][1]
    gains = improvement(items)
    scores = [r["quiz"] for r in items if r["quiz"] is not None]
    reminders = [("red" if r["today"] else "amber", f"Revise {r['topic'].name} ({r['when']})")
                 for r in reminder_list(days)][:3]
    last_q = (QuizResult.query.join(Topic).join(Subject).filter(Subject.user_id == session["uid"])
              .order_by(QuizResult.id.desc()).first())
    if last_q:
        reminders.append(("green", f"Quiz saved: {last_q.topic.name}"))
    return render_template(
        "dashboard.html", items=items, due=due, reminders=reminders,
        scored=len(scores), improving=sum(n - f for _, f, n in gains) > 0,
        high=sum(r["risk"] == "High" for r in items),
        new_week=sum(r["topic"].created_at.date() >= today - timedelta(days=6) for r in items),
        avg=round(sum(scores) / len(scores)) if scores else None)


@app.route("/subjects")
@login_required
def subjects():
    subs = Subject.query.filter_by(user_id=session["uid"]).order_by(Subject.id).all()
    sel = request.args.get("subject", type=int)
    selected = next((s for s in subs if s.id == sel), subs[0] if subs else None)
    return render_template("subjects.html", subs=subs, selected=selected)


@app.post("/subjects/add")
@login_required
def add_subject():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Enter a subject name.", "error")
        return redirect(url_for("subjects"))
    s = Subject(user_id=session["uid"], name=name)
    db.session.add(s)
    starters = STARTER_TOPICS.get(" ".join(name.lower().split())) or make_topics(name)
    for topic, difficulty in starters:
        s.topics.append(Topic(name=topic, difficulty=difficulty))
    db.session.commit()
    if starters:
        flash(f"{name} added with {len(starters)} quiz topic(s).", "ok")
    else:
        flash(f"{name} added. Topics could not be created automatically, so add one yourself.", "ok")
    return redirect(url_for("subjects", subject=s.id))


@app.post("/topics/add")
@login_required
def add_topic():
    s = Subject.query.filter_by(id=request.form.get("subject_id", type=int),
                                user_id=session["uid"]).first_or_404()
    name = request.form.get("name", "").strip()
    diff = {v: k for k, v in DIFF.items()}.get(request.form.get("difficulty"), 2)
    if name:
        db.session.add(Topic(subject_id=s.id, name=name, difficulty=diff))
        db.session.commit()
    else:
        flash("Enter a topic name.", "error")
    return redirect(url_for("subjects", subject=s.id))


@app.route("/study-log", methods=["GET", "POST"])
@login_required
def study_log():
    topics = user_topics()
    if request.method == "POST":
        try:
            t = own_topic(request.form.get("topic_id", type=int))
            mins = int(request.form["minutes"])
            d = date.fromisoformat(request.form["date"])
            if not 1 <= mins <= 600:
                raise ValueError
            db.session.add(StudySession(topic_id=t.id, minutes=mins, studied_on=d))
            db.session.commit()
            flash(f"Saved {mins} min on {t.name}.", "ok")
        except (ValueError, KeyError):
            flash("Choose a topic, a duration of 1–600 minutes and a date.", "error")
        return redirect(url_for("study_log"))
    base = StudySession.query.join(Topic).join(Subject).filter(Subject.user_id == session["uid"])
    history = base.order_by(StudySession.studied_on.desc(), StudySession.id.desc()).limit(10).all()
    week = sum(s.minutes for s in base.filter(StudySession.studied_on >= date.today() - timedelta(days=6)))
    return render_template("study_log.html", topics=topics, history=history, week=week, today=date.today())


@app.route("/quizzes")
@login_required
def quizzes():
    topics = user_topics()
    latest = {t.id: t.quizzes[-1].score for t in topics if t.quizzes}
    weak = min((t for t in topics if t.id in latest), key=lambda t: latest[t.id], default=None)
    if weak and latest[weak.id] >= 60:
        weak = None
    return render_template("quizzes.html", topics=topics, latest=latest, weak=weak,
                           has_bank={t.id: t.name.lower() in QUESTION_BANK for t in topics})


@app.get("/api/quiz/<int:tid>")
@login_required
def quiz_questions(tid):
    qs = questions_for(own_topic(tid))
    return jsonify([{"q": q, "options": o} for q, o, _ in qs])


@app.post("/api/quiz/<int:tid>/submit")
@login_required
def quiz_submit(tid):
    t = own_topic(tid)
    qs = questions_for(t)
    answers = (request.get_json(silent=True) or {}).get("answers", [])
    if not qs:
        return jsonify(error="No questions for this topic"), 400
    correct = sum(1 for (_, _, a), g in zip(qs, answers) if g == a)
    score = round(100 * correct / len(qs))
    db.session.add(QuizResult(topic_id=t.id, score=score))
    db.session.commit()
    return jsonify(score=score, correct=correct, total=len(qs))


@app.post("/quizzes/manual")
@login_required
def quiz_manual():
    try:
        t = own_topic(request.form.get("topic_id", type=int))
        score = int(request.form["score"])
        if not 0 <= score <= 100:
            raise ValueError
        db.session.add(QuizResult(topic_id=t.id, score=score))
        db.session.commit()
        flash(f"Saved {score}% for {t.name}.", "ok")
    except (ValueError, KeyError):
        flash("Choose a topic and enter a score from 0 to 100.", "error")
    return redirect(url_for("quizzes"))


@app.route("/risk-prediction")
@login_required
def risk():
    return render_template("risk.html", items=analyse(), inputs=[
        "Study history", "Quiz scores", "Revision frequency", "Time spent studying", "Topic difficulty"])




@app.route("/schedule")
@login_required
def schedule():
    items = analyse()
    return render_template("schedule.html", first=items[:3], days=build_plan(items))


@app.route("/progress")
@login_required
def progress():
    items = analyse()
    today = date.today()
    done = [v.done_on for r in items for v in r["topic"].revisions]
    chart = [(d.strftime("%a"), done.count(d)) for d in (today - timedelta(days=i) for i in range(4, -1, -1))]
    return render_template("progress.html", reminders=reminder_list(build_plan(items)), chart=chart,
                           top=max([n for _, n in chart] + [1]), gains=improvement(items))


@app.post("/revise/<int:tid>")
@login_required
def revise(tid):
    t = own_topic(tid)
    if not any(v.done_on == date.today() for v in t.revisions):
        db.session.add(Revision(topic_id=t.id))
        db.session.commit()
    flash(f"Revision of {t.name} recorded. Its forgetting risk has been updated.", "ok")
    return redirect(url_for("progress"))


@app.cli.command("reset-password")
@click.argument("email")
@click.password_option()
def reset_password(email, password):
    """Set a new password for a student who forgot theirs."""
    u = User.query.filter_by(email=email.strip().lower()).first()
    if not u or len(password) < 6:
        raise click.ClickException("Unknown email, or password shorter than 6 characters.")
    u.password_hash = generate_password_hash(password)
    db.session.commit()
    print("Password updated.")


# ---------- demo data ----------
def create_demo():
    """Create demo@memora.app / demo123 with the sample topics from the prototype."""
    if User.query.filter_by(email="demo@memora.app").first():
        print("Demo user already exists.")
        return
    u = User(name="Sanju", email="demo@memora.app", password_hash=generate_password_hash("demo123"))
    db.session.add(u)
    db.session.flush()
    today = date.today()
    data = {"Biology": [("Photosynthesis", 3, 6, 45, 48), ("Cell division", 1, 2, 25, 86), ("Genetics", 2, 5, 30, None)],
            "Physics": [("Newton's laws", 2, 4, 60, 64)],
            "Computer Science": [("Binary trees", 2, 3, 30, 61)]}
    for sname, topics in data.items():
        s = Subject(user_id=u.id, name=sname)
        db.session.add(s)
        db.session.flush()
        for name, diff, ago, mins, score in topics:
            t = Topic(subject_id=s.id, name=name, difficulty=diff, created_at=datetime.now() - timedelta(days=ago))
            db.session.add(t)
            db.session.flush()
            db.session.add(StudySession(topic_id=t.id, minutes=mins, studied_on=today - timedelta(days=ago)))
            if score is not None:
                db.session.add(QuizResult(topic_id=t.id, score=score, taken_on=datetime.now() - timedelta(days=ago)))
    db.session.commit()
    print("Demo user created: demo@memora.app / demo123")


@app.cli.command("seed-demo")
def seed_demo():
    create_demo()


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    with app.app_context():
        create_demo()  # demo login for local use; remove before deploying
    app.run(debug=True)
