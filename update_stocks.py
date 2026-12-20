import json
import time
from datetime import datetime, timezone
from pathlib import Path
import yfinance as yf

# Daftar emiten: (ticker_display, yfinance_symbol, market, currency, sector, sectorGroup)
TICKERS = [
    # --- 25 Emiten IDX Populer ---
    ("BBCA", "BBCA.JK", "IDX", "IDR", "Bank", "Bank"),
    ("BBRI", "BBRI.JK", "IDX", "IDR", "Bank", "Bank"),
    ("BMRI", "BMRI.JK", "IDX", "IDR", "Bank", "Bank"),
    ("BBNI", "BBNI.JK", "IDX", "IDR", "Bank", "Bank"),
    ("BRIS", "BRIS.JK", "IDX", "IDR", "Bank", "Bank"),
    ("TLKM", "TLKM.JK", "IDX", "IDR", "Telko & Tech", "Telko/Tech"),
    ("ISAT", "ISAT.JK", "IDX", "IDR", "Telko & Tech", "Telko/Tech"),
    ("EXCL", "EXCL.JK", "IDX", "IDR", "Telko & Tech", "Telko/Tech"),
    ("GOTO", "GOTO.JK", "IDX", "IDR", "Telko & Tech", "Telko/Tech"),
    ("ADRO", "ADRO.JK", "IDX", "IDR", "Energi & Tambang", "Energi/Tambang"),
    ("PTBA", "PTBA.JK", "IDX", "IDR", "Energi & Tambang", "Energi/Tambang"),
    ("ITMG", "ITMG.JK", "IDX", "IDR", "Energi & Tambang", "Energi/Tambang"),
    ("PGAS", "PGAS.JK", "IDX", "IDR", "Energi & Tambang", "Energi/Tambang"),
    ("ANTM", "ANTM.JK", "IDX", "IDR", "Energi & Tambang", "Energi/Tambang"),
    ("MDKA", "MDKA.JK", "IDX", "IDR", "Energi & Tambang", "Energi/Tambang"),
    ("INCO", "INCO.JK", "IDX", "IDR", "Energi & Tambang", "Energi/Tambang"),
    ("ASII", "ASII.JK", "IDX", "IDR", "Otomotif", "Lainnya"),
    ("ICBP", "ICBP.JK", "IDX", "IDR", "Consumer", "Consumer"),
    ("INDF", "INDF.JK", "IDX", "IDR", "Consumer", "Consumer"),
    ("UNVR", "UNVR.JK", "IDX", "IDR", "Consumer", "Consumer"),
    ("AMRT", "AMRT.JK", "IDX", "IDR", "Ritel", "Consumer"),
    ("KLBF", "KLBF.JK", "IDX", "IDR", "Kesehatan", "Lainnya"),
    ("MIKA", "MIKA.JK", "IDX", "IDR", "Kesehatan", "Lainnya"),
    ("JSMR", "JSMR.JK", "IDX", "IDR", "Infrastruktur", "Lainnya"),
    ("SMGR", "SMGR.JK", "IDX", "IDR", "Semen", "Lainnya"),

    # --- 10 Saham US Populer ---
    ("AAPL", "AAPL", "US", "USD", "Technology", "Telko/Tech"),
    ("MSFT", "MSFT", "US", "USD", "Technology", "Telko/Tech"),
    ("NVDA", "NVDA", "US", "USD", "Semiconductor", "Telko/Tech"),
    ("GOOGL", "GOOGL", "US", "USD", "Technology", "Telko/Tech"),
    ("AMZN", "AMZN", "US", "USD", "Consumer & Cloud", "Consumer"),
    ("META", "META", "US", "USD", "Technology", "Telko/Tech"),
    ("TSLA", "TSLA", "US", "USD", "Automotive & AI", "Lainnya"),
    ("BRK-B", "BRK-B", "US", "USD", "Financials", "Bank"),
    ("JPM", "JPM", "US", "USD", "Bank", "Bank"),
    ("KO", "KO", "US", "USD", "Consumer", "Consumer"),
]

# Metadata pengendali / tata kelola lengkap untuk seluruh 35 emiten.
# rptRisk=True akan muncul di filter "Risiko RPT" dan tab "Portofolio".
# Jika ada file sponsors.json di folder yang sama, nilainya akan menimpa map ini.
SPONSOR_MAP = {
    "BBCA": {"owner": "Djarum Group (PT Dwimuria Investama Andalan)", "tier": "A", "rptRisk": False, "notes": "Tata kelola solid, dividen konsisten."},
    "BBRI": {"owner": "Pemerintah RI (BUMN)", "tier": "A", "rptRisk": False, "notes": "Rasio dividen tinggi dan likuiditas dalam."},
    "BMRI": {"owner": "Pemerintah RI (BUMN)", "tier": "A", "rptRisk": False, "notes": "Eksekusi korporasi & digitalisasi disiplin."},
    "BBNI": {"owner": "Pemerintah RI (BUMN)", "tier": "A", "rptRisk": False, "notes": "Kualitas aset membaik pasca transformasi."},
    "BRIS": {"owner": "PT Bank Mandiri Tbk / BUMN", "tier": "A", "rptRisk": False, "notes": "Bank syariah terbesar, sinergi induk kuat."},
    "TLKM": {"owner": "Pemerintah RI (BUMN)", "tier": "A", "rptRisk": False, "notes": "Pemimpin infrastruktur telekomunikasi."},
    "ISAT": {"owner": "Ooredoo & CK Hutchison", "tier": "B", "rptRisk": False, "notes": "Fokus efisiensi pasca merger."},
    "EXCL": {"owner": "Axiata Group Berhad", "tier": "B", "rptRisk": False, "notes": "Strategi konvergensi fixed-mobile."},
    "GOTO": {"owner": "Publik & Saham Seri A/B (MVS)", "tier": "C", "rptRisk": False, "notes": "Struktur hak suara multipel & riwayat dilusi."},
    "ADRO": {"owner": "Garibaldi Thohir / Grup Adaro", "tier": "A", "rptRisk": False, "notes": "Alokasi modal konservatif & dividen kuat."},
    "PTBA": {"owner": "MIND ID (Pemerintah RI)", "tier": "A", "rptRisk": False, "notes": "Dividen tinggi, tergantung siklus batu bara."},
    "ITMG": {"owner": "Banpu Public Company Ltd", "tier": "A", "rptRisk": False, "notes": "Kas besar & rasio dividen atraktif."},
    "PGAS": {"owner": "PT Pertamina / Pemerintah RI", "tier": "B", "rptRisk": False, "notes": "Pantau regulasi harga gas & proyek."},
    "ANTM": {"owner": "MIND ID (Pemerintah RI)", "tier": "B", "rptRisk": False, "notes": "Hilirisasi nikel & emas."},
    "MDKA": {"owner": "Saratoga / Provident Capital", "tier": "B", "rptRisk": False, "notes": "Ekspansi proyek butuh capex besar."},
    "INCO": {"owner": "MIND ID & Vale Canada", "tier": "A", "rptRisk": False, "notes": "Tata kelola global, biaya energi rendah."},
    "ASII": {"owner": "Jardine Cycle & Carriage Ltd", "tier": "A", "rptRisk": False, "notes": "Tata kelola regional & dividen stabil."},
    "ICBP": {"owner": "Salim Group (PT Indofood Sukses Makmur Tbk)", "tier": "B", "rptRisk": False, "notes": "Merek kuat; cermati riwayat akuisisi afiliasi."},
    "INDF": {"owner": "Salim Group (First Pacific)", "tier": "B", "rptRisk": False, "notes": "Holding terdiversifikasi; pantau utang afiliasi."},
    "UNVR": {"owner": "Unilever Indonesia Holding B.V.", "tier": "A", "rptRisk": False, "notes": "Standar tata kelola multinasional."},
    "AMRT": {"owner": "PT Sigmantara Alfindo (Djoko Susanto)", "tier": "A", "rptRisk": False, "notes": "Ekspansi organik disiplin."},
    "KLBF": {"owner": "Keluarga Boenjamin Setiawan", "tier": "A", "rptRisk": False, "notes": "Neraca bersih & dividen konsisten."},
    "MIKA": {"owner": "PT Mitra Keluarga Karyasehat / Keluarga", "tier": "A", "rptRisk": False, "notes": "Margin tinggi & manajemen konservatif."},
    "JSMR": {"owner": "Pemerintah RI (BUMN)", "tier": "B", "rptRisk": False, "notes": "Aset konsesi kuat; pantau beban bunga."},
    "SMGR": {"owner": "Pemerintah RI (BUMN)", "tier": "B", "rptRisk": False, "notes": "Pemimpin pasar semen nasional."},
    "AAPL": {"owner": "Institusi Publik", "tier": "A", "rptRisk": False, "notes": "Buyback konsisten & tata kelola SEC transparan."},
    "MSFT": {"owner": "Institusi Publik", "tier": "A", "rptRisk": False, "notes": "Disiplin kapital & cloud/AI kuat."},
    "NVDA": {"owner": "Jensen Huang & Institusi Publik", "tier": "A", "rptRisk": False, "notes": "Skin-in-the-game pendiri kuat."},
    "GOOGL": {"owner": "Larry Page & Sergey Brin (Institusi Publik)", "tier": "A", "rptRisk": False, "notes": "Kas besar & neraca bersih."},
    "AMZN": {"owner": "Jeff Bezos & Institusi Publik", "tier": "A", "rptRisk": False, "notes": "Alokasi modal jangka panjang."},
    "META": {"owner": "Mark Zuckerberg & Institusi Publik", "tier": "B", "rptRisk": False, "notes": "Hak suara terkonsentrasi pada pendiri."},
    "TSLA": {"owner": "Elon Musk & Institusi Publik", "tier": "B", "rptRisk": False, "notes": "Risiko key-person tinggi & volatil."},
    "BRK-B": {"owner": "Warren Buffett & Institusi Publik", "tier": "A", "rptRisk": False, "notes": "Standar emas tata kelola & alokasi modal."},
    "JPM": {"owner": "Institusi Publik", "tier": "A", "rptRisk": False, "notes": "Bank terbesar AS dengan kontrol risiko ketat."},
    "KO": {"owner": "Institusi Publik & Berkshire Hathaway", "tier": "A", "rptRisk": False, "notes": "Dividen aristocrat & arus kas stabil."},
}


def load_sponsors():
    """Muat SPONSOR_MAP bawaan lalu gabungkan dengan sponsors.json eksternal jika tersedia."""
    sponsors = dict(SPONSOR_MAP)
    ext_path = Path(__file__).with_name("sponsors.json")
    if ext_path.exists():
        try:
            with open(ext_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k, v in data.items():
                sponsors[k] = {
                    "owner": v.get("owner") or "Perlu verifikasi pengendali",
                    "tier": v.get("tier") or "B",
                    "rptRisk": bool(v.get("rptRisk", False)),
                    "notes": v.get("notes") or "",
                }
            print(f"Loaded {len(data)} entri sponsor dari sponsors.json")
        except Exception as e:
            print(f"Peringatan: gagal membaca sponsors.json ({e}), memakai SPONSOR_MAP bawaan.")
    return sponsors


ALL_SPONSORS = load_sponsors()


def safe_num(val, decimals=2, default=None):
    try:
        if val is None:
            return default
        n = float(val)
        return round(n, decimals)
    except (TypeError, ValueError):
        return default


def clamp(val, low=0, high=100):
    return max(low, min(high, round(val)))


def get_row_latest(df, candidates):
    """Ambil nilai terbaru yang tidak NaN dari DataFrame laporan keuangan."""
    if df is None or getattr(df, "empty", True):
        return None
    for name in candidates:
        if name in df.index:
            series = df.loc[name].dropna()
            if not series.empty:
                return safe_num(series.iloc[0], 2)
    return None


def get_first_df(ticker, attr_names):
    for attr in attr_names:
        try:
            df = getattr(ticker, attr, None)
            if df is not None and not df.empty:
                return df
        except Exception:
            continue
    return None


def normalize_div_yield(raw_val):
    """Normalisasi dividendYield dari yfinance yang kadang desimal (0.045) atau sudah persen (4.5)."""
    n = safe_num(raw_val, 4, None)
    if n is None or n <= 0:
        return 0.0
    if n <= 0.35:
        return round(n * 100, 2)
    if n <= 35:
        return round(n, 2)
    return round(n / 100, 2) if n / 100 <= 30 else 0.0


def analyze_stock(code, yf_symbol, market, currency, sector, sector_group):
    ticker = yf.Ticker(yf_symbol)

    # Retry ringan jika info kosong karena rate limit Yahoo Finance
    info = {}
    for attempt in range(2):
        try:
            info = ticker.info or {}
            if info:
                break
        except Exception:
            pass
        time.sleep(0.8)

    price = safe_num(
        info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose"),
        2,
        0,
    )
    if not price or price <= 0:
        hist = ticker.history(period="5d")
        if hist is not None and not hist.empty and "Close" in hist.columns:
            closes = hist["Close"].dropna()
            if not closes.empty:
                price = safe_num(closes.iloc[-1], 2, 0)

    pe = safe_num(info.get("trailingPE"), 1)
    pbv = safe_num(info.get("priceToBook"), 2)
    roe = safe_num((info.get("returnOnEquity") or 0) * 100, 1) if info.get("returnOnEquity") is not None else None
    der = safe_num((info.get("debtToEquity") or 0) / 100, 2) if info.get("debtToEquity") is not None else None
    div_yield = normalize_div_yield(info.get("dividendYield"))
    rev_growth = safe_num((info.get("revenueGrowth") or 0) * 100, 1) if info.get("revenueGrowth") is not None else None
    gross_margin = safe_num((info.get("grossMargins") or 0) * 100, 1) if info.get("grossMargins") is not None else None
    net_margin = safe_num((info.get("profitMargins") or 0) * 100, 1) if info.get("profitMargins") is not None else None

    # --- Data Screening Lanjutan dengan Fallback (Tahunan -> Kuartalan -> info) ---
    cf_annual = get_first_df(ticker, ["cash_flow", "cashflow"])
    cf_quarterly = get_first_df(ticker, ["quarterly_cash_flow", "quarterly_cashflow"])
    inc_annual = get_first_df(ticker, ["income_stmt", "financials"])
    inc_quarterly = get_first_df(ticker, ["quarterly_income_stmt", "quarterly_financials"])

    cfo_candidates = [
        "Operating Cash Flow",
        "Total Cash From Operating Activities",
        "Cash Flow From Continuing Operating Activities",
    ]
    ni_candidates = [
        "Net Income",
        "Net Income Common Stockholders",
        "Net Income From Continuing Operation Net Minority Interest",
    ]

    cfo_val = get_row_latest(cf_annual, cfo_candidates)
    if cfo_val is None:
        cfo_val = get_row_latest(cf_quarterly, cfo_candidates)
    if cfo_val is None:
        cfo_val = safe_num(info.get("operatingCashflow"), 2)

    ni_val = get_row_latest(inc_annual, ni_candidates)
    if ni_val is None:
        ni_val = get_row_latest(inc_quarterly, ni_candidates)
    if ni_val is None:
        ni_val = safe_num(info.get("netIncomeToCommon"), 2)

    op_inc = get_row_latest(inc_annual, ["Operating Income", "EBIT"])
    if op_inc is None:
        op_inc = get_row_latest(inc_quarterly, ["Operating Income", "EBIT"])

    int_exp = get_row_latest(inc_annual, ["Interest Expense", "Interest Expense Non Operating"])
    if int_exp is None:
        int_exp = get_row_latest(inc_quarterly, ["Interest Expense", "Interest Expense Non Operating"])

    cfo_ratio = None
    cfo_status = "Data Belum Lengkap"
    if cfo_val is not None and ni_val is not None and ni_val != 0:
        cfo_ratio = round(cfo_val / abs(ni_val), 2)
        if cfo_val < 0:
            cfo_status = "Arus Kas Negatif"
        elif ni_val > 0 and cfo_val >= ni_val:
            cfo_status = "Sehat (CFO ≥ Laba)"
        elif ni_val > 0 and cfo_val >= ni_val * 0.7:
            cfo_status = "Cukup (CFO 70–99% Laba)"
        else:
            cfo_status = "Waspada (CFO < Laba)"

    interest_cov = None
    if sector_group == "Bank":
        interest_cov_label = "N/A (Sektor Bank)"
    elif op_inc is not None and int_exp is not None and abs(int_exp) > 0:
        interest_cov = round(op_inc / abs(int_exp), 1)
        interest_cov_label = f"{interest_cov}x"
    else:
        interest_cov_label = "Utang Min / N/A"

    info_url = (
        f"https://finance.yahoo.com/quote/{yf_symbol}/financials/"
        if market == "US"
        else f"https://www.idx.co.id/id/perusahaan-tercatat/profil-perusahaan-tercatat/{code}"
    )

    # --- Perhitungan Skor 4 Pilar (0-100) ---
    fundamental = 60
    if roe is not None:
        if roe >= 20:
            fundamental += 28
        elif roe >= 14:
            fundamental += 18
        elif roe >= 8:
            fundamental += 8
        elif roe < 5:
            fundamental -= 18
    if rev_growth is not None:
        if rev_growth >= 15:
            fundamental += 12
        elif rev_growth >= 5:
            fundamental += 6
        elif rev_growth < 0:
            fundamental -= 12
    fundamental = clamp(fundamental)

    valuasi = 60
    if pe is not None:
        if 0 < pe <= 12:
            valuasi += 24
        elif 12 < pe <= 20:
            valuasi += 12
        elif pe > 35 or pe < 0:
            valuasi -= 20
    if pbv is not None:
        if 0 < pbv <= 1.5:
            valuasi += 16
        elif pbv > 6 and market == "IDX":
            valuasi -= 12
    valuasi = clamp(valuasi)

    katalis = 65
    if div_yield >= 4:
        katalis += 18
    elif div_yield >= 1.5:
        katalis += 8
    if rev_growth is not None and rev_growth >= 10:
        katalis += 15
    elif rev_growth is not None and rev_growth < 0:
        katalis -= 12
    katalis = clamp(katalis)

    likuiditas = 92 if market == "US" else 82
    red_flags = []
    if der is not None and der > 1.8 and sector_group != "Bank":
        red_flags.append(f"DER Tinggi ({der}x)")
        fundamental = clamp(fundamental - 8)
    if pe is not None and pe < 0:
        red_flags.append("Rugi Bersih")
        fundamental = clamp(fundamental - 12)
    if roe is not None and roe < 5:
        red_flags.append("ROE Rendah")

    total_score = clamp(
        (fundamental * 0.35) + (valuasi * 0.30) + (katalis * 0.20) + (likuiditas * 0.15)
    )

    if total_score >= 76:
        verdict = "Layak Pantau"
    elif total_score >= 62:
        verdict = "Netral"
    elif total_score >= 50:
        verdict = "Hati-hati"
    else:
        verdict = "Mahal"

    mult = 1.15 if total_score >= 76 else (1.03 if total_score >= 62 else 0.92)
    fair_value = round(price * mult, 2) if currency == "USD" else round(price * mult, -1)
    mos = round(((fair_value - price) / fair_value) * 100, 1) if fair_value else 0.0

    pros, cons = [], []
    if roe is not None and roe >= 15:
        pros.append(f"Profitabilitas kuat (ROE {roe}%)")
    if pe is not None and 0 < pe <= 14:
        pros.append(f"Valuasi P/E menarik ({pe}x)")
    if div_yield >= 3:
        pros.append(f"Dividend yield atraktif ({div_yield}%)")
    if market == "US":
        pros.append("Akses pasar global dengan likuiditas tinggi")
    if not pros:
        pros.append("Likuiditas tinggi di indeks utama")

    if pe is not None and pe > 28:
        cons.append(f"Valuasi P/E relatif premium ({pe}x)")
    if rev_growth is not None and rev_growth < 0:
        cons.append(f"Pertumbuhan pendapatan melambat ({rev_growth}%)")
    if red_flags:
        cons.extend(red_flags)
    if not cons:
        cons.append("Perhatikan sentimen makro dan jadwal laporan keuangan")

    sponsor_data = ALL_SPONSORS.get(
        code,
        {"owner": "Perlu verifikasi pengendali", "tier": "B", "rptRisk": False, "notes": ""},
    )

    return {
        "code": code,
        "name": info.get("shortName") or info.get("longName") or code,
        "market": market,
        "currency": currency,
        "sector": sector,
        "sectorGroup": sector_group,
        "price": price,
        "fairValue": fair_value,
        "mos": mos,
        "score": total_score,
        "verdict": verdict,
        "pillars": {
            "fundamental": fundamental,
            "valuasi": valuasi,
            "katalis": katalis,
            "likuiditas": likuiditas,
        },
        "metrics": {
            "pe": pe,
            "pbv": pbv,
            "der": der,
            "roe": roe,
            "divYield": div_yield,
        },
        "sponsor": sponsor_data,
        "advanced": {
            "cfoVsNiStatus": cfo_status,
            "cfoRatio": cfo_ratio,
            "interestCoverage": interest_cov,
            "interestCoverageLabel": interest_cov_label,
            "grossMargin": gross_margin,
            "netMargin": net_margin,
            "revGrowth": rev_growth,
            "infoUrl": info_url,
        },
        "redFlag": red_flags[0] if red_flags else None,
        "pros": pros,
        "cons": cons,
    }


def main():
    results = []
    for item in TICKERS:
        code, yf_symbol, market, currency, sector, sector_group = item
        try:
            print(f"[{market}] Fetching {yf_symbol}...")
            data = analyze_stock(code, yf_symbol, market, currency, sector, sector_group)
            if data["price"] and data["price"] > 0:
                results.append(data)
            else:
                print(f"  -> Skip {yf_symbol} (harga kosong)")
        except Exception as e:
            print(f"  -> Gagal mengambil {yf_symbol}: {e}")
        time.sleep(0.8)

    payload = {
        "schema_version": "1.3.0",
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "source_label": "GitHub Actions (IDX + US)",
        "total_stocks": len(results),
        "stocks": sorted(results, key=lambda x: x["score"], reverse=True),
    }

    with open("stocks_analyzed.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Selesai! {len(results)} emiten tersimpan di stocks_analyzed.json (schema v1.3.0)")


if __name__ == "__main__":
    main()
