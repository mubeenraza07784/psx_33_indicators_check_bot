from __future__ import annotations
import re
import os
import shutil
from functools import lru_cache
from io import BytesIO, StringIO
from pathlib import Path
from typing import Optional, List, Dict, Any
import numpy as np
import pandas as pd
import requests

DEFAULT_SYMBOLS = ["NBP","NATF","SAZEW","UBL","MARI","OGDC","POL","PPL","EFERT","FFC","DCR","ATLH","INDU","SYS","KOHC","LUCK","HUBC","MCB","MEBL","PSO","ATRL","NRL","MLCF","FCCL"]
FALLBACK_ALL_PSX_SYMBOLS_TEXT = """786R 786 ABOT AGSML ABSON ADAMS AICL ALIFE AGHA AGP AGIL AGL AGLNCPS AAL AHTM AIRLINK ASL AKDHL AKDSL AABS AASM AGTL AKGL AMSL FANM ASC ACIETF AATM AWTX ABL ALTN ASTL AMTEX ANTM ANNT ANSM AMBL APOT ARPL ARCTM AHCL AHL ARMG ARPAK ADMM ARUJ ASHT ASIC ASTM AGIC AKBL ALAC PREMA ATBA ATLH ATIL ACPL APL ATRL AVN ANL AZMT BFMOD BOP BRRG BAFS BGL BWHL BAFL BAHL BML BOK BIPL BNWM BFAGRO BATA BAPL BECO BELA BERG BWCL BFBIO BHAT BIFO BBFL BTL BLUEX BCL BNL GEMBCEM BPL BIIC BUXL CENI CEPB CHAS CHBL CLCPS CHCC CPPL CPHL CLOV CNERGY COLG CTM FCONM CLVL CSIL CCM CFL CJPL CSAP CRTM DGKC DMC DSIL DBCI DCTL DBSL DADX DNCC DAAG DEL DLL DOL DWAE DCL DFSM DKTM DFML DMTM DSFL DWSM DWTM DIIL DINT DCR DSL DYNO EWIC ECOP EFUG EFUL ELCM FECM ELSM EMCO ENGL EFERT ENGROH EPCL EPQL FEM ESBL EXIDE FNEL FCIBL FTMM FASM FRSM FCL FIL FSWL FTHM FAEL FATIMA FCCL FFC FFL FABL FZCM FECTC FML FEROZ FCEL FDPL FIM FLYNG FCEPL FRCL GADT GAMON GATI GAL GHNI GTYR GCIL GCWL GDL GHGL GGL GVGL GGGL GWLC GFIL GLPL GLAXO GRR GLOT GOC GIL GRYL GATM GUSM GUTM GSPM HMIM HBL HICL HMB FHAM HRPL HABSM HAFL HAJT HKKT HAEL HALEON HATM HASCOL HWQS HADC HGFA HIFA HBLTETF HTL HINOON HINO HIRAT HPL HCAR HUBC HSPI HUMNL HUSI FIBLM IBLHL IBFL ICCI IDSM IDRT IGIHL IGIL IMAGE IREIT IML FIMM IDYM INDU INIL IPAK INKL ISL ILP IMS INMF ICIBL ISIL FCSC ITANZ ITTEFAQ ICL JATM JDWS JKSM JSCL JDMT JSML JVDC JVDCPS JSBL JSGBETF JSGCL JSIL JSMFETF JLICL JGICL JUBS KEL KSBP KAKL KCL KPUS KSTM KHYT KHTC KOHC KOHTM KOHE KOIL KML KOHP KOSM KTML KAPCO LPL LEUL LPGL LIVEN LOADS LOTCHEM LSECL LSEFSL LSEVL LUCK LCI MACFL MACTER MIIETF MWMP MLCF MQTM MARI MSOT MFL MCB MCBIM MDTL MEBL MZNPETF MEHT MRNS MERIT MSCL MTL MIRKS MFFL MFTM MOHE MUBT MUGHAL MUGHALC MUREB NATM NAGC FNBM NBP NAFL NATF NRL NSRM NCML NBPGETF NESTLE NETSOL NEXT NICL NRSL NINA NMFL NCL NCPL NML NPL NITGETF NONS OCTOPUS OGDC OBOY OLPL OLPM OML ORM OTSU PNSC PUDF PSO PTC PACE PKGS PAKD PAEL PECO PKGI PGLC PHDL PIBTL PAKL POL PAKOXY PPP PPL PAKQATAR PQGTL PRL PAKRI PSEL PSX PSYL PAKT PICL PICT PPVC PKGP PABC PCAL PTL FPRM PASM PASL PIAHCLB PIAHCLA PIL PIOC PIM POWER PINL PMRS PRET PRIC PRWM PRIB FPJM POML QTECH QUET QUICE RMPL REDCO REGAL RCML RICL REWM RPL RUBY RUPL SGPL SSOM SDOT SFAT SMCPL SPWL SAIF SKRS SLYT SANE SBL SNAI SANSM SFL SAPT SARC SSML SPCL SAZEW SCHT SIBL SLCPA SLGL SLCL SEPL SGF SERT SRVI SGABL STCL SHDT SHCM SHCI SHNI SHSML SHJS STJT SZTM SML STML SHEZ SCL SHFA STPL SIEM SRR SSIC SASML SINDM SITC SEL SPL SLL SNBL SPEL SCBPL SWL STYLERS SUHJ SNGP SSGC SUTM STL SURC SURAJ SYM SYS TAJT TSML TCORPCPS TCORP TGL TATM TELE TICL THALL THCCL TOMCL SEARL TOWL TPL TPLI TPLL TPLP TPLRF1 TPLT TBL TREET TRG TRIPF FTSM TSMF TSPL TSBL TRIBL TRSM UBLPETF UDLI UCAPM UPFL UBL UBDL UDPL UNIC UNITY UVIC USMT WAFI WAHN WASL WAVES WAVESAPP WTL YOUW ZAHID ZAL ZELP ZTL ZIL ZUMA"""

def safe_float(x, default=np.nan):
    try:
        if pd.isna(x): return default
        if isinstance(x, str):
            x = x.replace(',', '').replace('%', '').replace('x', '').strip()
            if x in ['', '-', 'N/A', 'NA', 'nan', 'None']: return default
        return float(x)
    except Exception:
        return default



SCREENSHOT_METRIC_ALIASES: Dict[str, List[str]] = {
    "Sales Growth": ["sales growth", "revenue growth", "rev growth", "net sales yoy growth"],
    "Operating Profit": ["operating profit", "operating profit ebit"],
    "Net Profit": ["net profit", "profit after tax", "pat", "net income"],
    "PE Ratio": ["pe ratio", "p e ratio", "price to earnings", "price earnings"],
    "PEG Ratio": ["peg ratio", "price earnings growth"],
    "Earnings Yield": ["earnings yield", "earning yield"],
    "PB Ratio": ["pb ratio", "p b ratio", "price to book", "price book"],
    "PS Ratio": ["ps ratio", "p s ratio", "price to sales", "price sales"],
    "Div. Yield": ["div yield", "dividend yield"],
    "EV over EBITDA": ["ev over ebitda", "ev ebitda", "enterprise value to ebitda", "enterprise value over ebitda"],
    "Oper. Margin": ["oper margin", "operating margin", "ebit margin"],
    "Profit Margin": ["profit margin", "net margin", "net profit margin"],
    "Tax Ratio": ["tax ratio", "tax rate", "effective tax rate"],
    "Int. Cov.": ["interest coverage", "interest cover", "int cov"],
    "Debt / Equity": ["debt equity", "debt to equity", "debt equity ratio"],
    "Total Debt": ["total debt", "debt growth"],
    "Current Ratio": ["current ratio"],
    "Cash Flow from Operation": ["cash flow from operation", "cash flow from operations", "operating cash flow", "cfo"],
    "Net Change in Cash": ["net change in cash", "change in cash"],
    "CCFO": ["ccfo", "cash coverage from operations"],
    "CPAT": ["cpat", "cash profit after tax"],
    "Net Fixed Asset Turnover": ["net fixed asset turnover", "fixed asset turnover"],
    "ROE": ["roe", "return on equity", "return on equity ratio"],
    "Free Cash Flows per Share": ["free cash flows per share", "free cash flow per share", "fcf per share", "fcf share"],
    "Free Cash Flows per Sale": ["free cash flows per sale", "free cash flow per sales", "free cash flow per sale", "fcf sales", "fcf per sales"],
    "Free Cash Flows per CFO": ["free cash flows per cfo", "free cash flow per cfo", "fcf cfo"],
    "ROIC": ["roic", "cash return on invested capital", "return on invested capital"],
    "Inventory Turnover Ratio": ["inventory turnover ratio", "inventory turnover", "inv turnover"],
    "Days Receivable Outstanding": ["days receivable outstanding", "days sales outstanding", "dso", "dro"],
    "Days Sales of Inventory": ["days sales of inventory", "days sales in inventory", "days inventory outstanding", "dsi"],
    "Days Payable Outstanding": ["days payable outstanding", "days of payables outstanding", "dpo"],
    "Cash Conversion Cycle": ["cash conversion cycle", "ccc"],
    "T-Bills": ["t bill", "t bills", "t-bill", "treasury bill yield", "treasury yield"],
}


def _numbers_from_screenshot_line(line: str) -> List[float]:
    """Extract display-style numeric values from OCR/manual screenshot text.

    Period markers such as 3Y / 5Y are removed first so the parser does not
    accidentally treat the period label itself as the metric value.
    """
    cleaned = re.sub(r"\b(?:3|5)\s*(?:y|yr|year)s?\b", " ", str(line or ""), flags=re.I)
    cleaned = re.sub(r"\b(?:three|five)\s+year(?:s)?\b", " ", cleaned, flags=re.I)
    raw = re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?%?", cleaned)
    out: List[float] = []
    for token in raw:
        token = token.replace(",", "").replace("%", "")
        try:
            out.append(float(token))
        except Exception:
            continue
    return out


def _match_screenshot_metric_alias(text: str) -> Optional[str]:
    """Return canonical screenshot metric name when the line/text looks like a known metric."""
    key = _normalize_metric_key(text)
    if not key:
        return None
    for canonical, aliases in SCREENSHOT_METRIC_ALIASES.items():
        alias_keys = {_normalize_metric_key(alias) for alias in aliases + [canonical]}
        if any(alias_key and alias_key in key for alias_key in alias_keys):
            return canonical
    return None


def _parse_metric_line(line: str, canonical: str, parsed: Dict[str, float]) -> bool:
    """Parse one OCR/manual line that contains both a metric label and numeric value(s)."""
    nums = _numbers_from_screenshot_line(line)
    if not nums:
        return False
    period_3y = bool(re.search(r"\b3\s*(?:y|yr|year)s?\b|\bthree\s+year", line, flags=re.I))
    period_5y = bool(re.search(r"\b5\s*(?:y|yr|year)s?\b|\bfive\s+year", line, flags=re.I))
    if period_3y and period_5y and len(nums) >= 2:
        parsed[f"{canonical} 3Y"] = nums[-2]
        parsed[f"{canonical} 5Y"] = nums[-1]
    elif period_3y:
        parsed[f"{canonical} 3Y"] = nums[-1]
    elif period_5y:
        parsed[f"{canonical} 5Y"] = nums[-1]
    else:
        parsed[canonical] = nums[-1]
    return True


def parse_screenshot_metric_text(text: str) -> Dict[str, float]:
    """
    Best-effort parser for OCR/copied screenshot text.

    It supports:
      - same-line values: "EV/EBITDA 7.2"
      - 3Y/5Y values: "CCC 3Y 48.2 5Y 55.1"
      - split OCR rows: metric label on one line, numeric value on the next line
      - split OCR columns: a metric line followed by several short/noisy numeric lines

    Returned keys are column-like names the fundamental engine can consume.
    """
    parsed: Dict[str, float] = {}
    if not text or not str(text).strip():
        return parsed

    raw_lines = [ln.strip() for ln in str(text).replace("\r", "\n").split("\n") if ln.strip()]
    if not raw_lines:
        return parsed

    # Pass 1: direct same-line rows.
    for line in raw_lines:
        canonical = _match_screenshot_metric_alias(line)
        if canonical:
            _parse_metric_line(line, canonical, parsed)

    # Pass 2: OCR often puts the metric name on one line and the value on the next.
    for idx, line in enumerate(raw_lines):
        canonical = _match_screenshot_metric_alias(line)
        if not canonical:
            continue
        # If Pass 1 already extracted a same-line value, keep it unless a period value is still missing.
        if _numbers_from_screenshot_line(line):
            continue
        lookahead = raw_lines[idx + 1: idx + 4]
        value_line = None
        for candidate in lookahead:
            # Stop if another metric starts before we see a number.
            if _match_screenshot_metric_alias(candidate):
                break
            if _numbers_from_screenshot_line(candidate):
                value_line = candidate
                break
        if value_line is None:
            continue
        combined = f"{line} {value_line}"
        _parse_metric_line(combined, canonical, parsed)

    # Pass 3: compact table OCR sometimes creates rows like:
    # "Cash Conversion Cycle" / "3Y" / "48.2" / "5Y" / "55.1".
    for idx, line in enumerate(raw_lines):
        canonical = _match_screenshot_metric_alias(line)
        if not canonical:
            continue
        window = " ".join(raw_lines[idx: idx + 7])
        if (re.search(r"\b3\s*(?:y|yr|year)s?\b", window, flags=re.I)
                and re.search(r"\b5\s*(?:y|yr|year)s?\b", window, flags=re.I)):
            _parse_metric_line(window, canonical, parsed)

    return parsed



SARMAAYA_SCREENSHOT_PERIODS = ["TTM", "2025", "2024", "2023", "2022", "2021"]

SARMAAYA_CATEGORY_ROW_ALIASES: Dict[str, Dict[str, List[str]]] = {
    "growth": {
        "Net Profit Series": ["net profit cagr", "net profit"],
        "EPS Series": ["eps"],
        "Operating Profit Series": ["opg cagr operating", "operating profit cagr", "operating profit"],
        "Revenue Series": ["revenue cagr", "revenue", "sales"],
    },
    "valuation": {
        "PE Ratio": ["price to earnings", "price to earning", "p e ratio", "pe ratio"],
        "PEG Ratio": ["peg ratio"],
        "Earnings Yield": ["earning yield", "earnings yield"],
        "PB Ratio": ["price to book ratio", "price to book", "pb ratio"],
        "Graham's Formula": ["graham value", "graham formula"],
        "PS Ratio": ["price to sales", "price sales", "ps ratio"],
        "Div. Yield": ["dividend yield", "div yield"],
        "EV over EBITDA": ["ev ebitda", "ev/ebitda", "ev over ebitda"],
    },
    "stability": {
        "Oper. Margin": ["operating margins", "operating margin", "oper margin"],
        "Profit Margin": ["net margin", "profit margin"],
        "Tax Ratio": ["tax rate", "tax ratio", "effective tax rate"],
        "Current Ratio": ["current ratio"],
        "Total Debt Series": ["total debt"],
        "Debt / Equity": ["debt to equity", "debt equity"],
        "Int. Cov.": ["interest coverage ratio", "interest coverage", "interest cover"],
        "Cash Flow from Operation Series": ["cash flow from operation", "cash flow from operations", "operating cash flow"],
        "Net Change in Cash": ["net change in cash", "change in cash"],
        "CCFO / CPAT Pair": ["ccfo vs cpat", "ccfo / cpat", "ccfo cpat"],
        "ROE": ["roe %", "roe", "return on equity"],
        "Net Fixed Asset Turnover Series": ["fixed asset turnover", "net fixed asset turnover"],
    },
    "inventory": {
        "Inventory Turnover Ratio Series": ["inventory turnover ratio", "inventory turnover"],
        "Days Receivable Outstanding Series": ["day receivable outstanding", "days receivable outstanding", "days sales outstanding"],
        "Days Sales of Inventory Series": ["day sales of inventory", "days sales of inventory", "days sales in inventory"],
        "Days Payable Outstanding Series": ["days payable outstanding", "days of payables outstanding", "day payable outstanding"],
        "Cash Conversion Cycle Series": ["cash conversion cycle"],
    },
    "cashflow": {
        "Free Cash Flows per Share Pair Series": ["free cash flow per share", "free cash flows per share", "fcf per share"],
        "Free Cash Flows per Sale": ["free cash flow per sale", "free cash flow per sales", "free cash flows per sale"],
        "Free Cash Flows per CFO Series": ["free cash flow per cfo", "free cash flows per cfo", "fcf per cfo"],
        "ROIC": ["cash return on invested capital", "return on invested capital", "roic"],
    },
}


def _ocr_cell_number(token: str) -> Optional[float]:
    """Parse one OCR cell into a float, keeping common Sarmaaya screenshot OCR quirks manageable."""
    if token is None:
        return None
    raw = str(token).strip()
    if not raw or raw in {"-", "–", "—"}:
        return None
    raw = raw.replace("~", "-").replace("−", "-")
    raw = raw.replace(":", ".")
    # Sarmaaya screenshots are decimals without thousands separators, but OCR
    # sometimes converts a decimal dot to a comma, e.g. 44.34 -> 44,34.
    # Preserve that common case; otherwise treat commas as thousands separators.
    if "," in raw and "." not in raw and re.fullmatch(r"[-+]?\d+,\d{1,2}", raw):
        raw = raw.replace(",", ".")
    else:
        raw = raw.replace(",", "")
    raw = re.sub(r"^\(([-+]?\d+(?:\.\d+)?)\)$", r"\1", raw)
    # OCR sometimes turns a standalone zero into O/o variants.
    if re.fullmatch(r"[oO]{1,2}", raw):
        raw = "0"
    try:
        return float(raw)
    except Exception:
        return None


def _ocr_pair_or_number(token: str) -> Any:
    raw = str(token or "").strip()
    if "/" in raw:
        left, right = raw.split("/", 1)
        left_n, right_n = _ocr_cell_number(left), _ocr_cell_number(right)
        if left_n is None and right_n is None:
            return None
        return (left_n, right_n)
    return _ocr_cell_number(raw)


def _sarmaaya_tail_tokens(line: str) -> List[str]:
    """Extract the six visual table cells from a Sarmaaya OCR row."""
    # Normalize common OCR substitutes only in the row-tail scanner.
    cleaned = str(line or "").replace("~", "-").replace("−", "-")
    cleaned = re.sub(r"\b(?:oO|OO|O|o)\b", "0", cleaned)
    # Put numeric/negative-number matches before the standalone dash match so
    # values such as -46.85 and -596.50/60.45 stay in one cell.
    pattern = r"(?:[-+]?\d[\d,]*(?:[\.:]\d+)?(?:/[-+]?\d[\d,]*(?:[\.:]\d+)?)?|[–—]|(?<!\d)-(?!\d))"
    return re.findall(pattern, cleaned)


def _line_matches_alias(line: str, aliases: List[str]) -> bool:
    line_key = _normalize_metric_key(line)
    if not line_key:
        return False
    for alias in aliases:
        alias_key = _normalize_metric_key(alias)
        if alias_key and alias_key in line_key:
            return True
    return False


def _is_period_header_line(line: str) -> bool:
    """True for copied-table header fragments such as TTM / 2025 / 2024."""
    normalized = re.sub(r"\s+", "", str(line or "").upper())
    return normalized in {"TTM", "2025", "2024", "2023", "2022", "2021", "RATIOS"}


def _collect_sarmaaya_row_tokens(lines: List[str], start_index: int, aliases_for_category: Dict[str, List[str]]) -> List[str]:
    """Collect up to six Sarmaaya cell tokens from one row.

    Sarmaaya data can arrive in two practical formats:
      1) OCR/screenshot text where metric + all numeric cells are on one line.
      2) Browser-copied table text where the metric is on one line and its TTM/annual
         cells appear on following lines or are separated with tabs.

    This helper accepts both without relying on Tesseract output style.
    """
    tokens = _sarmaaya_tail_tokens(lines[start_index])
    if len(tokens) >= 6:
        return tokens[-6:]

    # Gather continuation cells until the next recognizable metric row appears.
    collected = list(tokens)
    flat_aliases = [alias for aliases in aliases_for_category.values() for alias in aliases]
    for candidate in lines[start_index + 1: start_index + 16]:
        if _is_period_header_line(candidate):
            continue
        if any(_line_matches_alias(candidate, [alias]) for alias in flat_aliases):
            break
        continuation_tokens = _sarmaaya_tail_tokens(candidate)
        if not continuation_tokens:
            continue
        # Skip bare table year fragments that can be captured as numeric tokens.
        cleaned = []
        for tok in continuation_tokens:
            tok_key = str(tok).strip()
            if tok_key in {"2025", "2024", "2023", "2022", "2021"} and len(continuation_tokens) == 1:
                continue
            cleaned.append(tok)
        collected.extend(cleaned)
        if len(collected) >= 6:
            break
    return collected[-6:] if len(collected) > 6 else collected


def parse_sarmaaya_category_table_text(text: str, category: str) -> List[Dict[str, Any]]:
    """
    Parse one Sarmaaya category table into a structured six-period table.

    Supported inputs:
      - OCR text from the 5 Sarmaaya category screenshots.
      - Browser-copied Sarmaaya table text pasted directly from the site.

    Expected logical table shape:
      Ratios | TTM | 2025 | 2024 | 2023 | 2022 | 2021
    """
    rows: List[Dict[str, Any]] = []
    category_key = str(category or "").strip().lower()
    alias_map = SARMAAYA_CATEGORY_ROW_ALIASES.get(category_key, {})
    if not text or not alias_map:
        return rows

    # Tabs and repeated spaces are common when copying tables from the browser.
    normalized_text = str(text).replace("\r", "\n").replace("\t", " ")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in normalized_text.split("\n") if ln.strip()]
    seen = set()
    for idx, line in enumerate(lines):
        for source_metric, aliases in alias_map.items():
            if source_metric in seen or not _line_matches_alias(line, aliases):
                continue
            tokens = _collect_sarmaaya_row_tokens(lines, idx, alias_map)
            if not tokens:
                continue
            # Inventory rows commonly show '-' for TTM followed by 5 annual values.
            if len(tokens) == 5 and category_key == "inventory":
                tokens = ["-"] + tokens
            # Copied tables for annual-only rows may also omit TTM outside inventory.
            # Keep alignment conservative by padding missing tail cells, not by guessing.
            while len(tokens) < 6:
                tokens.append("-")
            values = [_ocr_pair_or_number(tok) for tok in tokens[:6]]
            # Require at least one numeric/pair value; this prevents a pure header block
            # from becoming an apparent metric row.
            if not any(v is not None for v in values):
                continue
            row = {"Category": category_key.title(), "Source Metric": source_metric}
            for period, value in zip(SARMAAYA_SCREENSHOT_PERIODS, values):
                row[period] = value
            rows.append(row)
            seen.add(source_metric)
            break
    return rows


def parse_sarmaaya_main_snapshot_text(text: str) -> Dict[str, float]:
    """Parse Sarmaaya's main stock snapshot screenshot OCR text.

    The user's sixth screenshot contains a hero summary panel with values such as
    intrinsic value, margin of safety, Sarmaaya score, and aggressive rank.  This
    parser is deliberately conservative: it extracts those values only when the
    label block is present and the trailing number sequence is recoverable.
    """
    raw = str(text or "").strip()
    if not raw:
        return {}

    cleaned = raw.replace("\r", "\n")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    lower = cleaned.lower()
    out: Dict[str, float] = {}

    def put(key: str, val: Optional[str]) -> None:
        if val is None:
            return
        num = _ocr_cell_number(str(val).replace("%", ""))
        if num is not None and not np.isnan(float(num)):
            out[key] = float(num)

    # Narrative sentence on the page is usually OCR-friendly.
    m = re.search(r"share price today is\s*(?:pkr)?\s*([\d,]+(?:\.\d+)?)", lower, flags=re.I)
    if m:
        put("Sarmaaya Current Price", m.group(1))
    m = re.search(r"volume traded .*? today is\s*([\d,]+)", lower, flags=re.I)
    if m:
        put("Sarmaaya Volume Today", m.group(1))
    m = re.search(r"price change is\s*([-+]?\d[\d,]*(?:\.\d+)?)\s*\(([-+]?\d[\d,]*(?:\.\d+)?)%\)", lower, flags=re.I)
    if m:
        put("Sarmaaya Price Change", m.group(1))
        put("Sarmaaya Price Change %", m.group(2))
    m = re.search(r"high price is\s*(?:pkr)?\s*([\d,]+(?:\.\d+)?)", lower, flags=re.I)
    if m:
        put("Sarmaaya High Price", m.group(1))
    m = re.search(r"low price is\s*(?:pkr)?\s*([\d,]+(?:\.\d+)?)", lower, flags=re.I)
    if m:
        put("Sarmaaya Low Price", m.group(1))

    # Hero summary cards: extract the value sequence that follows the labels.
    label_idx = -1
    label_candidates = [
        "intrinsic value",
        "margin of safety",
        "sarmaaya score",
        "sarmaaya aggressive",
    ]
    for label in label_candidates:
        idx = lower.find(label)
        if idx >= 0:
            label_idx = idx if label_idx < 0 else min(label_idx, idx)
    if label_idx >= 0:
        tail = cleaned[label_idx:]
        # Remove numeric noise embedded in common card labels, then focus on the tail.
        nums = re.findall(r"[-+]?\d[\d,]*(?:\.\d+)?", tail)
        values = []
        for token in nums:
            num = _ocr_cell_number(token)
            if num is not None:
                values.append(float(num))
        # In the provided Sarmaaya layout, the final four values are:
        # Intrinsic Value, Margin of Safety %, Score, Aggressive Rank.
        if len(values) >= 4:
            card_vals = values[-4:]
            out["Sarmaaya Intrinsic Value"] = card_vals[0]
            out["Sarmaaya Margin of Safety %"] = card_vals[1]
            out["Sarmaaya Score"] = card_vals[2]
            out["Sarmaaya Aggressive Rank"] = card_vals[3]

    return out


def _period_value(row: Dict[str, Any], period: str, *, pair_ratio: bool = False, pair_index: Optional[int] = None) -> Optional[float]:
    value = row.get(period)
    if isinstance(value, tuple):
        left, right = value
        if pair_index == 0:
            return left
        if pair_index == 1:
            return right
        if pair_ratio:
            if left is None or right in (None, 0):
                return None
            return left / right
        return None
    if pair_index is not None:
        return None
    if value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _mean_available(values: List[Optional[float]]) -> Optional[float]:
    nums = [float(v) for v in values if v is not None and not np.isnan(float(v))]
    return float(np.mean(nums)) if nums else None


def _series_average(
    row: Dict[str, Any],
    periods: List[str],
    *,
    pair_ratio: bool = False,
    pair_index: Optional[int] = None,
) -> Optional[float]:
    return _mean_available([
        _period_value(row, period, pair_ratio=pair_ratio, pair_index=pair_index)
        for period in periods
    ])


def _latest_value(row: Dict[str, Any], *, pair_ratio: bool = False, pair_index: Optional[int] = None) -> Optional[float]:
    for period in ["TTM", "2025"]:
        value = _period_value(row, period, pair_ratio=pair_ratio, pair_index=pair_index)
        if value is not None and not np.isnan(float(value)):
            return float(value)
    return None


def _cagr_percent(end_value: Optional[float], start_value: Optional[float], years: int = 4) -> Optional[float]:
    if end_value is None or start_value is None or years <= 0:
        return None
    if start_value <= 0 or end_value < 0:
        return None
    try:
        return float(((end_value / start_value) ** (1 / years) - 1) * 100)
    except Exception:
        return None


def derive_sarmaaya_screenshot_overrides(rows: List[Dict[str, Any]]) -> Dict[str, float]:
    """
    Convert parsed Sarmaaya category tables into metric/value overrides consumed by
    the 33-indicator Fundamental Check engine.
    """
    if not rows:
        return {}
    by_metric = {str(row.get("Source Metric", "")).strip(): row for row in rows}
    out: Dict[str, float] = {}

    def put(metric: str, value: Optional[float]) -> None:
        if value is None:
            return
        try:
            value_num = float(value)
        except Exception:
            return
        if np.isnan(value_num) or np.isinf(value_num):
            return
        out[metric] = value_num

    # Growth: derive percentage growth from annual 2021 -> 2025 series.
    revenue = by_metric.get("Revenue Series")
    op = by_metric.get("Operating Profit Series")
    net = by_metric.get("Net Profit Series")
    eps = by_metric.get("EPS Series")
    if revenue:
        put("Sales Growth", _cagr_percent(_period_value(revenue, "2025"), _period_value(revenue, "2021")))
    if op:
        put("Operating Profit", _cagr_percent(_period_value(op, "2025"), _period_value(op, "2021")))
    if net:
        put("Net Profit", _cagr_percent(_period_value(net, "2025"), _period_value(net, "2021")))
    if eps:
        put("EPS Growth 3Y", _series_average(eps, ["2025", "2024", "2023"]))
        put("EPS Growth 5Y", _series_average(eps, ["2025", "2024", "2023", "2022", "2021"]))

    # Valuation / direct threshold values.
    for source_metric, target_metric in {
        "PE Ratio": "PE Ratio",
        "PEG Ratio": "PEG Ratio",
        "Earnings Yield": "Earnings Yield",
        "PB Ratio": "PB Ratio",
        "Graham's Formula": "Graham's Formula",
        "PS Ratio": "PS Ratio",
        "Div. Yield": "Div. Yield",
        "EV over EBITDA": "EV over EBITDA",
        "Oper. Margin": "Oper. Margin",
        "Profit Margin": "Profit Margin",
        "Tax Ratio": "Tax Ratio",
        "Current Ratio": "Current Ratio",
        "Debt / Equity": "Debt / Equity",
        "Int. Cov.": "Int. Cov.",
        "Net Change in Cash": "Net Change in Cash",
        "ROE": "ROE",
        "Free Cash Flows per Sale": "Free Cash Flows per Sale",
        "ROIC": "ROIC",
    }.items():
        row = by_metric.get(source_metric)
        if row:
            put(target_metric, _latest_value(row))

    # Stability manual comparisons.
    total_debt = by_metric.get("Total Debt Series")
    cfo = by_metric.get("Cash Flow from Operation Series")
    ccfo_pair = by_metric.get("CCFO / CPAT Pair")
    fat = by_metric.get("Net Fixed Asset Turnover Series")
    if total_debt:
        put("Total Debt 3Y", _series_average(total_debt, ["2025", "2024", "2023"]))
        put("Total Debt 5Y", _series_average(total_debt, ["2025", "2024", "2023", "2022", "2021"]))
    # Prefer the CCFO side of the CCFO/CPAT pair row for CFO averages when it is
    # available.  In the Sarmaaya screenshots it repeats the same CFO series and
    # OCR usually preserves decimals there more reliably than in the standalone CFO row.
    if ccfo_pair:
        put("Cash Flow from Operation 3Y", _series_average(ccfo_pair, ["2025", "2024", "2023"], pair_index=0))
        put("Cash Flow from Operation 5Y", _series_average(ccfo_pair, ["2025", "2024", "2023", "2022", "2021"], pair_index=0))
    elif cfo:
        put("Cash Flow from Operation 3Y", _series_average(cfo, ["2025", "2024", "2023"]))
        put("Cash Flow from Operation 5Y", _series_average(cfo, ["2025", "2024", "2023", "2022", "2021"]))
    if fat:
        put("Net Fixed Asset Turnover 3Y", _series_average(fat, ["2025", "2024", "2023"]))
        put("Net Fixed Asset Turnover 5Y", _series_average(fat, ["2025", "2024", "2023", "2022", "2021"]))

    # CCFO vs CPAT direct manual comparison from TTM, falling back to 2025.
    ccfo_pair = by_metric.get("CCFO / CPAT Pair")
    if ccfo_pair:
        put("CCFO", _latest_value(ccfo_pair, pair_index=0))
        put("CPAT", _latest_value(ccfo_pair, pair_index=1))

    # Free cash-flow series rules.
    fcf_share = by_metric.get("Free Cash Flows per Share Pair Series")
    fcf_cfo = by_metric.get("Free Cash Flows per CFO Series")
    if fcf_share:
        put("Free Cash Flows per Share 3Y", _series_average(fcf_share, ["2025", "2024", "2023"], pair_ratio=True))
        put("Free Cash Flows per Share 5Y", _series_average(fcf_share, ["2025", "2024", "2023", "2022", "2021"], pair_ratio=True))
        put("FCF / Share", _latest_value(fcf_share, pair_ratio=True))
    if fcf_cfo:
        put("Free Cash Flows per CFO 3Y", _series_average(fcf_cfo, ["2025", "2024", "2023"]))
        put("Free Cash Flows per CFO 5Y", _series_average(fcf_cfo, ["2025", "2024", "2023", "2022", "2021"]))

    # Inventory / efficiency manual comparisons.
    for source_metric, target_base in {
        "Inventory Turnover Ratio Series": "Inventory Turnover Ratio",
        "Days Receivable Outstanding Series": "Days Receivable Outstanding",
        "Days Sales of Inventory Series": "Days Sales of Inventory",
        "Days Payable Outstanding Series": "Days Payable Outstanding",
        "Cash Conversion Cycle Series": "Cash Conversion Cycle",
    }.items():
        row = by_metric.get(source_metric)
        if row:
            put(f"{target_base} 3Y", _series_average(row, ["2025", "2024", "2023"]))
            put(f"{target_base} 5Y", _series_average(row, ["2025", "2024", "2023", "2022", "2021"]))

    return out


def _candidate_tesseract_paths(user_path: Optional[str] = None) -> List[str]:
    """Return likely Tesseract executables on Windows/Linux/macOS."""
    candidates: List[str] = []
    if user_path and str(user_path).strip():
        candidates.append(str(user_path).strip().strip('"'))
    path_hit = shutil.which("tesseract")
    if path_hit:
        candidates.append(path_hit)
    candidates.extend([
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        "/usr/bin/tesseract",
        "/usr/local/bin/tesseract",
        "/opt/homebrew/bin/tesseract",
    ])
    deduped: List[str] = []
    for candidate in candidates:
        if candidate and candidate not in deduped:
            deduped.append(candidate)
    return deduped


def configure_tesseract_path(user_path: Optional[str] = None) -> Optional[str]:
    """Configure pytesseract to an available Tesseract executable and return that path."""
    try:
        import pytesseract
    except Exception:
        return None
    for candidate in _candidate_tesseract_paths(user_path):
        try:
            if os.path.exists(candidate) or shutil.which(candidate):
                pytesseract.pytesseract.tesseract_cmd = candidate
                # Force a tiny version call so bad paths are rejected now.
                _ = pytesseract.get_tesseract_version()
                return candidate
        except Exception:
            continue
    return None


def check_tesseract_ocr_status(user_path: Optional[str] = None) -> Dict[str, Any]:
    """Report whether screenshot OCR can run locally without hiding the reason."""
    status: Dict[str, Any] = {
        "available": False,
        "path": None,
        "message": "",
    }
    try:
        import pytesseract  # noqa: F401
    except Exception:
        status["message"] = "Python package pytesseract is not installed. Install requirements.txt first."
        return status
    configured = configure_tesseract_path(user_path)
    if configured:
        status.update({
            "available": True,
            "path": configured,
            "message": f"Tesseract OCR is available: {configured}",
        })
    else:
        status["message"] = (
            "Tesseract OCR application was not found. Install Tesseract-OCR on Windows "
            "or paste its executable path, for example C:\\Program Files\\Tesseract-OCR\\tesseract.exe."
        )
    return status


def ocr_sarmaaya_screenshot_image(image: Any, tesseract_cmd: Optional[str] = None) -> str:
    """OCR preprocessing tuned for Sarmaaya 5-category ratio-table screenshots."""
    try:
        from PIL import ImageOps, ImageFilter, ImageEnhance
        import pytesseract
        configured = configure_tesseract_path(tesseract_cmd)
        if not configured:
            return ""
        if hasattr(image, "convert"):
            rgb = image.convert("RGB")
        else:
            return ""
        # These screenshots are wide tables with small but crisp text.  Upscale,
        # sharpen, and raise contrast slightly before Tesseract reads the rows.
        scale = 3 if rgb.width < 1200 else 2
        upscaled = rgb.resize((rgb.width * scale, rgb.height * scale))
        prepared = ImageOps.grayscale(upscaled)
        prepared = ImageEnhance.Contrast(prepared).enhance(1.35)
        prepared = prepared.filter(ImageFilter.SHARPEN)
        text = pytesseract.image_to_string(prepared, config="--psm 6") or ""
        return text.strip()
    except Exception:
        return ""


def apply_uploaded_indicator_overrides(
    fdf: pd.DataFrame,
    symbol_col: str,
    overrides_by_symbol: Optional[Dict[str, Dict[str, Any]]] = None,
) -> pd.DataFrame:
    """Overlay user-approved screenshot/manual values into the fundamentals frame."""
    if not overrides_by_symbol:
        return fdf
    df = fdf.copy()
    normalized_map = {str(k).upper().strip(): v for k, v in overrides_by_symbol.items() if isinstance(v, dict)}
    if not normalized_map:
        return df

    symbol_series = df[symbol_col].astype(str).str.upper().str.strip()
    for sym, values in normalized_map.items():
        mask = symbol_series == sym
        if not mask.any():
            continue
        for metric, raw_value in values.items():
            metric = str(metric or "").strip()
            if not metric:
                continue
            value = safe_float(raw_value)
            if np.isnan(value):
                continue
            existing_col = find_column(df, [metric])
            col = existing_col if existing_col is not None else metric
            if col not in df.columns:
                df[col] = np.nan
            # Screenshot-derived values are numeric. Uploaded CSVs can load metric
            # columns as pandas string dtype, and assigning a float directly into a
            # string column raises: "Invalid value ... for dtype 'str'". Normalize
            # only the target metric column to numeric before inserting the override.
            # Non-numeric placeholders such as blanks, dashes, or "N/A" become NaN,
            # which is the expected representation for missing ratio values.
            # Force float dtype, not merely "numeric".  If every existing value
            # happens to be whole numbers, pd.to_numeric can preserve int64 and
            # pandas will reject a decimal override such as 0.05 with:
            #   Invalid value '0.05' for dtype 'int64'
            # Screenshot-derived fundamentals often contain decimal ratios, so
            # this target column must support floats before assignment.
            df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
            df.loc[mask, col] = float(value)
    return df

def find_column(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    if df is None or df.empty: return None
    lookup = {str(c).strip().lower(): c for c in df.columns}
    for name in candidates:
        key = str(name).strip().lower()
        if key in lookup: return lookup[key]
    def clean(s): return re.sub(r'[^a-z0-9]+', ' ', str(s).lower()).strip()
    cleaned_cols = {clean(c): c for c in df.columns}
    for name in candidates:
        n = clean(name)
        if n in cleaned_cols: return cleaned_cols[n]
    for c in df.columns:
        cc = clean(c)
        cc_tokens = [t for t in cc.split() if t]
        for name in candidates:
            n = clean(name)
            n_tokens = [t for t in n.split() if t]
            if not n:
                continue
            if n in cc or cc in n:
                # Avoid unsafe one-token partial matches such as:
                #   "EBITDA" matching "EV over EBITDA"
                #   "Free Cash Flow" matching "Free Cash Flows per Sale"
                # Exact matches were already handled above, so partial matches should remain fairly specific.
                shorter = min(len(cc_tokens), len(n_tokens))
                shared = len(set(cc_tokens) & set(n_tokens))
                if shorter >= 2 and shared >= shorter:
                    return c
    return None

def _symbols_from_text(text: str) -> List[str]:
    tokens = re.findall(r'\b[A-Z][A-Z0-9]{1,12}\b', text.upper())
    bad = {'SELECT','SYMBOL','SECTOR','PSX','DATA','PORTAL','PAKISTAN','STOCK','EXCHANGE','LIMITED','DISCLAIMER','TERMS','LEGAL','NOTICE'}
    out, seen = [], set()
    for t in tokens:
        if t not in bad and t not in seen:
            seen.add(t); out.append(t)
    return out

@lru_cache(maxsize=1)
def fetch_psx_listed_symbols() -> List[str]:
    r = requests.get('https://dps.psx.com.pk/listings', headers={'User-Agent':'Mozilla/5.0'}, timeout=30)
    r.raise_for_status(); html = r.text.upper(); idx = html.find('SELECT SYMBOL')
    symbols = _symbols_from_text(html[idx:idx+25000] if idx != -1 else html)
    if len(symbols) < 100: raise ValueError('Could not parse enough symbols')
    return symbols

def get_all_psx_symbols(limit: int = 520) -> List[str]:
    try: syms = fetch_psx_listed_symbols()
    except Exception: syms = _symbols_from_text(FALLBACK_ALL_PSX_SYMBOLS_TEXT)
    return syms[:int(limit)] if limit else syms

def convert_google_link_to_download_url(url: str) -> str:
    url=(url or '').strip()
    if 'docs.google.com/spreadsheets' in url:
        sm = re.search(r'/spreadsheets/d/([a-zA-Z0-9-_]+)', url); gm = re.search(r'[#&?]gid=([0-9]+)', url)
        if sm: return f"https://docs.google.com/spreadsheets/d/{sm.group(1)}/export?format=csv&gid={gm.group(1) if gm else '0'}"
    fm = re.search(r'/file/d/([a-zA-Z0-9-_]+)', url)
    if fm: return f"https://drive.google.com/uc?export=download&id={fm.group(1)}"
    im = re.search(r'[?&]id=([a-zA-Z0-9-_]+)', url)
    if 'drive.google.com' in url and im: return f"https://drive.google.com/uc?export=download&id={im.group(1)}"
    return url

def read_table_from_public_link(url: str) -> pd.DataFrame:
    dl = convert_google_link_to_download_url(url)
    r = requests.get(dl, headers={'User-Agent':'Mozilla/5.0'}, timeout=40); r.raise_for_status()
    content = r.content; ctype = r.headers.get('Content-Type','').lower()
    if b'<!DOCTYPE html' in content[:300] or b'<html' in content[:500].lower():
        raise ValueError("Link returned HTML, not data. Share as 'Anyone with the link can view'.")
    if 'text/csv' in ctype or 'export?format=csv' in dl: return pd.read_csv(BytesIO(content))
    try: return pd.read_excel(BytesIO(content))
    except Exception: return pd.read_csv(BytesIO(content))


def load_embedded_36_indicator_rules() -> pd.DataFrame:
    path = Path(__file__).with_name("embedded_36_indicator_rules.csv")
    if path.exists():
        return pd.read_csv(path)
    return create_36_indicator_rules_template()


def _split_manual_compare_columns(text: str) -> List[str]:
    text = str(text or "").strip()
    parts = re.split(r"\s*/\s*|\s+vs\s+|\s+VS\s+", text)
    return [p.strip() for p in parts if p.strip()]


def _manual_compare_column_candidates(base_name: str):
    """
    Return likely 3Y/5Y column names for rules that compare 3-year vs 5-year values.

    The user's fundamentals sheet uses practical labels such as:
      - EPS Growth 3Y / EPS Growth 5Y
      - Debt Growth (3Y) / Debt Growth (5Y)
    rather than only "EPS 3Y" or "Total Debt 3Y".  These aliases make the bot match
    the actual file structure instead of incorrectly marking available comparisons as Missing.
    """
    base = str(base_name or "").strip()
    if not base:
        return [], []

    left_candidates = [
        f"{base} 3Y", f"{base} 3Y Avg", f"{base} (3Y)", f"{base} (3Y Avg)",
        f"3Y {base}", f"3Y Avg {base}", f"{base}_3Y", f"{base}_3Y_AVG",
        f"{base} - 3Y", f"{base} 3 Year", f"{base} 3-Year", f"{base} Three Year",
    ]
    right_candidates = [
        f"{base} 5Y", f"{base} 5Y Avg", f"{base} (5Y)", f"{base} (5Y Avg)",
        f"5Y {base}", f"5Y Avg {base}", f"{base}_5Y", f"{base}_5Y_AVG",
        f"{base} - 5Y", f"{base} 5 Year", f"{base} 5-Year", f"{base} Five Year",
    ]

    key = _normalize_metric_key(base)
    alias_pairs = {
        # Explicitly match the user's uploaded fundamentals header.
        "eps": (
            ["EPS Growth 3Y", "EPS Growth (3Y)", "EPS Growth 3-Year", "3Y EPS Growth"],
            ["EPS Growth 5Y", "EPS Growth (5Y)", "EPS Growth 5-Year", "5Y EPS Growth"],
        ),
        "total debt": (
            ["Debt Growth (3Y)", "Debt Growth 3Y", "Debt Growth 3-Year", "3Y Debt Growth", "Total Debt Growth (3Y)"],
            ["Debt Growth (5Y)", "Debt Growth 5Y", "Debt Growth 5-Year", "5Y Debt Growth", "Total Debt Growth (5Y)"],
        ),
        # Common alternatives for other 3Y/5Y compare rules, used only when those columns exist.
        "cash flow from operation": (
            ["Operating CF 3Y", "Operating CF (3Y)", "CFO 3Y", "CFO (3Y)", "Cash Flow from Operation 3Y", "Cash Flow from Operations 3Y"],
            ["Operating CF 5Y", "Operating CF (5Y)", "CFO 5Y", "CFO (5Y)", "Cash Flow from Operation 5Y", "Cash Flow from Operations 5Y"],
        ),
        "net fixed asset turnover": (
            ["Asset Turnover 3Y", "Asset Turnover (3Y)", "Net Fixed Asset Turnover 3Y", "Net Fixed Asset Turnover (3Y)"],
            ["Asset Turnover 5Y", "Asset Turnover (5Y)", "Net Fixed Asset Turnover 5Y", "Net Fixed Asset Turnover (5Y)"],
        ),
        "free cash flows per share": (
            ["FCF / Share 3Y", "FCF / Share (3Y)", "FCF per Share 3Y", "Free Cash Flows per Share 3Y"],
            ["FCF / Share 5Y", "FCF / Share (5Y)", "FCF per Share 5Y", "Free Cash Flows per Share 5Y"],
        ),
        "free cash flows per cfo": (
            ["FCF / CFO 3Y", "FCF / CFO (3Y)", "FCF per CFO 3Y", "Free Cash Flows per CFO 3Y"],
            ["FCF / CFO 5Y", "FCF / CFO (5Y)", "FCF per CFO 5Y", "Free Cash Flows per CFO 5Y"],
        ),
        "inventory turnover ratio": (
            ["Inv. Turnover 3Y", "Inv Turnover 3Y", "Inventory Turnover 3Y", "Inventory Turnover Ratio 3Y"],
            ["Inv. Turnover 5Y", "Inv Turnover 5Y", "Inventory Turnover 5Y", "Inventory Turnover Ratio 5Y"],
        ),
        "days receivable outstanding": (
            ["DRO 3Y", "Days Receivable Outstanding 3Y", "Days Receivable Outstanding (3Y)"],
            ["DRO 5Y", "Days Receivable Outstanding 5Y", "Days Receivable Outstanding (5Y)"],
        ),
        "days sales of inventory": (
            ["DSI 3Y", "Days Sales of Inventory 3Y", "Days Sales of Inventory (3Y)"],
            ["DSI 5Y", "Days Sales of Inventory 5Y", "Days Sales of Inventory (5Y)"],
        ),
        "days payable outstanding": (
            ["DPO 3Y", "Days Payable Outstanding 3Y", "Days Payable Outstanding (3Y)"],
            ["DPO 5Y", "Days Payable Outstanding 5Y", "Days Payable Outstanding (5Y)"],
        ),
        "cash conversion cycle": (
            ["CCC 3Y", "Cash Conversion Cycle 3Y", "Cash Conversion Cycle (3Y)"],
            ["CCC 5Y", "Cash Conversion Cycle 5Y", "Cash Conversion Cycle (5Y)"],
        ),
    }

    if key in alias_pairs:
        extra_left, extra_right = alias_pairs[key]
        left_candidates = extra_left + left_candidates
        right_candidates = extra_right + right_candidates

    return left_candidates, right_candidates


def _manual_compare_preference(note: str) -> str:
    n = str(note or "").lower()
    good_part = n.split("bad:")[0]
    if "<" in good_part or "less" in good_part or "lower" in good_part:
        return "left_less_than_right"
    return "left_greater_than_right"


def _classify_manual_compare(left_value, right_value, preference: str):
    left = safe_float(left_value)
    right = safe_float(right_value)
    if np.isnan(left) or np.isnan(right):
        return "Missing", 0, "Manual comparison value missing/non-numeric"
    if preference == "left_less_than_right":
        if left < right:
            return "Good", 100, f"{left:g} is lower than {right:g}"
        if left == right:
            return "Average", 60, f"{left:g} is equal to {right:g}"
        return "Bad", 20, f"{left:g} is higher than {right:g}"
    if left > right:
        return "Good", 100, f"{left:g} is higher than {right:g}"
    if left == right:
        return "Average", 60, f"{left:g} is equal to {right:g}"
    return "Bad", 20, f"{left:g} is lower than {right:g}"



def _direct_data_column_candidates(indicator: str, data_col_name: str) -> List[str]:
    """Return exact/direct aliases for the user's fundamentals sheet headers."""
    key = _normalize_metric_key(indicator or data_col_name)
    candidates = [data_col_name, indicator]
    aliases = {
        "sales growth": ["Rev. Growth", "Revenue Growth", "Sales Growth"],
        "operating profit": ["Operating Profit", "Operating Profit Growth", "Operating Income Growth", "EBIT Growth"],
        "net profit": ["Net Profit", "Net Profit Growth", "Net Income Growth", "NetInc Growth 5Y", "Net Income Growth 5Y"],
        "price to earnings": ["PE Ratio", "P/E", "Price to Earnings", "Price-to-Earnings"],
        "peg ratio": ["PEG Ratio", "PEG"],
        "earning yield": ["Earnings Yield", "Earning Yield"],
        "price to book value": ["PB Ratio", "P/B", "Price to Book", "Price-to-Book"],
        "price to sales ratio": ["PS Ratio", "P/S", "P/S Ratio", "Price Sales", "Price/Sales", "Price-to-Sales Ratio"],
        "dividend yield": ["Div. Yield", "Dividend Yield"],
        "ev over ebitda": ["EV/EBITDA", "EV EBITDA", "EV over EBITDA"],
        "operating margin": ["Oper. Margin", "Operating Margin"],
        "net margin": ["Profit Margin", "Net Margin", "Net Profit Margin"],
        "interest coverage": ["Int. Cov.", "Interest Coverage"],
        "debt to equity ratio": ["Debt / Equity", "Debt to Equity", "Debt-to-Equity Ratio"],
        "current ratio": ["Current Ratio"],
        "return on equity": ["ROE", "Return on Equity"],
        "tax ratio": ["Tax Ratio"],
        "net change in cash": ["Net Change in Cash"],
        "free cash flows per sale": ["Free Cash Flows per Sale", "FCF / Sales", "FCF to Sales"],
        "free cash flows per share": ["FCF / Share", "FCF per Share", "Free Cash Flow per Share", "Free Cash Flows per Share"],
        "cash return on invested capital": ["ROIC", "Cash Return on Invested Capital"],
    }
    for alias in aliases.get(key, []):
        if alias not in candidates:
            candidates.append(alias)
    return candidates


def _looks_like_period_column(column_name: Optional[str], period: str) -> bool:
    """Protect 3Y/5Y comparisons from accidentally matching current-value columns."""
    if not column_name:
        return False
    key = _normalize_metric_key(column_name)
    period = str(period).lower().strip()
    if period == "3y":
        return bool(re.search(r"(?:^|\s)3y(?:$|\s)", key) or re.search(r"(?:^|\s)3\s*year(?:$|\s)", key))
    if period == "5y":
        return bool(re.search(r"(?:^|\s)5y(?:$|\s)", key) or re.search(r"(?:^|\s)5\s*year(?:$|\s)", key))
    return False



def normalize_price_dataframe(df: pd.DataFrame, symbol: str = '') -> pd.DataFrame:
    if df is None or df.empty: return pd.DataFrame()
    d=df.copy(); d.columns=[str(c).strip() for c in d.columns]
    mapping={'date':['date','time','timestamp','datetime','d'],'open':['open','o'],'high':['high','h'],'low':['low','l'],'close':['close','c','price','last','rate','ltp'],'volume':['volume','vol','v']}
    ren={}
    for target,cands in mapping.items():
        col=find_column(d,cands)
        if col is not None: ren[col]=target
    d=d.rename(columns=ren)
    if 'date' not in d.columns: d['date']=pd.date_range(end=pd.Timestamp.today(), periods=len(d), freq='D')
    for col in ['open','high','low','close','volume']:
        if col not in d.columns:
            if col == 'volume': d[col]=0
            elif col in ['open','high','low'] and 'close' in d.columns: d[col]=d['close']
            else: return pd.DataFrame()
        d[col]=pd.to_numeric(d[col], errors='coerce')
    d['date']=pd.to_datetime(d['date'], errors='coerce')
    if d['date'].isna().all(): d['date']=pd.date_range(end=pd.Timestamp.today(), periods=len(d), freq='D')
    d=d.dropna(subset=['close']).sort_values('date').reset_index(drop=True)
    if symbol: d['symbol']=symbol.upper()
    cols=['symbol','date','open','high','low','close','volume'] if 'symbol' in d.columns else ['date','open','high','low','close','volume']
    return d[cols]

def _parse_psx_json(js: Any, symbol: str) -> pd.DataFrame:
    payload=None
    if isinstance(js,dict):
        for k in ['data','chart','prices','results']:
            if k in js and js[k]: payload=js[k]; break
        if payload is None:
            for v in js.values():
                if isinstance(v,list) and v: payload=v; break
    elif isinstance(js,list): payload=js
    if payload is None: return pd.DataFrame()
    if isinstance(payload,list) and payload and isinstance(payload[0],dict): return normalize_price_dataframe(pd.DataFrame(payload), symbol)
    if isinstance(payload,list) and payload and isinstance(payload[0],(list,tuple)):
        rows=[]
        for item in payload:
            if len(item)>=6: rows.append({'date':item[0],'open':item[-5],'high':item[-4],'low':item[-3],'close':item[-2],'volume':item[-1]})
            elif len(item)>=3: rows.append({'date':item[0],'open':item[1],'high':item[1],'low':item[1],'close':item[1],'volume':item[2]})
        return normalize_price_dataframe(pd.DataFrame(rows), symbol)
    return pd.DataFrame()

def load_psx_data(symbol: str, interval: str='daily', timeout:int=12) -> pd.DataFrame:
    symbol=symbol.upper().strip(); endpoints=[f'https://dps.psx.com.pk/timeseries/eod/{symbol}', f'https://dps.psx.com.pk/timeseries/int/{symbol}']
    if interval=='intraday': endpoints=list(reversed(endpoints))
    errs=[]
    for url in endpoints:
        try:
            r=requests.get(url, headers={'User-Agent':'Mozilla/5.0','Accept':'application/json,text/plain,*/*'}, timeout=timeout); r.raise_for_status()
            df=_parse_psx_json(r.json(), symbol)
            if not df.empty: return df
            errs.append(url+': parsed empty')
        except Exception as e: errs.append(url+': '+str(e))
    raise RuntimeError('Could not fetch usable PSX data. '+' | '.join(errs))

def ema(s,span): return s.ewm(span=span, adjust=False).mean()
def rsi(s,period=14):
    delta=s.diff(); gain=delta.clip(lower=0); loss=-delta.clip(upper=0)
    rs=gain.rolling(period).mean()/loss.rolling(period).mean().replace(0,np.nan)
    return (100-(100/(1+rs))).fillna(50)

def add_indicators(df):
    d=df.copy().sort_values('date').reset_index(drop=True); c=d['close']; h=d['high']; l=d['low']
    d['ma20']=c.rolling(20).mean(); d['ma50']=c.rolling(50).mean(); d['ma200']=c.rolling(200).mean(); d['rsi']=rsi(c,14)
    d['ema12']=ema(c,12); d['ema26']=ema(c,26); d['macd']=d['ema12']-d['ema26']; d['macd_signal']=ema(d['macd'],9)
    d['bb_mid']=c.rolling(20).mean(); d['bb_std']=c.rolling(20).std(); d['bb_upper']=d['bb_mid']+2*d['bb_std']; d['bb_lower']=d['bb_mid']-2*d['bb_std']
    pc=c.shift(1); tr=pd.concat([(h-l),(h-pc).abs(),(l-pc).abs()],axis=1).max(axis=1)
    d['atr']=tr.rolling(14).mean(); d['support']=l.rolling(20).min(); d['resistance']=h.rolling(20).max(); d['avg_volume_20']=d['volume'].rolling(20).mean(); d['volume_ratio']=d['volume']/d['avg_volume_20'].replace(0,np.nan); d['volatility_20d']=c.pct_change().rolling(20).std()*np.sqrt(252)*100
    return d

def evaluate_signal(df, symbol, fundamentals_df=None):
    if df is None or df.empty: return {'Symbol':symbol,'Signal':'No Data','Score':0,'Reason':'No data'}
    d=add_indicators(df) if 'rsi' not in df.columns else df.copy(); x=d.iloc[-1]
    close=safe_float(x.get('close')); rv=safe_float(x.get('rsi'),50); ma20=safe_float(x.get('ma20')); ma50=safe_float(x.get('ma50')); ma200=safe_float(x.get('ma200')); macd=safe_float(x.get('macd')); macds=safe_float(x.get('macd_signal')); vr=safe_float(x.get('volume_ratio'),1); sup=safe_float(x.get('support')); res=safe_float(x.get('resistance')); atr=safe_float(x.get('atr')); vol=safe_float(x.get('volatility_20d'),0)
    score=0; reasons=[]
    if not np.isnan(ma20) and close>ma20: score+=8; reasons.append('Above MA20')
    if not np.isnan(ma50) and close>ma50: score+=8; reasons.append('Above MA50')
    if not np.isnan(ma200) and close>ma200: score+=9; reasons.append('Above MA200')
    elif np.isnan(ma200): score+=4; reasons.append('MA200 unavailable')
    if 45<=rv<=65: score+=16; reasons.append('RSI healthy')
    elif 30<=rv<45: score+=10; reasons.append('RSI recovering')
    elif 65<rv<=75: score+=8; reasons.append('RSI strong but warm')
    else: score+=4; reasons.append('RSI weak/overheated')
    if not np.isnan(macd) and not np.isnan(macds) and macd>macds: score+=12; reasons.append('MACD bullish')
    else: score+=4; reasons.append('MACD not bullish')
    if vr>=1.5: score+=14; reasons.append('Strong volume')
    elif vr>=1: score+=9; reasons.append('Normal volume')
    else: score+=4; reasons.append('Weak volume')
    if not np.isnan(sup) and close<=sup*1.05: score+=10; reasons.append('Near support')
    elif not np.isnan(res) and close>res*0.98: score+=8; reasons.append('Near breakout')
    else: score+=5
    risk='Low'
    if vol>60: risk='High'; score-=5
    elif vol>35: risk='Medium'; score-=2
    score=int(max(0,min(100,score)))
    signal='Strong Buy' if score>=80 else 'Buy / Accumulate' if score>=65 else 'Hold' if score>=50 else 'Avoid / Weak' if score>=35 else 'Sell / High Risk'
    return {'Symbol':symbol.upper(),'Close':round(close,2),'Signal':signal,'Score':score,'Risk':risk,'RSI':round(rv,1),'Volume Ratio':round(vr,2) if not np.isnan(vr) else np.nan,'Support':round(sup,2) if not np.isnan(sup) else np.nan,'Resistance':round(res,2) if not np.isnan(res) else np.nan,'Stop Loss':round(close-2*atr,2) if not np.isnan(atr) else round(close*.92,2),'Target 1':round(res,2) if not np.isnan(res) and res>close else round(close*1.08,2),'Reason':'; '.join(reasons[:8])}

def scan_symbols(symbols, interval='daily', min_rows=80, uploaded_prices=None, fundamentals_df=None):
    results=[]
    for symbol in symbols:
        symbol=symbol.strip().upper()
        try:
            if uploaded_prices is not None and not uploaded_prices.empty:
                sc=find_column(uploaded_prices,['symbol','scrip','ticker'])
                raw=uploaded_prices[uploaded_prices[sc].astype(str).str.upper().str.strip()==symbol] if sc else uploaded_prices
                df=normalize_price_dataframe(raw, symbol)
            else: df=load_psx_data(symbol, interval)
            if df.empty or len(df)<min_rows:
                results.append({'Symbol':symbol,'Signal':'No Data','Score':0,'Reason':f'Only {len(df)} rows'}); continue
            results.append(evaluate_signal(df,symbol,fundamentals_df))
        except Exception as e: results.append({'Symbol':symbol,'Signal':'Data Error','Score':0,'Reason':str(e)[:250]})
    out=pd.DataFrame(results)
    if not out.empty and 'Score' in out: out=out.sort_values(['Score','Symbol'], ascending=[False,True])
    return out

def create_36_indicator_rules_template():
    path = Path(__file__).with_name("embedded_36_indicator_rules.csv")
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame(columns=[
        "Indicator", "Data Column", "Direction", "Good Max", "Average Max",
        "Good Min", "Average Min", "Weight", "Required",
        "Formula / Note", "Why Important", "Source URL"
    ])

def create_fundamentals_data_template():
    rules = create_36_indicator_rules_template()
    cols = ["Symbol"]
    if "Data Column" in rules.columns:
        for value in rules["Data Column"].dropna().astype(str).tolist():
            if str(value).strip().lower() in ["", "nan"]:
                continue
            parts = _split_manual_compare_columns(value)
            if len(parts) > 1:
                for part in parts:
                    if part not in cols:
                        cols.append(part)
            else:
                if value not in cols:
                    cols.append(value)
    sample = {col: 0 for col in cols}
    sample["Symbol"] = "NBP"
    return pd.DataFrame([sample])


def _classify(value, direction, good_max=np.nan, avg_max=np.nan, good_min=np.nan, avg_min=np.nan):
    value = safe_float(value)
    direction = str(direction).strip().lower()

    if np.isnan(value):
        return "Missing", 0, "Value missing/non-numeric"

    gmax = safe_float(good_max)
    amax = safe_float(avg_max)
    gmin = safe_float(good_min)
    amin = safe_float(avg_min)

    if direction in ["lower_is_better", "lower", "low is good"]:
        if not np.isnan(gmax) and value <= gmax:
            return "Good", 100, f"{value:g} <= Good Max {gmax:g}"
        if not np.isnan(amax) and value <= amax:
            return "Average", 60, f"{value:g} <= Average Max {amax:g}"
        return "Bad", 20, f"{value:g} is too high"

    if direction in ["higher_is_better", "higher", "high is good"]:
        if not np.isnan(gmin) and value >= gmin:
            return "Good", 100, f"{value:g} >= Good Min {gmin:g}"
        if not np.isnan(amin) and value >= amin:
            return "Average", 60, f"{value:g} >= Average Min {amin:g}"
        return "Bad", 20, f"{value:g} is too low"

    if direction in ["between_is_good", "between", "range"]:
        if not np.isnan(gmin) and not np.isnan(gmax) and gmin <= value <= gmax:
            return "Good", 100, f"{value:g} inside good range {gmin:g}-{gmax:g}"
        if not np.isnan(amin) and not np.isnan(amax) and amin <= value <= amax:
            return "Average", 60, f"{value:g} inside average range {amin:g}-{amax:g}"
        return "Bad", 20, f"{value:g} outside acceptable range"

    return "Missing", 0, f"Unknown direction '{direction}'"



def _is_missing_value(value) -> bool:
    try:
        if pd.isna(value):
            return True
    except Exception:
        pass
    s = str(value).strip().lower()
    return s in {"", "-", "n/a", "na", "nan", "none", "null"}


def _as_numeric(value):
    v = safe_float(value)
    return None if np.isnan(v) else v


def _ensure_col(df: pd.DataFrame, column: str) -> None:
    if column and column not in df.columns:
        df[column] = np.nan


def _safe_set_cell(df: pd.DataFrame, row_index, column: str, value) -> None:
    """
    Safely writes internet/formula fallback values into a DataFrame cell.

    Some Google Sheet / CSV columns are inferred as string dtype.
    Pandas 3.x can reject assigning a float such as 33.33 into a string dtype column.
    Converting the destination column to object first keeps the mixed uploaded/fallback
    data compatible with the evaluator.
    """
    if column not in df.columns:
        df[column] = np.nan
    try:
        df[column] = df[column].astype("object")
    except Exception:
        pass
    df.at[row_index, column] = value


def _find_or_create_data_column(df: pd.DataFrame, expected: str, indicator: str) -> str:
    """
    Resolve a rule's data column to an existing fundamentals-sheet column before
    creating a new blank fallback column.

    Earlier versions checked only the literal rule label, e.g.:
        - "EV over EBITDA"
        - "Price-to-Sales Ratio"
        - "Sales Growth"
    while the user's fundamentals sheet stores them as:
        - "EV/EBITDA"
        - "PS Ratio"
        - "Rev. Growth"

    That made the bot show Missing even though the values were already present.
    This resolver now checks the rule's direct aliases first and only creates a
    new blank column when no real local column exists.
    """
    candidates = _direct_data_column_candidates(indicator, expected)
    existing = find_column(df, candidates)
    if existing is not None:
        return existing
    clean = str(expected or indicator).strip()
    if not clean:
        clean = str(indicator).strip()
    _ensure_col(df, clean)
    return clean


def _normalize_metric_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def _row_col(row: pd.Series, candidates: List[str]) -> Optional[str]:
    """Find a matching column in a Series using the same tolerant matching style as find_column."""
    if row is None or len(row.index) == 0:
        return None
    index_lookup = {str(c).strip().lower(): c for c in row.index}
    for name in candidates:
        key = str(name or "").strip().lower()
        if key in index_lookup:
            return index_lookup[key]

    cleaned_lookup = {_normalize_metric_key(c): c for c in row.index}
    for name in candidates:
        key = _normalize_metric_key(name)
        if key in cleaned_lookup:
            return cleaned_lookup[key]

    # Only allow partial matching when the tokens are reasonably specific.
    for col in row.index:
        col_key = _normalize_metric_key(col)
        for name in candidates:
            key = _normalize_metric_key(name)
            if len(key) >= 4 and key and (key in col_key or col_key in key):
                return col
    return None


def _row_num(row: pd.Series, candidates: List[str]):
    col = _row_col(row, candidates)
    return _as_numeric(row.get(col)) if col is not None else None


def _first_numeric(row: pd.Series, candidates: List[str]):
    value = _row_num(row, candidates)
    return value


def _safe_formula_div(numerator, denominator, multiplier: float = 1.0):
    if numerator is None or denominator in [None, 0]:
        return None
    try:
        return round((float(numerator) / float(denominator)) * float(multiplier), 4)
    except Exception:
        return None


def _derive_formula_values(row: pd.Series, target_col: str, data_col_lookup: dict):
    """
    Formula-based fallbacks from the user's original_all_criteria_33_indicators.csv.

    This function intentionally derives only values that can be calculated from inputs already
    present in the uploaded fundamentals sheet. It does not invent historical 3Y/5Y comparison
    values when those historical inputs are absent.
    """
    target = _normalize_metric_key(target_col)

    # Common raw inputs. The aliases are intentionally broad because fundamentals sheets often
    # use different labels for the same accounting value.
    price = _first_numeric(row, [
        "Current Market Price", "Current Price", "Share Price", "Market Price", "Price", "Close", "MTM Price"
    ])
    shares = _first_numeric(row, [
        "Shares Outstanding", "Total Shares Outstanding", "No. of Shares", "Number of Shares", "Shares"
    ])
    net_income = _first_numeric(row, [
        "Net Income", "Net Profit", "Profit After Tax", "PAT"
    ])
    equity = _first_numeric(row, [
        "Total Shareholder Equity", "Total Share Holders Equity", "Shareholders Equity", "Share Holder Equity", "Total Equity", "Equity"
    ])
    revenue = _first_numeric(row, [
        "Total Revenue", "Revenue", "Sales", "Net Sales"
    ])
    operating_profit = _first_numeric(row, [
        "Operating Profit", "Operating Income", "EBIT"
    ])
    tax = _first_numeric(row, [
        "Income Tax", "Tax Expense", "Tax", "Tax Paid"
    ])
    pbt = _first_numeric(row, [
        "Profit Before Tax", "PBT", "Earnings Before Tax", "EBT"
    ])
    interest_expense = _first_numeric(row, [
        "Interest Expense", "Interest Expence", "Finance Cost", "Finance Costs", "Interest Cost"
    ])
    current_assets = _first_numeric(row, ["Current Assets", "Total Current Assets"])
    current_liabilities = _first_numeric(row, ["Current Liabilities", "Total Current Liabilities"])
    enterprise_value = _first_numeric(row, ["Enterprise Value", "EV"])
    ebitda = _first_numeric(row, ["EBITDA", "Ebitda"])
    free_cash_flow = _first_numeric(row, ["Free Cash Flow", "Free Cash Flows", "FCF"])
    operating_cash_flow = _first_numeric(row, ["Cash Flow from Operation", "Cash Flow from Operations", "Operating Cash Flow", "CFO", "CCFO", "Operating CF"])
    investing_cash_flow = _first_numeric(row, ["Cash Flow from Investing", "Investing Cash Flow", "CFI"])
    financing_cash_flow = _first_numeric(row, ["Cash Flow from Financing", "Financing Cash Flow", "CFF"])

    # Additional inputs used by the formulas present in the user's 33-indicator criteria file.
    market_cap = _first_numeric(row, ["Market Cap", "Market Capitalization", "Mkt Cap"])
    avg_fixed_assets = _first_numeric(row, ["Average Fixed Asset", "Average Fixed Assets", "Avg Fixed Assets", "Average Net Fixed Assets"])
    fixed_assets = _first_numeric(row, ["Fixed Assets", "Net Fixed Assets", "Property Plant Equipment", "PPE"])
    cogs = _first_numeric(row, ["Cost of Goods Sold", "COGS", "Cost of Sales"])
    avg_inventory = _first_numeric(row, ["Average Inventory", "Avg Inventory"])
    avg_receivables = _first_numeric(row, ["Average Receivables", "Avg Receivables", "Average Trade Receivables"])
    avg_payables = _first_numeric(row, ["Average Accounts Payables", "Avg Accounts Payables", "Average Payables", "Average Trade Payables"])

    st_debt = _first_numeric(row, ["ST Debt", "Short Term Debt", "Short-Term Debt"])
    st_leases = _first_numeric(row, ["ST Capital Leases", "Short Term Capital Leases", "Short-Term Capital Leases"])
    lt_debt = _first_numeric(row, ["LT Debt", "Long Term Debt", "Long-Term Debt"])
    lt_leases = _first_numeric(row, ["LT Capital Leases", "Long Term Capital Leases", "Long-Term Capital Leases"])

    total_debt = _first_numeric(row, ["Total Debt", "Debt"])
    if total_debt is None:
        debt_parts = [st_debt, st_leases, lt_debt, lt_leases]
        if any(value is not None for value in debt_parts):
            total_debt = sum(value or 0 for value in debt_parts)

    # Per-share values can be supplied directly or derived from totals.
    eps = _first_numeric(row, ["EPS", "Earning Per Share", "Earnings Per Share"])
    if eps is None:
        eps = _safe_formula_div(net_income, shares)

    book_value_per_share = _first_numeric(row, [
        "Book Value Per Share", "BVPS", "Book Value / Share"
    ])
    if book_value_per_share is None:
        book_value_per_share = _safe_formula_div(equity, shares)

    sales_per_share = _first_numeric(row, [
        "Sales Per Share", "Revenue Per Share", "Sales / Share"
    ])
    if sales_per_share is None:
        sales_per_share = _safe_formula_div(revenue, shares)

    dividend_per_share = _first_numeric(row, [
        "Dividend Per Share", "DPS", "Dividend Paid Per Share"
    ])
    if dividend_per_share is None:
        total_dividend = _first_numeric(row, ["Dividend Paid", "Total Dividend", "Cash Dividend"])
        dividend_per_share = _safe_formula_div(total_dividend, shares)

    # Existing calculated ratios may be present under common aliases.
    pe = _first_numeric(row, ["PE Ratio", "P/E", "Price-to-Earnings", "Price to Earnings", "PE"])
    if pe is None:
        pe = _safe_formula_div(price, eps)

    pb = _first_numeric(row, ["PB Ratio", "P/B", "Price-to-Book value", "Price to Book Value", "PB"])
    if pb is None:
        pb = _safe_formula_div(price, book_value_per_share)

    eps_growth = _first_numeric(row, [
        "EPS Growth", "Average Earnings Growth", "Average Earning Growth", "Earnings Growth", "Profit Growth"
    ])

    # Target-specific calculations based on the exact formulas provided in the user's criteria file.
    if target in {"eps", "earning per share", "earnings per share"} and eps is not None:
        return round(eps, 4), "Derived formula: Net Income / Shares Outstanding"

    if target in {"pe ratio", "price to earnings", "price to earning", "price to earnings ratio"} and pe is not None:
        return round(pe, 4), "Derived formula: Current Market Price / EPS"

    if target in {"peg ratio"} and pe is not None and eps_growth not in [None, 0]:
        return round(pe / eps_growth, 4), "Derived formula: PE Ratio / Average Earnings Growth"

    if target in {"earnings yield", "earning yield", "earning yield t bills", "earnings yield t bills"} and pe not in [None, 0]:
        return round(100.0 / pe, 4), "Derived formula: 100 / PE Ratio"

    if target in {"pb ratio", "price to book value", "price to book", "price to book value ratio"} and pb is not None:
        return round(pb, 4), "Derived formula: Share Price / Book Value Per Share"

    if target in {"graham s formula", "graham formula", "graham score pe x pb"} and pe is not None and pb is not None:
        return round(pe * pb, 4), "Derived formula: PE Ratio × PB Ratio"

    if target in {"price to sales ratio", "price sales ratio", "ps ratio", "p s ratio"}:
        value = _safe_formula_div(price, sales_per_share)
        if value is not None:
            return value, "Derived formula: Current Market Price / Sales Per Share"
        value = _safe_formula_div(market_cap, revenue)
        if value is not None:
            return value, "Derived formula: Market Capitalization / Total Revenue"

    if target in {"div yield", "dividend yield", "div yield ratio"}:
        value = _safe_formula_div(dividend_per_share, price, 100.0)
        if value is not None:
            return value, "Derived formula: Dividend Per Share / Current Share Price × 100"

    if target in {"ev over ebitda", "ev ebitda", "enterprise value ebitda"}:
        value = _safe_formula_div(enterprise_value, ebitda)
        if value is not None:
            return value, "Derived formula: Enterprise Value / EBITDA"

    if target in {"oper margin", "operating margin", "operating profit margin"}:
        value = _safe_formula_div(operating_profit, revenue, 100.0)
        if value is not None:
            return value, "Derived formula: Operating Profit / Total Revenue × 100"

    if target in {"profit margin", "net margin", "net profit margin"}:
        value = _safe_formula_div(net_income, revenue, 100.0)
        if value is not None:
            return value, "Derived formula: Net Income / Total Revenue × 100"

    if target in {"tax ratio"}:
        value = _safe_formula_div(abs(tax) if tax is not None else None, abs(pbt) if pbt is not None else None, 100.0)
        if value is not None:
            return value, "Derived formula: Income Tax / Profit Before Tax × 100"

    if target in {"int cov", "interest coverage", "interest coverage ratio"}:
        value = _safe_formula_div(operating_profit, abs(interest_expense) if interest_expense is not None else None)
        if value is not None:
            return value, "Derived formula: Operating Income / Interest Expense"

    if target in {"debt equity", "debt to equity ratio", "debt equity ratio"}:
        value = _safe_formula_div(total_debt, equity)
        if value is not None:
            return value, "Derived formula: Total Debt / Shareholders' Equity"

    if target in {"total debt"} and total_debt is not None:
        return round(total_debt, 4), "Derived formula: ST Debt + ST Capital Leases + LT Debt + LT Capital Leases"

    if target in {"current ratio"}:
        value = _safe_formula_div(current_assets, current_liabilities)
        if value is not None:
            return value, "Derived formula: Current Assets / Current Liabilities"

    if target in {"net change in cash"}:
        cash_parts = [operating_cash_flow, investing_cash_flow, financing_cash_flow]
        if all(value is not None for value in cash_parts):
            return round(sum(cash_parts), 4), "Derived formula: CFO + CFI + CFF"

    if target in {"roe", "return on equity", "return on equity ratio"}:
        value = _safe_formula_div(net_income, equity, 100.0)
        if value is not None:
            return value, "Derived formula: Net Income / Total Shareholders' Equity × 100"

    if target in {"free cash flows per sale", "free cash flow per sale", "fcf per sale"}:
        value = _safe_formula_div(free_cash_flow, revenue, 100.0)
        if value is not None:
            return value, "Derived formula: Free Cash Flow / Total Revenue × 100"

    if target in {"net fixed asset turnover", "fixed asset turnover"}:
        value = _safe_formula_div(revenue, avg_fixed_assets if avg_fixed_assets is not None else fixed_assets)
        if value is not None:
            return value, "Derived formula: Total Revenue / Average Fixed Assets"

    if target in {"inventory turnover ratio", "inventory turnover"}:
        value = _safe_formula_div(cogs, avg_inventory)
        if value is not None:
            return value, "Derived formula: Cost of Goods Sold / Average Inventory"

    if target in {"days receivable outstanding", "dro"}:
        value = _safe_formula_div(avg_receivables, revenue, 365.0)
        if value is not None:
            return value, "Derived formula: Average Receivables / Total Revenue × 365"

    if target in {"days sales of inventory", "dsi"}:
        value = _safe_formula_div(avg_inventory, cogs, 365.0)
        if value is not None:
            return value, "Derived formula: Average Inventory / Cost of Goods Sold × 365"

    if target in {"days payable outstanding", "dpo"}:
        value = _safe_formula_div(avg_payables, cogs, 365.0)
        if value is not None:
            return value, "Derived formula: Average Accounts Payables / Cost of Goods Sold × 365"

    if target in {"cash conversion cycle", "ccc"}:
        dro = _safe_formula_div(avg_receivables, revenue, 365.0)
        dsi = _safe_formula_div(avg_inventory, cogs, 365.0)
        dpo = _safe_formula_div(avg_payables, cogs, 365.0)
        if dro is not None and dsi is not None and dpo is not None:
            return round(dro + dsi - dpo, 4), "Derived formula: DRO + DSI - DPO"

    return None, None

def _html_to_text(html: str) -> str:
    html = re.sub(r"<script.*?</script>", " ", html, flags=re.I | re.S)
    html = re.sub(r"<style.*?</style>", " ", html, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"&nbsp;|&#160;", " ", text, flags=re.I)
    text = re.sub(r"&amp;", "&", text, flags=re.I)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _extract_value_after_label(text: str, label_patterns: List[str], scan_chars: int = 220):
    """
    Best-effort extraction from label-adjacent text. It ignores years like 2025
    and captures the first value that looks like a ratio/percentage/currency amount
    after the label.
    """
    for label in label_patterns:
        m = re.search(label, text, flags=re.I)
        if not m:
            continue
        chunk = text[m.end(): m.end() + scan_chars]
        # Prefer values that are followed by % or x.
        tagged = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:%|x)\b", chunk, flags=re.I)
        if tagged:
            return safe_float(tagged.group(1))
        # Otherwise take first plausible decimal/value, excluding 4-digit years.
        for num in re.findall(r"-?\d+(?:\.\d+)?", chunk):
            if re.fullmatch(r"20\d{2}", num):
                continue
            val = safe_float(num)
            if not np.isnan(val):
                return val
    return np.nan


@lru_cache(maxsize=512)
def fetch_scs_snapshot_online(symbol: str) -> Dict[str, Any]:
    """
    Best-effort public web fallback from SCS Trade company snapshot pages.
    """
    symbol = str(symbol).upper().strip()
    url = f"https://www.scstrade.com/stockscreening/SS_CompanySnapShot.aspx?symbol={symbol}"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,*/*"}
    out: Dict[str, Any] = {}
    try:
        r = requests.get(url, headers=headers, timeout=20)
        r.raise_for_status()
        text = _html_to_text(r.text)
    except Exception:
        return out

    mapping = {
        # Valuation / growth
        "PE Ratio": [r"Price To Earning P/?E"],
        "PEG Ratio": [r"Price Earning Growth"],
        "PB Ratio": [r"Price To Book Value"],
        "PS Ratio": [r"Price To Sales"],
        "Price-to-Sales Ratio": [r"Price To Sales"],
        "EV/EBITDA": [r"EV To EBITDA"],
        "EV over EBITDA": [r"EV To EBITDA"],
        "Sales Growth": [r"Sales Growth \(YoY\)"],

        # Profitability / balance sheet
        "ROE": [r"Return On Equity"],
        "Debt / Equity": [r"Debt to Equity Ratio"],
        "Div. Yield": [r"Dividend Yield"],
        "Profit Margin": [r"Net Profit Margin"],
        "Oper. Margin": [r"EBIT Margin", r"Operating Margin", r"Operating Profit Margin"],
        "Int. Cov.": [r"Interest Cover"],
        "Current Ratio": [r"Current Ratio"],
        "Tax Ratio": [r"Effective Tax Rate"],
        "Inv. Turnover": [r"Inventory Turnover"],
        "Asset Turnover": [r"Asset Turnover"],
    }

    for col, patterns in mapping.items():
        value = _extract_value_after_label(text, patterns)
        if not np.isnan(value):
            out[col] = value

    return out


@lru_cache(maxsize=512)
def fetch_scs_yearly_ratios_online(symbol: str) -> Dict[str, Any]:
    """
    Best-effort public web fallback from SCS Trade yearly-ratios pages.
    """
    symbol = str(symbol).upper().strip()
    url = f"https://www.scstrade.com/stockscreening/SS_CompanySnapShotYR.aspx?symbol={symbol}"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,*/*"}
    out: Dict[str, Any] = {}
    try:
        r = requests.get(url, headers=headers, timeout=20)
        r.raise_for_status()
        html = r.text
        text = _html_to_text(html)
    except Exception:
        return out

    mapping = {
        "Oper. Margin": [r"Operating Profit Margin", r"Operating Margin", r"EBIT Margin"],
        "Profit Margin": [r"Net Profit Margin", r"Profit Margin"],
        "Int. Cov.": [r"Interest Coverage", r"Interest Cover"],
        "Tax Ratio": [r"Effective Tax Rate"],
        "Current Ratio": [r"Current Ratio"],
        "Inv. Turnover": [r"Inventory Turnover"],
        "Asset Turnover": [r"Asset Turnover"],
        "ROIC": [r"Return On Invested Capital", r"Cash Return on Invested Capital", r"Return On Capital"],
    }

    for col, patterns in mapping.items():
        value = _extract_value_after_label(text, patterns, scan_chars=280)
        if not np.isnan(value):
            out[col] = value

    return out




def _to_numeric_list_from_row_values(values) -> List[float]:
    out: List[float] = []
    for value in values:
        num = safe_float(value)
        if not np.isnan(num):
            out.append(float(num))
    return out


@lru_cache(maxsize=512)
def fetch_scs_yearly_series_online(symbol: str) -> Dict[str, List[float]]:
    """
    Best-effort parser for SCS Trade Yearly Ratios pages.

    The yearly page commonly exposes ratio rows with the latest five annual values.
    We use it only for indicators whose labels are an exact conceptual match, e.g.
    Inventory Turnover Ratio 3Y vs 5Y. This avoids substituting a different metric
    just to reduce a Missing count.
    """
    symbol = str(symbol).upper().strip()
    url = f"https://www.scstrade.com/stockscreening/SS_CompanySnapShotYR.aspx?symbol={symbol}"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,*/*"}
    out: Dict[str, List[float]] = {}
    try:
        r = requests.get(url, headers=headers, timeout=25)
        r.raise_for_status()
        tables = pd.read_html(StringIO(r.text))
    except Exception:
        return out

    wanted = {
        "Inventory Turnover Ratio": [
            "Inventory Turnover", "Inventory Turnover Ratio"
        ],
    }

    for table in tables:
        if table is None or table.empty:
            continue
        table = table.copy()
        table.columns = [str(c).strip() for c in table.columns]
        for _, row in table.iterrows():
            row_values = [str(v).strip() for v in row.tolist()]
            if not row_values:
                continue
            label = row_values[0]
            label_key = _normalize_metric_key(label)
            for metric, aliases in wanted.items():
                if metric in out:
                    continue
                alias_keys = {_normalize_metric_key(a) for a in aliases}
                if label_key not in alias_keys:
                    continue
                nums = _to_numeric_list_from_row_values(row.tolist()[1:])
                if len(nums) >= 5:
                    out[metric] = nums[:5]
                elif len(nums) >= 3:
                    out[metric] = nums
    return out


def _mean_recent(values: List[float], n: int) -> Optional[float]:
    vals = [float(v) for v in values if v is not None and not np.isnan(v)]
    if len(vals) < n:
        return None
    return round(sum(vals[:n]) / n, 4)


def enrich_missing_manual_compare_from_internet(
    fdf: pd.DataFrame,
    rules: List[Dict[str, Any]],
    symbol_col: str,
    use_internet: bool = True,
    sarmaaya_email: str = "",
    sarmaaya_password: str = "",
    sarmaaya_session_cookie: str = "",
    sarmaaya_authenticated_session: Optional[requests.Session] = None,
) -> tuple[pd.DataFrame, List[Dict[str, Any]], List[str]]:
    """
    Fill exact-match 3Y/5Y manual-comparison fields from public yearly ratio pages
    when the uploaded fundamentals sheet lacks those comparison columns.
    """
    df = fdf.copy()
    enrichment_log: List[Dict[str, Any]] = []
    warnings: List[str] = []

    if not use_internet:
        return df, enrichment_log, warnings

    if "_BOT_SYMBOL" not in df.columns:
        df["_BOT_SYMBOL"] = df[symbol_col].astype(str).str.upper().str.strip()

    supported = {
        "inventory turnover ratio": {
            "metric": "Inventory Turnover Ratio",
            "left_col": "Inventory Turnover Ratio 3Y",
            "right_col": "Inventory Turnover Ratio 5Y",
            "source": "Online fallback: SCS yearly ratios (Inventory Turnover 3Y/5Y averages)",
            "provider": "scs",
        },
        "days receivable outstanding": {
            "metric": "Days Receivable Outstanding",
            "left_col": "Days Receivable Outstanding 3Y",
            "right_col": "Days Receivable Outstanding 5Y",
            "source": "Online fallback: Sarmaaya ratio series (DRO 3Y/5Y averages)",
            "provider": "sarmaaya",
        },
        "days sales of inventory": {
            "metric": "Days Sales of Inventory",
            "left_col": "Days Sales of Inventory 3Y",
            "right_col": "Days Sales of Inventory 5Y",
            "source": "Online fallback: Sarmaaya ratio series (DSI 3Y/5Y averages)",
            "provider": "sarmaaya",
        },
        "days payable outstanding": {
            "metric": "Days Payable Outstanding",
            "left_col": "Days Payable Outstanding 3Y",
            "right_col": "Days Payable Outstanding 5Y",
            "source": "Online fallback: Sarmaaya ratio series (DPO 3Y/5Y averages)",
            "provider": "sarmaaya",
        },
        "cash conversion cycle": {
            "metric": "Cash Conversion Cycle",
            "left_col": "Cash Conversion Cycle 3Y",
            "right_col": "Cash Conversion Cycle 5Y",
            "source": "Online fallback: Sarmaaya ratio series (CCC 3Y/5Y averages)",
            "provider": "sarmaaya",
        },
    }

    missing_manual_rules = [
        rule for rule in rules
        if rule.get("direction") == "manual_compare"
        and (rule.get("left_col") is None or rule.get("right_col") is None)
        and _normalize_metric_key(rule.get("indicator", "")) in supported
    ]
    if not missing_manual_rules:
        return df, enrichment_log, warnings

    sarmaaya_session = sarmaaya_authenticated_session
    if sarmaaya_session is None:
        sarmaaya_session, sarmaaya_auth_note = _try_sarmaaya_authenticated_session(
            email=sarmaaya_email,
            password=sarmaaya_password,
            session_cookie=sarmaaya_session_cookie,
        )
        if sarmaaya_auth_note:
            warnings.append(sarmaaya_auth_note)
    else:
        warnings.append("Using the verified Sarmaaya session from the Sarmaaya Access tab for 3Y/5Y ratio fallback.")

    for idx, stock in df.iterrows():
        symbol = str(stock.get("_BOT_SYMBOL", "")).upper().strip()
        if not symbol:
            continue
        scs_series_lookup = fetch_scs_yearly_series_online(symbol)
        sarmaaya_series_lookup = (
            fetch_sarmaaya_yearly_series_authenticated(symbol, sarmaaya_session)
            if sarmaaya_session is not None
            else fetch_sarmaaya_yearly_series_online(symbol)
        )
        for rule in missing_manual_rules:
            cfg = supported[_normalize_metric_key(rule.get("indicator", ""))]
            provider = cfg.get("provider", "scs")
            if provider == "sarmaaya":
                values = sarmaaya_series_lookup.get(cfg["metric"], [])
            else:
                values = scs_series_lookup.get(cfg["metric"], [])
            avg3 = _mean_recent(values, 3)
            avg5 = _mean_recent(values, 5)
            if avg3 is None or avg5 is None:
                continue
            left_col = cfg["left_col"]
            right_col = cfg["right_col"]
            if left_col not in df.columns:
                df[left_col] = np.nan
            if right_col not in df.columns:
                df[right_col] = np.nan
            _safe_set_cell(df, idx, left_col, avg3)
            _safe_set_cell(df, idx, right_col, avg5)
            rule["left_col"] = left_col
            rule["right_col"] = right_col
            enrichment_log.extend([
                {
                    "Symbol": symbol,
                    "Indicator": rule.get("indicator", ""),
                    "Data Column": left_col,
                    "Value": avg3,
                    "Source": cfg["source"],
                },
                {
                    "Symbol": symbol,
                    "Indicator": rule.get("indicator", ""),
                    "Data Column": right_col,
                    "Value": avg5,
                    "Source": cfg["source"],
                },
            ])

    return df, enrichment_log, warnings



def _try_sarmaaya_authenticated_session(
    email: str = "",
    password: str = "",
    session_cookie: str = "",
) -> tuple[Optional[requests.Session], str]:
    """
    Best-effort Sarmaaya authenticated session builder.

    - Credentials are used only in memory for the current evaluation call.
    - If the website changes its login flow, requires CAPTCHA/2FA, or rejects
      scripted requests, this returns None and the bot falls back to public pages.
    - A pasted browser Cookie header is supported as a practical authenticated
      fallback for users who prefer to log in manually in the browser first.
    """
    email = str(email or "").strip()
    password = str(password or "")
    session_cookie = str(session_cookie or "").strip()
    if not email and not password and not session_cookie:
        return None, ""

    sess = requests.Session()
    sess.headers.update({
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Referer": "https://sarmaaya.pk/auth/login",
    })

    if session_cookie:
        sess.headers["Cookie"] = session_cookie
        return sess, "Sarmaaya cookie was provided. The bot will use it for Sarmaaya requests, but success still depends on Sarmaaya returning the ratio data in a fetchable response."

    if not email or not password:
        return None, "Sarmaaya login details were incomplete, so the bot used public Sarmaaya fallback only."

    try:
        # Load login page first so any CSRF/session cookies can be issued.
        sess.get("https://sarmaaya.pk/auth/login", timeout=20)
    except Exception:
        pass

    login_attempts = [
        ("https://sarmaaya.pk/auth/login", {"email": email, "password": password}),
        ("https://zar.sarmaaya.pk/login", {"email": email, "password": password}),
    ]

    for url, payload in login_attempts:
        try:
            resp = sess.post(url, data=payload, timeout=25, allow_redirects=True)
            text = str(getattr(resp, "text", "") or "").lower()
            cookie_names = {c.name.lower() for c in sess.cookies}
            auth_markers = ("logout", "dashboard", "profile", "premium")
            if resp.status_code < 400 and (cookie_names or any(m in text for m in auth_markers)):
                return sess, "Sarmaaya email/password sign-in was attempted successfully enough to create a session; premium fallback will try authenticated requests."
        except Exception:
            continue

    return None, "Sarmaaya email/password sign-in could not be verified automatically. The bot used public Sarmaaya fallback only; a browser session cookie can be pasted in the advanced field if needed."


def _sarmaaya_snapshot_from_html(symbol: str, html: str) -> Dict[str, Any]:
    text = _html_to_text(html)
    out: Dict[str, Any] = {}
    mapping = {
        "PE Ratio": [r"Price to Earnings", r"Price to Earning", r"P/E"],
        "PB Ratio": [r"Price to Book Value", r"P/B Value"],
        "PS Ratio": [r"Price to Sales"],
        "Price-to-Sales Ratio": [r"Price to Sales"],
        "PEG Ratio": [r"PEG Ratio"],
        "Earnings Yield": [r"Earnings Yield", r"Earning Yield"],
        "EV over EBITDA": [r"Enterprise Value to EBITDA", r"EV to EBITDA", r"EV over EBITDA", r"EV/EBITDA"],
        "EV/EBITDA": [r"Enterprise Value to EBITDA", r"EV to EBITDA", r"EV over EBITDA", r"EV/EBITDA"],
        "Sales Growth": [r"Net Sales YoY Growth", r"Sales Growth", r"Revenue Growth"],
        "Profit Margin": [r"Net Income Margin", r"Net Profit %", r"Net Profit Margin"],
        "Oper. Margin": [r"Operating Margin", r"EBIT Margin", r"Operating Profit Margin"],
        "Current Ratio": [r"Current Ratio"],
        "Debt / Equity": [r"Debt to Equity"],
        "Int. Cov.": [r"Interest Coverage"],
        "Tax Ratio": [r"Tax Rate", r"Effective Tax Rate", r"Tax Ratio"],
        "Div. Yield": [r"Dividend Yield %", r"Dividend Yield"],
        "FCF / Sales": [r"Free Cash Flow per Sales", r"Free Cash Flows per Sale"],
        "Free Cash Flows per Sale": [r"Free Cash Flow per Sales", r"Free Cash Flows per Sale"],
        "Free Cash Flows per CFO": [r"Free Cash Flow per CFO", r"Free Cash Flows per CFO"],
        "Operating Profit": [r"Operating Profit\s*\(EBIT\)", r"Operating Profit"],
        "Net Profit": [r"Net Profit", r"Net Income", r"Profit After Tax", r"PAT"],
        "Days Receivable Outstanding": [r"Days Receivable Outstanding", r"Days of Receivables Outstanding", r"Days Sales Outstanding"],
        "Days Sales of Inventory": [r"Days Sales of Inventory", r"Days Sales in Inventory"],
        "Days Payable Outstanding": [r"Days Payable Outstanding", r"Days of Payables Outstanding"],
        "Cash Conversion Cycle": [r"Cash Conversion Cycle"],
    }
    for col, patterns in mapping.items():
        value = _extract_value_after_label(text, patterns, scan_chars=300)
        if not np.isnan(value):
            out[col] = value
    return out


def fetch_sarmaaya_snapshot_authenticated(symbol: str, session: requests.Session) -> Dict[str, Any]:
    symbol = str(symbol).upper().strip()
    url = f"https://sarmaaya.pk/stocks/{symbol}"
    try:
        r = session.get(url, timeout=25)
        r.raise_for_status()
        return _sarmaaya_snapshot_from_html(symbol, r.text)
    except Exception:
        return {}


def fetch_sarmaaya_yearly_series_authenticated(symbol: str, session: requests.Session) -> Dict[str, List[float]]:
    symbol = str(symbol).upper().strip()
    url = f"https://sarmaaya.pk/stocks/{symbol}"
    out: Dict[str, List[float]] = {}
    try:
        r = session.get(url, timeout=30)
        r.raise_for_status()
        html = r.text
        text = _html_to_text(html)
    except Exception:
        return out

    wanted = {
        "Days Receivable Outstanding": ["Days Receivable Outstanding", "Days of Receivables Outstanding", "Days Sales Outstanding"],
        "Days Sales of Inventory": ["Days Sales of Inventory", "Days Sales in Inventory"],
        "Days Payable Outstanding": ["Days Payable Outstanding", "Days of Payables Outstanding"],
        "Cash Conversion Cycle": ["Cash Conversion Cycle"],
    }
    try:
        for table in pd.read_html(StringIO(html)):
            if table is None or table.empty:
                continue
            for _, row in table.iterrows():
                vals = [str(v).strip() for v in row.tolist()]
                if not vals:
                    continue
                label = vals[0]
                label_key = _normalize_metric_key(label)
                for metric, aliases in wanted.items():
                    if metric in out:
                        continue
                    alias_keys = {_normalize_metric_key(a) for a in aliases}
                    if label_key not in alias_keys:
                        continue
                    nums = _to_numeric_list_from_row_values(row.tolist()[1:])
                    if len(nums) >= 5:
                        out[metric] = nums[:5]
    except Exception:
        pass
    for metric, aliases in wanted.items():
        if metric in out:
            continue
        vals = _extract_ratio_series_after_label(text, [re.escape(a) for a in aliases])
        if vals:
            out[metric] = vals
    return out


@lru_cache(maxsize=512)
def fetch_sarmaaya_snapshot_online(symbol: str) -> Dict[str, Any]:
    """Best-effort public Sarmaaya stock-page fallback."""
    symbol = str(symbol).upper().strip()
    url = f"https://sarmaaya.pk/stocks/{symbol}"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,*/*"}
    try:
        r = requests.get(url, headers=headers, timeout=25)
        r.raise_for_status()
        return _sarmaaya_snapshot_from_html(symbol, r.text)
    except Exception:
        return {}


def _extract_ratio_series_after_label(text: str, label_patterns: List[str], scan_chars: int = 520) -> List[float]:
    """
    Conservative helper for Sarmaaya ratio tables embedded in page text.
    It collects a short numeric series appearing after a matching label. The
    return order follows the page's visible order and is used only to compute
    rough recent 3Y/5Y averages when at least five plausible numbers are present.
    """
    for label in label_patterns:
        m = re.search(label, text, flags=re.I)
        if not m:
            continue
        chunk = text[m.end(): m.end() + scan_chars]
        values: List[float] = []
        for token in re.findall(r"-?\d+(?:,\d{3})*(?:\.\d+)?", chunk):
            raw = token.replace(',', '')
            # Ignore obvious calendar years and tiny navigation/header fragments.
            if re.fullmatch(r"20\d{2}", raw):
                continue
            val = safe_float(raw)
            if np.isnan(val):
                continue
            # keep realistic ratio/day values; do not reject negatives because CCC can be negative
            if abs(val) > 1e9:
                continue
            values.append(float(val))
        # ratio tables commonly contain multiple values; require enough data to be useful
        if len(values) >= 5:
            return values[:5]
    return []


@lru_cache(maxsize=512)
def fetch_sarmaaya_yearly_series_online(symbol: str) -> Dict[str, List[float]]:
    """
    Best-effort extraction of Sarmaaya ratio-series values for exact 3Y/5Y rules.
    Sarmaaya's stock pages/search-indexed renderings expose rows such as Days
    Sales in Inventory, Days of Payables Outstanding, and Cash Conversion Cycle.
    """
    symbol = str(symbol).upper().strip()
    url = f"https://sarmaaya.pk/stocks/{symbol}"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,*/*"}
    out: Dict[str, List[float]] = {}
    try:
        r = requests.get(url, headers=headers, timeout=30)
        r.raise_for_status()
        html = r.text
        text = _html_to_text(html)
    except Exception:
        return out

    # First try structured HTML tables if present.
    wanted = {
        "Days Receivable Outstanding": [
            "Days Receivable Outstanding", "Days of Receivables Outstanding", "Days Sales Outstanding"
        ],
        "Days Sales of Inventory": [
            "Days Sales of Inventory", "Days Sales in Inventory"
        ],
        "Days Payable Outstanding": [
            "Days Payable Outstanding", "Days of Payables Outstanding"
        ],
        "Cash Conversion Cycle": [
            "Cash Conversion Cycle"
        ],
    }
    try:
        for table in pd.read_html(StringIO(html)):
            if table is None or table.empty:
                continue
            for _, row in table.iterrows():
                vals = [str(v).strip() for v in row.tolist()]
                if not vals:
                    continue
                label = vals[0]
                label_key = _normalize_metric_key(label)
                for metric, aliases in wanted.items():
                    if metric in out:
                        continue
                    alias_keys = {_normalize_metric_key(a) for a in aliases}
                    if label_key not in alias_keys:
                        continue
                    nums = _to_numeric_list_from_row_values(row.tolist()[1:])
                    if len(nums) >= 5:
                        out[metric] = nums[:5]
    except Exception:
        pass

    # Text fallback when page data is not represented as clean HTML tables.
    pattern_map = {
        "Days Receivable Outstanding": [r"Days Receivable Outstanding", r"Days of Receivables Outstanding"],
        "Days Sales of Inventory": [r"Days Sales of Inventory", r"Days Sales in Inventory"],
        "Days Payable Outstanding": [r"Days Payable Outstanding", r"Days of Payables Outstanding"],
        "Cash Conversion Cycle": [r"Cash Conversion Cycle"],
    }
    for metric, patterns in pattern_map.items():
        if metric in out:
            continue
        vals = _extract_ratio_series_after_label(text, patterns)
        if len(vals) >= 5:
            out[metric] = vals[:5]
    return out

@lru_cache(maxsize=512)
def fetch_psx_company_page_online(symbol: str) -> Dict[str, Any]:
    """
    Best-effort official PSX company-page fallback.
    The page commonly exposes P/E Ratio (TTM), market cap and shares.
    These values can directly fill ratios or support formula-based fallbacks.
    """
    symbol = str(symbol).upper().strip()
    url = f"https://dps.psx.com.pk/company/{symbol}"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,*/*"}
    out: Dict[str, Any] = {}
    try:
        r = requests.get(url, headers=headers, timeout=25)
        r.raise_for_status()
        text = _html_to_text(r.text)
    except Exception:
        return out

    pe = _extract_value_after_label(text, [r"P/E Ratio \(TTM\)", r"P/?E Ratio \(TTM\)", r"P/E Ratio"])
    if not np.isnan(pe):
        out["PE Ratio"] = pe

    market_cap = _extract_value_after_label(text, [r"Market Cap \(000'?s\)", r"Market Cap"])
    if not np.isnan(market_cap):
        # PSX company pages display market cap in thousands.
        out["Market Cap"] = market_cap

    shares = _extract_value_after_label(text, [r"Shares"])
    if not np.isnan(shares):
        out["Shares"] = shares
    return out


@lru_cache(maxsize=1)
def fetch_psx_screener_online_lookup() -> Dict[str, Dict[str, Any]]:
    """
    Best-effort public web fallback from PSX screener.
    Uses HTML-table parsing when available. If parsing fails, returns empty dict.
    """
    url = "https://dps.psx.com.pk/screener"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,*/*"}
    lookup: Dict[str, Dict[str, Any]] = {}
    try:
        r = requests.get(url, headers=headers, timeout=30)
        r.raise_for_status()
        tables = pd.read_html(StringIO(r.text))
    except Exception:
        return lookup

    for table in tables:
        if table is None or table.empty:
            continue
        cols = [str(c).strip().lower() for c in table.columns]
        joined = " | ".join(cols)
        if "symbol" not in joined or "pe" not in joined:
            continue

        symbol_col = next((c for c in table.columns if "symbol" in str(c).lower()), None)
        pe_col = next((c for c in table.columns if "pe" in str(c).lower()), None)
        div_col = next((c for c in table.columns if "dividend" in str(c).lower()), None)

        if symbol_col is None:
            continue

        for _, row in table.iterrows():
            sym = str(row.get(symbol_col, "")).upper().strip()
            if not sym or sym == "NAN":
                continue
            payload: Dict[str, Any] = {}
            if pe_col is not None:
                pe = _as_numeric(row.get(pe_col))
                if pe is not None:
                    payload["PE Ratio"] = pe
            if div_col is not None:
                dy = _as_numeric(row.get(div_col))
                if dy is not None:
                    payload["Div. Yield"] = dy
            if payload:
                lookup[sym] = payload

    return lookup


def enrich_missing_required_indicators_from_internet(
    fdf: pd.DataFrame,
    rules: List[Dict[str, Any]],
    symbol_col: str,
    use_internet: bool = True,
    sarmaaya_email: str = "",
    sarmaaya_password: str = "",
    sarmaaya_session_cookie: str = "",
    sarmaaya_authenticated_session: Optional[requests.Session] = None,
) -> tuple[pd.DataFrame, List[Dict[str, Any]], List[str]]:
    """
    Prioritizes required rules. It can:
      1) fill formula-derived values,
      2) fetch a best-effort subset of ratios from public web sources.
    Missing specialized metrics remain Missing if no reliable public fallback is found.
    """
    df = fdf.copy()
    enrichment_log: List[Dict[str, Any]] = []
    warnings: List[str] = []

    # Ensure symbols are usable.
    if "_BOT_SYMBOL" not in df.columns:
        df["_BOT_SYMBOL"] = df[symbol_col].astype(str).str.upper().str.strip()

    # Build a normalized map of expected data columns to actual frame columns.
    data_col_lookup: Dict[str, str] = {}
    for rule in rules:
        expected = str(rule.get("expected_data_col") or rule.get("data_col") or rule.get("indicator") or "").strip()
        actual = rule.get("data_col")
        if actual:
            data_col_lookup[expected.lower()] = actual
            data_col_lookup[str(rule.get("indicator", "")).strip().lower()] = actual

    required_rules = [
        rule for rule in rules
        if str(rule.get("required", "")).strip().lower() in {"yes", "y", "required", "true", "1"}
        and rule.get("direction") != "manual_compare"
    ]

    sarmaaya_session = sarmaaya_authenticated_session
    if use_internet and sarmaaya_session is None:
        sarmaaya_session, sarmaaya_auth_note = _try_sarmaaya_authenticated_session(
            email=sarmaaya_email,
            password=sarmaaya_password,
            session_cookie=sarmaaya_session_cookie,
        )
        if sarmaaya_auth_note:
            warnings.append(sarmaaya_auth_note)
    elif use_internet and sarmaaya_session is not None:
        warnings.append("Using the verified Sarmaaya session from the Sarmaaya Access tab for required-indicator fallback.")

    # Some useful online values can help optional indicators too if the same data columns are present,
    # but required values are always prioritized.
    for idx, row in df.iterrows():
        symbol = str(row.get("_BOT_SYMBOL", "")).upper().strip()
        if not symbol:
            continue

        # First, formula-derived fields for all rules where columns are absent/missing.
        for rule in rules:
            if rule.get("direction") == "manual_compare":
                continue
            expected = str(rule.get("expected_data_col") or rule.get("data_col") or rule.get("indicator") or "").strip()
            if not expected:
                continue
            actual_col = _find_or_create_data_column(df, expected, str(rule.get("indicator", "")))
            existing = df.at[idx, actual_col] if actual_col in df.columns else np.nan
            if not _is_missing_value(existing):
                continue
            derived_value, derived_source = _derive_formula_values(df.loc[idx], expected, data_col_lookup)
            if derived_value is not None:
                _safe_set_cell(df, idx, actual_col, derived_value)
                rule["data_col"] = actual_col
                data_col_lookup[expected.lower()] = actual_col
                enrichment_log.append({
                    "Symbol": symbol,
                    "Indicator": rule.get("indicator", ""),
                    "Data Column": actual_col,
                    "Value": derived_value,
                    "Source": derived_source
                })

        if not use_internet:
            continue

        missing_required_cols = []
        for rule in required_rules:
            expected = str(rule.get("expected_data_col") or rule.get("data_col") or rule.get("indicator") or "").strip()
            actual_col = _find_or_create_data_column(df, expected, str(rule.get("indicator", "")))
            rule["data_col"] = actual_col
            existing = df.at[idx, actual_col] if actual_col in df.columns else np.nan
            if _is_missing_value(existing):
                missing_required_cols.append((rule, actual_col))

        if not missing_required_cols:
            continue

        snapshot = fetch_scs_snapshot_online(symbol)
        yearly = fetch_scs_yearly_ratios_online(symbol)
        sarmaaya_snapshot = (
            fetch_sarmaaya_snapshot_authenticated(symbol, sarmaaya_session)
            if sarmaaya_session is not None
            else fetch_sarmaaya_snapshot_online(symbol)
        )
        psx_lookup = fetch_psx_screener_online_lookup().get(symbol, {})
        psx_company = fetch_psx_company_page_online(symbol)

        online_values = {}
        online_values.update(psx_lookup)
        online_values.update(psx_company)
        online_values.update(snapshot)
        online_values.update(yearly)
        online_values.update(sarmaaya_snapshot)

        for rule, actual_col in missing_required_cols:
            expected = str(rule.get("expected_data_col") or rule.get("data_col") or "").strip()
            candidates = [expected, str(rule.get("indicator", "")).strip()]
            value = None
            source = None

            for key in candidates:
                if key in online_values and not _is_missing_value(online_values[key]):
                    value = online_values[key]
                    if key in sarmaaya_snapshot:
                        source = "Online fallback: Sarmaaya stock page"
                    elif key in snapshot:
                        source = "Online fallback: SCS company snapshot"
                    elif key in yearly:
                        source = "Online fallback: SCS yearly ratios"
                    elif key in psx_lookup:
                        source = "Online fallback: PSX screener"
                    elif key in psx_company:
                        source = "Online fallback: PSX company page"
                    break

            # Map common aliases from embedded rules to online provider keys.
            alias_map = {
                "PE Ratio": "PE Ratio",
                "PB Ratio": "PB Ratio",
                "PS Ratio": "PS Ratio",
                "Price-to-Sales Ratio": "PS Ratio",
                "EV over EBITDA": "EV over EBITDA",
                "EV/EBITDA": "EV/EBITDA",
                "Sales Growth": "Sales Growth",
                "ROE": "ROE",
                "Debt / Equity": "Debt / Equity",
                "Div. Yield": "Div. Yield",
                "Oper. Margin": "Oper. Margin",
                "Profit Margin": "Profit Margin",
                "Int. Cov.": "Int. Cov.",
                "Current Ratio": "Current Ratio",
                "Tax Ratio": "Tax Ratio",
                "ROIC": "ROIC",
                "Operating Profit": "Operating Profit",
                "Net Profit": "Net Profit",
                "Free Cash Flows per Sale": "Free Cash Flows per Sale",
                "FCF / Sales": "FCF / Sales",
                "Days Receivable Outstanding": "Days Receivable Outstanding",
                "Days Sales of Inventory": "Days Sales of Inventory",
                "Days Payable Outstanding": "Days Payable Outstanding",
                "Cash Conversion Cycle": "Cash Conversion Cycle",
            }
            alias = alias_map.get(expected)
            if value is None and alias and alias in online_values and not _is_missing_value(online_values[alias]):
                value = online_values[alias]
                if alias in sarmaaya_snapshot:
                    source = "Online fallback: Sarmaaya stock page"
                elif alias in snapshot:
                    source = "Online fallback: SCS company snapshot"
                elif alias in yearly:
                    source = "Online fallback: SCS yearly ratios"
                elif alias in psx_lookup:
                    source = "Online fallback: PSX screener"
                elif alias in psx_company:
                    source = "Online fallback: PSX company page"

            if value is not None:
                _safe_set_cell(df, idx, actual_col, value)
                rule["data_col"] = actual_col
                enrichment_log.append({
                    "Symbol": symbol,
                    "Indicator": rule.get("indicator", ""),
                    "Data Column": actual_col,
                    "Value": value,
                    "Source": source or "Online fallback"
                })

    return df, enrichment_log, warnings


def evaluate_36_indicator_fundamentals(
    fundamentals_df,
    rules_df=None,
    auto_fill_missing_from_internet=True,
    sarmaaya_email: str = "",
    sarmaaya_password: str = "",
    sarmaaya_session_cookie: str = "",
    sarmaaya_authenticated_session: Optional[requests.Session] = None,
    uploaded_metric_overrides: Optional[Dict[str, Dict[str, Any]]] = None,
):
    fdf = fundamentals_df.copy()
    rdf = rules_df.copy() if rules_df is not None and not rules_df.empty else load_embedded_36_indicator_rules()
    fdf.columns = [str(c).strip() for c in fdf.columns]
    rdf.columns = [str(c).strip() for c in rdf.columns]

    sym_col = find_column(fdf, ["Symbol", "Scrip", "Ticker"])
    company_col = find_column(fdf, ["Company Name", "Name", "Company", "Security Name"])
    if sym_col is None:
        raise ValueError("Fundamentals data file must have Symbol/Scrip/Ticker column.")

    # Values approved in the Screenshot Import tab are injected before rule-column
    # detection, so they can satisfy both direct and 3Y-vs-5Y indicator rules.
    fdf = apply_uploaded_indicator_overrides(fdf, sym_col, uploaded_metric_overrides)

    ind_col = find_column(rdf, ["Indicator", "Metric", "Ratio", "Field"])
    data_col_col = find_column(rdf, ["Data Column", "Column", "Fundamental Column", "Source Column"])
    direction_col = find_column(rdf, ["Direction", "Type", "Rule Type"])
    weight_col = find_column(rdf, ["Weight", "Score Weight", "Points"])
    required_col = find_column(rdf, ["Required", "Mandatory"])
    why_col = find_column(rdf, ["Why Important", "Why", "Importance"])
    note_col = find_column(rdf, ["Formula / Note", "Formula", "Note", "Rules", "Rule"])
    source_col = find_column(rdf, ["Source URL", "Source", "URL"])
    good_max_col = find_column(rdf, ["Good Max", "Good Maximum", "Max Good"])
    avg_max_col = find_column(rdf, ["Average Max", "Avg Max", "Average Maximum", "Max Average"])
    good_min_col = find_column(rdf, ["Good Min", "Good Minimum", "Min Good"])
    avg_min_col = find_column(rdf, ["Average Min", "Avg Min", "Average Minimum", "Min Average"])

    missing = []
    if ind_col is None:
        missing.append("Indicator")
    if data_col_col is None:
        missing.append("Data Column")
    if direction_col is None:
        missing.append("Direction")
    if missing:
        raise ValueError("Rules file missing required column(s): " + ", ".join(missing))

    warnings = []
    rules = []

    for _, rule in rdf.iterrows():
        indicator = str(rule.get(ind_col, "")).strip()
        data_col_name = str(rule.get(data_col_col, "")).strip()
        direction = str(rule.get(direction_col, "")).strip().lower()
        if not indicator or not data_col_name or not direction:
            continue

        note = str(rule.get(note_col, "")).strip() if note_col else ""
        source = str(rule.get(source_col, "")).strip() if source_col else ""
        weight = safe_float(rule.get(weight_col, 3) if weight_col else 3, 3)
        weight = 3 if np.isnan(weight) or weight <= 0 else weight

        if direction == "manual_compare":
            parts = _split_manual_compare_columns(data_col_name)
            left_col = None
            right_col = None
            expected_description = ""

            if len(parts) >= 2:
                # Explicit non-temporal comparisons, e.g. Earnings Yield vs T-Bills or CCFO vs CPAT.
                if _normalize_metric_key(indicator) in {"earning yield", "earnings yield"}:
                    left_col = find_column(fdf, ["Earnings Yield", "Earning Yield", parts[0]])
                    right_col = find_column(fdf, ["T-Bills", "T Bills", "T-Bill Yield", "Treasury Bill Yield", parts[1]])
                else:
                    left_col = find_column(fdf, [parts[0]])
                    right_col = find_column(fdf, [parts[1]])
                expected_description = f"'{parts[0]}' and '{parts[1]}'"
            else:
                # True 3Y-vs-5Y rules. Require actual temporal columns so a present-value metric
                # such as 'Inv. Turnover' is never compared against itself by fuzzy matching.
                left_candidates, right_candidates = _manual_compare_column_candidates(data_col_name)
                left_col = find_column(fdf, left_candidates)
                right_col = find_column(fdf, right_candidates)
                if not _looks_like_period_column(left_col, "3y"):
                    left_col = None
                if not _looks_like_period_column(right_col, "5y"):
                    right_col = None
                expected_description = f"3Y and 5Y columns based on '{data_col_name}'"

            if left_col is not None and right_col is not None and left_col == right_col:
                # Never score a comparison of the same current-value column against itself.
                left_col = None
                right_col = None

            if left_col is None or right_col is None:
                warnings.append(
                    f"Manual compare columns not fully found for '{indicator}'. "
                    f"Expected {expected_description}. This indicator will still appear as Missing."
                )

            rules.append({
                "indicator": indicator,
                "data_col": data_col_name,
                "left_col": left_col,
                "right_col": right_col,
                "direction": direction,
                "good_max": np.nan,
                "avg_max": np.nan,
                "good_min": np.nan,
                "avg_min": np.nan,
                "weight": weight,
                "required": str(rule.get(required_col, "No")).strip() if required_col else "No",
                "why": str(rule.get(why_col, "")).strip() if why_col else "",
                "note": note,
                "source": source,
                "preference": _manual_compare_preference(note)
            })
            continue

        detected = find_column(fdf, _direct_data_column_candidates(indicator, data_col_name))
        if detected is None:
            warnings.append(
                f"Missing data column for rule '{indicator}' expected as '{data_col_name}'. "
                "This indicator will still appear as Missing."
            )

        rules.append({
            "indicator": indicator,
            "data_col": detected,
            "expected_data_col": data_col_name,
            "left_col": None,
            "right_col": None,
            "direction": direction,
            "good_max": rule.get(good_max_col, np.nan) if good_max_col else np.nan,
            "avg_max": rule.get(avg_max_col, np.nan) if avg_max_col else np.nan,
            "good_min": rule.get(good_min_col, np.nan) if good_min_col else np.nan,
            "avg_min": rule.get(avg_min_col, np.nan) if avg_min_col else np.nan,
            "weight": weight,
            "required": str(rule.get(required_col, "No")).strip() if required_col else "No",
            "why": str(rule.get(why_col, "")).strip() if why_col else "",
            "note": note,
            "source": source,
            "preference": ""
        })

    if not rules:
        raise ValueError("No valid rules matched the fundamentals data columns.")

    fdf["_BOT_SYMBOL"] = fdf[sym_col].astype(str).str.upper().str.strip()
    fdf = fdf[fdf["_BOT_SYMBOL"] != ""].copy()

    fdf, enrichment_log, enrichment_warnings = enrich_missing_required_indicators_from_internet(
        fdf=fdf,
        rules=rules,
        symbol_col=sym_col,
        use_internet=auto_fill_missing_from_internet,
        sarmaaya_email=sarmaaya_email,
        sarmaaya_password=sarmaaya_password,
        sarmaaya_session_cookie=sarmaaya_session_cookie,
        sarmaaya_authenticated_session=sarmaaya_authenticated_session,
    )
    warnings.extend(enrichment_warnings)

    # A second pass handles exact-match multi-year manual comparisons that can be
    # recovered from public yearly-ratio pages, currently Inventory Turnover 3Y vs 5Y.
    fdf, manual_enrichment_log, manual_enrichment_warnings = enrich_missing_manual_compare_from_internet(
        fdf=fdf,
        rules=rules,
        symbol_col=sym_col,
        use_internet=auto_fill_missing_from_internet,
        sarmaaya_email=sarmaaya_email,
        sarmaaya_password=sarmaaya_password,
        sarmaaya_session_cookie=sarmaaya_session_cookie,
        sarmaaya_authenticated_session=sarmaaya_authenticated_session,
    )
    enrichment_log.extend(manual_enrichment_log)
    warnings.extend(manual_enrichment_warnings)
    enrichment_source_lookup = {
        (str(item.get("Symbol", "")).upper(), str(item.get("Data Column", "")).strip()): item.get("Source", "")
        for item in enrichment_log
    }
    screenshot_source_lookup = {
        (str(sym).upper().strip(), str(metric).strip()): "Screenshot/manual import"
        for sym, values in (uploaded_metric_overrides or {}).items()
        if isinstance(values, dict)
        for metric in values.keys()
    }

    def _display_data_source(symbol: str, data_column_display: Any) -> str:
        display = str(data_column_display or "").strip()
        direct = enrichment_source_lookup.get((symbol, display))
        if direct:
            return direct
        screenshot_direct = screenshot_source_lookup.get((symbol, display))
        if screenshot_direct:
            return screenshot_direct
        if " / " in display:
            parts = [part.strip() for part in display.split(" / ") if part.strip()]
            if parts and all((symbol, part) in screenshot_source_lookup for part in parts):
                return "Screenshot/manual import"
        return "Uploaded fundamentals sheet"

    details = []
    finals = []

    for _, stock in fdf.iterrows():
        symbol = stock["_BOT_SYMBOL"]
        company_name = str(stock.get(company_col, "")).strip() if company_col else ""
        weighted_points = 0
        total_weight = 0
        good = avg = bad = missing_count = 0
        good_reasons, bad_reasons = [], []

        for rule in rules:
            if rule["direction"] == "manual_compare":
                if rule.get("left_col") is None or rule.get("right_col") is None:
                    if _normalize_metric_key(rule.get("indicator", "")) in {"earning yield", "earnings yield"}:
                        status, points, reason = "Missing", 0, "Earnings Yield or T-Bills benchmark column was not available. Enter the T-Bill benchmark in the dashboard sidebar or include a T-Bills column in the fundamentals sheet."
                    elif _normalize_metric_key(rule.get("indicator", "")) == "free cash flows per share":
                        current_fcf_share_col = find_column(fdf, ["FCF / Share", "FCF per Share", "Free Cash Flow per Share", "Free Cash Flows per Share"])
                        if current_fcf_share_col is not None:
                            current_fcf_share_value = stock.get(current_fcf_share_col, np.nan)
                            status, points, reason = "Missing", 0, (
                                f"Current Free Cash Flow per Share is available from '{current_fcf_share_col}', "
                                "but this 33-indicator rule requires 3Y and 5Y average FCF-per-share comparison values."
                            )
                            value_display = safe_float(current_fcf_share_value)
                            data_column_display = current_fcf_share_col
                        else:
                            status, points, reason = "Missing", 0, "Matching 3Y/5Y comparison columns were not found in the fundamentals sheet for this rule."
                            value_display = ""
                            data_column_display = rule["data_col"]
                    else:
                        status, points, reason = "Missing", 0, "Matching 3Y/5Y comparison columns were not found in the fundamentals sheet for this rule."
                        value_display = ""
                        data_column_display = rule["data_col"]
                else:
                    left_value = stock.get(rule["left_col"], np.nan)
                    right_value = stock.get(rule["right_col"], np.nan)
                    status, points, reason = _classify_manual_compare(left_value, right_value, rule["preference"])
                    value_display = f"{safe_float(left_value)} / {safe_float(right_value)}"
                    data_column_display = f'{rule["left_col"]} / {rule["right_col"]}'
            else:
                if rule.get("data_col") is None:
                    status, points, reason = "Missing", 0, f"Column '{rule.get('expected_data_col', '')}' was not available from the uploaded sheet; the bot could not derive it from available formula inputs or from the enabled online fallback sources."
                    value_display = ""
                    data_column_display = rule.get("expected_data_col", "")
                else:
                    value = stock.get(rule["data_col"], np.nan)
                    status, points, reason = _classify(
                        value=value,
                        direction=rule["direction"],
                        good_max=rule["good_max"],
                        avg_max=rule["avg_max"],
                        good_min=rule["good_min"],
                        avg_min=rule["avg_min"],
                    )
                    value_display = safe_float(value)
                    data_column_display = rule["data_col"]

            weight = rule["weight"]
            weighted_points += points * weight
            total_weight += weight

            if status == "Good":
                good += 1
                if len(good_reasons) < 6:
                    good_reasons.append(f'{rule["indicator"]} Good')
            elif status == "Average":
                avg += 1
            elif status == "Bad":
                bad += 1
                if len(bad_reasons) < 7:
                    bad_reasons.append(f'{rule["indicator"]} Bad: {reason}')
            else:
                missing_count += 1

            details.append({
                "Symbol": symbol,
                "Company Name": company_name,
                "Indicator": rule["indicator"],
                "Data Column": data_column_display,
                "Value": value_display,
                "Status": status,
                "Points": points,
                "Weight": weight,
                "Weighted Score": round(points * weight, 2),
                "Direction": rule["direction"],
                "Rule / Formula": rule["note"],
                "Reason": reason,
                "Why Important": rule["why"],
                "Source URL": rule["source"],
                "Data Source": _display_data_source(symbol, data_column_display)
            })

        final_score = round(weighted_points / total_weight, 1) if total_weight else 0
        checked_count = len(rules)

        if final_score >= 78 and bad <= max(3, checked_count * 0.18):
            view = "Strong"
            decision = "Invest / Accumulate"
        elif final_score >= 60 and bad <= max(6, checked_count * 0.32):
            view = "Average"
            decision = "Watchlist / Buy on Dip"
        else:
            view = "Weak"
            decision = "Avoid / Do Not Invest"

        if bad >= max(8, checked_count * 0.35):
            view = "Weak"
            decision = "Avoid / Do Not Invest"

        why_parts = []
        if good_reasons:
            why_parts.append("Strengths: " + ", ".join(good_reasons))
        if bad_reasons:
            why_parts.append("Risks: " + ", ".join(bad_reasons))
        if not why_parts:
            why_parts.append("Mostly average/missing indicators based on embedded rules.")

        finals.append({
            "Symbol": symbol,
            "Company Name": company_name,
            "Final Score": final_score,
            "Fundamental View": view,
            "Investment Decision": decision,
            "Good Indicators": good,
            "Average Indicators": avg,
            "Bad Indicators": bad,
            "Missing Indicators": missing_count,
            "Total Checked Indicators": checked_count,
            "Why": " | ".join(why_parts)
        })

    final_df = pd.DataFrame(finals).sort_values(["Final Score", "Good Indicators"], ascending=[False, False])
    detail_df = pd.DataFrame(details).sort_values(["Symbol", "Indicator"])

    summary = {
        "stocks_checked": int(final_df["Symbol"].nunique()) if not final_df.empty else 0,
        "rules_loaded": int(len(rules)),
        "invest_count": int(final_df["Investment Decision"].astype(str).str.startswith("Invest /").sum()) if not final_df.empty else 0,
        "watchlist_count": int(final_df["Investment Decision"].astype(str).str.startswith("Watchlist /").sum()) if not final_df.empty else 0,
        "avoid_count": int(final_df["Investment Decision"].astype(str).str.startswith("Avoid /").sum()) if not final_df.empty else 0,
    }

    return {
        "summary": summary,
        "final": final_df,
        "details": detail_df,
        "warnings": warnings,
        "enrichment_log": pd.DataFrame(enrichment_log)
    }


def check_file_readiness(df, file_type):
    warnings=[]; cols=[str(c) for c in df.columns]
    if file_type=='fundamentals':
        sc=find_column(df,['Symbol','Scrip','Ticker'])
        if sc is None: warnings.append('Missing Symbol/Scrip/Ticker column.')
        else:
            blanks=(df[sc].astype(str).str.strip()=='').sum(); dups=df[sc].astype(str).str.upper().str.strip().duplicated().sum()
            if blanks: warnings.append(f'{blanks} blank symbols found.')
            if dups: warnings.append(f'{dups} duplicate symbols found.')
    if file_type=='rules':
        for col in ['Indicator','Data Column','Direction']:
            if find_column(df,[col]) is None: warnings.append(f'Missing required rules column: {col}')
    return {'rows':int(len(df)),'columns':int(len(df.columns)),'columns_list':cols,'warnings':warnings}
