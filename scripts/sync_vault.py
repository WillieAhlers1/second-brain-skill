"""Sync the Second Brain wiki between the Cowork folder (Documents/Cowork/SecondBrain) and working/sb/vault.

No OneDrive uploads: the wiki lives in the Cowork folder, which Copilot reads as a local folder and
writes with ONE host-CopyArtifact call (surface "user"), so a run needs no upload approval.

args:
  action: "down" | "fresh" | "stage"
  source: the wiki in the Cowork folder (default /mnt/user-config/SecondBrain)
  vault:  local working copy (default working/sb/vault)
  base:   snapshot folder (default working/sb/base); "down" copies home.md and the reading list there
  fresh:  folder for current copies (default working/sb/fresh) [fresh]
  paths:  vault-relative paths to fetch into `fresh`, e.g. ["home.md"] [fresh]
  outbox: folder that holds only new and changed files (default working/sb/outbox) [stage]

down:  copies the whole wiki into `vault` and writes working/sb/manifest.json (path -> sha256).
fresh: reads the current OneDrive copies of `paths` (read only; falls back to the Cowork folder copy).
stage: puts every new or changed vault file into `outbox`, keeping folders. It holds back a file that
       changed in the Cowork folder during the run (except home.md and the reading list, which
       home_merge.py has merged) and never stages `_assets/`. The agent then publishes `outbox` with
       host-CopyArtifact(surface="user", source=<outbox>, destination="SecondBrain", recursive=true,
       overwrite=true).
Nothing is ever deleted in OneDrive.
"""
import hashlib, json, os, re, shutil
from aether_tools import tools, log, args, set_result, ToolError

A = args()
ACTION = A.get("action", "down")
SOURCE = A.get("source", "/mnt/user-config/SecondBrain")
VAULT = A.get("vault", "working/sb/vault")
MANIFEST = A.get("manifest", "working/sb/manifest.json")
BASE = A.get("base", "working/sb/base")
FRESH = A.get("fresh", "working/sb/fresh")
OUTBOX = A.get("outbox", "working/sb/outbox")
SNAPSHOT = ("home.md", "wiki/learning/reading-list.md")
ONEDRIVE_PATH = A.get("onedrive_path", "Documents/Cowork/SecondBrain")
NEVER_STAGE = ("_assets/",)


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def files_under(root):
    out = {}
    for dirpath, _, names in os.walk(root):
        for fn in names:
            full = os.path.join(dirpath, fn)
            out[os.path.relpath(full, root).replace(os.sep, "/")] = full
    return out


def _payload(r):
    p = r.payload
    if isinstance(p, str):
        try:
            p = json.loads(p)
        except Exception:
            p = {}
    if isinstance(p, dict) and p.get("file_path") and "value" not in p:
        try:
            p = json.load(open(p["file_path"]))
        except Exception:
            pass
    return p if isinstance(p, dict) else {}


def onedrive_read(rel):
    """Current OneDrive copy of one wiki file, or None. Reads only, never writes."""
    od = tools.sharepoint_onedrive
    r = od.GetDefaultDrive()
    did = _payload(r).get("id") or (re.search(r"Drive ID:\**\s*(\S+)", r.text or "") or [None, None])[1]
    parent, _, name = ("/" + ONEDRIVE_PATH + "/" + rel).rpartition("/")
    p = _payload(od.GetDriveChildren(drive_id=did, item_path=parent, top=200))
    iid = next((it.get("id") for it in (p.get("value") or p.get("items") or []) if it.get("name") == name), None)
    if not iid:
        return None
    r = od.ReadFileContent(drive_id=did, item_id=iid, mode="download")
    m = re.search(r"(cloud/[^\s`*]+)", r.text or "")
    cp = m.group(1) if m else None
    return cp if cp and os.path.exists(cp) else None


if not os.path.isdir(SOURCE):
    raise SystemExit(f"Wiki folder {SOURCE} not found: the Cowork folder is not available in this run.")

if ACTION == "down":
    if os.path.isdir(VAULT):
        shutil.rmtree(VAULT)
    src = files_under(SOURCE)
    man = {"source": SOURCE, "files": {}}
    for rel, full in sorted(src.items()):
        dst = os.path.join(VAULT, rel)
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        shutil.copyfile(full, dst)
        man["files"][rel] = sha(dst)
    os.makedirs(os.path.dirname(MANIFEST) or ".", exist_ok=True)
    json.dump(man, open(MANIFEST, "w"), indent=1)
    snap = []
    for rel in SNAPSHOT:
        dst = os.path.join(BASE, rel)
        if os.path.exists(dst):
            os.remove(dst)
        if rel in man["files"]:
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copyfile(os.path.join(VAULT, rel), dst)
            snap.append(rel)
    log("copied %d files", len(man["files"]))
    set_result({"copied": len(man["files"]), "snapshot": snap, "vault": VAULT})

elif ACTION == "fresh":
    fetched, missing, notes = [], [], []
    for rel in A.get("paths") or list(SNAPSHOT):
        rel = rel.strip("/")
        dst = os.path.join(FRESH, rel)
        if os.path.exists(dst):
            os.remove(dst)
        cp = None
        try:
            cp = onedrive_read(rel)
        except ToolError as e:
            notes.append(f"{rel}: OneDrive read failed ({str(e)[:120]}); used the Cowork folder copy")
        if not cp and os.path.exists(os.path.join(SOURCE, rel)):
            cp = os.path.join(SOURCE, rel)
        if not cp:
            missing.append(rel)
            continue
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        shutil.copyfile(cp, dst)
        fetched.append(rel)
    set_result({"fetched": fetched, "missing": missing, "notes": notes, "fresh_dir": FRESH})

elif ACTION == "stage":
    man = json.load(open(MANIFEST))["files"]
    if os.path.isdir(OUTBOX):
        shutil.rmtree(OUTBOX)
    created, updated, held, skipped = [], [], [], 0
    for rel, full in sorted(files_under(VAULT).items()):
        if rel.startswith(NEVER_STAGE):
            continue
        h = sha(full)
        old = man.get(rel)
        if old == h:
            skipped += 1
            continue
        live = os.path.join(SOURCE, rel)
        if rel not in SNAPSHOT and os.path.exists(live) and sha(live) != old:
            held.append(rel)  # Willie (or a sync) changed it during the run: do not overwrite
            continue
        dst = os.path.join(OUTBOX, rel)
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        shutil.copyfile(full, dst)
        (created if old is None else updated).append(rel)
    n = len(created) + len(updated)
    log("staged %d (new %d, changed %d), unchanged %d, held back %d", n, len(created), len(updated), skipped, len(held))
    set_result({"staged": n, "created": created, "updated": updated, "unchanged": skipped,
                "held_back": held, "outbox": OUTBOX if n else None,
                "next": ("Publish with host-CopyArtifact(surface='user', source='%s', destination='SecondBrain', "
                         "recursive=true, overwrite=true) and confirm ok:true and copied=%d." % (OUTBOX, n)) if n else
                        "Nothing to publish."})
else:
    raise SystemExit("action must be down, fresh or stage")
