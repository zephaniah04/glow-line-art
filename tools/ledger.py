#!/usr/bin/env python3
"""ledger.py — the evidence ledger: every claim about a reference says HOW we know it.

    python3 tools/ledger.py check  projects/<id>/analysis          # validate (exit 1 on errors)
    python3 tools/ledger.py add    projects/<id>/analysis --kind inferred --claim "..." --evidence sheets/shots_p1.png --why "..." [--id H1] [--confidence medium]
    python3 tools/ledger.py list   projects/<id>/analysis [--kind unknown]
    python3 tools/ledger.py close  projects/<id>/analysis U2 --by H3 --note "..."      # resolve an unknown with another entry
    python3 tools/ledger.py summary projects/<id>/analysis                                # counts by kind + open unknowns

Kinds (REA's discipline, applied to video):
  observed  a tool measured it / it is plainly visible in a cited frame            -> needs evidence files
  derived   computed from observed facts by a stated method (e.g. tempo grid)      -> needs evidence + `method` or limits
  inferred  our reading of why/what (intent, preset name, 'looks like back.out')   -> needs evidence AND `why`
  unknown   we do not know; says what would resolve it                             -> needs `next`
Rules the checker enforces: unique ids; evidence paths exist (relative to the analysis folder); inferred has `why`;
unknown has `next`; closed unknowns point at an existing entry; nothing is 'observed' without evidence.
Absence is not evidence: a bounded search that found nothing is `unknown` with the search boundary in `limits`.
"""
import argparse, json, os, sys

KINDS = ("observed", "derived", "inferred", "unknown")


def _p(d):
    return os.path.join(d, "ledger.json")


def load(d):
    if not os.path.exists(_p(d)):
        return {"version": 1, "ledger": []}
    return json.load(open(_p(d), encoding="utf-8"))


def save(d, led):
    json.dump(led, open(_p(d), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def check(d):
    led = load(d); errs, warns = [], []
    ids = [e.get("id") for e in led["ledger"]]
    for e in led["ledger"]:
        i = e.get("id", "?")
        if ids.count(e.get("id")) > 1: errs.append(f"{i}: duplicate id")
        if e.get("kind") not in KINDS: errs.append(f"{i}: kind must be one of {KINDS}"); continue
        if not e.get("claim"): errs.append(f"{i}: empty claim")
        k = e["kind"]; ev = e.get("evidence") or []
        if k in ("observed", "derived", "inferred") and not ev: errs.append(f"{i}: {k} claim needs evidence")
        for f in ev:
            path = f.split("#")[0]
            if path and not os.path.exists(os.path.join(d, path)): errs.append(f"{i}: evidence not found: {f}")
        if k == "inferred" and not e.get("why"): errs.append(f"{i}: inferred claim needs `why` (the reasoning, and what else it could be)")
        if k == "derived" and not (e.get("method") or e.get("limits")): warns.append(f"{i}: derived claim should state `method` or `limits`")
        if k == "unknown":
            if e.get("closed_by") and e["closed_by"] not in ids: errs.append(f"{i}: closed_by {e['closed_by']} does not exist")
            elif not e.get("closed_by") and not e.get("next"): errs.append(f"{i}: unknown needs `next` (what would resolve it)")
        if k == "observed" and e.get("confidence") in ("low", "guess"): warns.append(f"{i}: observed but low confidence: should this be inferred?")
    return errs, warns, led


def summary(led):
    c = {k: 0 for k in KINDS}
    for e in led["ledger"]: c[e["kind"]] = c.get(e["kind"], 0) + 1
    open_unk = [e for e in led["ledger"] if e["kind"] == "unknown" and not e.get("closed_by")]
    return c, open_unk


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("check", "list", "summary"):
        p = sub.add_parser(c); p.add_argument("dir")
        if c == "list": p.add_argument("--kind", choices=KINDS)
    p = sub.add_parser("add"); p.add_argument("dir"); p.add_argument("--kind", required=True, choices=KINDS); p.add_argument("--claim", required=True)
    p.add_argument("--evidence", nargs="*", default=[]); p.add_argument("--why"); p.add_argument("--id"); p.add_argument("--confidence", default="medium")
    p.add_argument("--next"); p.add_argument("--limits"); p.add_argument("--method")
    p = sub.add_parser("close"); p.add_argument("dir"); p.add_argument("id"); p.add_argument("--by", required=True); p.add_argument("--note", default="")
    a = ap.parse_args()
    if a.cmd == "check":
        errs, warns, led = check(a.dir)
        for w in warns: print("warn ", w)
        for e in errs: print("ERROR", e)
        c, op = summary(led); print(f"{len(led['ledger'])} entries: " + ", ".join(f"{k} {v}" for k, v in c.items()) + f" | open unknowns {len(op)}")
        sys.exit(1 if errs else 0)
    led = load(a.dir)
    if a.cmd == "add":
        n = a.id or f"{a.kind[0].upper()}{sum(1 for e in led['ledger'] if e['kind'] == a.kind) + 1}x"
        e = {"id": n, "claim": a.claim, "kind": a.kind, "evidence": a.evidence, "confidence": a.confidence}
        for k in ("why", "next", "limits", "method"):
            if getattr(a, k): e[k] = getattr(a, k)
        led["ledger"].append(e); save(a.dir, led); print("added", n)
    elif a.cmd == "close":
        e = next((x for x in led["ledger"] if x["id"] == a.id), None)
        if not e or e["kind"] != "unknown": sys.exit("no such unknown")
        e["closed_by"] = a.by; e["close_note"] = a.note; save(a.dir, led); print("closed", a.id, "by", a.by)
    elif a.cmd == "list":
        for e in led["ledger"]:
            if a.kind and e["kind"] != a.kind: continue
            print(f"[{e['kind']:8s}] {e['id']:>6s}  {e['claim']}" + (f"   (closed by {e['closed_by']})" if e.get("closed_by") else ""))
    else:
        c, op = summary(led); print(c)
        for e in op: print(f"  open {e['id']}: {e['claim']}   next: {e.get('next', '-')}")


if __name__ == "__main__":
    main()
