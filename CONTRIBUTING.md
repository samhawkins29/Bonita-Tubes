# Working on Bonita Bullets together

Bonita Bullets is a two-person team project. Ben and Sam both design, change, merge and
decide. Whoever has the better idea on a part runs with it. The only rule is that everything
ends up on `main` **so we keep one shared master copy** that we both print, buy and wire from.
The repository sits on Sam's GitHub account only because it had to live somewhere.

New here? Do the checklist in [START-HERE.md](START-HERE.md) first.

## The short version

1. Pull the newest `main` before you start.
2. Make a branch: `ben/<topic>` or `sam/<topic>`.
3. Change things, commit with a message that says what and why.
4. Open a pull request into `main` and merge it when you're happy. Heads-up the other person
   if it touches what they're working on.

Our Claudes (Sam's project threads and Ben's own Claude) follow the same rules. Sam's Claude
threads sometimes push small app and doc fixes straight to `main`, so always pull first.

## What lives where

| Folder / branch | What it is |
|---|---|
| `app/` | Android app (Java). Publishes itself when `VERSION` goes up on `main`. |
| `web/` | iPhone web app, published to GitHub Pages from `main`. |
| `docs/` | App docs: bait flow table, rack self-configuration. |
| `docs/printing/` on branch `printing-docs` | Print order, fit table, print-mistakes log. |
| `START-HERE.md` | Onboarding checklist and every link. |

Not on GitHub yet: CAD source, Bambu Studio print files and firmware source. Sam sends the
latest zips directly.

## The two logs that stop expensive mistakes

ASA prints are expensive, so two files are mandatory:

- **FIT-TABLE.md**: every mating joint (slides, snaps, twist locks, pins, bolts) with its
  real ASA clearance on a 0.6 mm nozzle and pass/fail. If you change a part that mates with
  another, update its row before any print file is released. No print goes out with a
  failing or unchecked fit.
- **PRINT-MISTAKES-LOG.md**: every print failure or bad fit gets the next M-number (M-014,
  M-015, ...): what happened, why, the fix, and the rule so it never repeats. Add only; never
  delete or renumber.

## Avoiding clashes

- One topic per branch, and keep branches short-lived (merge within a day or two).
- If two pull requests touch the same file, merge one, then update the other from `main`
  (GitHub's **Update branch** button) before merging.
- A conflict just means we both changed the same lines. Talk it through, keep the better
  version, merge.
- Print releases get a new letter (r8, r9, ...) and a "What changed" paragraph at the top of
  PRINT-ORDER.md, so nobody prints from an old set.

## Good to know

- **Real measurements beat estimates.** Anything measured on the boat (well size, lid
  clearance, fill rate, water temperature, how a pump runs) is gold.
- **Some names stay "TunaTubes" on purpose**: `TunaTubes.apk`, the rack Wi-Fi name
  `TunaTubes-XXXX` and the app's package name. Changing them breaks updates and stops phones
  finding the rack.
- **No secrets in the repo.** It is public. Wi-Fi passwords and the app signing key are
  swapped directly, never committed.
- **Salt water rules**: only ASA, PVC, StarBoard and 316 stainless in the water; no brass,
  zinc or copper.
