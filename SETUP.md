# SETUP — SEN · Purple Cyberpunk AI Hacker Profile

Everything needed to get this profile live, in order. Steps 0–3 are required; step 4
onward is polish.

---

## Step 0 — the account

This profile is live on:

```
sengarcia32-ux          https://github.com/sengarcia32-ux
```

The original brief gave the handle as `sengarcia32-ux`, which returns HTTP 404 — no such
account exists. The real handle, confirmed from the authenticated GitHub CLI session on
this machine, is **`sengarcia32-ux`** (display name "Sen"). Every URL in `README.md` now
uses it.

If you ever move to a different handle, replace it everywhere in one go:

```powershell
Get-ChildItem -Recurse -File -Include *.md | ForEach-Object { (Get-Content $_.FullName -Raw).Replace('sengarcia32-ux','NEW-HANDLE') | Set-Content $_.FullName -NoNewline }
```

The workflow needs no edit — it derives the owner from the repository itself.

---

## Step 1 — create the profile repository and push  ✅ done

A GitHub **profile README** lives in a repository whose name is *identical* to your
username. For `sengarcia32-ux`, that is `sengarcia32-ux/sengarcia32-ux`.

1. On GitHub: **New repository**
   - Repository name: `sengarcia32-ux` — exactly your username
   - Visibility: **Public** — a private repo will not render on your profile
   - Do **not** tick "Add a README", ".gitignore" or "license"; this project has them
2. GitHub shows a green banner confirming it is a special profile repository.
3. Push this folder:

```powershell
git init
git add .
git commit -m "feat: purple cyberpunk AI hacker profile"
git branch -M main
git remote add origin https://github.com/sengarcia32-ux/sengarcia32-ux.git
git push -u origin main
```

Then open `https://github.com/sengarcia32-ux` — the README now renders on your profile.

> The default branch **must be `main`** for the workflow's `push` trigger to fire as
> written. If you use `master`, change the branch name in
> `.github/workflows/snake.yml`.

---

## Step 2 — GitHub Actions: the snake  ✅ done

`.github/workflows/snake.yml` renders your real contribution graph as an animated snake
and pushes the result to a branch called `output`. The README reads it from there.

### Enable it

1. Repo → **Settings → Actions → General**
2. **Actions permissions** → *Allow all actions and reusable workflows*
3. **Workflow permissions** → **Read and write permissions** → **Save**

Setting 3 is the one people miss. Without it the render succeeds and the push to
`output` fails with `403`.

### Run it once by hand

Repo → **Actions** → **Generate Contribution Snake** → **Run workflow**.

The first run takes roughly 30–60 seconds. When it goes green:

- a new branch `output` appears, containing four files
- the snake in README section 11 starts rendering

If the Actions tab offers **"I understand my workflows, go ahead and enable them"**,
click it first.

### Schedule

| Trigger | When |
| :--- | :--- |
| `schedule` | every 12 hours (`0 */12 * * *`, UTC) |
| `push` | every push to `main` |
| `workflow_dispatch` | manually, any time |

GitHub pauses scheduled workflows on repositories that see no activity for 60 days; one
commit re-enables them.

### No token needed

The workflow uses the automatic `secrets.GITHUB_TOKEN`. You do **not** need to create a
personal access token.

---

## Step 3 — verify the render

Open your profile and check:

- [ ] Banner, terminal, robot and hacker animations play (local files — these always work)
- [ ] Stats, languages and streak cards show real numbers
- [ ] Contribution chart renders in purple
- [ ] Snake animates (only after the workflow has run once)
- [ ] Nothing shows a broken-image icon

GitHub proxies every external image through its `camo` cache, so a card can take a few
minutes to refresh. A hard reload (`Ctrl + Shift + R`) helps.

---

## Step 4 — featured projects  ✅ done

README section 9 shows four live repo cards:

| Repo | Why it is featured |
| :--- | :--- |
| `deepseek-mcp-server` | the AI-engineering piece — MCP server for the DeepSeek API |
| `sengarcia32-ux.github.io` | full-stack — storefront plus a separate admin panel |
| `store-plus` | iOS app distribution for SideStore |
| `seoul-sakura-food-shop` | front-end build |

Every field on those cards — description, language, stars, forks — is read from the
GitHub API at render time, so they cannot drift out of date or overstate anything.

Two of the four have **no repository description set**, so their cards render with an
empty body. Adding a one-line description on GitHub (repo → About → ⚙) immediately
improves how the card looks; nothing in this project needs changing.

To feature a different repo, edit the `repo=` value and the matching `href`.

---

## Step 5 — "currently learning"

README section 8 lists your stack in four groups, all marked **◆ core**. The
**◇ currently learning** block exists but is commented out, so nothing unfinished shows
on the live profile.

Only you know what belongs there. To switch it on, open `README.md`, find the
`◇ CURRENTLY LEARNING` comment in section 8, delete the `<!--` and `-->` markers around
it, and edit the badges. Keep `logoColor=D946EF` so they read as *exploring* rather than
*core*. Logo slugs: <https://simpleicons.org>

---

## Step 6 — contact links

README section 12 shows **only GitHub**, because that is the only channel confirmed as
yours. No e-mail address or social handle was published on your behalf — that is your
call, not an automated one.

LinkedIn, X, Discord and e-mail badges are ready but commented out just below. Uncomment
the block, replace the placeholder URLs, and delete any row you skip.

---

## Regenerating the artwork

All four GIFs are produced from scratch by one script — no stock assets, no image
services, no AI image generation.

```powershell
python -m pip install Pillow
python tools/generate_assets.py
```

Output:

| File | Size | Frames | Contents |
| :--- | ---: | ---: | :--- |
| `assets/banner.gif` | 1000×300 | 30 | city, hooded hacker, AI robot, code rain, SEN wordmark |
| `assets/hacker.gif` | 560×300 | 30 | hooded figure at a triple-monitor rig inside the rain |
| `assets/ai-robot.gif` | 320×320 | 36 | robot head, glowing visor, rotating HUD ring |
| `assets/terminal.gif` | 760×300 | 67 | the boot sequence typing itself out |

`assets/divider.svg` and `assets/footer.svg` are hand-written animated SVGs.

To check the result without pushing anything, open `preview.html` — it shows every asset
on a GitHub-dark background. Some browsers block local files loading siblings, so serve
the folder instead:

```powershell
python -m http.server 8711
```

…then open <http://127.0.0.1:8711/preview.html>.

### Retheming

Edit the palette block near the top of `tools/generate_assets.py`:

```python
VIOLET  = (124, 58, 237)   # #7c3aed
PURPLE  = (168, 85, 247)   # #a855f7
MAGENTA = (217, 70, 239)   # #d946ef
```

Re-run the script. To match the README cards to a new palette, update the hex values in
the badge and card URLs: `A855F7`, `D946EF`, `C4B5FD`, `0D0117`.

The script falls back through several font families, so it runs on Windows, Linux and
macOS, and it prints which fonts it picked.

### How the look is built

Each frame is composed in two layers — a dark "base" and a black "emissive" layer that
holds only the things that glow. The emissive layer is blurred at three radii and
screened back over the base, which is what produces neon bloom rather than flat bright
pixels. Scanlines and a vignette are multiplied over the result. Code rain uses integer
speed multipliers so every column returns to its start position on the last frame, which
is what makes the loop seamless.

GIFs are quantised against a single shared palette sampled from eight frames across the
animation. Sampling only frame 0 starves the bright neon highlights and visibly chews up
glyph edges — that bug is worth knowing about if you edit the encoder.

---

## File map

```
.
├── README.md                     the profile itself
├── SETUP.md                      this file
├── LICENSE                       MIT
├── .gitignore
├── assets/
│   ├── banner.gif                section 1  — animated hero banner
│   ├── terminal.gif              section 4  — hacker terminal
│   ├── ai-robot.gif              section 5  — AI robot companion
│   ├── hacker.gif                section 7  — hooded hacker + code rain
│   ├── divider.svg               neon section divider (animated)
│   └── footer.svg                section 13 — animated footer
├── tools/
│   └── generate_assets.py        regenerates every GIF above
└── .github/
    └── workflows/
        └── snake.yml             contribution snake → `output` branch
```

---

## Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| Every card says *user not found* | The handle does not exist | Step 0 |
| Snake image is broken | Workflow has not run, or no `output` branch | Step 2 |
| Workflow fails with `403` | Workflow permissions are read-only | Step 2, setting 3 |
| README does not show on the profile | Repo name ≠ username, or repo is private | Step 1 |
| GIFs do not load | `assets/` was not committed | `git add assets/ -f` |
| Stats card is empty but the user exists | New account, no public activity yet | Nothing to fix |
| Animations look frozen in the GitHub mobile app | Known app behaviour | Works in mobile browsers |

### A note on external services

Live GitHub stats have to come from third-party renderers. Each of these was verified
reachable when this project was generated:

| Service | Used for |
| :--- | :--- |
| `readme-typing-svg.demolab.com` | typing animation |
| `github-readme-stats.vercel.app` | stats, languages, repo pins |
| `streak-stats.demolab.com` | contribution streak |
| `ghchart.rshah.org` | contribution chart |
| `github-profile-summary-cards.vercel.app` | productive time, commit languages |
| `img.shields.io` | all badges |
| `komarev.com` | profile view counter |

Two services common in other profile templates were **deliberately left out** because
they returned HTTP 402 and are effectively offline: `github-profile-trophy.vercel.app`
and `github-readme-activity-graph.vercel.app`. If you copy those in from elsewhere,
expect broken images.
