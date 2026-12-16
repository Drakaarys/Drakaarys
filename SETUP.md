# Observatory profile: setup

1. Create a public repo named exactly like your GitHub username (e.g. `your-github-username/your-github-username`).
2. Copy everything in this folder into it.
3. Edit **`profile.toml`**. It's the only file you need to touch. Replace every `⟨placeholder⟩`.
4. Rebuild locally (optional, because the Action does it for you on push):
   ```bash
   pip install fonttools brotli
   python3 scripts/build.py
   ```
5. Push. The `observatory` workflow rebuilds the plates whenever `profile.toml` changes, and
   redraws **Plate V** from your real contribution calendar every night.
   - Repo → Settings → Actions → General → Workflow permissions → **Read and write**.
   - Optional: add a PAT with `read:user` as secret `SKY_TOKEN` to count private contributions.

## What's what
| file | what it is |
|---|---|
| `assets/hero.svg` | Plate I: your name spelled out in stars, with a "NOW" crosshair, and a shooting star |
| `assets/chart.svg` | Plate II: a rotating planisphere of skills, where level 1–5 sets star brightness |
| `assets/obj-NN.svg` | Plate III: one plate per project, each with a constellation seeded from its name |
| `assets/sky.svg` | Plate V: your year of contributions as an arc of sky, with your 9 brightest days joined up |
| `assets/{dark,light}/` | section headers and link tags that follow GitHub's light or dark theme |

Fonts: Instrument Serif and JetBrains Mono (SIL Open Font License 1.1), subset and embedded in each SVG.
