import argparse
import json

from .core import AgentOrchestrator


def main():
    parser = argparse.ArgumentParser(prog="medevidence", description="Agentic medication-label evidence benchmark")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Run an offline architecture smoke demo")
    check = sub.add_parser("check", help="Check a claim against live DailyMed label evidence")
    check.add_argument("--drug", required=True)
    check.add_argument("--claim", required=True)
    check.add_argument("--smpc", help="a UK SmPC (PDF or text from products.mhra.gov.uk or medicines.org.uk) to use "
                       "as the label instead of DailyMed")
    check.add_argument("--research", help="a MUAVİN deep research folder (papers.json): add related papers to read")
    post = sub.add_parser("post", help="check every claim in a post or question (English, Urdu or Roman Urdu)")
    post.add_argument("text", help="the text, or @file.txt")
    post.add_argument("--drugs", required=True, help="comma-separated drug names to look for")
    post.add_argument("--lang", default="en", choices=["en", "ur-roman"])
    post.add_argument("--html", help="also write claim cards to this HTML file")
    post.add_argument("--json", help="also write the checked claims to this JSON file (for the report command)")
    sv = sub.add_parser("serve", help="a simple page: write a medicine and a claim, see the label's answer")
    sv.add_argument("--port", type=int, default=8796)
    sv.add_argument("--lan", action="store_true")
    ix = sub.add_parser("interactions", help="every pair in a medicine list, checked against the labels")
    ix.add_argument("drugs", nargs="+", help="two or more medicine names")
    ix.add_argument("--output", default="interactions.md")
    rep = sub.add_parser("report", help="charts (four colours) and Markdown/LaTeX tables from checked claims JSON")
    rep.add_argument("results")
    rep.add_argument("--out", default="report")
    args = parser.parse_args()
    if args.command == "interactions":
        from . import interactions as IX

        rows = IX.check(args.drugs)
        open(args.output, "w", encoding="utf-8").write(IX.markdown(rows))
        for r in rows:
            print(f"{r['pair']}: {r['status']}")
        print(f"{IX.ASK}\nwritten to {args.output}")
        return 0
    if args.command == "post":
        from .claims import card, check_text, label_version
        from .core import DailyMedTool, RetrievalAgent

        text = open(args.text[1:], encoding="utf-8").read() if args.text.startswith("@") else args.text
        tool = DailyMedTool()
        retr = RetrievalAgent(tool)

        def info(drug):
            recs = tool.search(drug)
            sid = recs[0].get("setid") if recs else None
            return label_version(tool.fetch_label(sid)) if sid else {}

        rows = check_text(text, [d.strip() for d in args.drugs.split(",")], retr.retrieve, info, args.lang)
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        if args.html:
            open(args.html, "w", encoding="utf-8").write("<meta charset='utf-8'>" + "".join(card(r) for r in rows))
        if args.json:
            open(args.json, "w", encoding="utf-8").write(json.dumps(rows, indent=1, ensure_ascii=False))
        return
    if args.command == "serve":
        from .web import serve
        serve(args.port, args.lan)
        return
    if args.command == "report":
        from pathlib import Path

        from . import report
        print(json.dumps(report.write(report.load(Path(args.results)), Path(args.out)), indent=1))
        return
    if args.command == "demo":
        result = {"project": "MedEvidence-AgentBench", "status": "ready",
                  "agent_trace": ["planner", "retrieval", "evidence_verifier", "citation_auditor"],
                  "note": "Use 'check' for live DailyMed retrieval. No synthetic medical evidence is presented."}
    else:
        try:
            if args.smpc:
                from .smpc import SmPCRetriever

                result = AgentOrchestrator(SmPCRetriever(args.smpc)).run(args.drug, args.claim)
                result["label_source"] = "UK SmPC file"
            else:
                result = AgentOrchestrator().run(args.drug, args.claim)
        except Exception as exc:
            result = {"error": str(exc), "research_only": True}
        if args.research:
            from . import research_link as RL

            papers = RL.related(RL.load(args.research), args.claim, must=args.drug)
            result["research_papers"] = [{"title": p.get("title"), "year": p.get("year"), "doi": p.get("doi"),
                                          "venue": p.get("venue")} for p in papers]
            result["research_note"] = ("Papers from MUAVİN's literature search, for further reading; the verdict "
                                       "above rests on the label only.")
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
