"""Presentation content transcribed from the group's supplied drafts."""

HOLDINGS = [
    {"sleeve": "MSCI World", "short": "World", "role": "Core", "weight": .60,
     "fund": "Invesco MSCI World UCITS ETF Acc", "isin": "IE00B60SX394", "ter": .0005,
     "description": "The developed-market core. The satellites reduce reliance on US large companies."},
    {"sleeve": "MSCI Emerging Markets", "short": "Emerging Markets", "role": "Satellite", "weight": .15,
     "fund": "Invesco MSCI Emerging Markets UCITS ETF Acc", "isin": "IE00B3DWVS88", "ter": .0009,
     "description": "Emerging-market equity exposure beyond the developed markets held in MSCI World."},
    {"sleeve": "MSCI Europe", "short": "Europe", "role": "Satellite", "weight": .15,
     "fund": "UBS Core MSCI Europe UCITS ETF EUR Acc", "isin": "LU0950668524", "ter": .0006,
     "description": "An intentional European tilt. This sleeve overlaps with the European holdings already inside MSCI World."},
    {"sleeve": "MSCI World Small Cap", "short": "Small Caps", "role": "Satellite", "weight": .10,
     "fund": "UBS MSCI World Small Cap UCITS ETF USD Acc", "isin": "IE000AZ2HZ31", "ter": .0020,
     "description": "Smaller developed-market companies. The smallest satellite reflects its higher fund cost and equity risk."},
]

PROXIES = [
    ["World", "May 2008–Oct 2009", "WLD.PA", "EUR"],
    ["World", "Nov 2009–Nov 2026", "EUNL.DE", "EUR"],
    ["Emerging Markets", "May 2008–Oct 2009", "LEM.PA", "EUR"],
    ["Emerging Markets", "Nov 2009–Nov 2026", "EUNM.DE", "EUR"],
    ["Europe", "May 2008–Nov 2026", "MEU.PA", "EUR"],
    ["Small Caps", "May 2008–Dec 2013", "60% VB + 40% SCZ", "USD → EUR"],
    ["Small Caps", "Jan 2014–May 2018", "ZPRS.DE", "EUR"],
    ["Small Caps", "Jun 2018–Nov 2026", "IUSN.DE", "EUR"],
    ["ACWI benchmark", "May 2008–Apr 2012", "ACWI", "USD → EUR"],
    ["ACWI benchmark", "May 2012–Nov 2026", "IUSQ.DE", "EUR"],
]

MEMBERS = ["Leonardo Corrado", "Luca De Berardinis", "Milán Márk Andrik", "Madalena Marques Oliveira Morgado", "Emanuele Parigi"]
FREQUENCIES = {"Annual": "A", "Semiannual": "S", "Quarterly": "Q", "Monthly": "M", "Buy & hold": "none"}

LIMITATIONS = [
    ("A fully invested equity portfolio", "Substantial losses are possible. The long horizon in the client profile does not remove equity risk."),
    ("Historical proxies", "The funds proposed for the client are different from several backtest ETFs. Early small caps use a daily-rebalanced 60/40 proxy mix."),
    ("Lump sum versus monthly saving", "The full-sample backtest starts with one investment. The PAC and November account examples are separate simulations. Personal taxes and currency hedging are not modeled."),
    ("Data adjustments", "The notebook removes one-day price spikes, interpolates gaps in EUR/USD and rejects runs of at least five trading days with zero returns. IUSQ.DE is used from May 2012 to exclude its earlier frozen prices. These retrospective repairs are separate from the allocation rule."),
    ("Currency and overlap", "EUR is the backtest reporting currency. An ETF traded in EUR can still have foreign-currency exposure. The Europe satellite overlaps with the World core."),
    ("Historical evidence", "The simulation describes this historical sample. It does not promise future returns or demonstrate the absence of selection bias."),
]
