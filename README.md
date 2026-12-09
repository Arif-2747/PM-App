# GreenSpec AI

**An AI-assisted sustainable product design advisor** — a self-contained educational web application for the GreenSpec interdisciplinary Project Management brief.

GreenSpec screens a product's primary material against four environmental indicators, offers two conditional alternative design directions and a manufacturing improvement, surfaces regulatory references, and produces a downloadable PDF report. It uses a deterministic scoring engine and optionally calls Google's Gemini API; it does not require a separate backend, Firebase, a database account, or a paid AI subscription.

## Deploy to Streamlit Community Cloud (recommended)

1. Extract the ZIP. Create a new GitHub repository (e.g. `greenspec-ai`).
2. Upload **the contents** of the extracted project folder, not the ZIP file itself. Ensure `app.py`, `requirements.txt`, `greenspec/`, `data/`, `assets/`, and `.streamlit/` are at the repository root. GitHub's browser uploader may skip dot-directories; use Git or explicitly create `.streamlit/config.toml` if necessary. The theme file is optional for functionality, but recommended for the intended appearance. Never upload a real `.streamlit/secrets.toml` file.
3. Go to [Streamlit Community Cloud](https://share.streamlit.io/) and sign in using GitHub. Select **Create app** → deploy from GitHub → choose your repo and branch (usually `main`) → set the main file to `app.py`. Choose Python 3.12 in Advanced settings if available.
4. Create a Gemini key at [Google AI Studio](https://aistudio.google.com/apikey). In **Advanced settings → Secrets**, or after deployment under **Manage app → Settings → Secrets**, paste:

   ```toml
   GEMINI_API_KEY = "PASTE_YOUR_REAL_KEY_HERE"
   GEMINI_MODEL = "gemini-3.1-flash-lite"
   ```

   Only the key must be replaced. The model setting is optional; this is the default. Use a free-tier eligible project, and check the limits shown in AI Studio. Do not share your real key, place it in Python, or commit it to GitHub.
5. Deploy the app. Streamlit installs packages from `requirements.txt` automatically. Open the public URL, select **New assessment**, load the PET water bottle example, and click **Analyse product**. Check the four indicators, recommendations, regulatory tab and PDF download.
6. If Gemini is not configured, disabled, rate limited, unavailable, or returns invalid data, the app still calculates scores and displays clearly labeled curated recommendations. If Gemini reports an error after setting a key, check your AI Studio key, model access and current quota. You can temporarily remove the key and use offline mode for the demo.

> Public deployment allows visitors to trigger AI calls if Gemini is enabled. GreenSpec limits API attempts to 100 per UTC day per running process; this is not a billing guarantee because restarts and multiple replicas can reset the counter. The provider's quota is authoritative. Do not enable paid billing if you want to avoid unexpected charges. Product inputs are sent to Gemini only if AI recommendations are enabled; free-tier data may be used to improve Google products. Do not enter confidential data.

## Upload via Git instead of the browser (optional)

On macOS, open Terminal in the extracted project folder and run:

```bash
git init
git add .
git commit -m "Initial GreenSpec AI release"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/greenspec-ai.git
git push -u origin main
```

Create the empty repository first and replace `YOUR_USERNAME`. Authenticate with GitHub if prompted. This method preserves `.streamlit/config.toml` and all folders. The `.gitignore` excludes real local secrets and virtual environments.

## Run locally

Python 3.11 or 3.12 is recommended. On macOS or Linux, from the extracted project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For local Gemini access, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste your key. Alternatively, set the `GEMINI_API_KEY` environment variable. **No key is needed for local offline operation.**

## What's included

- **Overview:** custom green editorial interface, animated hero illustration, hover interactions and clear navigation; reduced-motion support.
- **New assessment:** product name, primary material, process, market and category; optional description; 10 loadable examples; animated score ring and indicator bars; interactive radar/bar charts; design recommendations, regulatory review and PDF export.
- **Materials lab:** search, category filters, comparison of up to three materials, and complete CSV export.
- **Methodology:** formula, normalization anchors, recyclability rubric, evidence links and limitations.
- **Evidence:** 25 material reference rows, UAE/EU/international references, actual offline example results and a sample PDF report.

## Materials database / Google Sheets submission

The app uses a version-controlled CSV (`data/materials.csv`) so deployment never depends on a private Google Sheet or credentials. For the required shared Google Sheets deliverable:

1. Open [Google Sheets](https://sheets.google.com/) and create a blank spreadsheet.
2. Select **File → Import → Upload**, and import `data/GreenSpec_Materials_Database.csv` (the enriched export).
3. Use the name **GreenSpec AI — Materials Database**. It contains 25 material references, their source ranges, midpoint factors, scores out of 10, overall score, notes, source page and reference links.
4. Share the sheet according to your faculty's requirements. The same enriched file can be downloaded from the Materials lab.

The Google Sheet is a submission copy, not a live backend. To modify the running model, update `data/materials.csv`, run the tests and regenerate the export before committing changes. No additional Google Sheets API key is necessary.

## Model and evidence

- Carbon 40%, recyclability 30%, energy 20%, water 10%.
- Published ranges from M. Ashby, *Material property data for engineering materials*, 5th ed., Ansys Granta EduPack (2021), Table A10, pages 26–28, are used as generic reference inputs. Midpoints are normalized via fixed, explicitly chosen piecewise-linear scoring anchors. The app reports low/high reference-range sensitivity, not a statistical confidence interval.
- Recyclability is a qualitative rating (0–10) based on plausible recovery pathways, not a measured recycling rate. HDPE and LDPE use a generic polyethylene proxy; the copper alloy value is a proxy for copper wire. Other generic grades also differ from supplier-specific data. The grading thresholds and weights are project assumptions, not ISO-certified criteria.
- Process and market inform design suggestions and regulatory references, not numerical factors. The app cannot assess an entire life cycle without mass, functional service, manufacturing measurements, transport, use phase and end-of-life data.
- ISO guidance, policy and law are distinguished. The app does not declare legal compliance or certified sustainability claims. Verify the actual market, product, deadlines, exemptions and sector regulations.
- The AI response is validated for structure and length. Model output cannot modify deterministic scores. AI suggestions and curated alternatives require engineering validation; do not use them as unqualified substitutes.
- All datasets and references are included for this **educational prototype**. Review any third-party data licensing and obtain suitable data before commercial use.

See `data/SOURCES.md` for the source ledger.

## Testing and evidence

Run from the project root after installing dependencies:

```bash
python -m unittest discover -s tests -v
python -m tests.run_examples
```

The 14 unit tests cover material integrity, scoring anchors and monotonicity, input validation, reproducibility, regulatory scope, CSV export, mocked successful and failed Gemini requests, rate caps, and PDF generation. `tests.run_examples` evaluates 10 product cases using the actual scoring and report engine and saves the observed results under `examples/`.

The included results were generated in an offline development environment: 14/14 unit tests and 10/10 example engine checks passed. PDF generation was tested and a sample rendered for visual inspection. Gemini success/error paths use mocked responses; a real API key and Streamlit runtime were unavailable in this environment, so live API calls, browser rendering and Community Cloud deployment are **not verified**. Use the checklist in `examples/SMOKE_TEST.md` after deployment. Engineering suitability and legal interpretation are not validated by these software tests.

## Project structure

```text
app.py                      Streamlit interface
assets/style.css            Local responsive theme and animation
.streamlit/config.toml      App appearance and basic server configuration
.streamlit/secrets.toml.example   Safe API configuration template
greenspec/engine.py         Materials, scoring and regulatory lookup
greenspec/advice.py         Curated fallback + optional Gemini REST API
greenspec/report.py         PDF report generation
data/materials.csv          Runtime material dataset
data/GreenSpec_Materials_Database.csv   Complete submission-ready CSV
data/regulations.json       Curated market references
data/examples.json          Ten product test inputs
data/SOURCES.md             Data and regulation source ledger
tests/                      Unit tests and offline example runner
examples/                   Test results, sample report, deployment checks
requirements.txt            Dependencies
.gitignore                  Excludes secrets and local environments
```

## Notes for the presentation

Use **PET water bottle** for the first live demo, then compare PET and glass in the Materials lab. Explain that a higher per-kg score does not necessarily make a replacement better overall: mass, durability and reuse can alter the full life-cycle result. The app substitutes Gemini for Claude because the original Claude API was a paid dependency; seek faculty approval for that substitution if it is a strict requirement.
# PM-App
