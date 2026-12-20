import os

from app.alerts import send_new_alerts
from app.anomaly import find_anomalies, format_alert
from app.db import SessionLocal

with SessionLocal() as db:
    anomalies = find_anomalies(db)
    if not anomalies:
        print("No anomalies.")
    for a in anomalies:
        print(format_alert(a))
    if anomalies and os.environ.get("SLACK_WEBHOOK_URL"):
        sent = send_new_alerts(db, anomalies)
        print(f"Slack: {len(sent)} of {len(anomalies)} sent (rest in cooldown).")