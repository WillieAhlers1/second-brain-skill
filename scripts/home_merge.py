"""Merge Willie's own edits from OneDrive into the local home.md or reading list before sync up.

Local only, no tool calls. Runs through RunScript or with plain python:
  python3 home_merge.py '{"base": "...", "fresh": "...", "target": "..."}'

args:
  base:   the file as downloaded at the start of the run (working/sb/base/<path>)
  fresh:  the current OneDrive copy, fetched just before sync up (working/sb/fresh/<path>)
  target: the file this run wrote (working/sb/vault/<path>); changed in place
  today:  YYYY-MM-DD for new ids (optional; default today in Pacific time)

For every line with a `<!-- loop:... -->` or `<!-- link:... -->` id:
  - checkbox: if fresh differs from base, fresh's state is applied to target (a line not in base counts
    as unticked there, so only a tick is applied);
  - P label: if fresh differs from base, fresh's label is set in target and `<!-- pinned -->` is added.
List lines Willie added in fresh (not in base, no id, not already in target) are appended to target under
the same section (else Open loops > P2, or To read in the reading list) and given an id.
Lines Willie deleted are not deleted from target. A tick or label change on a line with no id cannot be
matched to target; such lines are listed under `unmatched` for the run to apply by hand.
"""
import json, os, re, datetime as dt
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

ID_RE = re.compile(r"<!--\s*(loop|link):(\d{4}-\d\d-\d\d)-(\d+)\s*-->")
BOX_RE = re.compile(r"^(\s*(?:>\s*)?[-*]\s+)\[( |x|X)\]")
ITEM_RE = re.compile(r"^(\s*(?:>\s*)?[-*]\s+)(.*)$")
P_RE = re.compile(r"\*\*P([123])\*\*")
HEAD_RE = re.compile(r"^(#{2,3})\s+(.*?)\s*$")
PINNED = "<!-- pinned -->"


def read(p):
    if p and os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return fh.read().splitlines()
    return None


def box(line):
    m = BOX_RE.match(line)
    return None if not m else (m.group(2).lower() == "x")


def set_box(line, ticked):
    m = BOX_RE.match(line)
    if not m:
        return line
    return m.group(1) + ("[x]" if ticked else "[ ]") + line[m.end():]


def label(line):
    m = P_RE.search(line)
    return m.group(1) if m else None


def set_label(line, p):
    if P_RE.search(line):
        line = P_RE.sub("**P%s**" % p, line, count=1)
    if PINNED not in line:
        m = ID_RE.search(line)
        line = (line[:m.start()] + PINNED + " " + line[m.start():]) if m else (line.rstrip() + " " + PINNED)
    return line


def ids(lines):
    out = {}
    for i, l in enumerate(lines or []):
        m = ID_RE.search(l)
        if m:
            out.setdefault(m.group(1) + ":" + m.group(2) + "-" + m.group(3), i)
    return out


def sections(lines):
    """For each line, the (h2, h3) headings it sits under."""
    h2 = h3 = None
    out = []
    for l in lines:
        m = HEAD_RE.match(l.lstrip("> ").rstrip()) if not l.startswith(">") else None
        if m:
            if len(m.group(1)) == 2:
                h2, h3 = m.group(2), None
            else:
                h3 = m.group(2)
        out.append((h2, h3))
    return out


def key(h):
    return (h or "").split(":")[0].strip().lower()


def find_section_end(lines, h2, h3):
    """Index to insert at: the end of the list under heading h3 (inside h2), or under h2 if h3 is None."""
    secs = sections(lines)
    hits = [i for i, (a, b) in enumerate(secs)
            if key(a) == key(h2) and (key(b) == key(h3) if h3 else True)]
    if not hits:
        return None
    items = [i for i in hits if ITEM_RE.match(lines[i]) and not lines[i].lstrip().startswith(">")]
    return (items[-1] if items else hits[0]) + 1  # after the last list item, else under the heading


def pacific_today():
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).date().isoformat()


A = args()
base, fresh, target = read(A.get("base")), read(A.get("fresh")), read(A.get("target"))
today = A.get("today") or pacific_today()
res = {"ticked": 0, "unticked": 0, "pinned": 0, "added": 0, "unmatched": [], "base_missing": base is None,
       "fresh_missing": fresh is None, "target": A.get("target")}

if target is None:
    res["note"] = "target not found; nothing to merge"
    set_result(res)
    raise SystemExit(0)
if fresh is None:
    res["note"] = "no OneDrive copy fetched; target unchanged"
    set_result(res)
    raise SystemExit(0)

base = base or []
b_ids, f_ids, t_ids = ids(base), ids(fresh), ids(target)

# 1. checkbox and P label changes Willie made on lines with an id
for i_d, ti in t_ids.items():
    if i_d not in f_ids:
        continue
    fl = fresh[f_ids[i_d]]
    bl = base[b_ids[i_d]] if i_d in b_ids else None
    tl = target[ti]
    fb, bb = box(fl), (box(bl) if bl is not None else False)
    if fb is not None and fb != bb and box(tl) is not None and box(tl) != fb:
        tl = set_box(tl, fb)
        res["ticked" if fb else "unticked"] += 1
    fp, bp = label(fl), (label(bl) if bl is not None else None)
    if bl is not None and fp and fp != bp and (label(tl) != fp or PINNED not in tl):
        tl = set_label(tl, fp)
        res["pinned"] += 1
    target[ti] = tl

# 2. list lines Willie added himself in fresh
def norm(l):
    return re.sub(r"\s+", " ", BOX_RE.sub(lambda m: m.group(1), l.strip(), count=1))  # drop the checkbox


def core(l):  # the line's own text: no checkbox, P label, comments or spacing
    l = P_RE.sub("", norm(l))
    l = re.sub(r"<!--.*?-->", "", l)
    return re.sub(r"[\s·]+", " ", l).strip()


base_set = set(norm(l) for l in base)
base_nolabel = set(P_RE.sub("", b) for b in base_set)
base_raw = set(l.strip() for l in base)
target_set = set(core(l) for l in target)
is_reading_list = any(key(h) in ("to read", "read") for h, _ in sections(fresh))
f_secs = sections(fresh)
seq = {}
for l in target + fresh:
    m = ID_RE.search(l)
    if m and m.group(2) == today:
        seq[m.group(1)] = max(seq.get(m.group(1), 0), int(m.group(3)))

for i, l in enumerate(fresh):
    s = l.strip()
    if not s or core(l) in target_set or ID_RE.search(l) or not ITEM_RE.match(l):
        continue
    if norm(l) in base_set or P_RE.sub("", norm(l)) in base_nolabel:
        if s not in base_raw:
            res["unmatched"].append(s[:200])  # Willie changed a line that has no id yet: handle by hand
        continue
    if l.lstrip().startswith(">"):
        continue  # customer cards are rebuilt by the skill
    h2, h3 = f_secs[i]
    if key(h2) in ("active customers", "executive briefings (ebc)", "latest week", "how this works"):
        continue  # only loops and links are merged
    kind = "link" if (is_reading_list or key(h2) == "learning") else "loop"
    line = l.rstrip()
    if box(line) is None:
        m = ITEM_RE.match(line)
        line = m.group(1) + "[ ] " + m.group(2)
    if kind == "loop" and not label(line):
        p = re.match(r"p([123])", key(h3)) if h3 else None
        lab = p.group(1) if p else "2"
        m = BOX_RE.match(line)
        line = line[:m.end()] + " **P%s** ·" % lab + line[m.end():]
    seq[kind] = seq.get(kind, 0) + 1
    line += " <!-- %s:%s-%02d -->" % (kind, today, seq[kind])
    at = find_section_end(target, h2, h3) if h2 and (h3 or kind == "link") else None
    if at is None:
        if kind == "loop":
            at = find_section_end(target, "Open loops", "P2")
        else:
            at = find_section_end(target, "To read", None) or find_section_end(target, "Learning", None)
    if at is None:
        target.append(line)
    else:
        target.insert(at, line)
    target_set.add(core(l))
    res["added"] += 1

with open(A["target"], "w", encoding="utf-8") as fh:
    fh.write("\n".join(target) + "\n")
set_result(res)
