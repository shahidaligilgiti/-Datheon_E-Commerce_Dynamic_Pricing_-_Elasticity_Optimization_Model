# Intelligent Pricing Optimization System

An end-to-end Python project implementing **all four milestones** from the Pricing Optimization assignment. It cleans sales history, estimates price elasticity, optimizes SKU prices, and exposes the resulting recommendations through a deployable FastAPI service with an executive briefing.

> **Data notice:** No instructor-provided or company dataset was supplied. The project therefore generates reproducible synthetic data for 500 SKUs. All results and business metrics produced from that data are simulations, not real company findings.

## Assignment tasks covered

| Milestone | Assignment task | Implementation |
|---|---|---|
| 1 | Clean historical transaction records with irregular price changes and stockouts | Pandas validation, duplicate removal, stockout flags, anomaly flags |
| 2 | Fit log-log regression models to estimate price elasticity | Statsmodels OLS, weekday controls, SKU-level elasticity classification |
| 3 | Solve optimal price points using SciPy across 500 SKUs | Bounded profit maximization subject to price floor and ceiling |
| 4 | Pricing Recommendation API & Executive Report | FastAPI endpoints, interactive Swagger tester, Render configuration, generated executive briefing |

## Workflow

```text
Synthetic daily sales history (500 SKUs)
                 |
                 v
      Data cleaning and validation
                 |
                 v
    Log-log price elasticity models
                 |
                 v
       Constrained price optimizer
                 |
                 v
    SKU-level pricing recommendations
                 |
          +------+------+
          |             |
          v             v
     FastAPI API   Executive report
          |
          v
  Interactive API docs (/docs)
```

## Repository structure

```text
pricing-optimization-system/
├── api/
│   ├── __init__.py
│   ├── main.py                 # FastAPI service and endpoints
│   └── schemas.py              # Typed API response models
├── data/
│   ├── raw/                    # Generated input data
│   └── processed/              # Clean data, models and recommendations
├── reports/
│   ├── figures/                # Generated diagnostic charts
│   └── executive_report.md     # Generated executive briefing
├── src/
│   ├── __init__.py
│   ├── generate_data.py        # Reproducible synthetic data generator
│   ├── data_pipeline.py        # Data cleaning and validation
│   ├── elasticity.py           # Log-log regression
│   ├── optimize.py             # SciPy price optimization
│   ├── recommendations.py      # Recommendation data access
│   └── reporting.py            # Executive report generation
├── tests/                      # Automated unit tests
├── run_project.py              # Runs all four milestones
├── requirements.txt
├── Dockerfile                  # Container deployment
├── render.yaml                 # Render deployment configuration
├── .gitignore
└── LICENSE
```

## Requirements

- Python 3.10 or newer
- pip
- Internet connection for installing dependencies and deploying to Render

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/pricing-optimization-system.git
cd pricing-optimization-system
```

### 2. Create and activate a virtual environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Execute all four milestones

```bash
python run_project.py
```

The default run generates 500 SKUs and 180 days of simulated history. You can change the SKU count, date range, or random seed:

```bash
python run_project.py --skus 500 --days 180 --seed 123
```

The complete pipeline creates the raw and processed data, model outputs, optimized price recommendations, diagnostic charts, and `reports/executive_report.md`.

## Run the API

Run the data pipeline first so the recommendation CSV exists:

```bash
python run_project.py
```

Start the API from the repository root:

```bash
uvicorn api.main:app --reload
```

Open these local URLs in a browser:

| URL | Purpose |
|---|---|
| `http://127.0.0.1:8000/` | API landing page |
| `http://127.0.0.1:8000/health` | Service health and loaded recommendation count |
| `http://127.0.0.1:8000/docs` | Interactive Swagger UI for testing endpoints |

### API endpoints

**1. Health check**

```http
GET /health
```

Returns service status and the number of loaded recommendations.

**2. List recommendations**

```http
GET /recommendations?limit=20
```

Optional query parameters:

- `limit`: number of recommendations to return (1–500; default 50).
- `min_profit_change_pct`: only include rows whose estimated profit change is at least this percentage.

**3. Recommendation for one SKU**

```http
GET /recommendations/SKU0001
```

The response includes the current reference price, recommended price, estimated demand at the recommended price, projected volume lift percentage, estimated profit comparison, elasticity, and optimizer status.

Example request using curl:

```bash
curl http://127.0.0.1:8000/recommendations/SKU0001
```

The API returns HTTP 404 when the SKU has no generated recommendation and HTTP 503 when pipeline outputs are not available or invalid.

## Deploy to Render

The repository includes both a `Dockerfile` and `render.yaml`.

1. Push the complete repository to GitHub.
2. Sign in to [Render](https://render.com/).
3. Choose **New + → Blueprint** and connect the GitHub repository.
4. Render reads `render.yaml` and builds the Docker service.
5. The container runs `python run_project.py`, then starts Uvicorn on Render's assigned `PORT`.
6. Once deployment is healthy, open the deployed service URL and append `/docs` to use the interactive API tester.

The service regenerates the default synthetic data and recommendations at startup. For a real production service, use a persistent and versioned data/model artifact workflow instead of regenerating synthetic data on each deployment. Render plan availability and limits can change; select an available plan in the Render dashboard if the configured plan is unavailable.

## Generated outputs

| File | Description |
|---|---|
| `data/raw/sales_history.csv` | Synthetic daily SKU sales history |
| `data/processed/clean_sales.csv` | Validated observations with stockout and anomaly flags |
| `data/processed/elasticity_results.csv` | Per-SKU elasticity, standard error, R-squared and classification |
| `data/processed/optimized_prices.csv` | Current and recommended prices, predicted quantity, volume lift and estimated profit |
| `reports/figures/elasticity_distribution.png` | Distribution of fitted own-price elasticities |
| `reports/figures/profit_comparison.png` | Reference-price vs. optimized estimated profit |
| `reports/executive_report.md` | Included sample executive briefing from the default 500-SKU synthetic run; regenerated when the pipeline runs |

Generated CSV and PNG files are excluded from Git by `.gitignore` to keep the repository lightweight. The pipeline recreates them when run. A sample `reports/executive_report.md` is included in this repository so the fourth milestone is visible immediately; rerun the pipeline to refresh its metrics for your own run.

## Methodology

### Milestone 1 — Sales history cleaning

- Validates required columns and data types.
- Removes exact duplicate observations.
- Removes records with invalid critical values, such as non-positive prices or negative quantities.
- Identifies stockout observations from quantity sold and available stock.
- Keeps stockout flags and excludes these observations from demand estimation because observed sales may be constrained by inventory.
- Flags large day-to-day price movements for review instead of automatically deleting legitimate promotions.

### Milestone 2 — Price elasticity estimation

For each SKU, the model estimates:

\[
\ln(Q_{it}) = \beta_{0i} + \beta_{1i}\ln(P_{it}) + \sum_{d=1}^{6}\gamma_{di}D_{dt} + \epsilon_{it}
\]

Where `Q` is quantity sold, `P` is selling price, and `D` represents weekday indicators. The coefficient `β1` is the estimated own-price elasticity.

- `β1 < -1`: elastic demand.
- `-1 < β1 < 0`: inelastic demand.
- `β1 ≈ -1`: approximately unit elastic.

The model excludes stockout and zero-quantity observations. SKUs with insufficient observations or price variation are reported as unavailable rather than assigned fabricated estimates.

**Limitation:** These are observational estimates on synthetic data. Price endogeneity, promotions, competitor prices, availability, and omitted variables can bias elasticity estimates. Causal conclusions require stronger identification or controlled experiments.

### Milestone 3 — Constrained profit optimization

The objective for each SKU is:

\[
\max_{p_i}\ \Pi_i(p_i)=(p_i-c_i)\widehat{Q_i}(p_i)
\]

The fitted demand relationship is used to predict quantity at candidate price `p`:

\[
\widehat{Q_i}(p)=Q_{ref}\left(\frac{p}{P_{ref}}\right)^{\hat\beta_{1i}}
\]

SciPy's bounded scalar optimizer searches between an illustrative price floor (unit cost plus a 5% markup) and a ceiling (150% of the reference price). These are configurable demonstration constraints, not universal pricing policies.

### Milestone 4 — Pricing recommendation API and executive report

- FastAPI exposes individual and bulk SKU recommendations.
- The API returns recommended price and projected volume lift per SKU, alongside estimated profit metrics.
- FastAPI's Swagger UI at `/docs` acts as the interactive test client.
- `render.yaml` and `Dockerfile` provide a Render deployment path.
- `src/reporting.py` generates an executive briefing using metrics from the current pipeline run.

The assignment screenshot mentions an expected 8–12% gross-margin improvement. The report treats this as a target or hypothesis to evaluate, **not a guaranteed or pre-assumed result**. The report calculates the synthetic run's modelled metrics and clearly labels them as simulated projections.

## Run automated tests

```bash
python -m pytest -q
```

## Academic integrity and limitations

- The default dataset is simulated because no actual business dataset was provided.
- Do not present synthetic estimates as real company performance.
- The implementation estimates own-price elasticity; it does not currently estimate cross-price elasticity or merge an external competitor-price feed.
- Profit is modelled as `(price - unit_cost) × predicted_quantity`; fixed costs, taxes, fulfilment expenses and other operating costs are outside the current scope.
- Price constraints must be reviewed and configured to match real business policy.
- A controlled pilot is required before claiming that pricing changes caused a gross-margin improvement.

## GitHub repository description

`End-to-end Python pricing optimization project: sales data cleaning, log-log price elasticity, SciPy profit optimization, FastAPI recommendations, Render deployment, and executive reporting.`

## License

MIT. See `LICENSE`.
