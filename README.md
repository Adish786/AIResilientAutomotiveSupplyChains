**AI Resilient Automotive Supply Chains**

Description
- Small supply-chain routing helper that finds shortest/weighted paths between suppliers and a production `goal` using a sample graph or user-supplied JSON.

Prerequisites
- Python 3.8 or newer

Recommended (virtual environment)
- Create and activate a virtual environment to isolate dependencies.

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Windows (cmd.exe):

```cmd
python -m venv .venv
.\.venv\Scripts\activate.bat
```

Unix / macOS (bash/zsh):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies
- This project has no mandatory third-party dependencies. If you add dependencies, create a `requirements.txt` and run:

```bash
pip install -r requirements.txt
```

Run the sample analysis (no input file required)

```bash
python solution.py --json-output
```

Write JSON output to a file

```bash
python solution.py --json-output --output results.json
```

Provide an input JSON file
- Input JSON may include `edges`, `suppliers`, `goal`, and optional `objective_weights`.

Example input (save as `my_input.json`):

```json
{
  "edges": [
    {"from": "S1", "to": "H1", "lead_time": 2, "cost": 100, "risk": 0.1},
    {"from": "H1", "to": "P", "lead_time": 1, "cost": 20, "risk": 0.05}
  ],
  "suppliers": ["S1"],
  "goal": "P",
  "objective_weights": {"lead_time": 1.0, "cost": 0.0, "risk": 0.0}
}
```

Run with an input file and explicit flags

```bash
python solution.py --input my_input.json --suppliers S1 --goal P --json-output
```

Tuning objective weights
- When not supplying `objective_weights` in JSON, use CLI flags:

```bash
python solution.py --cost-weight 1.0 --lead-time-weight 0.5 --risk-weight 0.0 --json-output
```

Material substitution lookup

```bash
python solution.py --material LITHIUM_ION_CELL --json-output
```

Behavior and exit codes
- Exits `0` on success and prints results to stdout (or writes to `--output`).
- Exits `1` when required inputs are missing (and prints error to stderr).
- Exits `2` on input-read failures and `3` on output-write failures.

Quick verification (example output)

```json
{
  "shortest_path": {
    "supplier": "S1",
    "goal": "P",
    "path": ["S1","H1","P"],
    "score": 3.0
  },
  "best_alternate_sourcing": {
    "supplier": "S1",
    "path": ["S1","H1","P"],
    "score": 3.0,
    "weights": {"lead_time": 1.0, "cost": 0.0, "risk": 0.0}
  }
}
```