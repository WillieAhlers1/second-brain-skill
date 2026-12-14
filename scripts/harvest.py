"""Harvest Willie's Microsoft 365 activity for a time window, filter noise and private items, split by Pacific day.

args: since, until (UTC ISO, e.g. 2026-12-07T02:00:00Z), out (JSON path), me (UPN, default you@contoso.com)
Output JSON: {window, days: {YYYY-MM-DD: {sent, inbox, meetings, chats, files, notes_to_self}}, counts, errors}
notes_to_self: mail Willie sent himself with "note to self" in the subject, with the links in the body
({subject, at, link, text, links: [{url, text}]}). These skip the noise filters and are not listed under sent/inbox.
Reads only. Never sends, posts or changes anything.
"""
import json, os, re, html, datetime as dt
from urllib.parse import urlparse, parse_qs, quote
from aether_tools import tools, log, args, set_result, ToolError

A = args()
since, until, outp = A["since"], A["until"], A["out"]
ME = A.get("me", "you@contoso.com")
os.makedirs(os.path.dirname(outp), exist_ok=True)
errors = []

def strip(h):
    if not h:
        return ""
    h = re.sub(r"(?is)<(script|style).*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    h = html.unescape(h)
    h = re.sub(r"[ \t\r\f\v]+", " ", h)
    h = re.sub(r"\n\s*\n+", "\n", h)
    return h.strip()


NTS = re.compile(r"(?i)note\s*to\s*self")
URL_RE = re.compile(r"https?://[^\s<>\"'\])]+")
A_RE = re.compile(r"(?is)<a\b[^>]*?href\s*=\s*([\"'])(.*?)\1[^>]*>(.*?)</a>")


def unwrap(u):
    u = html.unescape((u or "").strip())
    try:
        pu = urlparse(u)
        if (pu.hostname or "").lower().endswith("safelinks.protection.outlook.com"):
            inner = parse_qs(pu.query).get("url")
            if inner:
                u = inner[0]
    except Exception:
        pass
    return u.rstrip(".,;:")


def extract_links(body_html, text):
    out, seen = [], {}
    for _, href, inner in A_RE.findall(body_html or ""):
        u = unwrap(href)
        if not re.match(r"(?i)https?://", u):
            continue  # drops mailto:, tel:, anchors
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", inner))).strip()
        if u in seen:
            if t and not re.match(r"(?i)https?://", t) and re.match(r"(?i)https?://", out[seen[u]]["text"]):
                out[seen[u]]["text"] = t
            continue
        seen[u] = len(out)
        out.append({"url": u, "text": t or u})
    for raw in URL_RE.findall(text or ""):
        u = unwrap(raw)
        if u not in seen:
            seen[u] = len(out)
            out.append({"url": u, "text": u})
    return out


def load(r):
    p = r.payload
    if isinstance(p, str):
        try: p = json.loads(p)
        except Exception: return {}
    if isinstance(p, dict) and p.get("file_path") and "value" not in p:
        try:
            return json.load(open(p["file_path"]))
        except Exception as e:
            errors.append("spill read: %s" % e); return {}
    return p if isinstance(p, dict) else {}

def sql_rows(r):
    m = re.search(r"(\.mcp-results/qbd/[0-9a-f]+/result\.jsonl)", r.text or "")
    if not m: return []
    lines = [json.loads(l) for l in open(m.group(1)) if l.strip()]
    hdr = lines[0]
    return [dict(zip(hdr, row)) for row in lines[1:]]

def graph_all(path, params, cap=400):
    items = []
    r = tools.graph.QueryGraph(path=path, query_params=params, description="Read items for the weekly capture")
    while True:
        p = load(r)
        items.extend(p.get("value") or [])
        nl = p.get("@odata.nextLink") or r.next_link
        if not nl or len(items) >= cap:
            break
        r = tools.graph.QueryGraph(path=nl, description="Next page")
    return items

def addr(x):
    return ((x or {}).get("emailAddress") or {})

# ---- Sent mail
sent = []
try:
    rows = graph_all("/me/mailFolders/sentitems/messages", {
        "$filter": f"sentDateTime ge {since} and sentDateTime lt {until}",
        "$select": "id,subject,sentDateTime,toRecipients,ccRecipients,conversationId,webLink,uniqueBody,importance",
        "$top": "50"})
    for m in rows:
        sent.append({
            "id": m.get("id"), "subject": m.get("subject"), "at": m.get("sentDateTime"),
            "raw_html": (m.get("uniqueBody") or {}).get("content") or "",
            "to": [addr(x).get("name") or addr(x).get("address") for x in (m.get("toRecipients") or [])][:12],
            "to_addr": [addr(x).get("address") for x in (m.get("toRecipients") or []) + (m.get("ccRecipients") or [])][:25],
            "conv": m.get("conversationId"), "link": m.get("webLink"),
            "text": strip((m.get("uniqueBody") or {}).get("content"))[:3000]})
except ToolError as e:
    errors.append("sent: " + str(e)[:300])
log("sent mail: %d", len(sent))

# ---- Received mail (all folders except sent/drafts handled by filter)
recv = []
try:
    rows = graph_all("/me/mailFolders/inbox/messages", {
        "$filter": f"receivedDateTime ge {since} and receivedDateTime lt {until}",
        "$select": "id,subject,receivedDateTime,from,toRecipients,ccRecipients,conversationId,webLink,bodyPreview,importance,flag,inferenceClassification,isRead",
        "$top": "50"}, cap=800)
    for m in rows:
        f = addr(m.get("from"))
        recv.append({
            "id": m.get("id"), "subject": m.get("subject"), "at": m.get("receivedDateTime"),
            "from": f.get("name"), "from_addr": (f.get("address") or "").lower(),
            "to_me": any((addr(x).get("address") or "").lower() == ME for x in (m.get("toRecipients") or [])),
            "n_to": len(m.get("toRecipients") or []), "n_cc": len(m.get("ccRecipients") or []),
            "conv": m.get("conversationId"), "link": m.get("webLink"),
            "preview": (m.get("bodyPreview") or "")[:400],
            "importance": m.get("importance"), "flag": ((m.get("flag") or {}).get("flagStatus")),
            "focused": m.get("inferenceClassification")})
except ToolError as e:
    errors.append("inbox: " + str(e)[:300])
log("inbox mail: %d", len(recv))

# ---- Notes to self (sent items, plus inbox copies from Willie himself), full body for the links
def _minute(s):
    try:
        return int(dt.datetime.fromisoformat((s or "").replace("Z", "")[:19]).timestamp() // 60)
    except Exception:
        return 0

notes, nts_keys = [], set()
def take_note(m, fallback_html):
    key = ((m.get("conv") or ""), (m.get("subject") or "").strip().lower())
    mi = _minute(m.get("at"))
    if any((key, mi + d) in nts_keys for d in (-1, 0, 1)):
        return
    nts_keys.add((key, mi))
    body_html = None
    try:
        rr = tools.graph.QueryGraph(path="/me/messages/" + quote(m["id"] or "", safe="=-_"),
                                    query_params={"$select": "body"}, description="Read a note to self for its links")
        body_html = ((load(rr).get("body") or {}).get("content"))
    except ToolError as e:
        errors.append("note to self body: " + str(e)[:200])
    body_html = body_html or fallback_html or ""
    text = strip(body_html) if "<" in body_html else body_html
    notes.append({"subject": m.get("subject"), "at": m.get("at"), "link": m.get("link"),
                  "text": text[:2000], "links": extract_links(body_html, text)})

for m in sent:
    if NTS.search(m.get("subject") or ""):
        m["nts"] = True
        take_note(m, m.get("raw_html"))
for m in recv:
    if (m.get("from_addr") or "") == ME.lower() and NTS.search(m.get("subject") or ""):
        m["nts"] = True
        take_note(m, m.get("preview"))
log("notes to self: %d", len(notes))

# ---- Calendar
meetings = []
try:
    r = tools.business_data.ExecuteSql(sql=(
        "SELECT TOP 200 id, subject, organizer, startDateTime, endDateTime, isAllDay, isCancelled, showAs, "
        "sensitivity, responseStatus, isOrganizer, joinUrl, attendeeNames, attendeeCount, webLink, meetingChatId, bodyPreview "
        f"FROM calendarView WHERE startDateTime BETWEEN '{since}' AND '{until}' ORDER BY startDateTime"))
    meetings = sql_rows(r)
except ToolError as e:
    errors.append("calendar: " + str(e)[:300])
log("calendar read done")

# ---- Chats
chats_out = []
try:
    r = tools.business_data.ExecuteSql(sql="SELECT TOP 80 id, topic, chatType, lastMessageDateTime, webUrl FROM chats ORDER BY lastMessageDateTime DESC")
    chats = sql_rows(r)
    chats = [c for c in chats if (c.get("lastMessageDateTime") or "") >= since]
    log("chats active in window: %d", len(chats))
    for c in chats:
        try:
            rr = tools.m365_teams.ListChatMessages(chat_id=c["id"], top=50)
            pp = load(rr)
            msgs = pp.get("value") or pp.get("messages") or (rr.items if isinstance(rr.items, list) else [])
            msgs = [m for m in msgs if (m.get("createdDateTime") or "") >= since]
        except Exception as e:
            errors.append("chat %s: %s" % (c.get("topic"), str(e)[:200]))
            continue
        keep = []
        for m in msgs:
            if m.get("messageType") != "message":
                continue
            u = ((m.get("from") or {}).get("user") or {})
            keep.append({"at": m.get("createdDateTime"), "from": u.get("displayName") or "bot/system",
                         "text": strip((m.get("body") or {}).get("content"))[:1200]})
        keep.sort(key=lambda x: x["at"] or "")
        chats_out.append({"id": c["id"], "topic": c.get("topic"), "type": c.get("chatType"),
                          "link": c.get("webUrl"), "messages": keep,
                          "i_posted": any("Ahlers" in (k["from"] or "") for k in keep)})
except ToolError as e:
    errors.append("chats: " + str(e)[:300])

# ---- Files: OneDrive recent + insights used
files = []
try:
    rows = graph_all("/me/drive/recent", {"$top": "200"}, cap=200)
    for f in rows:
        rf = f.get("remoteItem") or {}
        lm = f.get("lastModifiedDateTime") or rf.get("lastModifiedDateTime")
        if not lm or lm < since or lm >= until:
            continue
        by = (((f.get("lastModifiedBy") or rf.get("lastModifiedBy") or {}).get("user")) or {})
        files.append({"name": f.get("name"), "modified": lm, "by": by.get("displayName"),
                      "link": f.get("webUrl") or rf.get("webUrl"),
                      "drive_id": ((rf.get("parentReference") or f.get("parentReference") or {}).get("driveId")),
                      "item_id": rf.get("id") or f.get("id"),
                      "path": ((f.get("parentReference") or rf.get("parentReference") or {}).get("path")),
                      "created": f.get("createdDateTime") or rf.get("createdDateTime"),
                      "creator": ((((f.get("createdBy") or rf.get("createdBy") or {}).get("user")) or {}).get("displayName"))})
except ToolError as e:
    errors.append("recent: " + str(e)[:300])
log("recent files in window: %d", len(files))


# ---- Filter and split by Pacific day
SKIP_SUBJ = re.compile(r"(?i)^(accepted|declined|tentative|new time proposed|following|canceled|cancelled)[: ]|feedback|people discussion|mid.?year review|coaching|promotion|compensation|benefits")
NOISE_FROM = re.compile(r"(?i)noreply|no-reply|notification|mailer|newsletter|digest|donotreply|yammer|viva|sharepointonline|events@|microsoft365|teams\.mail|o365|msft_")


def pdate(s):
    t = dt.datetime.fromisoformat(s.replace("Z", "")[:19]) - dt.timedelta(hours=8)
    return t.date().isoformat()


days = {}
def bucket(d):
    return days.setdefault(d, {"date": d, "sent": [], "inbox": [], "meetings": [], "chats": [], "files": [], "notes_to_self": []})

for n in notes:
    bucket(pdate(n["at"]))["notes_to_self"].append(n)
for m in sent:
    if m.get("nts"):
        continue
    if SKIP_SUBJ.search(m["subject"] or ""):
        continue
    if "Microsoft Teams meeting" in (m["text"] or "")[:400] and len(m["text"] or "") < 700:
        continue
    if "protected with Microsoft Information Protection" in (m["text"] or ""):
        m["text"] = "[Protected message: record title, date and recipients only]"
    bucket(pdate(m["at"]))["sent"].append({k: m[k] for k in ("subject", "at", "to", "link", "text")})
for m in recv:
    if m.get("nts"):
        continue
    if SKIP_SUBJ.search(m["subject"] or "") or NOISE_FROM.search(m["from_addr"] or ""):
        continue
    bucket(pdate(m["at"]))["inbox"].append({k: m[k] for k in ("subject", "at", "from", "from_addr", "to_me", "n_to", "n_cc", "link", "preview", "importance", "flag", "focused")})
for m in (meetings if isinstance(meetings, list) else []):
    if m.get("isCancelled") or m.get("responseStatus") == "declined" or m.get("sensitivity") in ("private", "confidential"):
        continue
    if SKIP_SUBJ.search(m.get("subject") or "") or re.search(r"(?i)focus time|\bOOF\b|reminder:", m.get("subject") or ""):
        continue
    bucket(pdate(m["startDateTime"]))["meetings"].append({k: m.get(k) for k in ("subject", "organizer", "startDateTime", "endDateTime", "responseStatus", "isOrganizer", "joinUrl", "attendeeNames", "attendeeCount", "webLink", "meetingChatId", "bodyPreview")})
for c in chats_out:
    for msg in c["messages"]:
        lst = bucket(pdate(msg["at"]))["chats"]
        e = next((x for x in lst if x["id"] == c["id"]), None)
        if not e:
            e = {"id": c["id"], "topic": c["topic"], "type": c["type"], "link": c["link"], "messages": []}
            lst.append(e)
        e["messages"].append(msg)
for f in files:
    if re.search(r"(?i)\.(gif|jpe?g|png|bmp|svg)$", f["name"] or ""):
        continue
    bucket(pdate(f["modified"]))["files"].append(f)

data = {"window": [since, until], "days": days, "errors": errors,
        "counts": {d: {k: len(v[k]) for k in ("sent", "inbox", "meetings", "chats", "files", "notes_to_self")} for d, v in sorted(days.items())}}
with open(outp, "w") as fh:
    json.dump(data, fh)
for d, v in days.items():
    p = os.path.join(os.path.dirname(outp), "days", d + ".json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(v, open(p, "w"), indent=1)
set_result({"counts": data["counts"], "notes_to_self": len(notes), "errors": errors, "day_files": sorted(days)})
