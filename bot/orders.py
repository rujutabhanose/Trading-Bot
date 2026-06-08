"""
orders.py — high-level order placement logic.

Sits between the CLI layer and the raw BinanceFuturesClient.
Builds the correct parameter dict for each order type,
calls the client, and returns a structured OrderResult.
"""

from dataclasses import dataclass, field
from typing import Any

from .client import BinanceFuturesClient
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


@dataclass
class OrderResult:
    success: bool
    order_id: int | None = None
    symbol: str = ""
    side: str = ""
    order_type: str = ""
    status: str = ""
    orig_qty: str = ""
    executed_qty: str = ""
    avg_price: str = ""
    price: str = ""
    raw: dict = field(default_factory=dict)
    error: str = ""

    def print_summary(self) -> None:
        """Pretty-print the order result to stdout."""
        sep = "─" * 52
        if self.success:
            print(f"\n✅  Order placed successfully")
            print(sep)
            print(f"  Order ID      : {self.order_id}")
            print(f"  Symbol        : {self.symbol}")
            print(f"  Side          : {self.side}")
            print(f"  Type          : {self.order_type}")
            print(f"  Status        : {self.status}")
            print(f"  Quantity      : {self.orig_qty}")
            print(f"  Executed Qty  : {self.executed_qty}")
            if self.avg_price and self.avg_price != "0":
                print(f"  Avg Price     : {self.avg_price}")
            if self.price and self.price != "0":
                print(f"  Limit Price   : {self.price}")
            print(sep)
        else:
            print(f"\n❌  Order failed")
            print(sep)
            print(f"  Error: {self.error}")
            print(sep)


def _parse_response(raw: dict) -> OrderResult:
    return OrderResult(
        success=True,
        order_id=raw.get("orderId"),
        symbol=raw.get("symbol", ""),
        side=raw.get("side", ""),
        order_type=raw.get("type", ""),
        status=raw.get("status", ""),
        orig_qty=raw.get("origQty", ""),
        executed_qty=raw.get("executedQty", ""),
        avg_price=raw.get("avgPrice", "0"),
        price=raw.get("price", "0"),
        raw=raw,
    )


def place_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
) -> OrderResult:
    """Place a MARKET order on Binance Futures Testnet."""
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }
    logger.info("Placing MARKET order | symbol=%s side=%s qty=%s", symbol, side, quantity)
    try:
        raw = client.place_order(**params)
        result = _parse_response(raw)
        logger.info("MARKET order success | orderId=%s status=%s", result.order_id, result.status)
        return result
    except Exception as exc:
        logger.error("MARKET order failed | %s", exc)
        return OrderResult(success=False, error=str(exc))


def place_limit_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> OrderResult:
    """Place a LIMIT order on Binance Futures Testnet."""
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": time_in_force,
    }
    logger.info(
        "Placing LIMIT order | symbol=%s side=%s qty=%s price=%s tif=%s",
        symbol, side, quantity, price, time_in_force,
    )
    try:
        raw = client.place_order(**params)
        result = _parse_response(raw)
        logger.info("LIMIT order success | orderId=%s status=%s", result.order_id, result.status)
        return result
    except Exception as exc:
        logger.error("LIMIT order failed | %s", exc)
        return OrderResult(success=False, error=str(exc))


def place_stop_market_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
) -> OrderResult:
    """Place a STOP_MARKET (bonus) order on Binance Futures Testnet."""
    params: dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "quantity": quantity,
        "stopPrice": stop_price,
    }
    logger.info(
        "Placing STOP_MARKET order | symbol=%s side=%s qty=%s stopPrice=%s",
        symbol, side, quantity, stop_price,
    )
    try:
        raw = client.place_order(**params)
        result = _parse_response(raw)
        logger.info(
            "STOP_MARKET order success | orderId=%s status=%s", result.order_id, result.status
        )
        return result
    except Exception as exc:
        logger.error("STOP_MARKET order failed | %s", exc)
        return OrderResult(success=False, error=str(exc))