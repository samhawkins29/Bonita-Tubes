# Bonita Bullets: start here, finish here

Ben, this is your page. You are a full partner on Bonita Bullets: you can change anything in
this repository, open and merge your own changes, and run your own Claude on it. The one
habit we both keep is that every change lands back on `main`, **so we keep one shared master
copy** that we both build, print and buy from.

Do the **Start here** list once. Do the **Finish here** list every time you finish a piece of
work. Tick boxes as you go (on GitHub you can edit this file, or just keep track on the phone
page).

---

## All the links in one place

| What | Link |
|---|---|
| This checklist as a phone page (tick boxes) | https://claude.ai/artifact/AsgrxFMhMUZGGBMBrGZKqm (opens once Sam shares it) |
| This repository (the shared master copy) | https://github.com/samhawkins29/Bonita-Tubes |
| Accept your invite (after Sam adds you) | https://github.com/samhawkins29/Bonita-Tubes/invitations |
| Printing docs: print order, fit table, print-mistakes log | https://github.com/samhawkins29/Bonita-Tubes/tree/printing-docs/docs/printing |
| Print-mistakes log | https://github.com/samhawkins29/Bonita-Tubes/blob/printing-docs/docs/printing/PRINT-MISTAKES-LOG.md |
| Fit table (every mating joint, with ASA clearances) | https://github.com/samhawkins29/Bonita-Tubes/blob/printing-docs/docs/printing/FIT-TABLE.md |
| Print order (current release r7) | https://github.com/samhawkins29/Bonita-Tubes/blob/printing-docs/docs/printing/PRINT-ORDER.md |
| Your Ace hardware list + fit-check page | https://claude.ai/artifact/T9NJShso9wx5NErmfrsb7s (opens once Sam shares it) |
| Android app (direct download) | https://github.com/samhawkins29/Bonita-Tubes/releases/latest/download/TunaTubes.apk |
| Android app (release page) | https://github.com/samhawkins29/Bonita-Tubes/releases/latest |
| iPhone web app | https://samhawkins29.github.io/Bonita-Tubes/ |
| How the app picks flow per bait | [docs/bait-flow-table.md](docs/bait-flow-table.md) |
| How the rack tells the app its setup | [docs/rack-self-configuration.md](docs/rack-self-configuration.md) |
| Hardware store checklist (Pro v1, checked 19 Dec) | [docs/hardware/ACE-SHOPPING-LIST.md](docs/hardware/ACE-SHOPPING-LIST.md) |
| One-stop online carts for all Pro v1 hardware (19 Dec) | [docs/hardware/ONE-STOP-CARTS.md](docs/hardware/ONE-STOP-CARTS.md) |
| Teamwork rules (branches, pull requests, logs) | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Open pull requests (work in progress) | https://github.com/samhawkins29/Bonita-Tubes/pulls |
| Claude Code on the web (your Claude, on this repo) | https://claude.ai/code |

The printing docs live on the `printing-docs` branch for now. If they move to `main`, the same
files will be at `docs/printing/` on `main` and the links above still work.

The latest Bambu Studio print files (release **r7**, `tuna-tube-pro-v1-bambu-projects-r7.zip`)
are not on GitHub yet, because this repository is public. Sam sends the zip directly.

---

## Start here (once)

### 1. Get a GitHub account
- **Do:** if you don't have one, go to https://github.com/signup and sign up with your personal
  email. The free plan is all you need. Turn on two-factor login when it offers.
- **Then:** text Sam your GitHub **username** (the short name, not the email).
- **Done when:** Sam has your username.

### 2. Accept the invite
- **Do:** Sam adds you as a collaborator. GitHub emails you "invited you to collaborate on
  samhawkins29/Bonita-Tubes". Click **View invitation**, then **Accept invitation**. No email?
  Open https://github.com/samhawkins29/Bonita-Tubes/invitations while signed in.
- **Done when:** on any file in the repo, the pencil (edit) icon lets you edit straight away
  without making a fork. The invite expires after 7 days; if it does, Sam re-sends it.

### 3. Look around the repo
- **Do:** open https://github.com/samhawkins29/Bonita-Tubes and read `README.md` (the app),
  then this page, then [CONTRIBUTING.md](CONTRIBUTING.md). Switch the branch picker (top left,
  says `main`) to `printing-docs` and open `docs/printing/` to see the print order, fit table
  and print-mistakes log.
- **Done when:** you know where the print order, fit table and mistakes log are.

### 4. Put the app on your phone
- **Android:** on the phone open
  https://github.com/samhawkins29/Bonita-Tubes/releases/latest/download/TunaTubes.apk, open
  the download, allow "install unknown apps" for your browser, tap **Install**, and pick
  **Install anyway** if Play Protect asks. After that it updates itself.
- **iPhone:** open https://samhawkins29.github.io/Bonita-Tubes/ in **Safari**, tap **Share**,
  then **Add to Home Screen**. (If it shows a 404, Sam still has one GitHub setting to flip.)
- **Try it:** tap **Test mode** to see simulated GPM on every tube without the rack.
- **Done when:** Test mode shows four tubes with flow numbers.

### 5. Open your hardware list and fit-check page
- **Do:** open https://claude.ai/artifact/T9NJShso9wx5NErmfrsb7s on your phone. It has the
  316 stainless hardware to grab at Ace, and lettered fit questions (A to I) on the 3D test
  coupon. Your answers save on your phone.
- **Done when:** the page opens. If it says you have no access, Sam hasn't shared it yet.

### 6. Get the latest print files
- **Do:** get `tuna-tube-pro-v1-bambu-projects-r7.zip` from Sam. Read
  [PRINT-ORDER](https://github.com/samhawkins29/Bonita-Tubes/blob/printing-docs/docs/printing/PRINT-ORDER.md)
  and the
  [print-mistakes log](https://github.com/samhawkins29/Bonita-Tubes/blob/printing-docs/docs/printing/PRINT-MISTAKES-LOG.md)
  before printing anything. Plate 00 (the fit coupon) always prints first.
- **Done when:** you know which release is current (r7 as of 19 Dec 2026).

### 7. Set up your own Claude on this repo
You have your own Claude account, so you run your own Claude and it works straight on the
shared repo. Two ways; the first lets Claude make changes for you.

**A. Claude Code on the web (recommended: Claude can edit and open pull requests)**
1. Go to https://claude.ai/code and sign in with your Claude account.
2. When it asks, **connect GitHub** and sign in as your GitHub account. Allow the Claude
   GitHub app.
3. Pick the repository `samhawkins29/Bonita-Tubes`. If it isn't in the list, tell Sam: he
   checks that the Claude GitHub app on his account includes Bonita-Tubes.
4. Paste the starter prompt below as your first message (or save it as the environment's
   instructions, if offered).
5. Ask for something small first, such as "Read START-HERE.md and tell me what's open."

**B. A claude.ai Project (read and discuss; you copy changes in yourself)**
1. On https://claude.ai click **Projects**, then **New project**, and name it "Bonita Bullets".
2. In **Project knowledge** click **+**, choose **GitHub**, and pick
   `samhawkins29/Bonita-Tubes` (both branches you care about: `main`, and `printing-docs`
   for print files). Re-sync it whenever we've changed things.
3. Paste the starter prompt into the project **Instructions**.

#### Starter prompt
```
You are helping me (Ben) with Bonita Bullets, a 4-tube flow-controlled tuna tube rack for the
live well of my Cobia 320 CC. My brother Sam and I are equal partners on it. The GitHub repo
samhawkins29/Bonita-Tubes is our one shared master copy. Read START-HERE.md and
CONTRIBUTING.md first, and docs/printing/ on the printing-docs branch for print files,
the fit table and the print-mistakes log.

Current decisions (Pro v1): 3/4 in 316 stainless tube legs, 316 links, 3 in foot pads; 4 in
SDR 35 PVC lower tubes with printed ends; 1/2 in StarBoard top plate; one Attwood T800 per
tube at full flow (~8.3 GPM, ~12 A total); boat 12 V main power, battery cells as backup
later; parts printed in Bambu ASA on a Bambu Lab H2D with a 0.6 mm nozzle. Only ASA, PVC,
StarBoard and 316 stainless in the water: no brass, zinc or copper.

How we work:
1. Before any change, pull the latest main. Work on a branch named ben/<short-topic>.
2. Tell me which files a change touches and its knock-on effects (fit, load, wiring, cost).
3. Any change to a part that mates with another part (slides, snaps, twist locks, pins,
   bolts) must be checked against FIT-TABLE.md with real ASA clearances, and the table
   updated, before any print file is released. ASA prints are expensive.
4. If a print goes wrong, add the next M-number entry to PRINT-MISTAKES-LOG.md: what
   happened, why, the fix, and the rule that stops it repeating. Never delete entries.
5. Finish by committing to my branch and opening a pull request into main with a plain
   summary, so it lands in our shared master copy.
6. Never put Wi-Fi passwords or signing keys in the repo; it is public.
Be honest about what is estimated versus measured. Keep answers plain and practical.
```
- **Done when:** your Claude can read this file from the repo.

### 8. Say hi with a first change
- **Do:** make a tiny change the proper way, so you've done it once: add your name and the
  date to the "Who's on the team" list at the bottom of this file, on a branch, and open a
  pull request (steps in **Finish here**, or ask your Claude to do it). Merge it yourself.
- **Done when:** your name shows on `main`.

---

## Finish here (every time you finish a piece of work)

1. **Pull first, always.** Before starting, get the newest `main` (Claude does this when you
   start a session; on your computer `git pull`). This is what stops us overwriting each
   other.
2. **Work on your own branch:** `ben/<topic>` (Sam uses `sam/<topic>`). Never edit `main`
   directly. One topic per branch keeps it easy to review.
3. **If you changed a part that fits into another part,** update its row in
   [FIT-TABLE.md](https://github.com/samhawkins29/Bonita-Tubes/blob/printing-docs/docs/printing/FIT-TABLE.md)
   with the clearance and a pass/fail. No print file goes out with a failing or unchecked fit.
4. **If a print failed or something didn't fit,** add the next numbered entry (M-014, M-015,
   ...) to
   [PRINT-MISTAKES-LOG.md](https://github.com/samhawkins29/Bonita-Tubes/blob/printing-docs/docs/printing/PRINT-MISTAKES-LOG.md):
   what happened, why, the fix, and the rule so it never repeats. Add only; never delete.
5. **Commit with a plain message** that says what and why, for example "Plate shrunk to
   27 x 17 in: measured the opening".
6. **Open a pull request into `main`** (into `printing-docs` for print docs, until they move
   to `main`). Say what changed, why, and what it affects: cost, fit, wiring, print time.
7. **Merge it.** You can merge your own pull requests. If it touches something the other one
   is in the middle of, give them a heads-up first. If GitHub says there's a conflict, that
   means we both changed the same lines: talk it through, keep the better version, merge.
8. **Tell each other in one text:** "merged: plate is now 27 x 17". Real measurements from
   the boat (well size, lid clearance, fill rate, how a pump runs) are gold: post them even
   without a file change.
9. **New app or print release?** The app publishes itself when the number in `VERSION` goes
   up on `main`. Print files get a new release letter (r8, r9, ...) and a "What changed"
   paragraph at the top of PRINT-ORDER.md.

---

## Sam's part (once)

- [ ] Add Ben: https://github.com/samhawkins29/Bonita-Tubes/settings/access, then
  **Add people**, type Ben's username, pick him, choose **Write** if asked, **Add**.
- [ ] Share Ben's Ace list + fit-check page (https://claude.ai/artifact/T9NJShso9wx5NErmfrsb7s):
  open it, **Share**, and turn on link sharing so Ben can open it from his own account.
- [ ] Turn on the iPhone web app: https://github.com/samhawkins29/Bonita-Tubes/settings/pages,
  **Source: GitHub Actions**.
- [ ] Send Ben `tuna-tube-pro-v1-bambu-projects-r7.zip`.
- [ ] Send Ben the rack Wi-Fi password directly (never in the repo).

---

## Who's on the team

- Sam (samhawkins29), 19 Dec 2026
