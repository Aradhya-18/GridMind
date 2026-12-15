# GridMind

GridMind's research question is whether today's information can predict Rajasthan's peak electricity load tomorrow. Peak load is the highest demand recorded during a day. If the source measures demand in megawatts (MW), the daily peak is also in MW.

The project includes daily electricity preparation and historical weather collection. Later stages will study weather and calendar effects, then uncertainty, high-load risk and economic optimisation.

## Collect historical weather

With the cleaned electricity calendar in place, run `.\.venv\Scripts\python scripts/02_download_weather.py` from GridMind. It derives the start and end dates from that calendar, downloads six ERA5 city CSVs sequentially, validates their date coverage and units, and builds `data/processed/weather_combined.csv` and `reports/weather_data_audit.md`. Each successful city download is reusable if the run is interrupted.

For manual collection, run `.\.venv\Scripts\python scripts/02_download_weather.py --urls`. Open each printed URL in a browser and save the CSV at its corresponding printed path. Keep the metadata lines and original encoding. Space downloads at least 35 seconds apart for the current date range. If the service reports a quota limit, wait until the limit resets. Run the collector again to validate the local files and combine them.

## Project guide

| Path | Purpose |
| --- | --- |
| `data/raw/electricity/` | Original electricity records, kept exactly as received. |
| `data/raw/weather/` | Original observations of weather that actually occurred. |
| `data/raw/forecasts/` | Archived forecasts, with the time each forecast was issued. |
| `data/processed/` | Future cleaned or combined copies of the data. |
| `src/gridmind/` | Reusable Python code, starting with the package definition. |
| `scripts/` | Commands to run from the project, including the environment check. |
| `models/` | Locally saved models in later stages. |
| `reports/` | Written findings. Put large generated outputs under `reports/generated/`. |
| `notebooks/` | Future interactive investigations. |
| `tests/` | Automated checks run by pytest. |
| `docs/` | Project notes, including the dated research log. |
| `.venv/` | Private copy of the project's Python environment on this computer. |

Git keeps small `.gitkeep` files so that empty folders survive a clone. The ignore rules keep data, local secrets and generated model files out of ordinary Git staging.

## Windows PowerShell setup

Open PowerShell in GridMind. On a fresh checkout, create the environment with the installed Python 3.11.11 runtime. This machine's Python launcher identifies it by its Astral tag. On a computer with a standard Python 3.11 installation, the equivalent first command is `py -3.11 -m venv .venv`.

```powershell
py -V:Astral/CPython3.11.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The first line creates an isolated environment. The next lines run its installer and read the exact versions recorded for this Windows setup. Calling the executable directly also works when PowerShell activation scripts are disabled.

For an existing setup, run these checks from the project folder.

```powershell
.\.venv\Scripts\python.exe scripts/check_environment.py
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
```

The first command checks the folders and imports each library. The second checks that installed packages agree about dependency versions. The third runs the project's setup tests.

## Why these libraries?

| Library | Role in GridMind |
| --- | --- |
| pandas | Read tables and line up electricity and weather records by time. |
| NumPy | Calculate efficiently with arrays of numbers. |
| scikit-learn | Build baseline forecasts and measure how far predictions are from actual loads. |
| SciPy | Supply statistical and optimisation routines for later research. |
| Matplotlib | Plot demand over time and compare predictions with observations. |
| Requests | Retrieve data from web services when data collection begins. |
| holidays | Identify holiday dates for calendar features. |
| joblib | Save and reload Python objects such as fitted models. |
| XGBoost | Fit a forecasting model using a sequence of decision trees. |
| pytest | Run repeatable checks on project code. |
| Streamlit | Turn Python results into an interactive dashboard later. |

See [the research log](docs/research_log.md) for the setup record and [the working rules](AGENTS.md) for research and coding conventions.
