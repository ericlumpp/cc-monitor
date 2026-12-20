import os
from sqlalchemy import text
import httpx

from app.anomaly import format_alert

COOLDOWN_HOURS = 6

# Atomically "claim" an endpoint: insert, or update only if the last alert is older than the cooldown.
# No row returned = still in cooldown.
CLAIM_SQL = text("""
INSERT INTO alert_log (endpoint, sent_at) VALUES (:endpoint, now())
ON CONFLICT (endpoint) DO UPDATE SET sent_at = now()
WHERE alert_log.sent_at < now() - make_interval(hours => :hours)
RETURNING endpoint
""")


def post_to_slack(message):
    url = os.environ["SLACK_WEBHOOK_URL"]
    httpx.post(url, json={"text": message}, timeout=10).raise_for_status()


def send_new_alerts(db, anomalies, post=post_to_slack):
    """Post each anomaly once per cooldown. Returns the ones sent."""
    sent = []
    for a in anomalies:
        if db.execute(CLAIM_SQL, {"endpoint": a["endpoint"], "hours": COOLDOWN_HOURS}).first() is None:
            continue
        post(format_alert(a))  # if this raises, the claim is rolled back and retried next run
        db.commit()
        sent.append(a)
    return sent