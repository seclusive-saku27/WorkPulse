import datetime
import numpy as np

TICKET_KEYWORDS = {
    "IT": ["password", "login", "network", "computer", "software", "laptop", "vpn", "wifi", "server", "email"],
    "HR": ["leave", "salary", "payroll", "policy", "hr", "benefits", "onboarding", "harassment"],
    "FINANCE": ["invoice", "reimbursement", "expense", "budget", "payment", "finance", "tax"],
    "FACILITIES": ["ac", "chair", "desk", "parking", "cleaning", "maintenance", "facility", "electricity"],
}


def _task_features(task):
    days_left = (task.due_date - datetime.date.today()).days if task.due_date else 7
    hours_ratio = (task.actual_hours / task.estimated_hours) if task.estimated_hours else 0
    priority_score = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "URGENT": 4}.get(task.priority, 2)
    status_score = {"TODO": 0, "IN_PROGRESS": 1, "REVIEW": 2, "DONE": 3}.get(task.status, 0)
    return [days_left, hours_ratio, priority_score, status_score]


def predict_task_risk(task):
    """Returns (label, on_time_probability 0-1)."""
    try:
        from sklearn.linear_model import LogisticRegression
        from .models import Task

        done = Task.objects.exclude(due_date__isnull=True).filter(status="DONE")
        if done.count() >= 15:
            X, y = [], []
            for t in done:
                on_time = 1 if t.updated_at.date() <= t.due_date else 0
                X.append(_task_features_hist(t))
                y.append(on_time)
            if len(set(y)) > 1:
                model = LogisticRegression(max_iter=200)
                model.fit(np.array(X), np.array(y))
                prob = model.predict_proba([_task_features(task)])[0][1]
                label = "LOW RISK" if prob >= 0.66 else ("MEDIUM RISK" if prob >= 0.35 else "HIGH RISK")
                return label, round(float(prob), 2)
    except Exception:
        pass
    return _task_risk_fallback(task)


def _task_features_hist(t):
    hours_ratio = (t.actual_hours / t.estimated_hours) if t.estimated_hours else 0
    priority_score = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "URGENT": 4}.get(t.priority, 2)
    status_score = 3
    days_left = (t.due_date - t.created_at.date()).days if t.due_date else 7
    return [days_left, hours_ratio, priority_score, status_score]


def _task_risk_fallback(task):
    if task.status == "DONE":
        return "COMPLETED", 1.0
    days_left = (task.due_date - datetime.date.today()).days if task.due_date else 7
    hours_ratio = (task.actual_hours / task.estimated_hours) if task.estimated_hours else 0
    score = 0.9
    if days_left < 0:
        score = 0.05
    elif days_left <= 1:
        score -= 0.4
    elif days_left <= 3:
        score -= 0.2
    if hours_ratio > 1:
        score -= 0.3
    if task.priority == "URGENT":
        score -= 0.15
    score = max(0.02, min(0.98, score))
    label = "LOW RISK" if score >= 0.66 else ("MEDIUM RISK" if score >= 0.35 else "HIGH RISK")
    return label, round(score, 2)


def predict_workload(user):
    """Returns (label, active_hours)."""
    from .models import Task
    active = Task.objects.filter(assigned_to=user).exclude(status="DONE")
    total_hours = sum((t.estimated_hours - t.actual_hours) for t in active if t.estimated_hours > t.actual_hours)
    total_hours += sum(0 for t in active if t.estimated_hours <= t.actual_hours)
    capacity = getattr(getattr(user, "profile", None), "daily_capacity_hours", 8.0) * 5
    try:
        from sklearn.cluster import KMeans
        ratio = total_hours / capacity if capacity else 0
        if ratio == 0:
            return "LOW", round(total_hours, 1)
        km = KMeans(n_clusters=3, n_init=5, random_state=0)
        km.fit(np.array([[0.1], [0.6], [1.0], [1.5], [ratio]]))
        cluster_order = np.argsort(km.cluster_centers_.flatten())
        rank = list(cluster_order).index(km.labels_[-1])
        label = ["LOW", "NORMAL", "HIGH"][min(rank, 2)]
        if ratio > 1.3:
            label = "CRITICAL"
        return label, round(total_hours, 1)
    except Exception:
        return _workload_fallback(total_hours, capacity)


def _workload_fallback(total_hours, capacity):
    ratio = total_hours / capacity if capacity else 0
    if ratio >= 1.3:
        label = "CRITICAL"
    elif ratio >= 0.9:
        label = "HIGH"
    elif ratio >= 0.4:
        label = "NORMAL"
    else:
        label = "LOW"
    return label, round(total_hours, 1)


def classify_ticket(subject, description):
    """Returns (category, confidence 0-1)."""
    text = f"{subject} {description}"
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.naive_bayes import MultinomialNB
        from .models import Ticket

        qs = Ticket.objects.exclude(category="OTHER")
        if qs.count() >= 20:
            texts = [f"{t.subject} {t.description}" for t in qs]
            labels = [t.category for t in qs]
            if len(set(labels)) > 1:
                vec = TfidfVectorizer(max_features=200, stop_words="english")
                X = vec.fit_transform(texts)
                model = MultinomialNB()
                model.fit(X, labels)
                pred = model.predict(vec.transform([text]))[0]
                proba = model.predict_proba(vec.transform([text])).max()
                return pred, round(float(proba), 2)
    except Exception:
        pass
    return _ticket_fallback(text)


def _ticket_fallback(text):
    text_lower = text.lower()
    scores = {cat: sum(1 for kw in kws if kw in text_lower) for cat, kws in TICKET_KEYWORDS.items()}
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "OTHER", 0.3
    confidence = min(0.5 + 0.1 * scores[best], 0.95)
    return best, round(confidence, 2)


def workload_advisor_recommendations(manager_user):
    """Generate short text recommendations for a manager's team."""
    from django.contrib.auth.models import User
    from .models import Task, Project

    recs = []
    team_ids = set()
    for p in Project.objects.filter(manager=manager_user):
        team_ids.update(p.members.values_list("id", flat=True))
    if not team_ids:
        return ["No team members assigned yet. Add members to your projects to get AI recommendations."]

    team = User.objects.filter(id__in=team_ids)
    for member in team:
        label, hours = predict_workload(member)
        if label == "CRITICAL":
            recs.append(f"{member.get_full_name() or member.username} is CRITICALLY overloaded (~{hours}h pending). Consider reassigning tasks.")
        elif label == "HIGH":
            recs.append(f"{member.get_full_name() or member.username} has a HIGH workload (~{hours}h pending). Monitor closely.")

    urgent = Task.objects.filter(assigned_to__in=team).exclude(status="DONE").order_by("due_date")[:30]
    for t in urgent:
        label, prob = predict_task_risk(t)
        if label == "HIGH RISK":
            who = t.assigned_to.get_full_name() or t.assigned_to.username if t.assigned_to else "Unassigned"
            recs.append(f"Task '{t.title}' ({who}) is HIGH RISK of missing its deadline (on-time probability {int(prob*100)}%).")

    if not recs:
        recs.append("Team workload and deadlines look healthy. No immediate action needed.")
    return recs[:10]
