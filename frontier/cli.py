"""CLI for experiments and read-only HTML reports."""
import argparse
import json
from html import escape
from pathlib import Path
from . import store, experiment
from .providers import DeterministicProvider, MetaProvider

def provider(args):
    return MetaProvider(args.model) if args.provider == "meta" else DeterministicProvider()

def main():
    parser = argparse.ArgumentParser(prog="muse-lab")
    parser.add_argument("--db", default="experiments.sqlite3")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("run", "validate"):
        p = sub.add_parser(command)
        p.add_argument("--provider", choices=["offline","meta"], default="offline")
        p.add_argument("--model", default="muse-spark-1.1")
        p.add_argument("--seed", type=int, required=True)
        p.add_argument("--count", type=int, default=40)
        p.add_argument("--max-calls", type=int, default=300)
        if command == "validate":
            p.add_argument("approval_id", type=int)
    p = sub.add_parser("approve")
    p.add_argument("run_id")
    p.add_argument("--policy", required=True)
    p.add_argument("--reviewer", required=True)
    p.add_argument("--note", required=True)
    for command in ("report","dashboard"):
        p = sub.add_parser(command)
        p.add_argument("run_id")
        if command == "dashboard":
            p.add_argument("--output", default="report.html")
    args = parser.parse_args()
    with store.connect(args.db) as db:
        if args.command == "run":
            result = experiment.run(db, provider(args), args.seed, args.count,
                                    max_calls=args.max_calls)
        elif args.command == "validate":
            result = experiment.validate(db, provider(args), args.approval_id,
                                         args.seed, args.count, args.max_calls)
        elif args.command == "approve":
            result = store.approve(db, args.run_id, args.policy, args.reviewer, args.note)
        else:
            result = experiment.report(db, args.run_id)
        if args.command == "dashboard":
            lines = []
            for name, m in result["metrics"].items():
                score = m["accuracy"]
                label = f"{score:.1%}" if score is not None else "N/A"
                lines.append(f"<tr><td>{escape(name)}</td><td>{label}</td><td>{m['n']}</td><td>{m['errors']}</td></tr>")
            html = ("<!doctype html><html lang='en'><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                    "<title>MuseFrontierLab results</title><style>body{font:16px system-ui;"
                    "max-width:900px;margin:3rem auto;padding:1rem;background:#f4f7fb;color:#16233c}"
                    "table{border-collapse:collapse;width:100%;background:white}td,th{padding:1rem;"
                    "border-bottom:1px solid #ddd;text-align:left}pre{overflow:auto}</style>"
                    "<h1>MuseFrontierLab | Experiment report</h1><p>Independent synthetic benchmark</p>"
                    "<table><tr><th>Policy</th><th>Accuracy</th><th>Cases</th><th>Errors</th></tr>"
                    + "".join(lines) + "</table><h2>Run metadata and statistics</h2><pre>"
                    + escape(json.dumps(result, indent=2)) + "</pre></html>")
            Path(args.output).write_text(html, encoding="utf-8")
            print(args.output)
        else:
            print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
