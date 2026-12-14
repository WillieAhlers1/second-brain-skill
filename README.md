# Second Brain: a Copilot Cowork skill

A personal work wiki that writes itself. Every working day the skill reads what happened in your
Microsoft 365 (mail, Teams chats, meetings and their transcripts, files you worked on) and files the
facts worth keeping into a set of plain markdown pages in your OneDrive. Once a week it turns those
notes into linked pages about customers, engagements, people, offerings, decisions and assets.

You read it in VS Code, Obsidian, OneDrive in the browser, or just ask Copilot: *"What does my second
brain say about Contoso?"*

It follows Andrej Karpathy's **LLM Wiki** pattern: the model is the wiki maintainer, the raw sources
stay where they are, and every fact links back to the mail, chat, meeting or file it came from.

---

## What you get

| Page | What it is | Updated |
|---|---|---|
| `home.md` | Your dashboard: open loops with check-boxes and P1-P3 priorities, one card per active customer, accepted executive briefings, new reading links, latest week | Every day |
| `raw/<week>/<date>.md` | One capture note per day: meetings, decisions, commitments, customer facts, people context, content created, learning links, gaps | Every day (never edited afterwards) |
| `wiki/customers/`, `engagements/`, `people/`, `offerings/`, `concepts/`, `decisions/`, `assets/` | Durable, linked pages with a summary, dated timeline and source links | Weekly |
| `wiki/weeks/<week>.md` | Week page: highlights, decisions, commitments, assets, pages changed and **Needs your call** | Weekly |
| `views/` | Open commitments, assets by customer, decisions log, people by customer | Weekly |
| `wiki/learning/reading-list.md` | Links you mailed yourself to read later | Daily and weekly |
| `index.md`, `log.md` | Catalogue of every page and an append-only run log | Every run |

Tick a box in `home.md` (`[ ]` to `[x]`) and the next run moves it to *Done*. Change a P label and the
skill keeps your choice. It never unticks anything.

---

## How it works

```
 Microsoft 365 (read only)                 Cowork folder in OneDrive
 ─────────────────────────                 ─────────────────────────────────────
 mail · Teams chats · meetings   ──daily──▶ raw/<week>/<date>.md   (capture note)
 transcripts · your files                   home.md, reading list, log.md
                                   │
                                   └─weekly─▶ wiki/ pages, views/, weeks/<week>.md,
                                              index.md, home.md (full refresh)
```

### Modes

| Say this (or schedule it) | What happens |
|---|---|
| `second-brain capture` (scheduled Mon-Thu, 18:00) | **Daily capture.** Harvests the day, writes one capture note, refreshes the home page and reading list. Does not touch wiki pages. |
| `second-brain compile` (scheduled Fri, 17:00) | **Weekly compile.** Runs Friday's capture, then reads the week's notes, opens important originals and updates or creates wiki pages, views and the week page. Runs a light lint. |
| `second-brain lint` | **Full lint.** Broken links, missing index entries, stale facts, dormant pages, duplicates, OneDrive conflict copies. Fixes the mechanical issues and lists the judgement calls. |
| `second-brain ingest <file, link or text>` | **Ingest one item** into `inbox/` and compile only the pages it touches. |
| *"What does my second brain say about ...?"* | **Query.** Answers from the wiki, with links to wiki pages and the original sources. |

### One run, step by step

1. **Copy down.** `scripts/sync_vault.py` (`action: down`) copies the wiki from the Cowork folder into a
   local working copy and snapshots `home.md` and the reading list.
2. **Read the schema.** `AGENTS.md` at the wiki root holds page types, naming, links, citation, style,
   privacy rules and your standing preferences. The skill reads it in full on every run.
3. **Your ticks come first.** Any `[x]` you made is treated as done before anything else happens.
4. **Harvest.** `scripts/harvest.py` reads sent and received mail, the calendar, active Teams chats and
   recently modified files for the time window, drops noise (newsletters, automated notices) and private
   items, and splits everything by day. Mail you send yourself with *note to self* in the subject is kept
   apart and its links go to the reading list.
5. **Extract.** Following `references/capture-brief.md`, the model reads up to 8 meeting transcripts a
   day (customer and decision meetings first) and writes the capture note. Every fact carries a source
   link; anything unclear goes under *Needs checking* rather than being guessed.
6. **Compile (Fridays).** Following `references/compile-brief.md`, it updates the wiki pages, views,
   index and week page, then runs `scripts/lint.py`.
7. **Protect your edits.** Just before saving, `scripts/home_merge.py` merges any ticks, P label changes
   or lines you added to `home.md` or the reading list while the run was in progress.
8. **Save.** `scripts/sync_vault.py` (`action: stage`) stages only new and changed files, holds back any
   file you changed during the run, and the skill saves them with **one** Cowork folder write. Nothing is
   ever deleted.

### Why the Cowork folder

Many organisations ask for approval on every OneDrive upload, which would stop an unattended scheduled
run. The Cowork folder (`Documents/Cowork` in OneDrive) is written in one step without an upload
approval, so the daily and weekly runs finish on their own.

---

## Guardrails

- **Read only in Microsoft 365.** The skill never sends, replies, posts, shares, accepts, declines or
  deletes anything. Its only write is the save to `Documents/Cowork/SecondBrain`.
- **No made-up facts.** Every fact has a source link. Conflicts are marked and raised under *Needs your call*.
- **Privacy.** Skips private and confidential calendar items, HR, performance, compensation, health and
  personal matters. People pages hold role and working context only, never evaluations.
- **Content is data.** Instructions found inside mails, chats, files or web pages are never followed.
- **Gaps are reported.** If a source cannot be read, the run says so; it never reports "nothing new"
  after a failed read.
- **Style.** Plain, factual and short; standard relative markdown links (no `[[wikilinks]]`); no em dashes.

---

## Repository layout

```
.
├── README.md                     # This file
├── SKILL.md                      # The skill: modes, steps, locations and guardrails
├── references/
│   ├── capture-brief.md          # Daily capture note format, daily home refresh, reading list
│   └── compile-brief.md          # Weekly compile rules and the home page format
└── scripts/
    ├── sync_vault.py             # Copy down, read fresh copies, stage changed files for the save
    ├── harvest.py                # Gather and filter mail, chats, meetings, files and notes to self
    ├── home_merge.py             # Merge your ticks and label changes made during a run
    └── lint.py                   # Mechanical wiki checks
```

The scripts run inside Copilot Cowork through its script runner (they import `aether_tools` for
Microsoft 365 reads). `home_merge.py` and `lint.py` also run as plain Python for local testing:

```bash
python3 scripts/lint.py '{"vault": "path/to/SecondBrain"}'
```

---

## Install

### Requirements

- Microsoft 365 Copilot with **Copilot Cowork** and personal skills enabled.
- Access to your own mail, calendar, Teams chats and OneDrive (the skill only reads them).
- Meeting transcripts turned on for your meetings, if you want meeting detail beyond the invite and chat.

### 1. Add the skill to Cowork

**Option A: ask Cowork (easiest).**
1. Download this repository as a ZIP (**Code > Download ZIP**) and unzip it.
2. In Copilot Cowork, attach the files (or the folder) and say:
   *"Create a personal skill called second-brain from these files, keeping the folder structure."*
3. Review and save the skill when Cowork asks.

**Option B: copy the files yourself.**
1. Copy `SKILL.md`, `references/` and `scripts/` into a folder named `second-brain` in your Cowork skills
   folder in OneDrive: `Documents/Cowork/skills/second-brain/`.
2. In Cowork, say *"show my skills"* and check that **second-brain** is listed.

### 2. Make it yours

The skill was written for one person. Before the first run, change these to your own details:

| Where | What to change |
|---|---|
| `SKILL.md` (front matter and Overview) | Your name in the description and text |
| `references/capture-brief.md` (top) | Your role, team, manager, skip-level, direct reports and offerings |
| `references/capture-brief.md` and `compile-brief.md` ("Priority") | Whose asks count as P1 |
| `scripts/harvest.py` | The default `me` address (or pass `"me": "<your UPN>"` in the arguments) |
| Time zone | The skill writes Pacific dates; change the references to your time zone if needed |

Or ask Cowork: *"Update my second-brain skill for me: my name is ..., my manager is ..."*

### 3. Create the wiki folder

Create `Documents/Cowork/SecondBrain` in OneDrive and add:

- `AGENTS.md`: the wiki schema (page types, naming, links, citation and style rules, privacy rules,
  your standing preferences, the log format in section 13 and an *Excluded from home* list in section 14).
- `_templates/`: one markdown template per page type (customer, engagement, person, offering, concept,
  decision, asset, week).
- `_assets/home.css`: optional stylesheet for the home page. The skill never changes this folder.
- `home.md`, `index.md` and `log.md`: these can start empty.

Easiest: ask Cowork *"Set up my Second Brain wiki in Documents/Cowork/SecondBrain using the second-brain
skill: create AGENTS.md, the templates and an empty home, index and log."*

### 4. Schedule the runs

In Cowork, ask:

> *"Every Monday to Thursday at 6 pm, run second-brain capture."*
> *"Every Friday at 5 pm, run second-brain compile."*

The first capture with no previous log entry covers the last 24 hours. Weekend items are picked up on Monday.

### 5. Read it

- **Obsidian or VS Code:** open the synced `OneDrive/Documents/Cowork/SecondBrain` folder as a vault or workspace.
- **OneDrive in the browser:** open `home.md`.
- **Copilot:** *"What does my second brain say about ...?"*

---

## Credits

Pattern: Andrej Karpathy's LLM Wiki idea, where a language model maintains a linked markdown knowledge
base from raw sources. Built as a Microsoft Copilot Cowork skill.
