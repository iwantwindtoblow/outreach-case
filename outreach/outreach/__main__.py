"""python -m outreach <command>; run with no command for the list."""

import argparse
import time


def main():
    ap = argparse.ArgumentParser(prog="python -m outreach")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="command")
    r = sub.add_parser("run", help="build emails and demos for new prospects (visits their sites: VPN on)")
    who = r.add_mutually_exclusive_group(required=True)
    who.add_argument("--new", type=int, metavar="N", help="N prospects never processed, spread across clusters")
    who.add_argument("--ids", type=int, nargs="+", metavar="ID", help="these prospects (source ids)")
    r.add_argument("--parallel", type=int, default=3)
    r.add_argument("--run", default=time.strftime("%Y%m%d-%H%M"), help="run id (default: date and time)")
    one = sub.add_parser("run-one")  # one prospect, in its own process (used by run)
    one.add_argument("id", type=int)
    one.add_argument("--run", required=True)
    sub.add_parser("review", help="the review page and the demo pages at http://127.0.0.1:8040")
    sub.add_parser("inbox", help="collect and match new replies")
    for name, text in (("publish", "put these prospects' demos online at their links"), ("off", "take demos offline"), ("on", "put them back online")):
        sub.add_parser(name, help=text).add_argument("pids", type=int, nargs="+", help="prospect ids (local)")
    sub.add_parser("report", help="rebuild a run's walk report").add_argument("run")
    sub.add_parser("gmail", help="connect the mailbox (auth) or check which one is connected").add_argument(
        "action", choices=["auth", "check"]
    )
    a = ap.parse_args()

    if a.cmd == "run":
        from . import db, pipeline, sources

        pipeline.run(a.ids or sources.pick_new(a.new, db.done_sources()), a.run, a.parallel)
    elif a.cmd == "run-one":
        from . import pipeline

        r = pipeline.process(a.id, a.run)
        print(f"{a.id} {r['name']}: {r['status']} ${r['cost_usd']:.3f} {r.get('error', '')}")
    elif a.cmd == "review":
        from . import review

        review.serve()
    elif a.cmd == "inbox":
        from . import inbox

        print(inbox.check(), "new message(s)")
    elif a.cmd in ("publish", "on", "off"):
        from . import publish

        if a.cmd == "publish":
            print(publish.publish(a.pids), "published")
        else:
            for pid in a.pids:
                publish.switch(pid, a.cmd == "on")
            print("done")
    elif a.cmd == "report":
        from . import report

        print(report.write(a.run))
    elif a.cmd == "gmail":
        from . import mail

        print("Connected as", mail.auth() if a.action == "auth" else mail.account())


if __name__ == "__main__":
    main()
