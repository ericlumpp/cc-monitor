from app.alerts import send_new_alerts
from app.db import SessionLocal

SPIKE = {"endpoint": "/x", "recent": 9, "baseline": 1.0, "common": []}


def test_alert_sent_once_per_cooldown():
    posted = []
    with SessionLocal() as db:
        assert send_new_alerts(db, [SPIKE], posted.append) == [SPIKE]
        assert send_new_alerts(db, [SPIKE], posted.append) == []
    assert len(posted) == 1