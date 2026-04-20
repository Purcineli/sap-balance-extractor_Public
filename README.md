# SAP Fiori Balance Report Extractor

Python + Playwright RPA that automates the monthly extraction of a SAP Balance Report and saves it as a PDF — replacing a repetitive manual process with a single command.

---

## The Problem

Each month, an analyst had to manually open SAP Fiori, navigate to the Balance report, fill in the period parameters (current month, previous month, fiscal year), click Execute, click Print, confirm the dialog, and save the resulting PDF. A multi-step process repeated every month, with no tolerance for mistakes on the date parameters or wrong report configuration.

---

## How It Works

```
python main.py
      │
      ├─ auth.py → Microsoft SSO + MFA login (first run only)
      │   └─ Saves session to auth_login.json for reuse
      │
      ├─ relatorio.py → Navigates to the SAP Balance report
      │   ├─ Waits for SAP UI5 framework to initialize
      │   ├─ Accesses the SAP iframe
      │   └─ Auto-fills period fields (dates calculated from system clock)
      │
      ├─ relatorio.py → Executes the report (clicks Execute / F8)
      │   └─ Waits for SAP processing with two-phase busy-indicator detection
      │
      └─ download.py → Prints to PDF and saves
          ├─ Clicks Print, confirms dialog
          ├─ Intercepts the new PDF preview tab
          └─ Finds download button in Shadow DOM iframe → saves to ~/Desktop/Balanco.pdf
```

Key design decisions:
- **Session persistence**: MFA is only needed once; `auth_login.json` stores the browser session for all subsequent runs
- **Event-driven waits**: No `sleep()` calls — every wait uses Playwright's native selectors or JavaScript conditions on SAP UI5 state
- **Shadow DOM handling**: The PDF viewer's download button lives inside an iframe within the new tab; the script iterates `page.frames` to find it
- **`expect_page()` pattern**: The print action that opens a new tab must be inside the `with browser_context.expect_page()` block or the event is missed

---

## Outcome / Impact

Reduces a multi-step monthly manual process to a single command. The script completes in ~40 seconds on an active session (the main bottleneck is SAP server rendering time, not the automation itself).

> **Note:** Add your own time-saved or error-reduction metrics here if you want to quantify the impact.

---

## Tech Stack

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.10+ | Runtime |
| Playwright | 1.58.0 | Browser automation |
| python-dateutil | 2.8.2 | Date arithmetic (relativedelta) |
| pypdf | ≥3.0.0 | PDF validation |

---

## Features

- **One-command execution** — `python main.py`
- **MFA once, then automatic** — session reused until it expires
- **Auto-calculated dates** — current month / previous month / fiscal year derived from system clock
- **Robust SAP waits** — two-phase busy-indicator detection, UI5 readiness check
- **PDF download via real click** — no `page.pdf()` (incompatible with `headless=False`); intercepts the actual download event
- **Structured logging** — `[MODULE]` prefixes for easy debugging
- **Error screenshots** — saved as `error.png` on failure

---

## Setup

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/your-username/sap-balance-extractor.git
cd sap-balance-extractor
python -m venv venv
.\venv\Scripts\Activate.ps1       # Windows PowerShell
# or
venv\Scripts\activate.bat         # Windows CMD
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. Configure `config.ini`

```bash
copy config.ini.template config.ini   # Windows
# or
cp config.ini.template config.ini     # Unix
```

Edit `config.ini` and fill in your SAP Fiori details:

```ini
[sap]
base_url = https://your-sap-fiori-host.example.com
report_id = S_ALR_87012284
estrutura_balanco = YOUR_STRUCTURE_CODE
plano_contas = YOUR_CHART_CODE
```

### 4. Run

```bash
python main.py
```

**First run:** a browser window opens → enter your email → password → approve MFA on your authenticator app (90-second window). Session is saved automatically.

**Subsequent runs:** no login needed — session is reused.

**Output:** `~/Desktop/Balanco.pdf`

---

## Project Structure

```
sap-balance-extractor/
├── main.py                  # Orchestration and timing
├── auth.py                  # Microsoft SSO + MFA login, session management
├── relatorio.py             # SAP navigation, parameter fill, report execution
├── download.py              # PDF tab handling and file download
├── utils.py                 # Date calculation, path helpers
├── test_estrutural.py       # 6 structural tests (no browser needed)
├── requirements.txt
├── config.ini.template      # Copy to config.ini and fill in your values
├── auth_login.json.example  # Session file structure reference
└── .gitignore
```

---

## Troubleshooting

| Problem | Solution |
|---------|---------|
| Session expired / login prompted | `del auth_login.json` then rerun |
| PDF not saved / 0 bytes | Check logs for `[DOWNLOAD] ❌` |
| SAP timeout | SAP server may be slow; increase `timeout_total` in `aguardar_processamento_sap()` |
| MFA timeout (90s) | Open your authenticator app *before* running the script |
| Wrong period in PDF | Check your system clock with `date` |
| `config.ini not found` | Run `copy config.ini.template config.ini` and fill values |

---

## Running Tests

```bash
python test_estrutural.py
```

6 structural tests validate imports, date logic, paths, `.gitignore`, and dependencies — no browser or SAP credentials required. Runs in ~2.5 seconds.
