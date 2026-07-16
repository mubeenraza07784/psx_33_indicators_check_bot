# PSX Advanced Investor Bot

Advanced PSX bot with:

- Technical scanner
- Empty symbol box = scan all PSX symbols
- Google Sheet link for latest fundamentals data
- Google Sheet link for 33-indicator checking rules
- Indicator-wise Good / Average / Bad result
- Final score
- Strong / Average / Weak view
- Invest / Watchlist / Avoid recommendation
- Reasons explaining why

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run dashboard.py
```

## Required Google Sheets

### 1. Latest Fundamentals Data Sheet
One row per symbol. Minimum required column: `Symbol`.

### 2. 33 Indicator Rules Sheet
Required columns:

- Indicator
- Data Column
- Direction
- Good Max
- Average Max
- Good Min
- Average Min
- Weight
- Required
- Why Important

Direction values:

- `lower_is_better`
- `higher_is_better`
- `between_is_good`

## Google Sheet sharing
For both sheets: Share -> Anyone with the link -> Viewer. Then paste both links in the sidebar.


## Embedded fixed rules

Your uploaded 33-indicator rules CSV has been embedded in the bot as:

- `embedded_36_indicator_rules.csv`

Rows found in your uploaded rules file: 33

The bot now uses these embedded rules automatically. You only need to paste/upload the latest fundamentals data Google Sheet. The rules Google Sheet link remains optional and can be used to override embedded rules.

Important: your uploaded file contains 33 rule rows, not exactly 36 rows. I kept your file as-is and made the bot use every valid rule row it contains.


## Rules fallback behavior

If no custom indicator rules Google Sheet link is pasted and no rules file is uploaded, the bot automatically uses the embedded fixed rules file:

- `embedded_36_indicator_rules.csv`

This embedded file currently contains 33 indicator rules from the user-provided rules CSV.
The fundamentals check will continue normally using those 33 embedded rules.


## Symbol / Company Fundamental Search

In the **33-Indicator Fundamentals** tab, you can now type either:

- A PSX symbol, such as `NBP`
- A company name, such as `National Bank`

Then select the matching company to see:

- Fundamental final score
- Strong / Average / Weak status
- Invest / Watchlist / Avoid decision
- Explanation of why
- Good / Average / Bad indicator counts
- Indicator-wise detail table for the selected company

Company-name search works when the fundamentals file contains a column named `Company Name`, `Name`, `Company`, or `Security Name`.


## Updated embedded rules file

The embedded indicator rules file has been replaced with the newly uploaded `psx_36_indicator_rules_template.csv`, which contains **33 indicator rules**.

The bot now:
- Uses this new 33-rule file by default.
- Shows all 33 indicator rows for every symbol in the fundamentals file.
- Marks unavailable fundamentals as **Missing** instead of silently skipping the rule.


## Missing required fundamentals: online fallback

The bot now includes an optional checkbox:

`Use slower internet fallback for still-missing required indicators`

When enabled, the bot will:
1. Try formula-derived values first when possible, such as:
   - Earnings Yield from PE Ratio
   - Graham Score from PE × PB
   - PEG Ratio from PE / EPS Growth
2. Try selected public web fallbacks for some missing ratios, including:
   - SCS company snapshot / yearly ratio pages
   - PSX screener where table parsing is available

The bot records every filled value in an `Online / formula fallback values used` table.

Important:
- This fallback is best-effort.
- Highly specialized 3Y/5Y comparison metrics may still remain Missing if no reliable public value is found.
- The uploaded fundamentals sheet remains the primary data source.


## Embedded All Criteria 33-indicator file

The embedded rules have been replaced with the user's latest file:

- `original_all_criteria_33_indicators.csv`

The bot converts this criteria file into its internal rule-engine format and embeds the structured result as:

- `embedded_36_indicator_rules.csv`

Despite the legacy filename, this embedded rule file now contains **33 active indicator rules** from the user's latest All Criteria CSV.

All 33 indicators are marked as required so the evaluator will:
- Check every indicator,
- Show Missing instead of silently dropping a rule,
- Attempt formula/public-web fallback where available when that option is enabled.


## v10 dtype assignment fix

Fixed an error that could appear during online/formula fallback enrichment:

`Invalid value '33.33' for dtype 'str'`

The engine now safely converts target columns to a mixed/object dtype before writing numeric fallback values, so the fundamental check can continue normally.


## Fundamental Check symbol / company selector

The second tab is now labeled:

- `🏆 Fundamental Check`

Inside it, you can:
- Type a PSX symbol, such as `NBP`
- Type a company name, such as `National Bank`
- Select the matching company
- See the full Good / Average / Bad indicator status
- See the final fundamental score
- See `Invest / Accumulate`, `Watchlist / Buy on Dip`, or `Avoid / Do Not Invest`
- Read the explanation of why the bot reached that fundamental decision

Company-name search works when the fundamentals data sheet contains a company-name column such as:
- `Company Name`
- `Name`
- `Company`
- `Security Name`

## v12 formula fallback expansion — Missing indicator fix

The Fundamental Check engine has been upgraded so it now derives many more indicator values from the formulas in `original_all_criteria_33_indicators.csv` when the final ratio column is missing but the raw fundamentals are available.

New formula-based fallbacks include:

- Price-to-Earnings from Market Price / EPS
- Price-to-Book from Share Price / Book Value Per Share
- Price-to-Sales from Market Price / Sales Per Share
- Dividend Yield from Dividend Per Share / Share Price
- EV / EBITDA
- Operating Margin
- Net Margin
- Tax Ratio
- Interest Coverage
- Debt-to-Equity
- Current Ratio
- Net Change in Cash
- Return on Equity
- Free Cash Flows per Sale
- Existing fallbacks for PEG Ratio and Graham's Formula remain active

The bot also now avoids unsafe partial column matches such as treating `EBITDA` as `EV over EBITDA` or `Free Cash Flow` as `Free Cash Flows per Sale`.

Important: indicators that require a true **3-year vs 5-year historical comparison** still need 3Y/5Y data columns in the fundamentals file. The bot will keep them as **Missing** when the historical inputs are not available, rather than fabricating a result.

### v13 Manual 3Y vs 5Y Comparison Fix
The Fundamental Check tab now recognizes the actual 3Y/5Y headings used in the fundamentals sheet, including:
- `EPS Growth 3Y` vs `EPS Growth 5Y` for the **EPS** criterion.
- `Debt Growth (3Y)` vs `Debt Growth (5Y)` for the **Total Debt** criterion.

It also supports common alias patterns for other 3Y/5Y comparison metrics when those columns are present, instead of incorrectly showing them as Missing.


## v14 Fundamental Check speed optimization

The Fundamental Check tab has been reworked for much faster day-to-day use:

- **Selected symbol/company only — fastest** mode is now the default.
- **Entire fundamentals sheet — slower** mode is still available when you want a full ranking.
- The bot now runs only after you click the Fundamental Check button instead of recalculating the full sheet on every Streamlit rerun.
- The result is saved in the current Streamlit session, so changing filters, selecting a company, or opening the Indicator Detail tab does **not** rerun the entire evaluation.
- The Indicator Detail tab now reuses the saved Fundamental Check result instead of recomputing it again.
- Local **formula fallbacks remain active**.
- The **internet fallback** is now off by default because fetching public values symbol-by-symbol can be slow. Turn it on only when needed.

## v15 Fundamental Check analysis-universe selector

The Fundamental Check tab now supports four explicit analysis universes:

- **Selected Symbol — fastest**: checks only the one selected company.
- **KSE-100 Symbols only**: checks only KSE-100 constituents that are present in the uploaded/pasted fundamentals file.
- **KMI-30 Symbols only**: checks only KMI-30 constituents that are present in the fundamentals file.
- **All Symbols in fundamentals file**: checks the full fundamentals dataset.

The KSE-100 universe is aligned with the PSX recomposition implemented from **01-Apr-2026**.
The KMI-30 universe automatically switches from the list currently in force before **25-May-2026** to the recomposed PSX list effective from **25-May-2026**.

Each universe shows how many matching symbols were found in the fundamentals file before the check runs, and the run button label changes to match the selected universe.


## v16 missing-status correction notes
- Directly recognizes the user's fundamentals headers such as `Rev. Growth`, `PS Ratio`, and `EV/EBITDA`.
- Prevents false 3Y-vs-5Y comparisons where the same current-value column was accidentally used on both sides.
- Adds a sidebar `T-Bill yield benchmark (%)` input so the Earnings Yield vs T-Bills rule can be evaluated when `Earnings Yield` is present.
- Genuine Missing statuses remain when the uploaded fundamentals sheet does not contain the required 3Y/5Y series or formula inputs.


## v17 update — formula-first missing indicator recovery + online fallback

The Fundamental Check engine now uses the formulas and intent from `original_all_criteria_33_indicators.csv` more aggressively before marking a row as **Missing**.

### Local formula recovery added or expanded
- Price-to-Sales Ratio can now be recovered from `Market Cap / Revenue` when `PS Ratio` is not directly matched.
- Free Cash Flows per Sale is calculated as `FCF / Revenue × 100`.
- Graham's Formula remains calculated as `PE Ratio × PB Ratio`.
- The engine can now calculate these formula-based metrics when the required raw inputs are present in future fundamentals files:
  - Net Fixed Asset Turnover
  - Inventory Turnover Ratio
  - Days Receivable Outstanding
  - Days Sales of Inventory
  - Days Payable Outstanding
  - Cash Conversion Cycle
- Net Change in Cash is calculated only when **all three** components are present: CFO + CFI + CFF. It is no longer inferred from Operating CF alone.

### Existing fundamentals-header mappings strengthened
- `Rev. Growth` → Sales Growth
- `EV/EBITDA` → EV over EBITDA
- `Earnings Yield` → Earning Yield comparison input
- `PS Ratio` → Price-to-Sales Ratio
- `NetInc Growth 5Y` → Net Profit growth criterion when no closer explicit Net Profit Growth column exists

### Optional online enrichment
When **Use slower internet fallback for still-missing required indicators** is enabled, the bot now tries:
- PSX Stock Screener
- PSX official company page
- Existing public ratio fallbacks already bundled in the bot

The online fallback is still optional because checking many symbols over the internet can be slow. For the fastest workflow, run local formulas first; enable online enrichment only when you want a deeper second pass on unresolved indicators.

## v18: Multi-website missing-indicator recovery
The optional internet fallback has been expanded to use multiple public sources when local formulas are not enough:
- SCS company snapshot pages for P/S, EV/EBITDA, Sales Growth, Net Profit Margin, EBIT/Operating Margin, Interest Cover, Current Ratio, Effective Tax Rate, Inventory Turnover, and Asset Turnover.
- SCS yearly ratio pages for exact 3Y-vs-5Y Inventory Turnover recovery when those columns are absent locally.
- PSX company pages and PSX screener remain available as official/portal fallbacks for directly exposed company and valuation fields.

The bot now recognizes `FCF / Share` as the same current metric as Free Cash Flow per Share. However, the 33-indicator rule for this item still requires a 3Y-vs-5Y average comparison. If those two historical comparison values are unavailable, the detail view will show the current `FCF / Share` value and explain that the 3Y/5Y comparison inputs are still missing. Metrics such as FCF per CFO, CCFO vs CPAT, Net Change in Cash, DRO/DSI/DPO, and Cash Conversion Cycle remain Missing unless a matching structured source or the necessary raw accounting fields are available.


## v20 update — Sarmaaya.pk missing-indicator fallback
When **Use slower internet fallback for still-missing required indicators** is enabled, the bot now also attempts a **best-effort Sarmaaya.pk fallback** after local formulas and the existing PSX/SCS sources.

New Sarmaaya recovery paths:
- Single-value/page-level recovery when publicly exposed on the Sarmaaya stock page: Operating Profit (EBIT), Net Profit/PAT labels, P/E, P/B, P/S, PEG, dividend yield, current ratio, debt/equity, operating margin, net margin, and Free Cash Flow per Sales.
- 3Y-vs-5Y manual comparison recovery when Sarmaaya exposes a usable five-value ratio series: Days Receivable Outstanding, Days Sales of Inventory / Days Sales in Inventory, Days Payable Outstanding / Days of Payables Outstanding, and Cash Conversion Cycle.

Notes:
- This is a **best-effort public-page parser**. Sarmaaya page structure, premium gating, or JavaScript-rendered content can limit what is recoverable at runtime.
- The bot does not force substitutes. If a value cannot be reliably extracted, it remains Missing rather than creating a misleading score.

## v21 Sarmaaya Premium Access — optional
- Added a sidebar section for Sarmaaya email/login ID and password.
- Credentials are only used in-memory while the Streamlit bot is running; they are not written to local files by the bot.
- The bot makes a best-effort authenticated Sarmaaya session attempt for missing-indicator enrichment.
- If Sarmaaya blocks scripted login, requires extra verification, or the login flow changes, the bot falls back to public Sarmaaya pages.
- An advanced optional Sarmaaya session-cookie field is included for users who log in manually in a browser and need authenticated fallback requests.


## v22 Sarmaaya login visibility fix
- Added an explicit **Test Sarmaaya Login** button inside the **Sarmaaya Premium Access — optional** section.
- The bot no longer looks like it is missing a login action: users can now verify email/password or session-cookie access before running online fallback.
- Added in-app step-by-step guidance for obtaining the Sarmaaya browser Cookie header from Chrome DevTools.

## v23 fix — Sarmaaya fallback + local alias recovery
- Corrected a major lookup bug where existing fundamentals columns such as `EV/EBITDA`, `PS Ratio`, and `Rev. Growth` could still be treated as missing because the rule labels used different names.
- Expanded Sarmaaya label matching for `Enterprise Value to EBITDA`, `Tax Rate`, `Net Sales YoY Growth`, `Free Cash Flow per Sales`, `Free Cash Flow per CFO`, `Days Sales Outstanding`, and related stock-page labels.
- Sarmaaya cookie mode remains best-effort: the cookie is used for requests, but Sarmaaya must still return the requested ratio data in a fetchable response.


## v24 update — Dedicated Sarmaaya Access tab
- Added a new **🔐 Sarmaaya Access** tab.
- Connect Sarmaaya once with email/password or a browser Cookie header value.
- Test what data is actually extractable for a symbol before running full Fundamental Check.
- Reuses the verified Sarmaaya session during internet fallback so the bot does not need to rebuild access repeatedly.
- Fundamental Check can now use the session from the Sarmaaya Access tab when online fallback is enabled.


## Screenshot / Image Data Import

A new **🖼️ Screenshot Import** tab lets you upload screenshots from Sarmaaya.pk or other websites and recover missing ratio values manually.

Workflow:
1. Enter the PSX symbol, for example `INDU`.
2. Upload one or more screenshots.
3. If local OCR is available, the bot tries to extract text automatically. If not, paste or type the visible ratio rows.
4. Review/edit the extracted Metric / Value table.
5. Click **Save Screenshot Values for This Symbol**.
6. Run **Fundamental Check**. Saved screenshot values are used before a metric is marked Missing.

Examples of accepted manual text:
- `EV/EBITDA 7.4`
- `Tax Rate 29.5`
- `Cash Conversion Cycle 3Y 48.2 5Y 55.1`
- `Days Sales of Inventory 3Y 72 5Y 81`

For automatic OCR, Python packages `Pillow` and `pytesseract` are included in requirements. On Windows, the separate Tesseract OCR application may also need to be installed. The screenshot import still works with manual text entry if OCR is unavailable.

## v26: 5-category Screenshot Import
The Screenshot Import tab now uses five dedicated upload slots per symbol:
1. Growth
2. Stability
3. Valuation
4. Inventory
5. Cashflow

The bot extracts OCR text where available, keeps text areas separated by category, allows manual correction, and saves approved Metric/Value pairs for the selected symbol so Fundamental Check can use them before showing Missing.

## v27 screenshot import fix
- Fixed the screenshot-import warning: **No usable Metric / Value rows were found to save**.
- Parser now handles OCR where the metric label and value are split across separate lines.
- When OCR extracts no usable values, the bot now shows a pre-filled review table with the expected metrics for Growth, Stability, Valuation, Inventory, and Cashflow so values can be typed manually from the images.
- The save warning now explains whether numeric values are missing and how to proceed.

## v28: Sarmaaya 5-Screenshot Table OCR fix
The **Screenshot Import** tab now recognizes the full Sarmaaya table layout for:
1. Growth
2. Stability
3. Valuation
4. Inventory
5. Cashflow

It extracts the table columns **TTM, 2025, 2024, 2023, 2022, 2021**, derives the required 3Y/5Y inputs, and sends those values to the Fundamental Check tab.

### Important: Windows OCR setup
The Python package `pytesseract` is already in `requirements.txt`, but Windows also needs the **Tesseract-OCR application** installed.

After installation, either:
- reopen the bot if Tesseract is already in PATH, or
- paste this executable path in the Screenshot Import tab:
  `C:\Program Files\Tesseract-OCR\tesseract.exe`

The bot now shows an OCR status message so you can see immediately whether screenshots can be read.

## v30 update — 6 Sarmaaya screenshot import
The Screenshot Import tab now accepts six Sarmaaya images for one symbol:
1. Main Snapshot / Margin of Safety
2. Growth
3. Stability
4. Valuation
5. Inventory
6. Cashflow

The Main Snapshot screenshot extracts current price, intrinsic value, margin of safety, Sarmaaya score, aggressive rank, volume, price change, high and low price. These are displayed in the Fundamental Check result when saved for the selected symbol.

The 5 ratio-table screenshots continue to fill missing 33-indicator inputs. OCR parsing was also improved for Sarmaaya decimal values where OCR may read a decimal dot as a comma, e.g. 44.34 as 44,34.

## v31 numeric override dtype fix
- Fixes Fundamental Check crash: `Invalid value '...' for dtype 'str'`.
- Screenshot/manual numeric overrides now safely convert target metric columns to numeric before insertion.
- This specifically protects derived 3Y/5Y averages imported from Sarmaaya screenshots.

### v32 screenshot-to-fundamental integration fix
- Saving Sarmaaya screenshot values now clears any stale cached Fundamental Check result.
- Fundamental Check shows when screenshot-derived metrics are active for the selected symbol/universe.
- Imported screenshot values are injected before rule matching and scoring, so they satisfy missing indicators where the screenshot tables provide the required input.
- The Earnings Yield rule still needs a T-Bill benchmark from the sidebar or a T-Bills column in the uploaded fundamentals file; the Sarmaaya screenshots do not contain that benchmark.

## v34: Sarmaaya Table Import (recommended)
A new **📋 Sarmaaya Table Import** tab lets you copy/paste Sarmaaya Growth, Stability, Valuation, Inventory, and Cashflow table text directly into the bot. This avoids OCR/Tesseract errors from screenshots. The bot parses table rows, derives the same 3Y/5Y values used by the 33-indicator Fundamental Check, saves them for the selected symbol in the current session, clears stale cached Fundamental Check results, and reuses the imported values when the check is run again.

The old **🖼️ Screenshot Import** tab remains available as a backup.
