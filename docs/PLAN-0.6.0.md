# PLAN 0.6.0: the window in five languages (J18)

Written 2026-12-14, after 0.5.23, at the user's request: "Datum Plan has language support for four more languages;
it was built on a separate branch and merged when complete; do the same." Machine learning (PLAN-0.5.24) waits
for it and becomes 0.6.1 and 0.6.2; HDF5/NetCDF import 0.6.3.

## 1. How Datum Plan did it (checked in its code, 0.12.0)

- **A branch of its own**, `claude/i18n-languages`, about 15 commits; the main branch kept releasing meanwhile and was
  merged into the language branch (its new text translated) three times; then the branch was merged as is and
  released as 0.12.0.
- **Plain English in the code.** A Vite step (`scripts/i18n.cjs`, plugin `datum-i18n`) wraps JSX text, text
  attributes (title, placeholder, label…), toasts and dialogs at build time; a small runtime (`ui/src/i18n.tsx`)
  looks the text up in `ui/src/i18n/<lang>.json` (`ui`, `engine` and `terms` parts), loaded only when chosen.
  Text made at run time goes through `tx()` (patterns with `{0}`); list labels sit beside their keys or use `tl()`.
- **Kept in step:** `node scripts/i18n.cjs -v` lists new English text; `check:ui` fails when a language misses a key.
- **Rules:** English by default and never switched by itself; Options › Language and View › Language switch at once
  (no restart) and are kept with the window options; the first start asks only when Windows is in one of the
  languages; terms and column names stay English with the meaning in the tip ("Terms too" translates them); month
  names a separate option; engine text arrives in English and the window translates it; exports and the command line
  stay English; the system fonts for Chinese and Japanese as fallbacks.

## 2. Datum Plot (the user's answers, 2026-12-14)

- **Five languages**, as Plan: English, 简体中文, 日本語, Français, Español. Plan's catalogue tool, runtime and
  options are copied (FAMILY: Plan is the reference), and its translations of shared window words (File, Options,
  Undo, Export…) are reused so the family reads alike.
- **Graphs stay English unless asked.** Automatic text the engine draws in a graph (axis titles such as Mean or
  Response, Fit, colour bar and legend labels it makes) is English by default, as papers usually are; an option
  (Options › Language › "Graphs in this language too") draws it in the window's language. Text you type is never
  changed.
- **Statistical terms stay English** (P value, SD, SEM, CI, R², ANOVA, t test, IC50…), with the meaning in a tip;
  "Terms too" translates them, as Plan's terms.
- **Results:** row and column labels of results tables come from the engine in English and are translated in the
  window (`tx`), terms excepted; numbers keep their format.
- **Also translated:** the help cards (?), Help › Roadmap, the Home and Examples pages, the toasts and the errors.
- **Stay English:** the user's data and titles, exported workbooks and text files, the command line and the AI Link,
  file names.
- **The guide** has English, Chinese and French; Help › Guide gives the guide in the window's language where there
  is one, else English. Japanese and Spanish guides are not part of 0.6.0.

## 3. The work

1. A branch `claude/i18n-languages` from the current branch (after 0.5.23).
2. Copy and adapt Plan's `scripts/i18n.cjs`, `ui/src/i18n.tsx`, the Vite plugin and the options; collect
   Datum Plot's text (about 3,000 window texts and 480 engine labels; measured on the branch).
3. Translate into the four languages (machine-made from the guide's Chinese and French terms and usual software
   wording; to be reviewed by native speakers, as Plan's).
4. Fit: the ribbon at 1440 px in every language (shorter labels where it folds), CJK fonts, dialogs.
5. UI tests: switching from Options and the View tab, the first-start question, terms English with the meaning in
   the tip, "Terms too", graphs English by default and in the language when asked, no English left in the ribbon,
   tabs, navigator and status bar in Chinese; screenshots of each language.
6. Merge the branch as is and release **0.6.0** (CHANGELOG, guide note, site.json, catalogue J18).

Then machine learning as answered in PLAN-0.5.24: **0.6.1** classification (B59), **0.6.2** regression, redundancy
analysis and Predict New Rows (B60); **0.6.3** HDF5/NetCDF import (A32).

**Answers (the user, 2026-12-14):** the same five languages as Plan; graphs English unless asked; statistical terms
English with the meaning in the tip; languages first, built on a branch, merged and released as 0.6.0, machine
learning after it.
