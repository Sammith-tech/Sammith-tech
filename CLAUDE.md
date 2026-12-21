# Arkhe Training app

Personal gym + food tracker, published as a Claude artifact.

- Artifact slug: `894c046d-625d-4c65-9b4e-f416b37ab582` (title "Arkhe Training")
- Source: `app/index.html` (the whole page), `app/plan.json` (the plan that was seeded into the db)
- Self-check: `node app/check.cjs <screenshot-dir>` (mock db, asserts the progression rules, saves screenshots)
- Republish: `publish_files` with `app/index.html` as `index.html`. Capabilities: db (owner-only read/write), sample with images, ui claims all.
- Write code the ponytail way (`.claude/skills/ponytail/SKILL.md`): smallest change that fully works.

## Database (artifact db, edit with db_get / db_write)

| Path | What |
|---|---|
| `plan/current` | `days` keyed by JS weekday ("0" = Sunday): `{name, focus, warmup, ex:[{id, sets, rest (s), ramp?}], finisher?}` or `{rest:true, note}`. `ex` catalogue: `{name, inc (kg step), top? (set-1 reps that earn more weight, default 13), kind? ("bw" reps only, "added" = added kg, negative for assist), per? ("each"), cues[], yt? (pinned video URL)}` |
| `lifts/{exId}` | `{w, log:[{d:"YYYY-MM-DD", w (set-1 weight), r:[reps per set]}]}`, last 30 sessions |
| `sessions/{YYYY-MM-DD}` | `{day, name, start, end?, min?, sets:{exId:[{w,r,t}]}, beat:{exId:bool}, planned, nEx, watch?:{kcal, hr}}` |
| `meals/{id}` | `{d:"YYYY-MM-DD", t:"HH:MM", name, kcal, p, c, f, src:"photo"|"chat"|"manual", items?:[{food, grams, kcal}]}` |
| `foods/{slug}` | `{t, at}`: one remembered food as plain text, e.g. `Nandini slim milk, per 200 ml: <kcal> kcal, P <g> g, C <g> g, F <g> g`. The page feeds every `t` into its photo estimate; a plain "milk" means the ordinary one. Estimates add named products here; the user edits by deleting and re-adding (same name = same id). |
| `pain/{YYYY-MM-DD}` | `{n}`: shoulder pain 0 (none) to 10 (worst), one per day, set on the Care tab. When it stays 5+ for 3 days, swap pressing work for lighter options. |
| `goals/nutrition` | `{kcal, p, c, f}` (grams). |
| `routine/skin` | `{note?, am:[{id, name, how?, days?:[JS weekdays]}], pm:[…]}`: the Care tab's steps; `days` limits a step to those weekdays (tretinoin starts Mon/Wed/Fri). |
| `skin/{YYYY-MM-DD}` | `{done:[step ids]}` ticked that day |

Progression (in the page): set 1 reps ≥ `top` (13, or 20 on light raises) → +`inc` next time; set 1 < 8 → −`inc`; else same weight, aim set-1 reps + 1. Three sessions with no gain → "stuck" note.

## Jobs the user will ask for

- **Meal photo sent in chat**: read `foods` first and use those entries; when the user says how a product differs ("Nandini slim milk"), `db_write` it to `foods/<slug>`. A before photo and an after photo of the same container: eaten = before minus left; no after photo means everything shown was eaten. Estimate it, then `db_write` a `set` at `meals/<new id>` with `src:"chat"`, today's local date and time.
- **Change the plan**: `db_get plan/current`, edit, `db_write` `set` with its `ifVersion`. Keep exercise ids stable so history follows; new exercise = new id. Update `app/plan.json` to match and commit.
- **Set nutrition goals** after the user's details: `db_write` `goals/nutrition`.
- **Review progress**: read `lifts` and `sessions`, swap stuck exercises.
- **Change the skin routine** (e.g. tretinoin to every other night after 2 weeks): `db_get routine/skin`, edit, `db_write` with `ifVersion`.

Got: 20 y, 182 cm, ~73 kg, 1 year of on-off training, goal lean and muscular (not bulky). goals/nutrition set to 2000 kcal, P 145, C 220, F 60 (user chose 2000 with a 150 kcal buffer). Lift history seeded from the user's past log (gym has DBs in 2.5 kg steps, pec deck, shoulder press machine, leg press). Cardio: ride to the gym, Wed long ride home, Sun easy 30-45 min, 8,000+ steps daily. Gym (photos 2026-12-11): pin-loaded stacks go in 5 kg plates; two cable crossovers, lat pulldown/row, long pull, chest press, shoulder press, pec deck/rear delt, standing lateral-raise machine, leg ext/curl, abductor, plate-loaded leg press, lever calf machine, flat/incline/decline barbell benches, power rack, preacher bench, captain's chair, 45° back extension. No Smith machine, no assisted pull-up. Can't do a pull-up yet (Friday negatives). Flat feet with runner's knee: legs only on Saturday, knee-friendly ranges.
