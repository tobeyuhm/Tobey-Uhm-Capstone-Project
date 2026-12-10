# Source Register

Information cutoff: November 30, 2026. Each id is used in the input files (`src` fields), the
methodology and the memo. "Retrieved" is the date the source was read or downloaded for this
project.

## Company filings (C)

| Id | Source | Dated / filed | Retrieved | Used for |
|---|---|---|---|---|
| C1 | Joby Aviation, Inc., Form 10-Q for the quarter ended September 30, 2026. SEC accession 0001819848-26-000533. <https://www.sec.gov/Archives/edgar/data/1819848/000181984826000533/joby-20260930.htm> | Filed Nov. 5, 2026 | Dec. 10, 2026 | Balance sheet, income statement, cash flow, debt and warrant notes, share count, MD&A certification and liquidity text; evidence passages E01-E11 |
| C2 | Joby Aviation, Inc., Form 8-K, Exhibit 99.1 (third quarter 2026 results release). SEC accession 0001819848-26-000531. Filing index: <https://www.sec.gov/Archives/edgar/data/1819848/000181984826000531/> | Nov. 4, 2026 | Dec. 10, 2026 | Full-year revenue outlook ($135-140M), second-half cash use ($385-415M), quarter highlights; evidence passages E12-E14 |
| C3 | SEC XBRL company facts for CIK 1819848. <https://data.sec.gov/api/xbrl/companyfacts/CIK0001819848.json> | Facts as filed in C1 | Dec. 10, 2026 | Cross-check of balance sheet and income statement values typed from C1 |

Sources carried from Project 1 and still used by the regression test only (file
`data/corporate/joby_inputs_2026-09-01.json`): S3 (FY2025 Form 10-K), S4 (Form 10-Q for June 30,
2026), S7 (August 2026 results release and guidance), S9 (Sept. 1, 2026 closing price). Their
full citations are in the Project 1 repository's validation record.

## Market data (M)

| Id | Source | As of | Retrieved | Used for |
|---|---|---|---|---|
| M1 | Yahoo Finance chart API, monthly adjusted close, for BIL, IEF, AGG, LQD, ACWI, JOBY. `tools/download_data.py` | Month-ends through Nov. 30, 2026 | 2026-12-10 18:58 UTC | JOBY price $4.02; trailing means, volatilities, correlations. File `data/portfolio/prices_monthly.csv`, SHA-256 `488f0110...` |
| M2 | U.S. Department of the Treasury, Daily Treasury Par Yield Curve Rates (CSV by year). <https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve> | Through Nov. 30, 2026; value used is the Nov. 27, 2026 observation (10-year 4.94%, 3-month 4.35%) | 2026-12-10 18:58 UTC | Shared risk-free rate; Project 2's term-spread signal. File `data/portfolio/treasury_curve_daily.csv`, SHA-256 `f5ea681f...` |

Note on M1: adjusted closes are restated after each distribution, so a later download can differ
slightly for the ETFs. The hashes in `data/portfolio/data_snapshot.json` identify the frozen files.

## My earlier work (P)

| Id | Source | Version | Used for |
|---|---|---|---|
| P1 | Project 1: <https://github.com/tobeyuhm/Tobey-Uhm-Project-1> | commit `f0781f7` | `joby/` valuation engine; initiate rule; regression value $0.34 |
| P2 | Project 2: <https://github.com/tobeyuhm/Tobey-Uhm-Project-2> | tag `project2-submission` (commit `6a120b6`) | `p2/` engine; mandate; regression portfolio BIL 85% / ACWI 15%; frozen October 2026 data |
| P3 | Lab repositories (Labs 10, 11, 13, 16, 17, 18, 19) under <https://github.com/tobeyuhm> | as of Dec. 10, 2026 | Read for history only. No code from them is in this repository beyond what Projects 1 and 2 already contained |

## Course and technical references (K)

| Id | Source | Retrieved | Used for |
|---|---|---|---|
| K1 | FIN 43900 capstone brief and student checklist, <https://github.com/CinderZhang/FIN43900-Fall2026> (`projects/capstone-integrated-financial-analysis-system.md`, `projects/major-project-student-checklist.md`) | Dec. 10, 2026 | Requirements, deliverables, manifest rows |
| K2 | Purdue RCAC, GenAI Studio API guide, <https://docs.rcac.purdue.edu/services/genai/api/> | Dec. 10, 2026 | Endpoint, authentication, request and reply format, rate limit, structured output options |

## Judgments (J)

These are my assumptions, not facts. Each is tested or disclosed.

| Id | Judgment | Where | Tested |
|---|---|---|---|
| J1 | Beta 1.8; equity risk premium 5%; pre-tax cost of debt 8%; tax rate 24% | corporate input file, `market` | Beta 1.4 to 2.2; premium 4% to 6% |
| J2 | Operating plan: fleet, flight hours, revenue per flight hour, margins, R&D, SG&A, capital spending, services revenue, 2026 to 2031 | corporate input file, `operating_plan` | Fleet x0.7 / x1.3; fare x0.8 / x1.2; reverse DCF |
| J3 | Convergence to steady state by 2040; terminal growth 3%; return on new capital 15% | corporate input file, `convergence`, `terminal` | Growth 2% and 4%; margin 35% and 45% |
| J4 | Convergence horizon of 3 years for the forward return | `data/assumptions/integration.json` | 1, 2, 3, 5 years |
| J5 | Scenario probability sets by evidence state | `data/assumptions/integration.json` | Bull probability 0% to 100% |
| J6 | Policy core ACWI 57.5 / AGG 37.5 / BIL 5; satellite sizes 5% and 8%; bear-loss budget 3% of the reserve | `data/assumptions/integration.json` | Three return views |

## How sources were read

The 10-Q and the 8-K exhibit were read on sec.gov in a browser on December 10, 2026, and the
values were cross-checked against the SEC's XBRL data (C3). The 14 evidence passages in
`data/evidence/source_packet.json` are verbatim excerpts with a locator and link for each.
