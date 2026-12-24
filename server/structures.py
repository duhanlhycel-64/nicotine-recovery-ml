from collections import deque
from datetime import datetime
import os
import uuid
import joblib
import pandas as pd


class ProcessingQueue:
    def __init__(self):
        self.queue = deque()

    def enqueue(self, data):
        self.queue.append(data)

    def dequeue(self):
        return self.queue.popleft() if self.queue else None


class LogNode:
    def __init__(self, data):
        self.data = data
        self.next = None


class SymptomHistoryLinkedList:
    def __init__(self):
        self.head = None

    def add_log(self, data):
        if not data.get("id"):
            data["id"] = str(uuid.uuid4())
        if not data.get("timestamp"):
            data["timestamp"] = datetime.now().isoformat()

        new_node = LogNode(data)
        new_node.next = self.head
        self.head = new_node
        return data

    def add_or_update_log(self, data):
        """Linear Search: find an existing log entry by date."""
        current = self.head
        while current:
            if current.data.get("date") == data.get("date"):
                existing_id = current.data.get("id")
                existing_timestamp = current.data.get("timestamp")
                current.data = data
                current.data["id"] = existing_id or str(uuid.uuid4())
                current.data["timestamp"] = existing_timestamp or datetime.now().isoformat()
                return current.data
            current = current.next

        return self.add_log(data)

    def delete_log_by_date(self, target_date):
        """Linear Search: find and delete log entry by date."""
        current = self.head
        prev = None
        while current:
            if current.data.get("date") == target_date:
                if prev:
                    prev.next = current.next
                else:
                    self.head = current.next
                return True
            prev = current
            current = current.next
        return False

    def remove_last_log(self):
        if not self.head:
            return None
        removed = self.head.data
        self.head = self.head.next
        return removed

    def get_all_logs(self):
        logs = []
        current = self.head
        while current:
            logs.append(current.data)
            current = current.next
        logs.sort(key=lambda x: x.get("date", ""), reverse=True)
        return logs


class UndoStack:
    def __init__(self):
        self.stack = []

    def push_action(self, log_id):
        self.stack.append(log_id)

    def pop_action(self):
        return self.stack.pop() if self.stack else None

    def is_empty(self):
        return len(self.stack) == 0


class TreeNode:
    def __init__(self, check=None, true_node=None, false_node=None, result=None):
        self.check = check
        self.true_node = true_node
        self.false_node = false_node
        self.result = result


class RiskDecisionTree:
    def __init__(self):
        res_high = TreeNode(result={"level": "HIGH", "type": "danger", "title": "High Craving Risk", "message": "Elevated cravings detected. Use immediate coping strategies and avoid high-risk triggers."})
        res_med = TreeNode(result={"level": "MODERATE", "type": "warning", "title": "Moderate Risk Alert", "message": "Anxiety or stress levels are noticeable. Practice deep breathing or take a short walk."})
        res_low = TreeNode(result={"level": "LOW", "type": "success", "title": "Stable Recovery State", "message": "Symptoms are well-managed. Keep maintaining your daily routine."})

        node_anx = TreeNode(lambda d: d.get("anxiety", 0) > 6, res_med, res_low)
        self.root = TreeNode(lambda d: d.get("cravings", 0) > 7, res_high, node_anx)

    def analyze(self, data):
        curr = self.root
        while curr.result is None:
            curr = curr.true_node if curr.check(data) else curr.false_node
        return curr.result


class TimelinePhaseDecisionTree:
    def __init__(self):
        phase_6 = TreeNode(result={"type": "success", "title": "Phase 6: Maintenance (30+ Days)", "message": "Brain nicotine receptors have normalized. Stay mindful of occasional situational triggers."})
        phase_5 = TreeNode(result={"type": "success", "title": "Phase 5: Stabilization (15-30 Days)", "message": "Circulation and lung function are improving steadily. Daily cravings are much weaker."})
        phase_4 = TreeNode(result={"type": "success", "title": "Phase 4: Habit Breaking (8-14 Days)", "message": "Physical withdrawal has largely subsided; focus now on breaking behavioral routines."})
        phase_3 = TreeNode(result={"type": "warning", "title": "Phase 3: Adjustment (4-7 Days)", "message": "Nicotine is fully cleared from your body. Irritability and restlessness begin tapering off."})
        phase_2 = TreeNode(result={"type": "danger", "title": "Phase 2: Peak Withdrawal (2-3 Days)", "message": "Peak physical withdrawal window. Stay hydrated, rest well, and lean on coping tools."})
        phase_1 = TreeNode(result={"type": "danger", "title": "Phase 1: Immediate Withdrawal (Day 0-1)", "message": "Heart rate and blood pressure start dropping within hours. Take it one hour at a time."})

        node_30 = TreeNode(lambda days: days > 30, phase_6, phase_5)
        node_14 = TreeNode(lambda days: days > 14, node_30, phase_4)
        node_7 = TreeNode(lambda days: days > 7, node_14, phase_3)
        node_3 = TreeNode(lambda days: days > 3, node_7, phase_2)
        self.root = TreeNode(lambda days: days > 1, node_3, phase_1)

    def calculate_days_smoke_free(self, logs):
        if not logs:
            return 0
        sorted_logs = sorted(logs, key=lambda x: x.get("date", ""))
        streak = 0
        for log in reversed(sorted_logs):
            if log.get("status") == "relapse":
                break
            if log.get("status") == "free":
                streak += 1
        return streak

    def analyze_timeline(self, logs):
        days = self.calculate_days_smoke_free(logs)
        curr = self.root
        while curr.result is None:
            curr = curr.true_node if curr.check(days) else curr.false_node
        res = dict(curr.result)
        res["days_smoke_free"] = days
        return res


class TopMetricsAnalyzer:
    def merge_sort(self, arr):
        if len(arr) <= 1:
            return arr
        mid = len(arr) // 2
        left = self.merge_sort(arr[:mid])
        right = self.merge_sort(arr[mid:])
        return self.merge(left, right)

    def merge(self, left, right):
        result = []
        i = j = 0
        while i < len(left) and j < len(right):
            if left[i]["count"] >= right[j]["count"]:
                result.append(left[i])
                i += 1
            else:
                result.append(right[j])
                j += 1
        result.extend(left[i:])
        result.extend(right[j:])
        return result

    def _top_k(self, items, k=5):
        freq = {}
        for item in items:
            freq[item] = freq.get(item, 0) + 1
        arr = [{"name": name, "count": count} for name, count in freq.items()]
        sorted_arr = self.merge_sort(arr)
        return sorted_arr[:k]

    def get_top_metrics(self, logs):
        all_triggers, all_coping, all_symptoms = [], [], []
        for log in logs:
            all_triggers.extend(log.get("triggers") or [])
            all_coping.extend(log.get("coping") or [])
            all_symptoms.extend(log.get("physical") or [])

        return {
            "triggers": self._top_k(all_triggers),
            "coping": self._top_k(all_coping),
            "symptoms": self._top_k(all_symptoms),
            "total_logs": len(logs),
        }


class MLCravingPredictor:
    """Loads the Kaggle-trained RandomForestClassifier to predict relapse/craving risk."""

    def __init__(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.model_path = os.path.join(base_dir, "craving_model.joblib")
        self.artifact = None
        self.load_model()

    def load_model(self):
        if os.path.exists(self.model_path):
            self.artifact = joblib.load(self.model_path)

    @staticmethod
    def encode_mood(mood_str):
        if not mood_str:
            return 7
        m = str(mood_str)
        if "None" in m:
            return 10
        if "Mild" in m:
            return 7
        if "Moderate" in m:
            return 4
        if "Severe" in m:
            return 1
        return 7

    @staticmethod
    def encode_sleep(sleep_str):
        if not sleep_str:
            return 7.5
        s = str(sleep_str)
        if s == "Very Good":
            return 10.0
        if s == "Good":
            return 7.5
        if s == "Poor":
            return 5.0
        if s == "Very Poor":
            return 2.5
        return 7.5

    def predict(self, features_dict):
        if not self.artifact:
            self.load_model()
        if not self.artifact:
            return {
                "model_ready": False,
                "status_label": "Model Not Ready",
                "risk_level": "LOW",
                "resistance_chance": 0,
                "next_day_craving": 0,
                "plain_explanation": "Run train_model.py first to load the 30-day dataset insights.",
                "dataset_comparison": "",
                "persona": {"name": "New Tracker", "strategy": "Log your first day to unlock personalized tips."},
            }

        model = self.artifact["model"]
        regressor = self.artifact.get("regressor")
        kmeans = self.artifact.get("kmeans")
        scaler = self.artifact.get("scaler")
        cluster_cols = self.artifact.get("cluster_cols", ["cravings", "anxiety", "sleep_score", "trigger_count"])
        cluster_profiles = self.artifact.get("cluster_profiles", {})
        feature_cols = self.artifact["features"]
        labels = self.artifact["labels"]
        benchmarks = self.artifact.get("benchmarks", {})

        days_free = int(features_dict.get("days_smoke_free", 1))
        raw_craving = float(features_dict.get("cravings", 0))
        anxiety = float(features_dict.get("anxiety", 0))
        sleep_score = float(features_dict.get("sleep_score", 7.5))
        trigger_count = int(features_dict.get("trigger_count", 0))
        coping_count = int(features_dict.get("coping_count", 0))

        coping_bonus = coping_count * 0.35
        effective_craving = max(0.0, raw_craving - coping_bonus)

        row = pd.DataFrame([{
            "days_smoke_free": float(days_free),
            "cravings": effective_craving,
            "anxiety": anxiety,
            "mood_score": float(features_dict.get("mood_score", 7)),
            "sleep_score": sleep_score,
            "trigger_count": float(trigger_count),
        }])[feature_cols]

        pred_idx = int(model.predict(row)[0])
        probs = model.predict_proba(row)[0]
        risk_level = labels[pred_idx]

        # Resistance chance = probability of LOW + half of MODERATE (easy for users to understand)
        resistance_chance = round(float(probs[0] + probs[1] * 0.5) * 100)
        resistance_chance = max(5, min(98, resistance_chance))

        next_day_craving = round(float(regressor.predict(row)[0]), 1) if regressor else round(effective_craving, 1)
        next_day_craving = max(0.0, min(10.0, next_day_craving))

        # Plain-language persona from K-Means
        persona_map = {
            "Steady Taperer": {
                "name": "Steady Progress Pattern",
                "strategy": "Your craving and anxiety levels are well-balanced. Keep your daily routine steady.",
            },
            "Stress-Sensitive Quitter": {
                "name": "Stress-Triggered Pattern",
                "strategy": "Urges tend to spike during stressful hours. Try a 5-minute breathing break or water reset.",
            },
            "High-Urge / Sleep-Disrupted": {
                "name": "High-Urge & Fatigue Pattern",
                "strategy": "Poor rest amplifies nicotine cravings. Prioritize sleep tonight and use the 10-minute delay rule.",
            },
        }
        persona = persona_map["Steady Taperer"]
        if kmeans is not None and scaler is not None:
            c_scaled = scaler.transform(row[cluster_cols])
            c_id = int(kmeans.predict(c_scaled)[0])
            raw_p = cluster_profiles.get(c_id, {})
            persona = persona_map.get(raw_p.get("name", ""), persona)

        # Human-friendly status labels (SteamSense-style clarity)
        status_labels = {
            "LOW": "Strong Resistance Day",
            "MODERATE": "Manageable Urge Day",
            "HIGH": "High Relapse Risk",
        }

        # Build plain-English explanation based on actual user inputs
        reasons = []
        if raw_craving >= 7:
            reasons.append(f"strong cravings ({int(raw_craving)}/10)")
        elif raw_craving <= 3:
            reasons.append(f"mild cravings ({int(raw_craving)}/10)")
        if anxiety >= 7:
            reasons.append(f"elevated anxiety ({int(anxiety)}/10)")
        if sleep_score <= 5:
            reasons.append("poor sleep quality")
        if coping_count > 0:
            reasons.append(f"{coping_count} active coping habit(s)")

        reason_text = ", ".join(reasons) if reasons else "balanced daily check-in scores"
        if risk_level == "HIGH":
            plain_explanation = f"Because of {reason_text}, your relapse risk is elevated today. Lean on immediate coping habits to ride out peak urges."
        elif risk_level == "MODERATE":
            plain_explanation = f"With {reason_text}, you are in a moderate urge window—staying mindful of triggers will keep your streak safe."
        else:
            plain_explanation = f"With {reason_text}, your profile matches participants who successfully stayed smoke-free."

        # Compare directly against the 30-day dataset average for the user's current streak day
        day_lookup = max(1, min(30, days_free if days_free > 0 else 1))
        avg_map = benchmarks.get("avg_craving_by_day", {})
        dataset_avg = avg_map.get(day_lookup) or avg_map.get(str(day_lookup)) or 5.0
        diff = round(raw_craving - float(dataset_avg), 1)
        if diff < -0.5:
            dataset_comparison = f"Your craving ({raw_craving}/10) is {abs(diff)} pts lower than the Day-{day_lookup} average ({dataset_avg}/10) in our 30-day study."
        elif diff > 0.5:
            dataset_comparison = f"Your craving ({raw_craving}/10) is {diff} pts higher than the Day-{day_lookup} average ({dataset_avg}/10) in our 30-day study."
        else:
            dataset_comparison = f"Your craving ({raw_craving}/10) is right on par with the Day-{day_lookup} average ({dataset_avg}/10) in our 30-day study."

        return {
            "model_ready": True,
            "risk_level": risk_level,
            "status_label": status_labels[risk_level],
            "resistance_chance": resistance_chance,
            "next_day_craving": next_day_craving,
            "plain_explanation": plain_explanation,
            "dataset_comparison": dataset_comparison,
            "persona": persona,
            "total_study_records": benchmarks.get("total_rows", 0),
            "total_participants": benchmarks.get("total_participants", 0),
            "benchmarks": benchmarks,
        }
