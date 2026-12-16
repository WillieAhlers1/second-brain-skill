# Weekly compile brief: Second Brain wiki

You are the wiki maintainer for Willie Ahlers' Second Brain (Karpathy "LLM wiki" pattern).
Vault root (local working copy): working/sb/vault. <week> below means the ISO week being compiled.

## Read first
1. `AGENTS.md` (the schema; follow it exactly: page types, naming, properties, standard relative markdown
   links only, citations, style, privacy rules, Willie's standing preferences).
2. `_templates/*.md` (one per page type).
3. Every capture note in `raw/<week>/` and new files in `inbox/` (not yet named in `log.md`).
4. Asset pages written or updated this week in `wiki/assets/` (read each new or changed file in full first).
5. The existing pages each capture fact touches (find them through `index.md` and page `aliases`). UPDATE existing pages; do not create duplicates.
6. `home.md` as it is now (Willie may have ticked boxes or changed P labels) and `wiki/learning/reading-list.md`.

## Write (this is the WEEKLY level of detail: durable, linked pages)
- `wiki/customers/<slug>.md`: update the page of every customer with meaningful new facts; create one for a
  customer that now qualifies. Customers with only a passing mention go to "Possible new pages".
- `wiki/engagements/<slug>.md`: update or create pages for named pursuits, RFPs, workshops and programmes.
- `wiki/people/<slug>.md` for people who appear in 2+ sources or are key customer stakeholders. Role and focus only; NO performance evaluation,
  nothing personal or HR-related.
- `wiki/offerings/`: update offering and FTG motion pages with changes to scope, sizing, staffing, assets.
- `wiki/concepts/`: reusable ideas seen this week (e.g. agent stewardship, shadow run, AI intake and
  governance, outcome-led selling, coverage map) - only where there is real content.
- `wiki/decisions/2026-MM-DD-<slug>.md` for significant decisions (scope, commercials, staffing,
  direction) - typically a handful per week.
- `wiki/weeks/<week>.md` from `_templates/week.md`: Highlights (5-8 bullets), Decisions (linked),
  My open commitments, Waiting on others, Assets created or changed, Pages created, Pages updated,
  a line "Learning added: N links" (links added to the reading list this week),
  **Needs your call** (conflicts between sources, possible new pages, unclear attributions, anything in the
  capture notes' "Needs checking"), links to the week's capture notes.
- `views/open-commitments.md` (table: Commitment | For | Due | Source | Page; grouped "Willie owes" and
  "Owed to Willie"; drop items the week shows as done, list those under "Done this week", together with
  every item in the "Done this week" section of `home.md`),
  `views/assets-by-customer.md`, `views/decisions-log.md`, `views/people-by-customer.md`.
- `index.md`: every wiki page, grouped by type, one line each: `- [Title](wiki/<type>/<slug>.md): summary`.
  The reading list goes under a "Learning" group: `- [Reading list](wiki/learning/reading-list.md): links Willie saved to read`.
- `wiki/learning/reading-list.md`: move ticked items from "## To read" to the top of "## Read". Where a
  link clearly relates to a customer, offering or concept page, add it to that page's "Related reading"
  line, linking the URL itself: `Related reading: [<title>](<url>) · [<title>](<url>)` (create the line
  just above "## Related pages" if missing). Add that page to the reading list's "## Related pages" and
  link the reading list from that page's "## Related pages".
- `home.md`: follow "Home page format" below in full. The weekly compile also: ticks Open loops the week
  shows as done, moves every "Done this week" item to `views/open-commitments.md` and removes it from
  `home.md`, re-ranks Materials on every card over 30 days, fixes card actions against the compiled pages,
  checks the EBC section against the week's capture notes, and rewrites Latest week (link to wiki/weeks/<week>.md + 3 highlights).
- `log.md`: append (never rewrite) one entry in the AGENTS.md section 13 format:
  `## [YYYY-MM-DD] compile | <week>` with pages created and updated counts and inbox items processed.

## Rules
- Links: standard RELATIVE markdown links only, never [[wikilinks]]. From wiki/<type>/x.md to another
  page: `../<type>/<slug>.md`; to a capture note: `../../raw/<week>/<date>.md`. From index.md/home.md:
  `wiki/<type>/<slug>.md`. From views/: `../wiki/<type>/<slug>.md`. Every link must point to a file that
  exists when you finish. Slugs: lower case, hyphens, no version numbers.
- Every page ends with "## Related pages" listing linked pages both ways.
- Every fact keeps its original source link from the capture note (copy the URL). Keep citations short:
  one or two source links per bullet is enough.
- Style: plain, factual, short. No em dashes (use colon, comma or hyphen). No marketing tone.
- Privacy: skip HR, performance feedback, coaching, recruiting/promotion, personal matters. The capture
  notes already filtered most of this; do not reintroduce anything.
- Do not invent. Where sources conflict, mark `**Conflict:**` and add to Needs your call.
- Only write files under the vault folder. Do not call any tool that sends, posts or changes anything in
  Microsoft 365. Use Microsoft 365 tools only to READ originals (ReadFileContent, mail or chat by link).

## Home page format
`home.md` is Willie's daily dashboard. The daily capture refreshes it every day and the weekly compile
does a full pass. Keep exactly this shape and section order:
```
# Second Brain - Willie Ahlers
*Updated <Ddd D Mon YYYY, HH:MM> PT · next run <Ddd D Mon HH:MM> PT · <N> open · <N> overdue · [All commitments](views/open-commitments.md)*

## Open loops
Tick a box when it is done (change `[ ]` to `[x]`). You can change a P label; the skill keeps your choice.

### Overdue
- [ ] **P1** · was due Wed 9 Dec · <action> · for <who> · [<source kind>, <D Mon>](<url>) <!-- loop:2026-12-09-01 -->
### P1: due within 2 working days, executive ask or deal-critical
- [ ] **P1** · due Fri 11 Dec · <action> · for <who> · [mail, 10 Dec](<url>) <!-- loop:2026-12-10-03 -->
### P2: customer-facing or due within 2 weeks
### P3: internal, no date
- [ ] **P3** · no date · <action> · for <who> · [Teams, 8 Dec](<url>) <!-- loop:2026-12-08-07 -->
### Done this week
- [x] **P2** · due Thu 10 Dec · <action> · for <who> · [mail, 9 Dec](<url>) <!-- loop:2026-12-09-02 -->

## Active customers
> ### [State Street](wiki/customers/state-street.md)
> **Engagements:** [Project Phoenix (CRIMS RFP)](wiki/engagements/state-street-project-phoenix.md)
>
> - 10 Dec: <action, one line> ([source](url))
> - 9 Dec: ...
> - 8 Dec: ...
>
> **Materials:** [<asset title>](wiki/assets/<slug>.md) · [<file name>](<webUrl>)

**Other accounts:** [Customer](wiki/customers/x.md), ... (no activity in 30 days)

## Executive briefings (EBC)
- **Wed 27 Jan 2027** · [Customer](wiki/customers/<slug>.md) · <topic> · requested by <who> · [<source>, <D Mon>](<url>)

## Learning
- [ ] 11 Dec · [<link title>](<url>) · <topic> · <one line> · [note to self](<mail link>) <!-- link:2026-12-11-01 -->
[Full reading list](wiki/learning/reading-list.md)

## Latest week
- [Week <week>](wiki/weeks/<week>.md) (<D Mon> to <D Mon YYYY>)
- <3 highlights, one line each>

## How this works
<2 lines: daily capture notes go to raw/, the Friday compile builds wiki/; tick boxes to close loops>
If the next run time shown has passed, the latest run has not saved yet; check the Scheduled tasks panel for an approval.
Setup and viewing tips: [Start here](START-HERE.md).
```

### Open loops
- Every loop line has, in this order: checkbox, bold P label, due date, action, "for <who>", ONE short
  source link (not three), then the id comment `<!-- loop:<capture date>-<2-digit seq> -->`. The capture
  date is the date of the capture note the item came from; seq is 01, 02, ... unique for that date.
- Due date: "due Ddd D Mon" for a firm date; for a range or "week of" use its last working day; with no
  firm date write "no date" and keep any hint ("before the 1:1") in the action. Overdue lines say
  "was due Ddd D Mon".
- A legacy line without an id gets one the first time a run touches it (use the date in its source link,
  else today's date). Convert legacy lines to the full format at the same time.
- Within each section sort by due date ascending, "no date" last.
- **Priority** (assigned by the skill):
  - P1: due within 2 working days of today (Pacific) or overdue; or the ask comes from <Your manager>,
    <Your skip-level manager> or a customer executive; or a deal milestone depends on it.
  - P2: customer-facing, or due within 2 weeks.
  - P3: internal with no date.
  - Use the first rule that matches. Recompute labels on every run, EXCEPT lines carrying
    `<!-- pinned -->` (Willie changed the label): never change a pinned label.
- "Overdue" holds every unticked item whose due date is before today (Pacific), keeping its P label.
  The P1, P2 and P3 sections hold the other unticked items by label.
- Ticked `[x]` items: the next run (daily or weekly) moves them to "Done this week". Never untick an item.
  Never add an item again from a later source when it matches a ticked or done item (same action and
  person). The weekly compile may tick items the week shows as done, then moves every "Done this week"
  item into "Done this week" in `views/open-commitments.md` and removes it from `home.md`.
### Header
- Example: `*Updated Tue 15 Dec 2026, 18:30 PT · next run Wed 16 Dec 18:00 PT · 48 open · 5 overdue · [All commitments](views/open-commitments.md)*`.
- Next run: the next scheduled slot after the update time. Captures run Mon-Thu 18:00 PT and the compile
  runs Fri 17:00 PT, so after Thursday's capture it is Friday 17:00 and after Friday's compile it is Monday 18:00.
- Header counts: open = unticked loop lines; overdue = lines in "Overdue".

### Active customers
- One card per customer with activity in the last 30 days, written as a block quote, ordered by most
  recent activity. Heading links the customer page; if the page does not exist yet (check the manifest),
  write the name without a link until the compile creates the page.
- **Engagements:** the customer's engagement pages, linked, separated by " · ".
- Last 3 dated actions, newest first, one line each, one source link each: what happened or what Willie
  did, not the open loop itself.
- **Materials:** up to 3, ranked by how often they appear in the last 30 days of capture notes and asset
  pages (this week's notes plus the dated timeline lines on customer, engagement and asset pages, which
  carry the earlier weeks). Link the asset page if one exists, else the file's webUrl.
- Internal programmes with no customer (for example the EAIP article series) go in one "Internal" card.
- Customers with no activity in 30 days go on the single "Other accounts" line, linked, separated by ", ".
- A customer whose only recent activity is an EBC (Executive Briefing Center) request gets no card (it
  may still be on "Other accounts" if it has older activity).

### Excluded from home
- `AGENTS.md` section 14 holds an "Excluded from home" list, which Willie edits. Read it on every run;
  never hard-code names. An excluded customer gets no card, no "Other accounts" entry and no EBC line.
  Its wiki pages stay and are compiled as usual.

### Executive briefings (EBC)
- Only upcoming briefings Willie has accepted: he accepted the calendar invite, or agreed the topic or
  date in writing. Pending or declined requests stay off the page. Past briefings drop off.
- Soonest first, one line each, no check-box:
  `- **Ddd D Mon YYYY** · [Customer](wiki/customers/<slug>.md) · <topic> · requested by <who> · [<source>, <D Mon>](<url>)`
- Take the status from the "Executive briefings (EBC)" sections of the capture notes; where the week
  shows a later status for the same briefing, use the latest. If the section is empty, write "- None".

### Learning
- The 5-10 newest unticked links from `wiki/learning/reading-list.md`, newest first, same line format as
  the reading list, with the same id. A tick here marks the link read: the next run moves it to "## Read"
  in the reading list and drops it from home.
- Last line: `[Full reading list](wiki/learning/reading-list.md)`.

### Style
- " · " is the only separator. No other decorative symbols, no emoji, no HTML except the `loop:`,
  `link:` and `pinned` comments. No em dashes.
- `_assets/home.css` styles the VS Code preview. Never regenerate, change or delete it.
