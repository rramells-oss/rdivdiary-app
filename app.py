import os
import io
import base64
import calendar
from datetime import datetime
import requests
import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.express as px

st.set_page_config(
    page_title="RDivDiary",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- Simple Password Gate (active on Streamlit Cloud when APP_PASSWORD is set) ---
if "APP_PASSWORD" in st.secrets:
    if not st.session_state.get("authenticated", False):
        st.markdown("<h2 style='text-align:center; margin-top:3rem;'>🔒 RDivDiary</h2>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            pwd = st.text_input("Enter PIN / Password", type="password")
            if st.button("Unlock", type="primary", use_container_width=True):
                if pwd == st.secrets["APP_PASSWORD"]:
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("Wrong password")
        st.stop()

# --- Custom Fintech CSS ---
st.markdown("""
<style>
  .block-container { padding-top: 4rem; padding-bottom: 2rem; max-width: 1280px; }
  #MainMenu { visibility: hidden; }
  footer { visibility: hidden; }

  .brand-title {
    font-size: 2rem; font-weight: 800; letter-spacing: -0.03em;
    background: linear-gradient(90deg, #F8FAFC 0%, #34D399 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 0.1rem;
  }
  .brand-sub { color: #94A3B8; font-size: 0.92rem; margin-bottom: 1.2rem; }

  .kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 0.8rem 0 1.4rem 0; }
  @media (max-width: 768px) {
    .kpi-grid { grid-template-columns: repeat(2, 1fr); gap: 0.7rem; }
  }
  .kpi-card {
    background: linear-gradient(145deg, #111827 0%, #162033 100%);
    border: 1px solid rgba(148, 163, 184, 0.15);
    border-radius: 14px; padding: 1.1rem 1.25rem;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
  }
  .kpi-card.accent { border-top: 3px solid #10B981; }
  .kpi-label { color: #94A3B8; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 600; }
  .kpi-value { color: #F8FAFC; font-size: 1.7rem; font-weight: 700; margin-top: 0.3rem; letter-spacing: -0.02em; }
  .kpi-value.green { color: #34D399; }
  .kpi-sub { color: #64748B; font-size: 0.78rem; margin-top: 0.2rem; }

  .cal-wrap { overflow-x: auto; border-radius: 14px; border: 1px solid rgba(148, 163, 184, 0.22); box-shadow: 0 8px 28px rgba(0, 0, 0, 0.35); }
  .cal-table { width: 100%; min-width: 640px; border-collapse: collapse; table-layout: fixed; background: #0F172A; }
  .cal-table th {
    background: linear-gradient(180deg, #1E293B 0%, #172033 100%); color: #CBD5E1;
    padding: 11px 6px; text-align: center; font-size: 0.78rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.06em;
    border-bottom: 2px solid rgba(99, 102, 241, 0.35);
  }
  .cal-table th.wknd { color: #94A3B8; background: linear-gradient(180deg, #192234 0%, #131B2B 100%); }
  .cal-table td {
    vertical-align: top; height: 108px; padding: 7px;
    border: 1px solid rgba(148, 163, 184, 0.12); font-size: 12px;
    transition: background 0.15s ease;
  }
  .cal-table td:hover:not(.cal-empty) { background: rgba(51, 65, 85, 0.38); }
  .cal-empty { background: #0A101D; }
  .cal-wknd { background: rgba(30, 41, 59, 0.28); }
  .cal-has-pay { background: linear-gradient(160deg, rgba(16, 185, 129, 0.13) 0%, rgba(15, 23, 42, 0.4) 100%); }
  .cal-has-est { background: linear-gradient(160deg, rgba(6, 182, 212, 0.12) 0%, rgba(15, 23, 42, 0.4) 100%); }
  .cal-has-ex  { background: linear-gradient(160deg, rgba(245, 158, 11, 0.11) 0%, rgba(15, 23, 42, 0.4) 100%); }
  .cal-today { box-shadow: inset 0 0 0 2px #818CF8; }
  .cal-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
  .cal-day { font-weight: 700; color: #E2E8F0; font-size: 0.84rem; }
  .cal-day.today-num { background: #6366F1; color: #FFFFFF; padding: 1px 6px; border-radius: 999px; font-size: 0.78rem; }
  .cal-total {
    background: rgba(16, 185, 129, 0.22); color: #6EE7B7; border: 1px solid rgba(16, 185, 129, 0.45);
    padding: 1px 6px; border-radius: 999px; font-size: 10px; font-weight: 700;
  }
  .badge-ex {
    background: rgba(245, 158, 11, 0.18); color: #FDE68A;
    border-left: 3px solid #F59E0B; padding: 3px 6px; margin-bottom: 4px;
    border-radius: 5px; font-size: 11px; line-height: 1.3;
  }
  .badge-pay {
    background: rgba(16, 185, 129, 0.22); color: #6EE7B7;
    border-left: 3px solid #10B981; padding: 3px 6px; margin-bottom: 4px;
    border-radius: 5px; font-size: 11px; line-height: 1.3;
  }
  .badge-est {
    background: rgba(6, 182, 212, 0.20); color: #67E8F9;
    border-left: 3px solid #06B6D4; padding: 3px 6px; margin-bottom: 4px;
    border-radius: 5px; font-size: 11px; line-height: 1.3;
  }

  .stTabs [data-baseweb="tab-list"] { gap: 8px; }
  .stTabs [data-baseweb="tab"] {
    background-color: #111827; border-radius: 8px 8px 0 0;
    padding: 8px 18px; border: 1px solid rgba(148, 163, 184, 0.12);
  }
</style>
""", unsafe_allow_html=True)

MONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PAYDAY_OFFSET_DAYS = {
    "DE": 3, "FR": 3, "DK": 3,
    "NL": 7, "CH": 7,
    "US": 21, "CA": 21, "IL": 21,
    "GB": 30, "KY": 30,
}
DE_NET_MULTIPLIER = 1 - 0.26375  # 25% Abgeltungssteuer + 5.5% Soli
DEPOT_CSV = "data/depot_latest.csv"
ISIN_MAP_CSV = "data/isin_map.csv"
REVOLUT_CSV = "data/revolut_holdings.csv"
BONDS_CSV = "data/manual_bonds.csv"

FINTECH_PALETTE = [
    "#10B981", "#3B82F6", "#6366F1", "#F59E0B", "#06B6D4",
    "#EC4899", "#8B5CF6", "#14B8A6", "#F97316", "#84CC16",
    "#38BDF8", "#FB7185", "#A78BFA", "#2DD4BF", "#FBBF24",
]

@st.cache_data(ttl=300)
def load_csv_data(local_path: str, required: bool = True) -> pd.DataFrame:
    """Load CSV from private GitHub repo on Cloud, or from local disk on Mac."""
    token = st.secrets.get("GITHUB_TOKEN", "")
    repo = st.secrets.get("GITHUB_REPO", "")
    if token and repo:
        api_url = f"https://api.github.com/repos/{repo}/contents/{local_path}"
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.raw"}
        r = requests.get(api_url, headers=headers, timeout=15)
        if r.status_code == 200:
            return pd.read_csv(io.BytesIO(r.content), encoding="utf-8-sig")
        if not required:
            return pd.DataFrame()
        st.error(f"Could not load `{local_path}` from `{repo}` (HTTP {r.status_code}). Check GITHUB_TOKEN & GITHUB_REPO.")
        st.stop()
    if os.path.exists(local_path):
        return pd.read_csv(local_path, encoding="utf-8-sig")
    return pd.DataFrame()

def save_file(local_path: str, content_bytes: bytes, commit_msg: str) -> str:
    """Save locally and, if GITHUB_TOKEN & GITHUB_REPO are in secrets, push to GitHub."""
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    with open(local_path, "wb") as f:
        f.write(content_bytes)

    token = st.secrets.get("GITHUB_TOKEN", "")
    repo = st.secrets.get("GITHUB_REPO", "")
    if not token or not repo:
        return "Saved locally."

    api_url = f"https://api.github.com/repos/{repo}/contents/{local_path}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}

    # Check if file exists to get its SHA
    r_get = requests.get(api_url, headers=headers, timeout=15)
    sha = r_get.json().get("sha") if r_get.status_code == 200 else None

    payload = {
        "message": commit_msg,
        "content": base64.b64encode(content_bytes).decode("utf-8"),
    }
    if sha:
        payload["sha"] = sha

    r_put = requests.put(api_url, headers=headers, json=payload, timeout=15)
    if r_put.status_code in (200, 201):
        st.cache_data.clear()
        return "Saved locally & synced to GitHub!"
    return f"Saved locally, but GitHub sync failed ({r_put.status_code})."

def estimate_pay_date(month_num: int, day: int, isin: str) -> tuple[int, int]:
    prefix = str(isin)[:2].upper() if isin else "US"
    offset = PAYDAY_OFFSET_DAYS.get(prefix, 14)
    base = pd.Timestamp(year=2026, month=month_num, day=min(day, 28))
    est = base + pd.Timedelta(days=offset)
    return int(est.month), int(est.day)

def parse_de_csv_number(val) -> float:
    if pd.isna(val) or str(val).strip() == "":
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    return float(str(val).strip().replace(".", "").replace(",", "."))

def parse_user_input_number(val) -> float:
    s = str(val).strip()
    if not s:
        return 0.0
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    return float(s)

@st.cache_data(ttl=3600)
def get_fx_to_eur(currency: str) -> float:
    if not currency or currency == "EUR":
        return 1.0
    if currency == "GBp":
        return get_fx_to_eur("GBP") / 100.0
    try:
        fx = yf.Ticker(f"{currency}EUR=X").history(period="5d")
        if not fx.empty:
            return float(fx["Close"].iloc[-1])
    except Exception:
        pass
    return 1.0

@st.cache_data(ttl=3600)
def fetch_dividend_events(ticker: str) -> tuple[list[dict], str, dict]:
    if not ticker or pd.isna(ticker):
        return [], "EUR", {}
    try:
        t = yf.Ticker(ticker)
        divs = t.dividends
        ccy = t.fast_info.get("currency", "EUR") or "EUR"
        events = []
        if divs is not None and not divs.empty:
            cutoff = pd.Timestamp.now(tz=divs.index.tz) - pd.Timedelta(days=365)
            recent = divs[divs.index >= cutoff]
            for dt, amt in recent.items():
                events.append({"month_num": int(dt.month), "day": int(dt.day), "amount_native": float(amt)})

        upcoming = {}
        try:
            cal = t.calendar
            if isinstance(cal, dict):
                if cal.get("Dividend Date"):
                    upcoming["pay_date"] = pd.to_datetime(cal["Dividend Date"])
                if cal.get("Ex-Dividend Date"):
                    upcoming["ex_date"] = pd.to_datetime(cal["Ex-Dividend Date"])
        except Exception:
            pass
        return events, ccy, upcoming
    except Exception:
        return [], "EUR", {}

@st.cache_data(ttl=3600)
def fetch_live_price_eur(ticker: str) -> float:
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="5d")
        if hist.empty:
            return 0.0
        ccy = t.fast_info.get("currency", "EUR") or "EUR"
        return float(hist["Close"].iloc[-1]) * get_fx_to_eur(ccy)
    except Exception:
        return 0.0

def load_revolut() -> pd.DataFrame:
    df_r = load_csv_data(REVOLUT_CSV, required=False)
    if not df_r.empty:
        return df_r
    return pd.DataFrame(columns=["NAME", "TICKER", "SHARES"])

def render_month_calendar(year: int, month_num: int, day_events: dict):
    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdayscalendar(year, month_num)
    now = datetime.now()
    html = """
    <div class="cal-wrap"><table class="cal-table">
      <tr><th>Mon</th><th>Tue</th><th>Wed</th><th>Thu</th><th>Fri</th><th class="wknd">Sat</th><th class="wknd">Sun</th></tr>
    """
    for week in weeks:
        html += "<tr>"
        for idx, day in enumerate(week):
            if day == 0:
                html += "<td class='cal-empty'></td>"
            else:
                evs = day_events.get(day, [])
                classes = []
                if idx >= 5:
                    classes.append("cal-wknd")
                kinds = {e["kind"] for e in evs}
                if "Pay" in kinds:
                    classes.append("cal-has-pay")
                elif "EstPay" in kinds:
                    classes.append("cal-has-est")
                elif "Ex" in kinds:
                    classes.append("cal-has-ex")
                is_today = (year == now.year and month_num == now.month and day == now.day)
                if is_today:
                    classes.append("cal-today")

                day_total = sum(e["payout"] for e in evs if e["kind"] in ("Pay", "EstPay") and e["payout"] > 0)
                total_html = f"<span class='cal-total'>+€{day_total:,.2f}</span>" if day_total > 0 else ""
                day_cls = "cal-day today-num" if is_today else "cal-day"

                badges = ""
                for ev in evs:
                    if ev["kind"] == "Pay":
                        cls, tag = "badge-pay", "PAY"
                    elif ev["kind"] == "EstPay":
                        cls, tag = "badge-est", "~PAY"
                    else:
                        cls, tag = "badge-ex", "EX"
                    amt_str = f" · €{ev['payout']:.2f}" if ev["payout"] > 0 else ""
                    badges += f"<div class='{cls}'><b>{tag}</b> {ev['asset']}{amt_str}</div>"

                td_cls = " ".join(classes)
                html += f"<td class='{td_cls}'><div class='cal-head'><span class='{day_cls}'>{day}</span>{total_html}</div>{badges}</td>"
        html += "</tr>"
    html += "</table></div>"
    st.markdown(html, unsafe_allow_html=True)

# --- Header ---
h_left, h_right = st.columns([3, 2])
with h_left:
    st.markdown('<div class="brand-title">RDivDiary</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Personal Dividend & Fixed-Income Tracker · Smartbroker+ & Revolut</div>', unsafe_allow_html=True)
with h_right:
    tax_mode = st.radio("Tax View", ["Gross (Brutto)", "Net (DE 26.375%)"], horizontal=True, label_visibility="collapsed")

if "rev_msg" in st.session_state:
    st.success(st.session_state.pop("rev_msg"))

tax_mult = 1.0 if tax_mode.startswith("Gross") else DE_NET_MULTIPLIER
tax_label = "Gross (Brutto)" if tax_mult == 1.0 else "Net after DE tax"

# --- Load Portfolio ---
df = load_csv_data(DEPOT_CSV, required=True)
isin_map = load_csv_data(ISIN_MAP_CSV, required=True)
bonds_df = load_csv_data(BONDS_CSV, required=False)
bonds_lookup = bonds_df.set_index("ISIN").to_dict("index") if not bonds_df.empty else {}

df["MARKTWERT_EUR"] = df["MARKTWERT"].apply(parse_de_csv_number)
df["STÜCKE"] = df["STÜCKE"].apply(parse_de_csv_number)
df = df.merge(isin_map[["ISIN", "TICKER"]], on="ISIN", how="left")
df["BROKER"] = "Smartbroker+"

# Detect unmapped stocks (excluding bonds & €0 positions)
unmapped_df = df[
    (df["ASSETKLASSE"] == "Aktien")
    & (df["MARKTWERT_EUR"] > 0)
    & (df["TICKER"].isna() | (df["TICKER"].astype(str).str.strip() == ""))
][["ISIN", "NAME 1"]].drop_duplicates()

rev_df = load_revolut()
if not rev_df.empty:
    rev_rows = []
    for _, r in rev_df.iterrows():
        price_eur = fetch_live_price_eur(r["TICKER"])
        rev_rows.append({
            "ISIN": "", "NAME 1": r["NAME"], "ASSETKLASSE": "Aktien",
            "STÜCKE": float(r["SHARES"]), "MARKTWERT_EUR": round(price_eur * float(r["SHARES"]), 2),
            "TICKER": r["TICKER"], "BROKER": "Revolut",
        })
    df = pd.concat([df, pd.DataFrame(rev_rows)], ignore_index=True)

# --- Calculate Income ---
calendar_rows, exact_day_events, annual_div_eur = [], [], []

with st.spinner("Syncing live dividends & bond coupons..."):
    for _, row in df.iterrows():
        isin = str(row.get("ISIN", "")).strip()
        if isin in bonds_lookup:
            b = bonds_lookup[isin]
            months = [int(m) for m in str(b["PAYOUT_MONTHS"]).split(";") if m.strip()]
            pay_day = int(b.get("PAYOUT_DAY", 15))
            annual_val = row["STÜCKE"] * float(b["NOMINAL_PER_UNIT"]) * (float(b["COUPON_PCT"]) / 100.0) * tax_mult
            annual_div_eur.append(round(annual_val, 2))
            per_payout = annual_val / max(len(months), 1)
            for m in months:
                calendar_rows.append({
                    "MonthNum": m, "Month": MONTH_ORDER[m - 1], "Day": pay_day,
                    "Event": "Pay (Coupon)", "Asset": b["NAME"], "Broker": row["BROKER"],
                    "Payout_EUR": round(per_payout, 2),
                })
                exact_day_events.append({
                    "month_num": m, "day": pay_day, "kind": "Pay",
                    "asset": b["NAME"], "payout": round(per_payout, 2),
                })
        else:
            events, ccy, upcoming = fetch_dividend_events(row["TICKER"])
            fx = get_fx_to_eur(ccy)
            total_pos = sum(e["amount_native"] for e in events) * fx * row["STÜCKE"] * tax_mult
            annual_div_eur.append(round(total_pos, 2))
            for e in events:
                payout = e["amount_native"] * fx * row["STÜCKE"] * tax_mult
                if payout > 0:
                    calendar_rows.append({
                        "MonthNum": e["month_num"], "Month": MONTH_ORDER[e["month_num"] - 1], "Day": e["day"],
                        "Event": "Ex-Dividend", "Asset": row["NAME 1"], "Broker": row["BROKER"],
                        "Payout_EUR": round(payout, 2),
                    })
                    exact_day_events.append({
                        "month_num": e["month_num"], "day": e["day"], "kind": "Ex",
                        "asset": row["NAME 1"], "payout": round(payout, 2),
                    })
                    est_m, est_d = estimate_pay_date(e["month_num"], e["day"], isin)
                    exact_day_events.append({
                        "month_num": est_m, "day": est_d, "kind": "EstPay",
                        "asset": row["NAME 1"], "payout": round(payout, 2),
                    })
            if "pay_date" in upcoming and pd.notna(upcoming["pay_date"]):
                pd_dt = upcoming["pay_date"]
                exact_day_events.append({
                    "month_num": int(pd_dt.month), "day": int(pd_dt.day), "kind": "Pay",
                    "asset": row["NAME 1"], "payout": 0.0,
                })

df["ANNUAL_INCOME_EUR"] = annual_div_eur
df["YIELD_%"] = (df["ANNUAL_INCOME_EUR"] / df["MARKTWERT_EUR"].replace(0, pd.NA) * 100).fillna(0).round(2)

total_val = df["MARKTWERT_EUR"].sum()
total_inc = df["ANNUAL_INCOME_EUR"].sum()
monthly_avg = total_inc / 12.0
port_yield = (total_inc / total_val * 100) if total_val > 0 else 0.0

# --- Styled KPI Cards ---
st.markdown(f"""
<div class="kpi-grid">
  <div class="kpi-card">
    <div class="kpi-label">Portfolio Value</div>
    <div class="kpi-value">€{total_val:,.2f}</div>
    <div class="kpi-sub">{len(df)} total positions</div>
  </div>
  <div class="kpi-card accent">
    <div class="kpi-label">Annual Income</div>
    <div class="kpi-value green">€{total_inc:,.2f}</div>
    <div class="kpi-sub">{tax_label}</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Monthly Average</div>
    <div class="kpi-value">€{monthly_avg:,.2f}</div>
    <div class="kpi-sub">Passive cash flow / mo</div>
  </div>
  <div class="kpi-card">
    <div class="kpi-label">Portfolio Yield</div>
    <div class="kpi-value green">{port_yield:.2f}%</div>
    <div class="kpi-sub">Stocks + Bond Coupons</div>
  </div>
</div>
""", unsafe_allow_html=True)

# --- Tabs ---
tab_cal, tab_hold, tab_add = st.tabs(["📅 Dividend Calendar", "📊 Holdings & Allocation", "➕ Revolut & Update"])

with tab_cal:
    if calendar_rows:
        cal_df = pd.DataFrame(calendar_rows)
        fig = px.bar(
            cal_df, x="Month", y="Payout_EUR", color="Asset",
            category_orders={"Month": MONTH_ORDER},
            color_discrete_sequence=FINTECH_PALETTE,
            labels={"Payout_EUR": "EUR (€)", "Month": ""},
        )
        fig.update_layout(
            barmode="stack", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E2E8F0"),
            legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="left", x=0, title_text=""),
            margin=dict(l=10, r=10, t=20, b=10),
            xaxis=dict(showgrid=False),
            yaxis=dict(gridcolor="rgba(148,163,184,0.12)", zeroline=False),
            height=420,
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### 🗓️ Monthly Schedule")
        col_m, col_y = st.columns([2, 1])
        chosen_month_name = col_m.selectbox("Month", MONTH_ORDER, index=3)
        chosen_year = col_y.number_input("Year", min_value=2024, max_value=2035, value=datetime.now().year, step=1)
        chosen_month_num = MONTH_ORDER.index(chosen_month_name) + 1

        month_day_map = {}
        for ev in exact_day_events:
            if ev["month_num"] == chosen_month_num:
                month_day_map.setdefault(ev["day"], []).append(ev)

        render_month_calendar(int(chosen_year), chosen_month_num, month_day_map)
        st.caption("🟠 EX = Ex-Dividend Day · 🟢 PAY = Exact Payment Day (Bonds / Yahoo) · 🔵 ~PAY = Estimated Stock Payday")

        sub = cal_df[cal_df["MonthNum"] == chosen_month_num].sort_values(["Day", "Payout_EUR"], ascending=[True, False])
        if not sub.empty:
            st.dataframe(sub[["Month", "Day", "Event", "Asset", "Broker", "Payout_EUR"]], use_container_width=True, hide_index=True)

with tab_hold:
    df["WEIGHT_%"] = (df["MARKTWERT_EUR"] / total_val * 100).round(2) if total_val > 0 else 0.0
    pie_mode = st.radio("Allocation View", ["Top 12 + Other", "Stocks vs. Bonds", "All Positions"], horizontal=True)

    alloc = df[df["MARKTWERT_EUR"] > 0].copy()
    if pie_mode == "Stocks vs. Bonds":
        pie_df = alloc.groupby("ASSETKLASSE", as_index=False)["MARKTWERT_EUR"].sum()
        fig_pie = px.pie(pie_df, names="ASSETKLASSE", values="MARKTWERT_EUR", hole=0.52, color_discrete_sequence=FINTECH_PALETTE)
    elif pie_mode == "Top 12 + Other":
        alloc = alloc.sort_values("MARKTWERT_EUR", ascending=False)
        top = alloc.head(12)[["NAME 1", "MARKTWERT_EUR"]]
        other_val = alloc.iloc[12:]["MARKTWERT_EUR"].sum()
        if other_val > 0:
            top = pd.concat([top, pd.DataFrame([{"NAME 1": "Other Positions", "MARKTWERT_EUR": other_val}])], ignore_index=True)
        fig_pie = px.pie(top, names="NAME 1", values="MARKTWERT_EUR", hole=0.52, color_discrete_sequence=FINTECH_PALETTE)
    else:
        fig_pie = px.pie(alloc, names="NAME 1", values="MARKTWERT_EUR", hole=0.52, color_discrete_sequence=FINTECH_PALETTE)

    fig_pie.update_traces(
        textposition="inside", textinfo="percent",
        hovertemplate="<b>%{label}</b><br>€%{value:,.2f} (%{percent})<extra></extra>",
        marker=dict(line=dict(color="#0B1120", width=2)),
    )
    fig_pie.update_layout(
        height=440, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"), margin=dict(l=10, r=10, t=20, b=10),
        showlegend=True, uniformtext_minsize=11, uniformtext_mode="hide",
    )
    st.plotly_chart(fig_pie, use_container_width=True)

    view = df.sort_values("MARKTWERT_EUR", ascending=False)
    st.dataframe(
        view[["BROKER", "NAME 1", "ASSETKLASSE", "TICKER", "STÜCKE", "MARKTWERT_EUR", "WEIGHT_%", "ANNUAL_INCOME_EUR", "YIELD_%"]],
        use_container_width=True, hide_index=True,
    )

with tab_add:
    # 1. Smartbroker+ CSV Uploader
    st.subheader("📤 Update Smartbroker+ Depot CSV")
    uploaded = st.file_uploader("Upload your latest Smartbroker+ Depotbestand CSV", type=["csv"])
    if uploaded is not None:
        raw_bytes = uploaded.getvalue()
        try:
            preview = pd.read_csv(uploaded, encoding="utf-8-sig")
            if "ISIN" not in preview.columns or "MARKTWERT" not in preview.columns:
                st.error("This doesn't look like a Smartbroker+ Depotbestand CSV (missing ISIN or MARKTWERT).")
            else:
                prev_val = preview["MARKTWERT"].apply(parse_de_csv_number).sum()
                st.info(f"Detected **{len(preview)} positions** · Total Market Value: **€{prev_val:,.2f}**")
                if st.button("Save & Replace Smartbroker+ Depot", type="primary"):
                    msg = save_file(DEPOT_CSV, raw_bytes, f"Update Smartbroker+ depot ({datetime.now().strftime('%Y-%m-%d')})")
                    st.session_state["rev_msg"] = f"Smartbroker+ Depot updated! {msg}"
                    st.rerun()
        except Exception as e:
            st.error(f"Could not read CSV: {e}")

    # 2. Unmapped New ISINs (if user bought a brand-new stock)
    if not unmapped_df.empty:
        st.divider()
        st.subheader("🆕 Map New Stocks to Yahoo Finance")
        st.caption("You bought a stock that isn't in `isin_map.csv` yet. Add its Yahoo Finance ticker so dividends load automatically.")
        for _, urow in unmapped_df.iterrows():
            c_name, c_tick, c_btn = st.columns([3, 2, 1])
            c_name.write(f"**{urow['NAME 1']}** (`{urow['ISIN']}`)")
            new_tick = c_tick.text_input("Ticker", key=f"map_{urow['ISIN']}", label_visibility="collapsed", placeholder="e.g. AAPL or SAP.DE")
            if c_btn.button("Save", key=f"save_map_{urow['ISIN']}"):
                if new_tick.strip():
                    updated_map = pd.concat([
                        isin_map,
                        pd.DataFrame([{"ISIN": urow["ISIN"], "TICKER": new_tick.strip().upper(), "NOTE": "Added in app"}])
                    ], ignore_index=True)
                    msg = save_file(ISIN_MAP_CSV, updated_map.to_csv(index=False).encode("utf-8"), f"Map {urow['ISIN']} -> {new_tick.strip().upper()}")
                    st.session_state["rev_msg"] = f"Mapped {urow['NAME 1']} to {new_tick.strip().upper()}. {msg}"
                    st.rerun()

    # 3. Revolut Quick-Add
    st.divider()
    st.subheader("➕ Add a Revolut Stock")
    r_name = st.text_input("Company Name (e.g., Realty Income)", key="rev_name")
    r_ticker = st.text_input("Yahoo Finance Ticker (e.g., O, AAPL, KO)", key="rev_ticker")
    r_shares_str = st.text_input("Number of Shares (e.g., 10 or 2.5 or 2,5)", key="rev_shares")

    if st.button("Save Revolut Position", type="primary"):
        try:
            shares_val = parse_user_input_number(r_shares_str)
        except Exception:
            shares_val = 0.0
        if not r_name.strip() or not r_ticker.strip() or shares_val <= 0:
            st.error("Please fill in Company Name, Ticker, and a valid number of shares > 0.")
        else:
            new_row = pd.DataFrame([{"NAME": r_name.strip(), "TICKER": r_ticker.strip().upper(), "SHARES": shares_val}])
            updated_rev = pd.concat([rev_df, new_row], ignore_index=True)
            msg = save_file(REVOLUT_CSV, updated_rev.to_csv(index=False).encode("utf-8"), f"Add Revolut {r_ticker.strip().upper()}")
            st.session_state["rev_msg"] = f"Saved {shares_val} shares of {r_name.strip()}! {msg}"
            st.rerun()

    if not rev_df.empty:
        st.subheader("Saved Revolut Positions")
        for idx, r in rev_df.iterrows():
            col_a, col_b = st.columns([4, 1])
            col_a.write(f"**{r['NAME']}** (`{r['TICKER']}`) — {r['SHARES']} shares")
            if col_b.button("Delete", key=f"del_rev_{idx}"):
                updated_rev = rev_df.drop(index=idx)
                msg = save_file(REVOLUT_CSV, updated_rev.to_csv(index=False).encode("utf-8"), f"Remove Revolut {r['TICKER']}")
                st.session_state["rev_msg"] = f"Removed {r['NAME']}. {msg}"
                st.rerun()
