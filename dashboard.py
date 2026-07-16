import pandas as pd
import streamlit as st
from datetime import date
from psx_bot_advanced import (
    DEFAULT_SYMBOLS, get_all_psx_symbols, read_table_from_public_link,
    scan_symbols, evaluate_36_indicator_fundamentals,
    create_36_indicator_rules_template, create_fundamentals_data_template,
    load_embedded_36_indicator_rules, check_file_readiness, find_column,
    _try_sarmaaya_authenticated_session,
    fetch_sarmaaya_snapshot_authenticated, fetch_sarmaaya_yearly_series_authenticated,
    parse_screenshot_metric_text, parse_sarmaaya_category_table_text,
    parse_sarmaaya_main_snapshot_text,
    derive_sarmaaya_screenshot_overrides, ocr_sarmaaya_screenshot_image,
    check_tesseract_ocr_status
)


# Official PSX index-universe symbol lists used by the Fundamental Check scope filter.
# KSE-100 list: PSX recomposition implemented w.e.f. 01-Apr-2026.
KSE100_SYMBOLS_2026_04_01 = {
    'ABL','ABOT','AGP','AHCL','AICL','AIRLINK','AKBL','APL','ATLH','ATRL',
    'BAFL','BAHL','BNWM','BOP','BWCL','CHCC','CNERGY','COLG','CPHL','DCR',
    'DGKC','EFERT','ENGROH','FABL','FATIMA','FCCL','FFC','FFL','FHAM','GADT',
    'GAL','GHGL','GHNI','GLAXO','HALEON','HBL','HCAR','HGFA','HINOON','HMB',
    'HUBC','HUMNL','IBFL','ILP','INDU','INIL','ISL','JDWS','JVDC','KAPCO',
    'KEL','KOHC','KTML','LCI','LOTCHEM','LUCK','MARI','MCB','MEBL','MEHT',
    'MLCF','MTL','MUREB','NATF','NBP','NESTLE','NML','NPL','OGDC','PABC',
    'PAEL','PAKT','PGLC','PIBTL','PIOC','PKGS','POL','POWER','PPL','PSEL',
    'PSO','PSX','PTC','RMPL','SAZEW','SCBPL','SEARL','SHFA','SNGP','SRVI',
    'SSGC','SSOM','SYS','TGL','THALL','TPLRF1','TRG','UBL','UPFL','YOUW'
}

# KMI-30 current list in force before 25-May-2026, per PSX notice implemented 24-Nov-2025.
KMI30_SYMBOLS_UNTIL_2026_05_24 = {
    'AIRLINK','ATRL','CNERGY','CPHL','DGKC','EFERT','ENGROH','FCCL','FFC','FFL',
    'GAL','GHNI','GLAXO','HUBC','LUCK','MARI','MEBL','MLCF','MTL','NRL',
    'OGDC','PAEL','PPL','PRL','PSO','SAZEW','SEARL','SNGP','SSGC','SYS'
}

# KMI-30 recomposed list to be implemented w.e.f. 25-May-2026, per PSX notice dated 15-May-2026.
KMI30_SYMBOLS_FROM_2026_05_25 = {
    'AIRLINK','ATRL','CPHL','DGKC','EFERT','ENGROH','FCCL','FFC','FFL','GAL',
    'GHNI','HCAR','HUBC','LUCK','MARI','MEBL','MLCF','NML','NRL','OGDC',
    'PAEL','PPL','PRL','PSO','SAZEW','SEARL','SNGP','SSGC','SYS','TREET'
}


def get_kmi30_scope_symbols(today: date | None = None) -> set[str]:
    today = today or date.today()
    return KMI30_SYMBOLS_FROM_2026_05_25 if today >= date(2026, 5, 25) else KMI30_SYMBOLS_UNTIL_2026_05_24


def filter_fundamentals_by_symbols(df: pd.DataFrame, symbol_col: str, allowed_symbols: set[str]) -> pd.DataFrame:
    normalized = df[symbol_col].astype(str).str.upper().str.strip()
    return df[normalized.isin(allowed_symbols)].copy()

st.set_page_config(page_title='PSX Advanced Investor Bot', layout='wide', page_icon='📊')
st.title('📊 PSX Advanced Investor Bot')
st.caption('Google Sheets fundamentals + 33-indicator Good/Average/Bad investment decision engine')


def style_indicator_status(row):
    status = str(row.get('Status', '')).strip().lower()
    if status == 'bad':
        return ['background-color: #ffcccc; color: #8b0000; font-weight: bold'] * len(row)
    if status == 'good':
        return ['background-color: #d9f2d9; color: #145214'] * len(row)
    if status == 'average':
        return ['background-color: #fff2cc; color: #7f6000'] * len(row)
    if status == 'missing':
        return ['background-color: #eeeeee; color: #555555'] * len(row)
    return [''] * len(row)


def style_final_decision(row):
    decision = str(row.get('Investment Decision', '')).strip().lower()
    bad_count = row.get('Bad Indicators', 0)
    try:
        bad_count = float(bad_count)
    except Exception:
        bad_count = 0

    styles = [''] * len(row)
    for i, col in enumerate(row.index):
        if col == 'Investment Decision':
            if 'avoid' in decision:
                styles[i] = 'background-color: #ffcccc; color: #8b0000; font-weight: bold'
            elif 'invest' in decision:
                styles[i] = 'background-color: #d9f2d9; color: #145214; font-weight: bold'
            elif 'watchlist' in decision:
                styles[i] = 'background-color: #fff2cc; color: #7f6000; font-weight: bold'
        elif col == 'Bad Indicators' and bad_count > 0:
            styles[i] = 'background-color: #ffcccc; color: #8b0000; font-weight: bold'
    return styles


with st.sidebar:
    st.header('Main Settings')
    symbols_text = st.text_area('Symbols to scan', value=','.join(DEFAULT_SYMBOLS), height=110,
                                help='Write comma-separated symbols. Leave empty to scan all PSX symbols.')
    scan_all_if_empty = st.checkbox('If symbol box is empty, scan all PSX symbols', value=True)
    max_scan_symbols = st.number_input('Maximum symbols to scan', min_value=10, max_value=700, value=520, step=10)
    interval = st.selectbox('Price data mode', ['daily', 'intraday'], index=0)
    min_rows = st.slider('Minimum candles required', 30, 250, 80, 10)

    auto_fill_missing_required = st.checkbox(
        'Use slower internet fallback for still-missing required indicators (PSX + SCS + Sarmaaya)',
        value=False,
        help='Formula fallbacks always run locally. Turn this ON only when you want the bot to try public web sources for required values that are still missing; this can be much slower.'
    )

    sarmaaya_session_ready = st.session_state.get('sarmaaya_verified_session') is not None
    if sarmaaya_session_ready:
        st.success('Sarmaaya session connected. The Fundamental Check tab can reuse it when internet fallback is enabled.')
    else:
        st.info('Sarmaaya login and data-access testing are now in the dedicated 🔐 Sarmaaya Access tab.')

    t_bill_yield_benchmark = st.number_input(
        'T-Bill yield benchmark (%) for Earnings Yield rule',
        min_value=0.0,
        max_value=100.0,
        value=0.0,
        step=0.25,
        help='Enter the T-Bill benchmark you want to compare against. Leave 0 to keep the Earnings Yield comparison unscored unless your fundamentals sheet already includes a T-Bills column.'
    )

    st.divider()
    st.header('Google Sheets / Files')
    st.subheader('1) Latest Fundamentals Data')
    fundamentals_link = st.text_input('Paste latest fundamentals Google Sheet link', value='',
                                      help='One row per PSX symbol. Share as Anyone with the link can view.')
    fundamentals_file = st.file_uploader('Or upload fundamentals data CSV/Excel', type=['csv','xlsx'], key='fundamentals_upload')

    st.subheader('2) 33 Indicator Checking Rules')
    rules_link = st.text_input('Paste 33-indicator checking rules Google Sheet link', value='',
                               help='Rules file with Indicator, Data Column, Direction, thresholds, and Weight.')
    rules_file = st.file_uploader('Or upload 33-indicator rules CSV/Excel', type=['csv','xlsx'], key='rules_upload')

    st.subheader('3) Optional Price Upload')
    price_file = st.file_uploader('Upload price data CSV/Excel', type=['csv','xlsx'], key='price_upload')

    run_scan = st.button('Run Technical Scan', type='primary', use_container_width=True)
    run_fundamental = st.button('Run 33-Indicator Fundamental Check', type='secondary', use_container_width=True)

def read_uploaded_table(uploaded_file):
    if uploaded_file is None: return None
    name = uploaded_file.name.lower()
    return pd.read_csv(uploaded_file) if name.endswith('.csv') else pd.read_excel(uploaded_file)

@st.cache_data(show_spinner=False)
def cached_read_public_link(url: str):
    if not url or not url.strip(): return None
    return read_table_from_public_link(url.strip())

def load_optional_table(uploaded, link):
    if uploaded is not None: return read_uploaded_table(uploaded)
    if link and link.strip(): return cached_read_public_link(link.strip())
    return None

manual_symbols = [s.strip().upper() for s in symbols_text.replace('\n', ',').split(',') if s.strip()]
if manual_symbols:
    symbols = manual_symbols[:int(max_scan_symbols)]
else:
    if scan_all_if_empty:
        symbols = get_all_psx_symbols(limit=int(max_scan_symbols))
        st.sidebar.info(f'Empty symbol box: loaded {len(symbols)} symbols.')
    else:
        symbols = DEFAULT_SYMBOLS[:int(max_scan_symbols)]

uploaded_prices = read_uploaded_table(price_file)
try:
    fundamentals_df = load_optional_table(fundamentals_file, fundamentals_link)
except Exception as e:
    fundamentals_df = None
    st.sidebar.error(f'Fundamentals link/file failed: {e}')
try:
    rules_df = load_optional_table(rules_file, rules_link)
    if rules_df is None:
        rules_df = load_embedded_36_indicator_rules()
except Exception as e:
    rules_df = None
    st.sidebar.error(f'Rules link/file failed: {e}')

if fundamentals_df is not None: st.sidebar.success(f'Fundamentals loaded: {len(fundamentals_df)} rows')
if rules_df is not None:
    if rules_file is None and not rules_link.strip():
        st.sidebar.success(f'No rules file provided: using {len(rules_df)} embedded indicator rules automatically.')
    else:
        st.sidebar.success(f'Custom rules loaded: {len(rules_df)} rows')

# Sarmaaya authentication values are managed in the dedicated Access tab.
sarmaaya_email = st.session_state.get('sarmaaya_email_input', '')
sarmaaya_password = st.session_state.get('sarmaaya_password_input', '')
sarmaaya_session_cookie = st.session_state.get('sarmaaya_cookie_input', '')
sarmaaya_verified_session = st.session_state.get('sarmaaya_verified_session')
if 'screenshot_metric_overrides' not in st.session_state:
    st.session_state['screenshot_metric_overrides'] = {}

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs(['📈 Technical Scanner','🏆 Fundamental Check','📋 Indicator Detail','✅ File Readiness','⚙️ Templates & Help','🔐 Sarmaaya Access','📋 Sarmaaya Table Import','🖼️ Screenshot Import'])

with tab6:
    st.subheader('Sarmaaya Login & Data Access')
    st.markdown(
        'Connect Sarmaaya once here, test whether the session can read ratio data, and then reuse the verified session in the Fundamental Check tab. '
        'The bot keeps entered credentials/cookies only in the current Streamlit session and does not write them to files.'
    )

    login_col, test_col = st.columns([1.15, 1])
    with login_col:
        st.markdown('### 1) Connect Sarmaaya')
        sarmaaya_email_tab = st.text_input('Sarmaaya email / login ID', value=st.session_state.get('sarmaaya_email_input', ''), key='sarmaaya_email_input')
        sarmaaya_password_tab = st.text_input('Sarmaaya password', value=st.session_state.get('sarmaaya_password_input', ''), type='password', key='sarmaaya_password_input')
        sarmaaya_cookie_tab = st.text_area(
            'Optional Sarmaaya Cookie header value',
            value=st.session_state.get('sarmaaya_cookie_input', ''),
            height=110,
            key='sarmaaya_cookie_input',
            help='Paste only the value after Cookie: from your browser request headers. Keep it private.'
        )
        st.caption('Use email/password or a valid browser Cookie value. Cookie mode is usually better when Sarmaaya uses browser-based or Google sign-in sessions.')
        connect_clicked = st.button('Connect / Test Sarmaaya Session', type='primary', use_container_width=True, key='connect_sarmaaya_access_tab')
        clear_clicked = st.button('Clear Sarmaaya Session', use_container_width=True, key='clear_sarmaaya_access_tab')
        if clear_clicked:
            st.session_state.pop('sarmaaya_verified_session', None)
            st.session_state.pop('sarmaaya_last_auth_note', None)
            st.session_state.pop('sarmaaya_last_extract_result', None)
            st.session_state['sarmaaya_auth_test_passed'] = False
            st.success('Sarmaaya session cleared from this bot session.')
        if connect_clicked:
            with st.spinner('Connecting to Sarmaaya...'):
                session_obj, auth_note = _try_sarmaaya_authenticated_session(
                    email=sarmaaya_email_tab,
                    password=sarmaaya_password_tab,
                    session_cookie=sarmaaya_cookie_tab,
                )
            st.session_state['sarmaaya_last_auth_note'] = auth_note
            if session_obj is not None:
                st.session_state['sarmaaya_verified_session'] = session_obj
                st.session_state['sarmaaya_auth_test_passed'] = True
                st.success(auth_note or 'Sarmaaya session is available for bot data requests.')
            else:
                st.session_state.pop('sarmaaya_verified_session', None)
                st.session_state['sarmaaya_auth_test_passed'] = False
                st.warning(auth_note or 'Sarmaaya session could not be verified automatically.')

        auth_note_existing = st.session_state.get('sarmaaya_last_auth_note')
        if auth_note_existing and not connect_clicked:
            st.info(auth_note_existing)

    with test_col:
        st.markdown('### 2) Test Extractable Sarmaaya Data')
        sarmaaya_test_symbol = st.text_input('Test symbol', value='INDU', key='sarmaaya_test_symbol').strip().upper()
        extract_clicked = st.button('Extract Test Data From Sarmaaya', use_container_width=True, key='extract_sarmaaya_test_data')
        session_for_test = st.session_state.get('sarmaaya_verified_session')
        if extract_clicked:
            if session_for_test is None:
                st.warning('Connect Sarmaaya first, then run the extraction test.')
            elif not sarmaaya_test_symbol:
                st.warning('Enter a test symbol, for example INDU.')
            else:
                with st.spinner(f'Extracting Sarmaaya data for {sarmaaya_test_symbol}...'):
                    snapshot = fetch_sarmaaya_snapshot_authenticated(sarmaaya_test_symbol, session_for_test)
                    series = fetch_sarmaaya_yearly_series_authenticated(sarmaaya_test_symbol, session_for_test)
                st.session_state['sarmaaya_last_extract_result'] = {
                    'symbol': sarmaaya_test_symbol,
                    'snapshot': snapshot,
                    'series': series,
                }
        extract_result = st.session_state.get('sarmaaya_last_extract_result')
        if extract_result:
            sym = extract_result.get('symbol', '')
            snapshot = extract_result.get('snapshot', {}) or {}
            series = extract_result.get('series', {}) or {}
            st.success(f'Sarmaaya extraction test completed for {sym}.')
            st.metric('Single-value fields found', len(snapshot))
            st.metric('3Y/5Y series groups found', len(series))
            if snapshot:
                st.markdown('**Snapshot values found**')
                st.dataframe(pd.DataFrame([{'Field': k, 'Value': v} for k, v in snapshot.items()]), use_container_width=True, hide_index=True)
            else:
                st.warning('No snapshot fields were extracted from the authenticated Sarmaaya page response.')
            if series:
                st.markdown('**Series values found**')
                series_rows = []
                for metric, values in series.items():
                    series_rows.append({'Metric': metric, 'Values': ', '.join(str(v) for v in values)})
                st.dataframe(pd.DataFrame(series_rows), use_container_width=True, hide_index=True)
            else:
                st.warning('No usable ratio-series values were extracted from the authenticated Sarmaaya page response.')

    with st.expander('How to copy the Sarmaaya Cookie value', expanded=False):
        st.markdown(
            '1. Log in to Sarmaaya in Chrome.\n'
            '2. Open a Sarmaaya stock page.\n'
            '3. Press **F12** → **Network** → refresh the page.\n'
            '4. Click the main Sarmaaya page request.\n'
            '5. In **Request Headers**, copy only the value after **Cookie:**.\n'
            '6. Paste it in the Cookie field above.\n\n'
            '**Do not share the Cookie value in chat or screenshots.**'
        )

with tab1:
    st.subheader('Technical Scanner')
    if not manual_symbols and scan_all_if_empty:
        st.warning(f'All-symbol scan mode is ON. The bot may scan up to {len(symbols)} symbols. This can take time.')
    if run_scan:
        with st.spinner('Scanning technical data...'):
            scan_df = scan_symbols(symbols=symbols, interval=interval, min_rows=min_rows, uploaded_prices=uploaded_prices, fundamentals_df=fundamentals_df)
        st.dataframe(scan_df, use_container_width=True, height=550)
        st.download_button('Download technical scanner CSV', data=scan_df.to_csv(index=False).encode('utf-8'), file_name='technical_scanner_results.csv', mime='text/csv')
    else:
        st.info('Click Run Technical Scan from the sidebar.')

with tab2:
    st.subheader('Fundamental Check — 33 Indicators + Invest / Avoid Decision')
    st.markdown('This tab checks your fundamentals against the 33 indicator rules and gives Good/Average/Bad status, final score, invest decision, and reasons.')
    if fundamentals_df is None:
        st.error("Kindly paste fundamental file link or upload file first.")
    elif rules_df is None:
        st.error("Embedded indicator rules could not be loaded.")
    else:
        sym_col_fast = find_column(fundamentals_df, ['Symbol', 'Scrip', 'Ticker'])
        company_col_fast = find_column(fundamentals_df, ['Company Name', 'Name', 'Company', 'Security Name'])
        if sym_col_fast is None:
            st.error('Fundamentals data file must have Symbol/Scrip/Ticker column.')
        else:
            st.markdown('### Choose Fundamental Check Universe')
            scope = st.radio(
                'Analysis universe',
                [
                    'Selected Symbol — fastest',
                    'KSE-100 Symbols only',
                    'KMI-30 Symbols only',
                    'All Symbols in fundamentals file'
                ],
                index=0,
                horizontal=False,
                key='fundamental_check_scope'
            )

            selected_source_symbol = None
            selected_source_label = None
            selected_subset = fundamentals_df
            selected_universe_label = scope
            allowed_index_symbols = None

            if scope.startswith('Selected Symbol'):
                source_labels = []
                label_to_symbol = {}
                source_view = fundamentals_df.copy()
                source_view['_BOT_FAST_SYMBOL'] = source_view[sym_col_fast].astype(str).str.upper().str.strip()
                source_view = source_view[source_view['_BOT_FAST_SYMBOL'] != '']
                for _, row in source_view.iterrows():
                    sym = str(row.get('_BOT_FAST_SYMBOL', '')).strip()
                    cname = str(row.get(company_col_fast, '')).strip() if company_col_fast else ''
                    label = f'{sym} — {cname}' if cname else sym
                    source_labels.append(label)
                    label_to_symbol[label] = sym

                source_query = st.text_input(
                    'Type symbol or company name',
                    value='',
                    placeholder='Example: NBP or National Bank',
                    key='fundamental_source_search_query'
                ).strip()
                filtered_source_labels = source_labels
                if source_query:
                    q = source_query.lower()
                    filtered_source_labels = [label for label in source_labels if q in label.lower()]

                if filtered_source_labels:
                    selected_source_label = st.selectbox(
                        'Select symbol/company to check',
                        options=filtered_source_labels,
                        key='fundamental_source_company_select'
                    )
                    selected_source_symbol = label_to_symbol.get(selected_source_label)
                    selected_subset = fundamentals_df[
                        fundamentals_df[sym_col_fast].astype(str).str.upper().str.strip() == str(selected_source_symbol).upper()
                    ].copy()
                else:
                    st.warning('No matching symbol or company name found in the fundamentals file.')
                    selected_subset = fundamentals_df.iloc[0:0].copy()
            elif scope.startswith('KSE-100'):
                allowed_index_symbols = KSE100_SYMBOLS_2026_04_01
                selected_subset = filter_fundamentals_by_symbols(fundamentals_df, sym_col_fast, allowed_index_symbols)
                found = len(selected_subset)
                st.info(f'KSE-100 universe selected: {found} symbols found in your fundamentals file out of {len(allowed_index_symbols)} official KSE-100 symbols.')
            elif scope.startswith('KMI-30'):
                allowed_index_symbols = get_kmi30_scope_symbols()
                selected_subset = filter_fundamentals_by_symbols(fundamentals_df, sym_col_fast, allowed_index_symbols)
                found = len(selected_subset)
                effective_note = 'KMI-30 list effective from 25-May-2026' if date.today() >= date(2026, 5, 25) else 'KMI-30 list currently in force before 25-May-2026'
                st.info(f'{effective_note}: {found} symbols found in your fundamentals file out of {len(allowed_index_symbols)} official KMI-30 symbols.')
            else:
                selected_subset = fundamentals_df.copy()
                st.info(f'All-symbol universe selected: {len(selected_subset)} rows from your fundamentals file will be checked.')

            # Make it visible that screenshot-import data is active for the selected universe.
            saved_screenshot_overrides = st.session_state.get('screenshot_metric_overrides', {})
            if saved_screenshot_overrides:
                if scope.startswith('Selected Symbol'):
                    active_symbol_key = str(selected_source_symbol or '').upper().strip()
                    active_values = saved_screenshot_overrides.get(active_symbol_key, {})
                    if active_values:
                        st.success(
                            f'Imported Sarmaaya values are active for **{active_symbol_key}**: '
                            f'{len(active_values)} derived metrics will be injected into Fundamental Check before scoring.'
                        )
                    else:
                        st.caption('No saved Sarmaaya Table/Screenshot Import values were found for the currently selected symbol.')
                else:
                    st.caption(
                        f'Sarmaaya Table/Screenshot Import data is saved for {len(saved_screenshot_overrides)} symbol(s). '
                        'Any matching symbols in this universe will use those values during Fundamental Check.'
                    )

            run_button_label = {
                'Selected Symbol — fastest': 'Run Selected Symbol Fundamental Check',
                'KSE-100 Symbols only': 'Run KSE-100 Fundamental Check',
                'KMI-30 Symbols only': 'Run KMI-30 Fundamental Check',
                'All Symbols in fundamentals file': 'Run All-Symbol Fundamental Check',
            }.get(scope, 'Run Fundamental Check')

            run_selected_check = st.button(
                run_button_label,
                type='primary',
                use_container_width=True,
                disabled=selected_subset.empty,
                key='run_fundamental_check_in_tab'
            )

            if run_fundamental or run_selected_check:
                eval_df = selected_subset
                try:
                    if scope.startswith('Selected Symbol'):
                        spinner_text = 'Checking selected symbol against your 33 indicator rules...'
                    elif scope.startswith('KSE-100'):
                        spinner_text = 'Checking KSE-100 symbols against your 33 indicator rules...'
                    elif scope.startswith('KMI-30'):
                        spinner_text = 'Checking KMI-30 symbols against your 33 indicator rules...'
                    else:
                        spinner_text = 'Checking all symbols in your fundamentals file against your 33 indicator rules...'
                    with st.spinner(spinner_text):
                        evaluation_df = eval_df.copy()
                        if 'T-Bills' not in evaluation_df.columns and t_bill_yield_benchmark > 0:
                            evaluation_df['T-Bills'] = float(t_bill_yield_benchmark)
                        result = evaluate_36_indicator_fundamentals(
                            evaluation_df,
                            rules_df,
                            auto_fill_missing_from_internet=auto_fill_missing_required,
                            sarmaaya_email=sarmaaya_email,
                            sarmaaya_password=sarmaaya_password,
                            sarmaaya_session_cookie=sarmaaya_session_cookie,
                            sarmaaya_authenticated_session=sarmaaya_verified_session,
                            uploaded_metric_overrides=st.session_state.get('screenshot_metric_overrides', {}),
                        )
                    st.session_state['fundamental_result'] = result
                    st.session_state['fundamental_result_scope'] = scope
                    st.session_state['fundamental_result_symbol'] = selected_source_symbol if scope.startswith('Selected Symbol') else ''
                except Exception as e:
                    st.error(f'Fundamental check failed: {e}')
                    result = None
            else:
                result = st.session_state.get('fundamental_result')

            if result is None:
                st.info('Choose the analysis universe and click its run button. Selected Symbol is fastest; KSE-100 and KMI-30 check only those index members present in your fundamentals file; All Symbols checks the full file. Formula fallbacks still work locally; the optional internet fallback is off by default for speed.')
            else:
                final_df = result['final']
                detail_df = result['details']
                result_scope = st.session_state.get('fundamental_result_scope', 'All Symbols in fundamentals file')
                if str(result_scope).startswith('Selected Symbol'):
                    st.success('Selected-symbol fundamental result is ready.')
                elif str(result_scope).startswith('KSE-100'):
                    st.success('KSE-100 fundamental result is ready and reused while you filter/view it.')
                elif str(result_scope).startswith('KMI-30'):
                    st.success('KMI-30 fundamental result is ready and reused while you filter/view it.')
                else:
                    st.success('All-symbol fundamental result is ready and reused while you filter/view it.')

                st.subheader('Check a Specific Symbol / Company Fundamentally')
                st.info(
                    'Select a result below and the bot will show Good / Average / Bad indicator status plus the '
                    'fundamental Invest / Watchlist / Avoid decision with reasons.'
                )

                company_labels = []
                if not final_df.empty:
                    for _, row in final_df.iterrows():
                        sym = str(row.get('Symbol', '')).strip()
                        cname = str(row.get('Company Name', '')).strip()
                        label = f'{sym} — {cname}' if cname else sym
                        company_labels.append(label)

                search_query = st.text_input(
                    'Filter analyzed results by symbol or company name',
                    value='',
                    placeholder='Example: NBP or National Bank',
                    key='fundamental_search_query'
                ).strip()

                filtered_labels = company_labels
                if search_query:
                    q = search_query.lower()
                    filtered_labels = [label for label in company_labels if q in label.lower()]

                selected_company_label = None
                if filtered_labels:
                    selected_company_label = st.selectbox(
                        'Select analyzed symbol/company',
                        options=filtered_labels,
                        key='fundamental_company_select'
                    )
                elif search_query:
                    st.warning('No matching analyzed symbol or company name found in the current result.')

                if selected_company_label:
                    selected_symbol = selected_company_label.split(' — ')[0].strip()
                    selected_final = final_df[
                        final_df['Symbol'].astype(str).str.upper() == selected_symbol.upper()
                    ]
                    selected_detail = detail_df[
                        detail_df['Symbol'].astype(str).str.upper() == selected_symbol.upper()
                    ]

                    if not selected_final.empty:
                        selected_row = selected_final.iloc[0]
                        st.markdown('### Fundamental Analysis Result')

                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric('Symbol', str(selected_row.get('Symbol', '')))
                        m2.metric('Final Score', f"{selected_row.get('Final Score', 0)}")
                        m3.metric('Fundamental View', str(selected_row.get('Fundamental View', '')))
                        m4.metric('Decision', str(selected_row.get('Investment Decision', '')))

                        selected_company_name = str(selected_row.get('Company Name', '')).strip()
                        if selected_company_name:
                            st.write(f'**Company Name:** {selected_company_name}')

                        saved_snapshot = st.session_state.get('screenshot_metric_overrides', {}).get(selected_symbol, {})
                        snapshot_order = [
                            'Sarmaaya Current Price', 'Sarmaaya Intrinsic Value', 'Sarmaaya Margin of Safety %',
                            'Sarmaaya Score', 'Sarmaaya Aggressive Rank', 'Sarmaaya Volume Today',
                            'Sarmaaya Price Change', 'Sarmaaya Price Change %', 'Sarmaaya High Price', 'Sarmaaya Low Price'
                        ]
                        snapshot_rows = [
                            {'Metric': metric, 'Value': saved_snapshot.get(metric)}
                            for metric in snapshot_order
                            if metric in saved_snapshot
                        ]
                        if snapshot_rows:
                            st.markdown('#### Sarmaaya Main Snapshot Imported from Screenshot')
                            st.dataframe(pd.DataFrame(snapshot_rows), use_container_width=True, hide_index=True)

                        st.write('**Should I invest fundamentally?**', str(selected_row.get('Investment Decision', '')))
                        st.write('**Why:**', str(selected_row.get('Why', '')))

                        s1, s2, s3, s4 = st.columns(4)
                        s1.metric('Good Indicators', int(selected_row.get('Good Indicators', 0)))
                        s2.metric('Average Indicators', int(selected_row.get('Average Indicators', 0)))
                        s3.metric('Bad Indicators', int(selected_row.get('Bad Indicators', 0)))
                        s4.metric('Missing Indicators', int(selected_row.get('Missing Indicators', 0)))

                        st.markdown('#### Indicator-wise Good / Average / Bad Status')
                        selected_columns = [
                            'Indicator', 'Value', 'Status', 'Points', 'Weight',
                            'Direction', 'Reason', 'Why Important', 'Data Source'
                        ]
                        selected_columns = [c for c in selected_columns if c in selected_detail.columns]
                        selected_view_df = selected_detail[selected_columns].copy()
                        st.dataframe(
                            selected_view_df.style.apply(style_indicator_status, axis=1),
                            use_container_width=True,
                            height=520
                        )

                        st.download_button(
                            'Download selected company fundamental detail CSV',
                            data=selected_detail.to_csv(index=False).encode('utf-8'),
                            file_name=f'{selected_symbol}_fundamental_detail.csv',
                            mime='text/csv',
                            key='download_selected_fundamental_detail'
                        )

                st.divider()

                c1,c2,c3,c4,c5 = st.columns(5)
                c1.metric('Stocks Checked', result['summary']['stocks_checked'])
                c2.metric('Rules Loaded', result['summary']['rules_loaded'])
                c3.metric('Invest', result['summary']['invest_count'])
                c4.metric('Watchlist', result['summary']['watchlist_count'])
                c5.metric('Avoid', result['summary']['avoid_count'])
                options = sorted(final_df['Investment Decision'].unique().tolist())
                filt = st.multiselect('Filter by decision', options, default=options, key='fundamental_decision_filter')
                filtered_final_df = final_df[final_df['Investment Decision'].isin(filt)].copy()
                st.dataframe(
                    filtered_final_df.style.apply(style_final_decision, axis=1),
                    use_container_width=True,
                    height=560
                )
                st.download_button('Download final investment decision CSV', data=final_df.to_csv(index=False).encode('utf-8'), file_name='psx_36_indicator_final_decision.csv', mime='text/csv')
                if result['warnings']:
                    st.subheader('Warnings')
                    for w in result['warnings']: st.warning(w)

                enrichment_log = result.get('enrichment_log')
                if enrichment_log is not None and not enrichment_log.empty:
                    with st.expander('Online / formula fallback values used'):
                        st.dataframe(enrichment_log, use_container_width=True, height=320)
                        st.download_button(
                            'Download fallback enrichment log CSV',
                            data=enrichment_log.to_csv(index=False).encode('utf-8'),
                            file_name='psx_fundamentals_online_enrichment_log.csv',
                            mime='text/csv',
                            key='download_enrichment_log'
                        )


with tab7:
    st.subheader('Sarmaaya Table Import — Recommended, No OCR Needed')
    st.markdown(
        'Copy the visible Sarmaaya table data from the website and paste it here. '
        'This is **more accurate than screenshots** because the bot reads the text directly—no Tesseract/OCR required. '
        'Paste the five category tables for one symbol; the bot will calculate the 3Y/5Y inputs and use them in Fundamental Check.'
    )

    paste_symbol = st.text_input(
        'Symbol these pasted Sarmaaya tables belong to', value='INDU', key='sarmaaya_paste_symbol'
    ).strip().upper()

    st.info(
        'Recommended method: open Sarmaaya for the symbol, highlight/copy each category table, and paste it into the matching box below. '
        'The text can include headers such as TTM, 2025, 2024, 2023, 2022, 2021.'
    )

    paste_categories = [
        ('Growth', 'growth', 'Revenue, Operating Profit, Net Profit, EPS rows.'),
        ('Stability', 'stability', 'Margins, debt, cashflow from operations, ROE, turnover rows.'),
        ('Valuation', 'valuation', 'P/E, PEG, yield, P/B, P/S, dividend yield, EV/EBITDA rows.'),
        ('Inventory', 'inventory', 'Inventory turnover, DSO, DSI, DPO, cash conversion cycle rows.'),
        ('Cashflow', 'cashflow', 'FCF/share, FCF/sales, FCF/CFO, ROIC rows.'),
    ]

    pasted_category_texts = {}
    paste_cols = st.columns(2)
    for idx, (label, key, helper) in enumerate(paste_categories):
        with paste_cols[idx % 2]:
            st.markdown(f'#### {idx + 1}. {label}')
            st.caption(helper)
            pasted_category_texts[key] = st.text_area(
                f'Paste {label} Sarmaaya table text',
                height=220,
                key=f'sarmaaya_paste_text_{key}',
                placeholder=f'Paste copied text from the Sarmaaya {label} table here.'
            )

    with st.expander('Optional: paste Main Snapshot / Margin of Safety text', expanded=False):
        pasted_main_snapshot_text = st.text_area(
            'Paste Main Snapshot text',
            height=160,
            key='sarmaaya_paste_text_mainpage',
            placeholder='Optional. Paste copied main-page text if available to capture Margin of Safety, Score, Rank, Current Price, etc.'
        )

    pasted_source_rows = []
    for _label, key, _helper in paste_categories:
        pasted_source_rows.extend(parse_sarmaaya_category_table_text(pasted_category_texts.get(key, ''), key))

    pasted_combined_values = derive_sarmaaya_screenshot_overrides(pasted_source_rows)
    pasted_combined_values.update(parse_sarmaaya_main_snapshot_text(pasted_main_snapshot_text))

    if pasted_source_rows:
        st.markdown('### Parsed Sarmaaya Source Tables')
        st.caption('Review the rows below. The bot converts these periods into the 33-indicator values required by Fundamental Check.')
        st.dataframe(pd.DataFrame(pasted_source_rows), use_container_width=True, height=360)
    elif any(str(txt).strip() for txt in pasted_category_texts.values()):
        st.warning(
            'Text was pasted, but no known Sarmaaya table rows were recognized yet. '
            'Copy the full category table including metric names and numbers, or correct values in the derived-value editor below.'
        )

    pasted_rows = [
        {'Metric': metric, 'Value': value}
        for metric, value in pasted_combined_values.items()
    ]
    if pasted_rows:
        pasted_values_df = pd.DataFrame(pasted_rows, columns=['Metric', 'Value'])
    else:
        pasted_values_df = pd.DataFrame(columns=['Metric', 'Value'])

    st.markdown('### Derived Values to Save')
    st.caption('These are the exact values the Fundamental Check engine will use. You may edit a value before saving.')
    edited_pasted_df = st.data_editor(
        pasted_values_df,
        num_rows='dynamic',
        use_container_width=True,
        key='sarmaaya_pasted_values_editor'
    )

    paste_save_col, paste_clear_col = st.columns(2)
    with paste_save_col:
        save_pasted_values = st.button(
            'Save Pasted Sarmaaya Values for This Symbol',
            type='primary',
            use_container_width=True,
            key='save_sarmaaya_pasted_values'
        )
    with paste_clear_col:
        clear_pasted_values = st.button(
            'Clear Imported Sarmaaya Values for This Symbol',
            use_container_width=True,
            key='clear_sarmaaya_pasted_values'
        )

    if save_pasted_values:
        if not paste_symbol:
            st.error('Enter the PSX symbol before saving pasted Sarmaaya values.')
        else:
            clean_paste_map = {}
            for _, row in edited_pasted_df.iterrows():
                metric = str(row.get('Metric', '')).strip()
                value = row.get('Value', None)
                if not metric:
                    continue
                try:
                    value_num = float(str(value).replace(',', '').replace('%', '').strip())
                except Exception:
                    continue
                clean_paste_map[metric] = value_num
            if not clean_paste_map and pasted_combined_values:
                clean_paste_map = {str(metric): float(value) for metric, value in pasted_combined_values.items()}
            if clean_paste_map:
                normalized_paste_symbol = str(paste_symbol).upper().strip()
                existing = st.session_state['screenshot_metric_overrides'].get(normalized_paste_symbol, {})
                merged = dict(existing)
                merged.update(clean_paste_map)
                st.session_state['screenshot_metric_overrides'][normalized_paste_symbol] = merged
                st.session_state.pop('fundamental_result', None)
                st.session_state.pop('fundamental_result_scope', None)
                st.session_state.pop('fundamental_result_symbol', None)
                st.success(
                    f'Saved {len(clean_paste_map)} pasted Sarmaaya values for {normalized_paste_symbol}. '
                    'Cached Fundamental Check results were cleared. Run Fundamental Check again for this symbol.'
                )
            else:
                st.error(
                    'No numeric Sarmaaya values were found to save. Paste the full table text including metric names and numbers, '
                    'or add Metric / Value rows manually in the derived-value editor.'
                )

    if clear_pasted_values and paste_symbol:
        normalized_paste_symbol = str(paste_symbol).upper().strip()
        st.session_state['screenshot_metric_overrides'].pop(normalized_paste_symbol, None)
        st.session_state.pop('fundamental_result', None)
        st.session_state.pop('fundamental_result_scope', None)
        st.session_state.pop('fundamental_result_symbol', None)
        st.success(f'Cleared imported Sarmaaya values for {normalized_paste_symbol}. Cached Fundamental Check result was also cleared.')

    saved_pasted_for_symbol = st.session_state.get('screenshot_metric_overrides', {}).get(paste_symbol, {})
    if saved_pasted_for_symbol:
        st.markdown('### Saved Imported Values for This Symbol')
        st.dataframe(pd.DataFrame([{'Metric': k, 'Value': v} for k, v in saved_pasted_for_symbol.items()]), use_container_width=True, height=280)


with tab8:
    st.subheader('6 Screenshot Import — Sarmaaya Tables + Main Snapshot')
    st.markdown(
        'Upload the **five Sarmaaya category tables** for one symbol: **Growth, Stability, Valuation, Inventory, and Cashflow**, '
        'plus the **Main Snapshot / Margin of Safety** image. The bot will read each image where OCR is available, let you review the extracted values, '
        'and save them into this running session. Fundamental Check will then use the table values before marking indicators as Missing, '
        'and it will also show the Sarmaaya snapshot metrics when available.'
    )

    screenshot_symbol = st.text_input(
        'Symbol these screenshots belong to', value='INDU', key='screenshot_import_symbol'
    ).strip().upper()

    st.markdown('### OCR Setup for Screenshot Reading')
    st.caption(
        'These Sarmaaya screenshots are table images. The bot needs the **Tesseract OCR application** installed on Windows, '
        'not only the Python `pytesseract` package. If Tesseract is installed but not detected, paste its executable path below.'
    )
    tesseract_path_input = st.text_input(
        'Optional Tesseract executable path',
        value=st.session_state.get('screenshot_tesseract_path', ''),
        key='screenshot_tesseract_path',
        placeholder=r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    )
    ocr_status = check_tesseract_ocr_status(tesseract_path_input)
    if ocr_status.get('available'):
        st.success(ocr_status.get('message', 'Tesseract OCR is ready.'))
    else:
        st.error(ocr_status.get('message', 'Tesseract OCR is not available.'))
        st.info(
            'After installing Tesseract-OCR, reopen the bot or paste the path above. '
            'The screenshot extractor will then read the tables automatically.'
        )

    screenshot_categories = [
        ('Main Snapshot / Margin of Safety', 'mainpage', 'Examples: Intrinsic Value, Margin of Safety, Sarmaaya Score, Aggressive Rank, current price.'),
        ('Growth', 'growth', 'Examples: Sales Growth, EPS Growth, Net Profit growth, Operating Profit growth.'),
        ('Stability', 'stability', 'Examples: Current Ratio, Debt / Equity, Interest Coverage, ROE, Total Debt growth.'),
        ('Valuation', 'valuation', 'Examples: P/E, PEG, Earnings Yield, P/B, P/S, Dividend Yield, EV/EBITDA.'),
        ('Inventory', 'inventory', 'Examples: Inventory Turnover, DSO, DSI, DPO, Cash Conversion Cycle.'),
        ('Cashflow', 'cashflow', 'Examples: Operating CF, Net Change in Cash, FCF / Share, FCF per Sale, FCF per CFO, CCFO, CPAT.'),
    ]

    st.markdown('### Upload the 6 Sarmaaya Screenshots')
    image_uploads = {}
    upload_cols = st.columns(2)
    for idx, (label, key, help_text) in enumerate(screenshot_categories):
        with upload_cols[idx % 2]:
            st.markdown(f'#### {idx + 1}. {label}')
            st.caption(help_text)
            image_uploads[key] = st.file_uploader(
                f'Upload {label} image',
                type=['png', 'jpg', 'jpeg', 'webp'],
                accept_multiple_files=False,
                key=f'screenshot_upload_{key}'
            )

    uploaded_count = sum(1 for image_file in image_uploads.values() if image_file is not None)
    st.info(f'{uploaded_count} of 6 screenshot slots uploaded for **{screenshot_symbol or "this symbol"}**. The five ratio-table screenshots fill missing indicators; the Main Snapshot image adds Margin of Safety and score fields.')

    extracted_text_by_category = {}
    any_ocr_failed = False
    if uploaded_count:
        st.caption('Uploaded screenshots are processed only in the current running bot session.')
        preview_cols = st.columns(2)
        for idx, (label, key, _) in enumerate(screenshot_categories):
            image_file = image_uploads.get(key)
            if image_file is None:
                continue
            with preview_cols[idx % 2]:
                st.image(image_file, caption=f'{label}: {image_file.name}', use_container_width=False, width=360)
            ocr_text = ''
            try:
                from PIL import Image
                image_file.seek(0)
                image = Image.open(image_file)
                ocr_text = ocr_sarmaaya_screenshot_image(image, tesseract_path_input) or ''
                if not ocr_text.strip():
                    any_ocr_failed = True
            except Exception:
                any_ocr_failed = True
            extracted_text_by_category[key] = ocr_text.strip()

    if uploaded_count and any_ocr_failed:
        if not ocr_status.get('available'):
            st.warning(
                'The images were uploaded, but OCR could not run because Tesseract-OCR is not available. '
                'Install/configure Tesseract above, then the bot will extract the screenshots automatically.'
            )
        else:
            st.warning(
                'OCR ran but one or more uploaded images did not return readable text. '
                'Use sharp, full-width screenshots like the Sarmaaya Main Snapshot and Growth/Stability/Valuation/Inventory/Cashflow tables.'
            )

    st.markdown('### OCR / Pasted Text by Category')
    category_texts = {}
    text_cols = st.columns(2)
    for idx, (label, key, _) in enumerate(screenshot_categories):
        with text_cols[idx % 2]:
            prior_key = f'screenshot_import_text_{key}'
            ocr_default = extracted_text_by_category.get(key, '') or ''

            # Streamlit keeps widget text in session_state after the first render.
            # In earlier builds, fresh OCR text was passed through `value=` but Streamlit
            # continued using the old blank session_state value, so the parser received
            # empty text even though OCR had worked.  Seed the widget state before render.
            if prior_key not in st.session_state:
                st.session_state[prior_key] = ocr_default
            elif ocr_default.strip() and not str(st.session_state.get(prior_key, '')).strip():
                st.session_state[prior_key] = ocr_default

            category_texts[key] = st.text_area(
                f'{label} screenshot text',
                height=180,
                key=prior_key,
                placeholder=f'Paste OCR/text copied from the {label} screenshot here if needed.'
            )

    source_table_rows = []
    for label, key, _ in screenshot_categories:
        if key == 'mainpage':
            continue
        table_rows = parse_sarmaaya_category_table_text(category_texts.get(key, ''), key)
        source_table_rows.extend(table_rows)

    combined_values = derive_sarmaaya_screenshot_overrides(source_table_rows)
    main_snapshot_values = parse_sarmaaya_main_snapshot_text(category_texts.get('mainpage', ''))
    combined_values.update(main_snapshot_values)
    parsed_rows = [
        {'Category': 'Derived rule input', 'Metric': metric, 'Value': value}
        for metric, value in combined_values.items()
    ]

    if source_table_rows:
        st.markdown('### Extracted Sarmaaya Source Tables')
        st.caption(
            'The bot reads each uploaded category screenshot as a Sarmaaya table with TTM, 2025, 2024, 2023, 2022 and 2021 columns. '
            'It then derives the exact values needed by the 33-indicator rules, such as 3Y/5Y averages and CAGR-style growth inputs.'
        )
        source_table_df = pd.DataFrame(source_table_rows)
        st.dataframe(source_table_df, use_container_width=True, height=360)

    screenshot_blank_templates = {
        'Main Snapshot': [
            'Sarmaaya Current Price', 'Sarmaaya Intrinsic Value', 'Sarmaaya Margin of Safety %',
            'Sarmaaya Score', 'Sarmaaya Aggressive Rank', 'Sarmaaya Volume Today',
            'Sarmaaya Price Change', 'Sarmaaya Price Change %', 'Sarmaaya High Price', 'Sarmaaya Low Price'
        ],
        'Growth': [
            'Sales Growth', 'Operating Profit', 'Net Profit',
            'EPS Growth 3Y', 'EPS Growth 5Y'
        ],
        'Stability': [
            'Current Ratio', 'Debt / Equity', 'Int. Cov.', 'ROE',
            'Total Debt 3Y', 'Total Debt 5Y'
        ],
        'Valuation': [
            'PE Ratio', 'PEG Ratio', 'Earnings Yield', 'PB Ratio',
            'PS Ratio', 'Div. Yield', 'EV over EBITDA'
        ],
        'Inventory': [
            'Inventory Turnover Ratio 3Y', 'Inventory Turnover Ratio 5Y',
            'Days Receivable Outstanding 3Y', 'Days Receivable Outstanding 5Y',
            'Days Sales of Inventory 3Y', 'Days Sales of Inventory 5Y',
            'Days Payable Outstanding 3Y', 'Days Payable Outstanding 5Y',
            'Cash Conversion Cycle 3Y', 'Cash Conversion Cycle 5Y'
        ],
        'Cashflow': [
            'Cash Flow from Operation 3Y', 'Cash Flow from Operation 5Y',
            'Net Change in Cash', 'CCFO', 'CPAT',
            'Free Cash Flows per Share 3Y', 'Free Cash Flows per Share 5Y',
            'Free Cash Flows per Sale',
            'Free Cash Flows per CFO 3Y', 'Free Cash Flows per CFO 5Y'
        ],
    }

    parsed_df = pd.DataFrame(parsed_rows)
    no_automatic_rows = parsed_df.empty
    if no_automatic_rows:
        # Do not leave the editor empty.  On many Windows systems OCR is not installed,
        # and users still need an obvious place to type/correct the values from the five screenshots.
        blank_rows = []
        for label, metrics in screenshot_blank_templates.items():
            for metric in metrics:
                blank_rows.append({'Category': label, 'Metric': metric, 'Value': ''})
        parsed_df = pd.DataFrame(blank_rows, columns=['Category', 'Metric', 'Value'])
        if not ocr_status.get('available'):
            st.warning(
                'No rows were extracted because Tesseract-OCR is not currently available. '
                'Install/configure it in the OCR Setup section above, then upload the five screenshots again.'
            )
        else:
            st.info(
                'OCR text was available, but no valid Sarmaaya table rows were recognized. '
                'The review table has been pre-filled as a fallback; you can type values manually if needed.'
            )

    st.markdown('### Review / Edit Extracted Values')
    st.caption(
        'You can correct OCR mistakes, add rows manually, or add 3Y/5Y rows such as '
        '`Cash Conversion Cycle 3Y` and `Cash Conversion Cycle 5Y`. '
        'The Category column is for organization only; the bot saves Metric / Value pairs.'
    )
    edited_values_df = st.data_editor(
        parsed_df,
        num_rows='dynamic',
        use_container_width=True,
        key='screenshot_extracted_values_editor'
    )

    save_col, clear_col = st.columns(2)
    with save_col:
        save_values = st.button(
            'Save Sarmaaya Screenshot Values for This Symbol',
            type='primary',
            use_container_width=True,
            key='save_screenshot_values'
        )
    with clear_col:
        clear_values = st.button(
            'Clear Saved Screenshot Values for This Symbol',
            use_container_width=True,
            key='clear_screenshot_values'
        )

    if save_values:
        if not screenshot_symbol:
            st.error('Enter the PSX symbol before saving screenshot values.')
        else:
            clean_map = {}
            for _, row in edited_values_df.iterrows():
                metric = str(row.get('Metric', '')).strip()
                value = row.get('Value', None)
                if not metric:
                    continue
                try:
                    value_num = float(str(value).replace(',', '').replace('%', '').strip())
                except Exception:
                    continue
                clean_map[metric] = value_num
            # If the automatic Sarmaaya table parser successfully derived values but the
            # editor returned no numeric rows (which can happen if Streamlit kept a stale
            # blank editor state from an earlier failed OCR run), save the derived values
            # rather than incorrectly showing an error.
            if not clean_map and combined_values:
                clean_map = {str(metric): float(value) for metric, value in combined_values.items()}

            if clean_map:
                normalized_screenshot_symbol = str(screenshot_symbol).upper().strip()
                st.session_state['screenshot_metric_overrides'][normalized_screenshot_symbol] = clean_map
                # Any previously cached fundamental result was computed before these
                # screenshot values were saved. Clear it so the Fundamental Check tab
                # cannot keep displaying stale Missing statuses.
                st.session_state.pop('fundamental_result', None)
                st.session_state.pop('fundamental_result_scope', None)
                st.session_state.pop('fundamental_result_symbol', None)
                st.success(
                    f'Saved {len(clean_map)} Sarmaaya screenshot values for {normalized_screenshot_symbol}. '
                    'The previous Fundamental Check result was cleared. Open Fundamental Check and run it again; '
                    'these screenshot values will now be injected before any indicator is marked Missing.'
                )
            else:
                if not ocr_status.get('available'):
                    st.error(
                        'No values were saved because Tesseract-OCR is not configured, so the screenshots could not be read. '
                        'Install Tesseract-OCR or paste its path above, then upload the five screenshots again.'
                    )
                else:
                    st.error(
                        'No numeric values were found to save. The screenshots were processed, but no valid Sarmaaya table rows were recognized. '
                        'Use clear full-table screenshots or correct the extracted values in the review table.'
                    )

    if clear_values and screenshot_symbol:
        normalized_screenshot_symbol = str(screenshot_symbol).upper().strip()
        st.session_state['screenshot_metric_overrides'].pop(normalized_screenshot_symbol, None)
        st.session_state.pop('fundamental_result', None)
        st.session_state.pop('fundamental_result_scope', None)
        st.session_state.pop('fundamental_result_symbol', None)
        st.success(f'Cleared saved screenshot/manual values for {normalized_screenshot_symbol}. Cached Fundamental Check result was also cleared.')

    saved_for_symbol = st.session_state.get('screenshot_metric_overrides', {}).get(screenshot_symbol, {})
    if saved_for_symbol:
        st.markdown('### Saved Session Values for This Symbol')
        saved_df = pd.DataFrame([{'Metric': k, 'Value': v} for k, v in saved_for_symbol.items()])
        st.dataframe(saved_df, use_container_width=True, height=260)

    all_saved = st.session_state.get('screenshot_metric_overrides', {})
    if all_saved:
        st.markdown('### Symbols With Screenshot Values Saved in This Session')
        saved_summary = pd.DataFrame([
            {'Symbol': sym, 'Saved Values': len(vals)} for sym, vals in all_saved.items()
        ])
        st.dataframe(saved_summary, use_container_width=True, hide_index=True)

with tab3:
    st.subheader('Indicator-wise Good / Average / Bad Detail')
    cached_result = st.session_state.get('fundamental_result')
    if cached_result is None:
        st.info('Run a Fundamental Check in the Fundamental Check tab first. This detail tab now reuses the saved result instead of recalculating everything again.')
    else:
        detail_df = cached_result['details']; final_df = cached_result['final']
        selected = st.selectbox('Select symbol for detail', ['ALL'] + final_df['Symbol'].astype(str).tolist(), key='indicator_detail_symbol_select')
        show = detail_df if selected == 'ALL' else detail_df[detail_df['Symbol'] == selected]
        ratings = st.multiselect('Filter by status', ['Good','Average','Bad','Missing'], default=['Good','Average','Bad','Missing'], key='indicator_detail_status_filter')
        show = show[show['Status'].isin(ratings)]
        st.dataframe(show, use_container_width=True, height=620)
        st.download_button('Download indicator-wise detail CSV', data=detail_df.to_csv(index=False).encode('utf-8'), file_name='psx_36_indicator_status_detail.csv', mime='text/csv')

with tab4:
    st.subheader('File Readiness Check')
    c1,c2 = st.columns(2)
    with c1:
        st.markdown('### Fundamentals Data File')
        if fundamentals_df is None: st.info('No fundamentals file loaded.')
        else:
            rd = check_file_readiness(fundamentals_df, 'fundamentals')
            st.metric('Rows', rd['rows']); st.metric('Columns', rd['columns'])
            st.write('**Detected columns:**'); st.write(', '.join(rd['columns_list']))
            if rd['warnings']:
                for w in rd['warnings']: st.warning(w)
            else: st.success('No major issue found.')
    with c2:
        st.markdown('### Rules File')
        if rules_df is None: st.info('No rules file loaded.')
        else:
            rd = check_file_readiness(rules_df, 'rules')
            st.metric('Rows', rd['rows']); st.metric('Columns', rd['columns'])
            st.write('**Detected columns:**'); st.write(', '.join(rd['columns_list']))
            if rd['warnings']:
                for w in rd['warnings']: st.warning(w)
            else: st.success('No major issue found.')

with tab5:
    st.subheader('Templates & Instructions')
    rules_template = create_36_indicator_rules_template()
    fundamentals_template = create_fundamentals_data_template()
    c1,c2 = st.columns(2)
    with c1:
        st.download_button('Download 33-indicator rules template CSV', data=rules_template.to_csv(index=False).encode('utf-8'), file_name='psx_36_indicator_rules_template.csv', mime='text/csv')
    with c2:
        st.download_button('Download fundamentals data template CSV', data=fundamentals_template.to_csv(index=False).encode('utf-8'), file_name='psx_fundamentals_data_template.csv', mime='text/csv')
    st.markdown('''
## How to use

### Step 1: Prepare latest fundamentals sheet
One row per stock symbol. Minimum column: `Symbol`. Add as many of the 33 indicator columns as possible.

### Step 2: Rules are already embedded
Your uploaded rules file is now fixed inside the bot as `embedded_36_indicator_rules.csv`. You can still paste/upload another rules file in the sidebar if you want to override it.

### Step 3: Share both Google Sheets
Set both links to **Anyone with the link can view**.

### Step 4: Paste both links in the sidebar
Then click **Run 33-Indicator Fundamental Check**.

### Direction options
- `lower_is_better`: PE, PB, Debt to Equity, Beta
- `higher_is_better`: ROE, EPS Growth, Dividend Yield
- `between_is_good`: Current Ratio, Payout Ratio
''')
    st.subheader('33-Indicator Rules Template Preview')
    st.dataframe(rules_template, use_container_width=True, height=520)
