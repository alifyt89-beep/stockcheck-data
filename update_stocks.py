import json
from datetime import datetime, timezone
import yfinance as yf

# Daftar 25 emiten IDX populer (kode ticker tanpa .JK)
TICKERS = [
    ("BBCA", "Perbankan"), ("BBRI", "Perbankan"), ("BMRI", "Perbankan"), ("BBNI", "Perbankan"),
    ("BRIS", "Perbankan"), ("TLKM", "Telekomunikasi"), ("EXCL", "Telekomunikasi"),
    ("ISAT", "Telekomunikasi"), ("ASII", "Otomotif & Konglomerasi"), ("ADRO", "Energi"),
    ("PTBA", "Energi"), ("PGAS", "Energi"), ("ITMG", "Energi"), ("MEDC", "Energi"),
    ("ICBP", "Konsumer"), ("INDF", "Konsumer"), ("UNVR", "Konsumer"), ("AMRT", "Ritel"),
    ("KLBF", "Kesehatan"), ("MIKA", "Kesehatan"), ("ANTM", "Tambang"), ("INCO", "Tambang"),
    ("CPIN", "Poultry"), ("SMGR", "Semen"), ("GOTO", "Teknologi")
]

def safe_num(val, default=None):
    try:
        return round(float(val), 2) if val is not None else default
    except (TypeError, ValueError):
        return default

def analyze_stock(code: str, sector: str):
    ticker = yf.Ticker(f"{code}.JK")
    info = ticker.info or {}

    price = safe_num(info.get("currentPrice") or info.get("regularMarketPrice"), 0)
    pe = safe_num(info.get("trailingPE"))
    pbv = safe_num(info.get("priceToBook"))
    roe = safe_num((info.get("returnOnEquity") or 0) * 100) if info.get("returnOnEquity") is not None else None
    der = safe_num((info.get("debtToEquity") or 0) / 100) if info.get("debtToEquity") is not None else None
    div_yield = safe_num((info.get("dividendYield") or 0) * 100) if info.get("dividendYield") is not None else 0
    rev_growth = safe_num((info.get("revenueGrowth") or 0) * 100) if info.get("revenueGrowth") is not None else None

    # --- Perhitungan Skor 4 Pilar (0-25 per pilar, total 0-100) ---
    fundamental = 15
    if roe is not None:
        if roe >= 15: fundamental += 6
        elif roe >= 10: fundamental += 3
        elif roe < 5: fundamental -= 5
    if rev_growth is not None:
        if rev_growth >= 10: fundamental += 4
        elif rev_growth < 0: fundamental -= 4
    fundamental = max(0, min(25, fundamental))

    valuation = 15
    if pe is not None:
        if 0 < pe <= 10: valuation += 6
        elif 10 < pe <= 16: valuation += 3
        elif pe > 25 or pe < 0: valuation -= 6
    if pbv is not None:
        if 0 < pbv <= 1.5: valuation += 4
        elif pbv > 4: valuation -= 4
    valuation = max(0, min(25, valuation))

    catalyst = 15
    if div_yield >= 4: catalyst += 5
    elif div_yield >= 2: catalyst += 2
    if rev_growth is not None and rev_growth >= 5: catalyst += 5
    catalyst = max(0, min(25, catalyst))

    risk = 20
    red_flags = []
    if der is not None and der > 1.5 and sector != "Perbankan":
        risk -= 8
        red_flags.append(f"DER tinggi ({der}x)")
    if pe is not None and pe < 0:
        risk -= 10
        red_flags.append("Laba negatif (P/E minus)")
    if roe is not None and roe < 5:
        risk -= 5
        red_flags.append(f"ROE rendah ({roe}%)")
    risk = max(0, min(25, risk))

    total_score = fundamental + valuation + catalyst + risk

    if total_score >= 75:
        verdict = "Layak Pantau"
    elif total_score >= 55:
        verdict = "Netral"
    else:
        verdict = "Hati-hati"

    pros, cons = [], []
    if roe and roe >= 15: pros.append(f"Profitabilitas kuat (ROE {roe}%)")
    if pe and 0 < pe <= 12: pros.append(f"Valuasi P/E menarik ({pe}x)")
    if div_yield >= 3: pros.append(f"Dividen yield atraktif ({div_yield}%)")
    if not pros: pros.append("Likuiditas tinggi di indeks utama IDX")

    if pe and pe > 22: cons.append(f"Valuasi P/E relatif mahal ({pe}x)")
    if rev_growth is not None and rev_growth < 0: cons.append(f"Pertumbuhan pendapatan melambat ({rev_growth}%)")
    if red_flags: cons.extend(red_flags)
    if not cons: cons.append("Tetap perhatikan sentimen makro dan jadwal rilis laporan keuangan")

    # Estimasi nilai wajar sederhana berbasis PBV/PE konservatif
    fair_value = round(price * (1.12 if total_score >= 75 else 1.0 if total_score >= 55 else 0.9), -1) if price else 0
    mos = round(((fair_value - price) / fair_value) * 100, 1) if fair_value else 0

    return {
        "code": code,
        "name": info.get("shortName") or info.get("longName") or code,
        "sector": sector,
        "price": price,
        "fairValue": fair_value,
        "marginOfSafety": mos,
        "score": total_score,
        "verdict": verdict,
        "pillars": {
            "fundamental": fundamental,
            "valuation": valuation,
            "catalyst": catalyst,
            "risk": risk
        },
        "metrics": {
            "pe": pe,
            "pbv": pbv,
            "roe": roe,
            "der": der,
            "dividendYield": div_yield
        },
        "redFlags": red_flags,
        "pros": pros,
        "cons": cons
    }

def main():
    results = []
    for code, sector in TICKERS:
        try:
            print(f"Fetching {code}...")
            results.append(analyze_stock(code, sector))
        except Exception as e:
            print(f"Gagal mengambil {code}: {e}")

    payload = {
        "schema_version": "1.0",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "total_stocks": len(results),
        "stocks": sorted(results, key=lambda x: x["score"], reverse=True)
    }

    with open("stocks_analyzed.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Selesai! {len(results)} emiten tersimpan di stocks_analyzed.json")

if __name__ == "__main__":
    main()
