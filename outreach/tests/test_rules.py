"""The rules that run in code, without models, network or the browser."""

import json

import pytest

from outreach import db, inbox, mail, publish
from outreach.demo import CALC_KEYS, to_page
from outreach.writer import code_checks, hard_pass

GOOD_BODY = (
    "Добрий день!\n\n"
    + "Ми подивилися на ваш сайт очима клієнта і помітили кілька моментів. " * 11
    + "**перше важливе** і **друге важливе**. Демо тут: {demo_link}\n\nМарія, команда AlexGPT"
)


def test_a_clean_email_passes_code_checks():
    assert code_checks({"body": GOOD_BODY}, facts=[])["fails"] == []


def test_code_checks_catch_each_rule():
    fails = code_checks({"body": "Я думаю — https://x.ua 500 грн"}, facts=[])["fails"]
    for rule in ("dash", "length", "bold", "{demo_link}", "raw URL", "price", "first person"):
        assert any(rule in f for f in fails), rule


def test_quoted_customer_words_may_say_ya():
    body = GOOD_BODY.replace("Демо тут", "Клієнт питає «а мені підійде?». Демо тут")
    assert code_checks({"body": body}, facts=[])["fails"] == []


def test_staff_names_blocked_but_the_director_we_greet_is_not():
    facts = [{"kind": "doctor", "text": "Лікар Петренко Ольга"}]
    body = GOOD_BODY.replace("Добрий день!", "Добрий день, пані Ольго!").replace("Демо тут", "Петренко радить. Демо тут")
    assert any("Петренко" in f and "Ольга" not in f for f in code_checks({"body": body}, facts, "Ольга Іванівна")["fails"])


def test_only_hard_criteria_decide():
    assert hard_pass({"criteria": [{"id": "H1", "pass": True}, {"id": "S2", "pass": False}]})
    assert not hard_pass({"criteria": [{"id": "H1", "pass": False}, {"id": "S2", "pass": True}]})


def test_recipient_prefers_own_domain_then_general_inbox():
    assert db.pick_recipient(["boss@gmail.com", "ivan@firm.ua", "info@firm.ua"], "https://www.firm.ua")[0] == "info@firm.ua"
    assert db.pick_recipient(["noreply@firm.ua", "a@gmail.com"], "https://firm.ua")[0] == "a@gmail.com"
    assert db.pick_recipient([], "https://firm.ua")[0] is None


def test_demo_prices_and_site_numbers_are_checked_against_the_site():
    beat = {
        "scene": 0,
        "from": "bot",
        "text": "Це коштує 1 500 грн",
        "time": "",
        "day": "",
        "buttons": [],
        "tap": -1,
        "fills": [],
        "row": "add",
        "focus": "none",
    }
    model = {
        "brand": "B",
        "bot_name": "Бот",
        "intro": "",
        "issues": [{"scene": "s", "noticed": "", "solved": "", "saves": ""}],
        "fields": [],
        "table": {"title": "", "cols": [], "rows": [], "added": [], "confirmed": ""},
        "beats": [beat],
        "calc": [{"key": k, "value": 42, "source": "site", "note": ""} for k in CALC_KEYS],
    }
    page, flags = to_page({"site": "https://b.ua"}, model, facts=[{"kind": "price", "text": "Консультація 900 грн"}])
    assert any("1 500" in f for f in flags)
    assert all(c["source"] == "assumption" for c in page["calc"])  # 42 is not on the site


def test_email_gets_link_signature_and_opt_out():
    subject, plain, rich = mail.compose(" Тема ", "Привіт **тут** {demo_link}\n\n{відправник}", "TOKEN123abc", "Марія")
    assert subject == "Тема" and "/demo/TOKEN123abc" in plain and "Марія" in plain and mail.OPT_OUT in plain
    assert "<b>тут</b>" in rich and f'href="{db.link("TOKEN123abc")}"' in rich


def test_demo_links_are_local():
    assert db.link("TOKEN123abc") == "http://127.0.0.1:8040/demo/TOKEN123abc"


def test_automated_senders_and_bounces_are_recognised():
    assert inbox.AUTOMATED.match("workspace-noreply@google.com") and not inbox.AUTOMATED.match("info@firm.ua")
    assert inbox.BOUNCE.match("mailer-daemon@googlemail.com")


# The local demo pages: who may see a demo, and which visitor events are stored


@pytest.fixture
def demo_db(tmp_path, monkeypatch):
    """A fresh database with one prospect whose demo is built but not yet approved."""
    monkeypatch.setattr(db, "DB", tmp_path / "outreach.db")
    with db.con() as c:
        c.execute(
            "insert into prospects(token,source_ref,name,run_id,status,demo_json,created_at) values(?,?,?,?,?,?,?)",
            ("TOKEN123abc", "directory:1", "B", "r", "passed", json.dumps({"brand": "B", "id": "directory:1"}), 0),
        )
    return 1


def event(kind="open", token="TOKEN123abc", session="s1"):
    return json.dumps({"t": token, "s": session, "k": kind, "d": {"w": 1200}})


def events(kind=None):
    with db.con() as c:
        return c.execute("select * from events" + (" where kind=?" if kind else ""), (kind,) if kind else ()).fetchall()


def test_a_demo_is_online_only_once_published_and_while_switched_on(demo_db):
    assert publish.page_data("TOKEN123abc") is None  # built, not approved yet
    assert publish.page_data("TOKEN123abc", preview=True)["brand"] == "B"  # the review page's preview
    publish.publish([demo_db])
    data = publish.page_data("TOKEN123abc")
    assert data["id"] == "TOKEN123abc"  # the business number is never sent out
    publish.switch(demo_db, False)
    assert publish.page_data("TOKEN123abc") is None
    publish.switch(demo_db, True)
    assert publish.page_data("TOKEN123abc") is not None
    assert publish.page_data("../etc/passwd") is None


def test_visitor_events_are_stored_only_for_live_demos(demo_db):
    assert not publish.record(event())  # not published yet
    publish.publish([demo_db])
    assert publish.record(event(), "Mozilla")
    assert not publish.record(event("booking"))  # bookings never come from the browser
    assert not publish.record(event("hack"))
    assert not publish.record(event(token="UNKNOWN123abc"))
    assert not publish.record("not json")
    assert not publish.record(json.dumps({"t": "TOKEN123abc", "s": "s1", "k": "open", "d": "x" * 5000}))
    rows = events()
    assert len(rows) == 1 and rows[0]["prospect_id"] == demo_db and rows[0]["kind"] == "open"
    publish.switch(demo_db, False)
    assert not publish.record(event())


def test_events_per_visit_are_capped(demo_db, monkeypatch):
    publish.publish([demo_db])
    monkeypatch.setattr(publish, "MAX_EVENTS_PER_SESSION", 3)
    assert [publish.record(event("beat")) for _ in range(4)] == [True, True, True, False]
    assert publish.record(event("beat", session="s2"))


def test_a_booking_is_recorded_with_its_contact(demo_db):
    assert not publish.record_booking("TOKEN123abc", {"name": "Оля", "email": "olya@firm.ua"})
    publish.publish([demo_db])
    assert publish.record_booking("TOKEN123abc", {"name": "Оля", "email": "olya@firm.ua", "start": "2026-12-20T10:00", "x": "dropped"})
    (b,) = events("booking")
    assert b["session"] == "server" and json.loads(b["data"]) == {"step": "confirmed", "name": "Оля", "email": "olya@firm.ua", "start": "2026-12-20T10:00"}
    with db.con() as c:
        assert c.execute("select how from contacts where value='olya@firm.ua'").fetchone()["how"] == "booking form"
