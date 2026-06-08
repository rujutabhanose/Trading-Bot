#### Rujuta Bhanose
#### rujuta.22311432@viit.ac.in

# Trading Bot — Binance Futures Testnet (USDT-M)

A lightweight Python CLI application to place **Market**, **Limit**, and **Stop-Market** orders on the Binance Futures Testnet.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, error handling)
│   ├── orders.py          # Order placement logic + OrderResult dataclass
│   ├── validators.py      # Input validation (raises ValueError on bad input)
│   └── logging_config.py  # Rotating file logger + console handler
├── cli.py                 # argparse CLI entry point
├── logs/                  # Auto-created; trading_bot.log written here
├── .env                   # Your API credentials (gitignored)
├── .env.example           # Template — copy to .env and fill in keys
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with GitHub
3. Go to **API Management** → click **Generate Key**
4. Copy your **API Key** and **Secret Key**

### 2. Clone / download and install dependencies

```bash
git clone <your-repo-url>
cd trading_bot

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure credentials

```bash
cp .env.example .env
# Open .env and fill in BINANCE_API_KEY and BINANCE_API_SECRET
```

---

## How to Run

### Market Order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Market Order (SELL)

```bash
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Limit Order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 50000
```

### Limit Order (SELL) with custom Time-in-Force

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 4000 --tif IOC
```

### Stop-Market Order (bonus)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 95000
```

---

## CLI Arguments

| Argument       | Required              | Description                                      |
|----------------|-----------------------|--------------------------------------------------|
| `--symbol`     | ✅ Always             | Trading pair, e.g. `BTCUSDT`, `ETHUSDT`         |
| `--side`       | ✅ Always             | `BUY` or `SELL`                                 |
| `--type`       | ✅ Always             | `MARKET`, `LIMIT`, or `STOP_MARKET`             |
| `--quantity`   | ✅ Always             | Order quantity (float), e.g. `0.001`            |
| `--price`      | ✅ For LIMIT          | Limit price, e.g. `50000`                       |
| `--stop-price` | ✅ For STOP_MARKET    | Stop trigger price                              |
| `--tif`        | ❌ Optional (LIMIT)   | Time-in-force: `GTC` (default), `IOC`, `FOK`   |

---

## Example Output

```
📋  Order Request Summary
────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
────────────────────────────────────────────────────

✅  Order placed successfully
────────────────────────────────────────────────────
  Order ID      : 3158377677
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Quantity      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 97845.20
────────────────────────────────────────────────────
```

---

## Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log`.

Log format:
```
2025-06-01 14:32:10 | DEBUG    | trading_bot.client | REQUEST  POST /fapi/v1/order | ...
2025-06-01 14:32:11 | DEBUG    | trading_bot.client | RESPONSE POST /fapi/v1/order | status=200 body=...
2025-06-01 14:32:11 | INFO     | trading_bot.orders | MARKET order success | orderId=3158377677 status=FILLED
```

Log files rotate at 5 MB with 3 backups kept.

---

## Assumptions

- All orders are placed on **Binance USDT-M Futures Testnet** only (`https://testnet.binancefuture.com`)
- No real money is involved
- Quantity precision requirements vary by symbol; if Binance returns a filter error, adjust quantity to match the symbol's `LOT_SIZE` filter
- `STOP_MARKET` orders require an open position or sufficient margin on testnet

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing/invalid input | Validation error printed; exits with code 1 |
| Network timeout / unreachable | Clear message printed; logged |
| Binance API error (e.g. -1121 invalid symbol) | Code + message printed; logged |
| Missing `.env` credentials | Exits immediately with instructions |