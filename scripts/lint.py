"""Mechanical lint for the Second Brain wiki. Local only, no tool calls.

args: vault (default working/sb/vault), today (YYYY-MM-DD, optional; enables staleness checks)
Also checks home.md Open loops lines (checkbox, **P1-3** label, <!-- loop:... --> id), duplicate ids in
home.md, and wiki/learning/reading-list.md lines (checkbox, <!-- link:... --> id, duplicate ids and URLs).
HTML comments are allowed; em dashes are not.
"""
import os, re, json, datetime as dt
import sys
CLI = len(sys.argv) > 1  # plain python run: args as a JSON string, result printed
try:
    from aether_tools import args as _args, set_result as _set_result
except Exception:
    _args = _set_result = None


def args():
    if CLI:
        return json.loads(sys.argv[1])
    return _args() if _args else {}


def set_result(v):
    if CLI or not _set_result:
        print(json.dumps(v, indent=1))
    else:
        _set_result(v)

A = args()
V = A.get("vault", "working/sb/vault")
today = A.get("today")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
pages, broken, wikilinks, emdash, no_related, thin, stale = {}, [], [], [], [], [], []
for d, _, fs in os.walk(V):
    if "/." in d.replace(V, "") or "_templates" in d:
        continue
    for f in fs:
        if f.endswith(".md"):
            p = os.path.join(d, f)
            pages[os.path.relpath(p, V)] = open(p, encoding="utf-8").read()
index = pages.get("index.md", "")
for rel, txt in pages.items():
    base = os.path.dirname(rel)
    for tgt in LINK.findall(txt):
        if re.match(r"(?i)https?:|mailto:|#", tgt):
            continue
        t = os.path.normpath(os.path.join(base, tgt.split("#")[0]))
        if not os.path.exists(os.path.join(V, t)):
            broken.append(f"{rel} -> {tgt}")
    if "[[" in txt:
        wikilinks.append(rel)
    if "\u2014" in txt:
        emdash.append(rel)
    if rel.startswith("wiki/"):
        if "## Related pages" not in txt:
            no_related.append(rel)
        body = [l for l in txt.split("---", 2)[-1].splitlines() if l.strip() and not l.startswith("#")]
        if len(body) < 8:
            thin.append(rel)
        if rel not in index and not rel.startswith("wiki/weeks/"):
            pass
        if today:
            dates = re.findall(r"20\d\d-\d\d-\d\d", txt)
            if dates and (dt.date.fromisoformat(today) - dt.date.fromisoformat(max(dates))).days > 90:
                stale.append(rel)
missing_index = [r for r in pages if r.startswith("wiki/") and r not in index]

# home.md open loops and the reading list: checkbox, P label, id; duplicate ids and URLs
ID = re.compile(r"<!--\s*(?:loop|link):\d{4}-\d\d-\d\d-\d+\s*-->")
BOX = re.compile(r"^\s*[-*]\s+\[( |x|X)\]")
ITEM = re.compile(r"^\s*[-*]\s+")


def section_items(txt, h2_names):
    """List lines under the given ## sections (any ### inside), as (line number, line)."""
    out, cur = [], None
    for n, l in enumerate(txt.splitlines(), 1):
        if l.startswith("## "):
            cur = l[3:].strip().lower()
            continue
        if cur in h2_names and ITEM.match(l) and not l.lstrip().startswith(">"):
            out.append((n, l))
    return out


def dupes(values):
    seen, d = set(), []
    for v in values:
        if v in seen and v not in d:
            d.append(v)
        seen.add(v)
    return d


home = pages.get("home.md", "")
loops = section_items(home, ("open loops",))
home_loops_no_checkbox = [f"home.md:{n}" for n, l in loops if not BOX.match(l)]
home_loops_no_priority = [f"home.md:{n}" for n, l in loops if not re.search(r"\*\*P[123]\*\*", l)]
home_loops_no_id = [f"home.md:{n}" for n, l in loops if not re.search(r"<!--\s*loop:\d{4}-\d\d-\d\d-\d+\s*-->", l)]
home_duplicate_ids = dupes(ID.findall(home))
RL = "wiki/learning/reading-list.md"
rl = pages.get(RL, "")
rl_items = section_items(rl, ("to read", "read"))
reading_list_no_checkbox = [f"{RL}:{n}" for n, l in rl_items if not BOX.match(l)]
reading_list_no_id = [f"{RL}:{n}" for n, l in rl_items if not re.search(r"<!--\s*link:\d{4}-\d\d-\d\d-\d+\s*-->", l)]
reading_list_duplicate_ids = dupes(ID.findall(rl))
reading_list_duplicate_urls = dupes([m.group(1) for _, l in rl_items
                                     for m in [re.search(r"\]\((https?://[^)\s]+)\)", l)] if m])
conflict_copies = [r for r in pages if re.search(r"-(DESKTOP|LAPTOP|[A-Z0-9]{6,})(-\d+)?\.md$", r)]
set_result({"pages": len(pages), "broken_links": broken[:200], "broken_count": len(broken),
            "missing_from_index": missing_index, "wikilinks": wikilinks, "em_dashes": emdash,
            "no_related_pages": no_related, "thin_pages": thin, "stale_pages": stale,
            "conflict_copies": conflict_copies,
            "home_loops_missing_checkbox": home_loops_no_checkbox,
            "home_loops_missing_priority": home_loops_no_priority,
            "home_loops_missing_id": home_loops_no_id,
            "home_duplicate_ids": home_duplicate_ids,
            "reading_list_missing_checkbox": reading_list_no_checkbox,
            "reading_list_missing_id": reading_list_no_id,
            "reading_list_duplicate_ids": reading_list_duplicate_ids,
            "reading_list_duplicate_urls": reading_list_duplicate_urls})
