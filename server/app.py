import json
import os
from flask import Flask, jsonify, redirect, request, send_from_directory
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash

from structures import (
    MLCravingPredictor,
    ProcessingQueue,
    RiskDecisionTree,
    SymptomHistoryLinkedList,
    TimelinePhaseDecisionTree,
    TopMetricsAnalyzer,
    UndoStack,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(BASE_DIR)
DATA_FILE = os.path.join(BASE_DIR, "symptom_data.json")
USERS_FILE = os.path.join(BASE_DIR, "users.json")

app = Flask(__name__)
CORS(app)

user_sessions = {}
user_undo_stacks = {}
users_db = {}

processing_queue = ProcessingQueue()
risk_tree = RiskDecisionTree()
timeline_tree = TimelinePhaseDecisionTree()
metrics_analyzer = TopMetricsAnalyzer()
ml_predictor = MLCravingPredictor()


def load_data():
    global users_db
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            users_db = json.load(f)

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
            for username, logs in raw_data.items():
                ll = SymptomHistoryLinkedList()
                for log in sorted(logs, key=lambda x: x.get("date", "")):
                    ll.add_log(log)
                user_sessions[username] = ll
                user_undo_stacks[username] = UndoStack()


def save_users():
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users_db, f, indent=2)


def save_logs():
    export_data = {}
    for user, linked_list in user_sessions.items():
        export_data[user] = linked_list.get_all_logs()
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2)


def get_user_structures(username):
    if username not in user_sessions:
        user_sessions[username] = SymptomHistoryLinkedList()
    if username not in user_undo_stacks:
        user_undo_stacks[username] = UndoStack()
    return user_sessions[username], user_undo_stacks[username]


@app.route("/")
def index():
    return redirect("/html/dashboard.html")



@app.route("/html/<path:filename>")
def serve_html(filename):
    return send_from_directory(os.path.join(ROOT_DIR, "html"), filename)


@app.route("/css/<path:filename>")
def serve_css(filename):
    return send_from_directory(os.path.join(ROOT_DIR, "css"), filename)


@app.route("/js/<path:filename>")
def serve_js(filename):
    return send_from_directory(os.path.join(ROOT_DIR, "js"), filename)


@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")
    email = data.get("email", "").strip()

    if not username or not password or not email:
        return jsonify({"status": "error", "message": "All fields are required"}), 400
    if username in users_db:
        return jsonify({"status": "error", "message": "Username already exists"}), 409

    users_db[username] = {
        "password_hash": generate_password_hash(password),
        "email": email,
    }
    save_users()
    get_user_structures(username)
    save_logs()
    return jsonify({"status": "success", "message": "Account created successfully"})


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if username not in users_db:
        return jsonify({"status": "error", "message": "Account not found", "redirect": "signup"}), 404

    if not check_password_hash(users_db[username]["password_hash"], password):
        return jsonify({"status": "error", "message": "Invalid password"}), 401

    get_user_structures(username)
    return jsonify({"status": "success", "message": "Login successful", "username": username})


@app.route("/api/log", methods=["POST"])
def save_log():
    data = request.get_json() or {}
    username = data.get("username")
    if not username:
        return jsonify({"status": "error", "message": "Username required"}), 400

    processing_queue.enqueue(data)
    processed_data = processing_queue.dequeue()

    user_list, user_stack = get_user_structures(username)
    final_data = user_list.add_or_update_log(processed_data)
    user_stack.push_action(final_data["id"])
    save_logs()

    return jsonify({"status": "success", "data": final_data})


@app.route("/api/log", methods=["DELETE"])
def delete_log():
    username = request.args.get("username")
    target_date = request.args.get("date")
    if not username or not target_date:
        return jsonify({"status": "error", "message": "Username and date required"}), 400

    user_list, _ = get_user_structures(username)
    deleted = user_list.delete_log_by_date(target_date)
    save_logs()
    return jsonify({"status": "success" if deleted else "not_found"})


@app.route("/api/undo", methods=["POST"])
def undo_last_log():
    data = request.get_json() or {}
    username = data.get("username")
    user_list, user_stack = get_user_structures(username)

    if user_stack.is_empty():
        return jsonify({"status": "empty", "message": "Nothing to undo"})

    user_stack.pop_action()
    user_list.remove_last_log()
    save_logs()
    return jsonify({"status": "success", "message": "Last log entry undone"})


@app.route("/api/timeline", methods=["GET"])
def get_timeline():
    username = request.args.get("username")
    if not username:
        return jsonify([])
    user_list, _ = get_user_structures(username)
    return jsonify(user_list.get_all_logs())


@app.route("/api/insights", methods=["GET"])
def get_insights():
    username = request.args.get("username")
    user_list, _ = get_user_structures(username)
    logs = user_list.get_all_logs()
    latest = logs[0] if logs else {"cravings": 0, "anxiety": 0}
    return jsonify(risk_tree.analyze(latest))


@app.route("/api/insights/timeline", methods=["GET"])
def get_timeline_insights():
    username = request.args.get("username")
    user_list, _ = get_user_structures(username)
    logs = user_list.get_all_logs()
    timeline_insight = timeline_tree.analyze_timeline(logs)

    additional = []
    if logs:
        latest = logs[0]
        if (latest.get("cravings") or 0) >= 6:
            additional.append({
                "type": "warning",
                "title": "Elevated Craving Spike",
                "message": f"Your latest craving intensity was {latest.get('cravings')}/10. Keep water or sugar-free gum handy.",
            })
        if (latest.get("coping") or []):
            additional.append({
                "type": "success",
                "title": "Active Coping Engagement",
                "message": f"You applied {len(latest.get('coping'))} coping strategies on {latest.get('date')}.",
            })

    return jsonify({"timeline": timeline_insight, "additional": additional})


@app.route("/api/insights/top-metrics", methods=["GET"])
def get_top_metrics():
    username = request.args.get("username")
    user_list, _ = get_user_structures(username)
    logs = user_list.get_all_logs()
    return jsonify(metrics_analyzer.get_top_metrics(logs))


@app.route("/api/progress", methods=["GET"])
def get_progress():
    username = request.args.get("username")
    user_list, _ = get_user_structures(username)
    logs = user_list.get_all_logs()
    free_days = sum(1 for l in logs if l.get("status") == "free")
    relapses = sum(1 for l in logs if l.get("status") == "relapse")
    return jsonify({
        "total_logs": len(logs),
        "free_days": free_days,
        "relapses": relapses,
        "days_smoke_free": timeline_tree.calculate_days_smoke_free(logs),
    })


@app.route("/api/ml/predict-risk", methods=["POST"])
def ml_predict_risk():
    payload = request.get_json() or {}
    username = payload.get("username")

    if payload.get("use_latest") and username:
        user_list, _ = get_user_structures(username)
        logs = user_list.get_all_logs()
        days_free = timeline_tree.calculate_days_smoke_free(logs)
        latest = logs[0] if logs else {}
        features = {
            "days_smoke_free": days_free,
            "cravings": latest.get("cravings", 0),
            "anxiety": latest.get("anxiety", 0),
            "mood_score": ml_predictor.encode_mood(latest.get("mood")),
            "sleep_score": ml_predictor.encode_sleep(latest.get("sleep")),
            "trigger_count": len(latest.get("triggers") or []),
            "coping_count": len(latest.get("coping") or []),
        }
    else:
        features = {
            "days_smoke_free": payload.get("days_smoke_free", 0),
            "cravings": payload.get("cravings", 0),
            "anxiety": payload.get("anxiety", 0),
            "mood_score": payload.get("mood_score", 7),
            "sleep_score": payload.get("sleep_score", 7.5),
            "trigger_count": payload.get("trigger_count", 0),
            "coping_count": payload.get("coping_count", 0),
        }

    prediction = ml_predictor.predict(features)
    prediction["input_features"] = features
    return jsonify(prediction)


load_data()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
