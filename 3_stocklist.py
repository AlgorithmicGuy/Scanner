#@title 4. Get the stock list
import io, requests
INDEX_FILES = {
    "Nifty 50": "ind_nifty50list.csv",
    "Nifty Next 50": "ind_niftynext50list.csv",
    "Nifty 100": "ind_nifty100list.csv",
    "Nifty 200": "ind_nifty200list.csv",
    "Nifty 500": "ind_nifty500list.csv",
    "Nifty Total Market": "ind_niftytotalmarket_list.csv",
    "Nifty Midcap 50": "ind_niftymidcap50list.csv",
    "Nifty Midcap 100": "ind_niftymidcap100list.csv",
    "Nifty Midcap 150": "ind_niftymidcap150list.csv",
    "Nifty Smallcap 50": "ind_niftysmallcap50list.csv",
    "Nifty Smallcap 100": "ind_niftysmallcap100list.csv",
    "Nifty Smallcap 250": "ind_niftysmallcap250list.csv",
    "Nifty Microcap 250": "ind_niftymicrocap250_list.csv",
    "Nifty Bank": "ind_niftybanklist.csv",
    "Nifty PSU Bank": "ind_niftypsubanklist.csv",
    "Nifty Private Bank": "ind_nifty_privatebanklist.csv",
    "Nifty Financial Services": "ind_niftyfinancelist.csv",
    "Nifty IT": "ind_niftyitlist.csv",
    "Nifty Auto": "ind_niftyautolist.csv",
    "Nifty Pharma": "ind_niftypharmalist.csv",
    "Nifty Healthcare": "ind_niftyhealthcarelist.csv",
    "Nifty FMCG": "ind_niftyfmcglist.csv",
    "Nifty Metal": "ind_niftymetallist.csv",
    "Nifty Realty": "ind_niftyrealtylist.csv",
    "Nifty Media": "ind_niftymedialist.csv",
    "Nifty Energy": "ind_niftyenergylist.csv",
    "Nifty Oil & Gas": "ind_niftyoilgaslist.csv",
    "Nifty Consumer Durables": "ind_niftyconsumerdurableslist.csv",
    "Nifty Infrastructure": "ind_niftyinfralist.csv",
    "Nifty Commodities": "ind_niftycommoditieslist.csv",
    "Nifty PSE": "ind_niftypselist.csv",
    "Nifty CPSE": "ind_niftycpselist.csv",
    "Nifty India Defence": "ind_niftyindiadefence_list.csv",
    "Nifty Chemicals": "ind_niftychemicals_list.csv",
}
# Backup if an index file can't be downloaded: pick the sector from the Nifty 500 "Industry" column
SECTOR_KEYWORDS = {
    "Nifty IT": ["information technology"], "Nifty Auto": ["automobile"], "Nifty Pharma": ["healthcare"],
    "Nifty Healthcare": ["healthcare"], "Nifty FMCG": ["fast moving consumer goods"], "Nifty Metal": ["metals"],
    "Nifty Realty": ["realty"], "Nifty Media": ["media"], "Nifty Energy": ["oil gas", "power"],
    "Nifty Oil & Gas": ["oil gas"], "Nifty Consumer Durables": ["consumer durables"],
    "Nifty Financial Services": ["financial services"], "Nifty Chemicals": ["chemicals"],
}
PSU_BANKS = ["SBIN", "BANKBARODA", "PNB", "CANBK", "UNIONBANK", "INDIANB", "BANKINDIA", "IOB",
             "CENTRALBK", "UCOBANK", "MAHABANK", "PSB"]

def fetch_index(fname):
    hdr = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*"}
    for base in ["https://niftyindices.com/IndexConstituent/",
                 "https://archives.nseindia.com/content/indices/"]:
        try:
            r = requests.get(base + fname, headers=hdr, timeout=20)
            if r.ok and "Symbol" in r.text[:600]:
                return pd.read_csv(io.StringIO(r.text))
        except Exception as e:
            print("  could not reach", base + fname, "-", e)
    return None

def get_symbols(name):
    if name == "Custom list":
        return [x.strip().upper() for x in CUSTOM_SYMBOLS.split(",") if x.strip()]
    df = fetch_index(INDEX_FILES[name])
    if df is not None:
        return df["Symbol"].astype(str).str.strip().tolist()
    print(f"  {name} list not available; trying backup...")
    if name == "Nifty PSU Bank":
        return PSU_BANKS
    if name in SECTOR_KEYWORDS:
        n500 = fetch_index(INDEX_FILES["Nifty 500"])
        if n500 is not None and "Industry" in n500.columns:
            ind = n500["Industry"].astype(str).str.lower().str.replace(",", "")
            mask = ind.apply(lambda v: any(k in v for k in SECTOR_KEYWORDS[name]))
            print(f"  using Nifty 500 stocks in this sector instead (approximate)")
            return n500.loc[mask, "Symbol"].astype(str).str.strip().tolist()
    return []

SYMBOLS = get_symbols(STOCK_LIST)
if not SYMBOLS:
    raise SystemExit(f"Couldn't get the {STOCK_LIST} list. Pick another list, or choose 'Custom list' and type symbols.")
print(f"{STOCK_LIST}: {len(SYMBOLS)} stocks, e.g. {SYMBOLS[:8]}")