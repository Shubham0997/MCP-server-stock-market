"""
Zerodha Trading Service
This service handles all trading operations including order retrieval, placement, and management
"""
import requests
from typing import Dict, Any
from src.services.zerodha_auth import ZerodhaAuthService
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class ZerodhaTradingService:
    """
    Handles Zerodha trading operations including order retrieval, placement, and management
    
    This service is separate from authentication concerns and focuses purely on trading operations.
    It uses the ZerodhaAuthService for authentication but maintains clean separation of concerns.
    """
    
    def __init__(self):
        """Initialize the trading service"""
        self.auth_service = ZerodhaAuthService()
        self.base_url = "https://api.kite.trade"
    
    def _get_auth_header(self) -> Dict[str, str]:
        """Get authentication headers from the auth service"""
        return self.auth_service.get_auth_header()
    
    def _ensure_authenticated(self):
        """Ensure user is authenticated before proceeding"""
        if not self.auth_service.is_authenticated():
            raise ValueError("No access token available. Please authenticate first.")
    
    def get_orders(self) -> Dict[str, Any]:
        """
        Get all orders for the current day
        
        This endpoint returns all orders for the day including open, pending, and executed ones.
        Orders are transient and only live for a day in the system.
        """
        self._ensure_authenticated()
        
        url = f"{self.base_url}/orders"
        headers = self._get_auth_header()
        print("Getting orders")
        try:
            logger.info("Fetching orders")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("status") == "success":
                logger.info("Successfully fetched orders")
                
                # Process orders to add calculated fields and categorize by status
                orders = result["data"]
                processed_orders = []
                status_summary = {
                    "total": len(orders),
                    "open": 0,
                    "complete": 0,
                    "cancelled": 0,
                    "rejected": 0,
                    "pending": 0
                }
                
                for order in orders:
                    # Count orders by status
                    status = order.get("status", "").upper()
                    if status in ["OPEN", "OPEN PENDING", "VALIDATION PENDING"]:
                        status_summary["open"] += 1
                    elif status == "COMPLETE":
                        status_summary["complete"] += 1
                    elif status == "CANCELLED":
                        status_summary["cancelled"] += 1
                    elif status == "REJECTED":
                        status_summary["rejected"] += 1
                    else:
                        status_summary["pending"] += 1
                    
                    # Calculate order value and P&L if applicable
                    quantity = order.get("quantity", 0)
                    price = order.get("price", 0)
                    average_price = order.get("average_price", 0)
                    
                    order_value = quantity * price if price > 0 else 0
                    executed_value = quantity * average_price if average_price > 0 else 0
                    
                    processed_order = {
                        "order_id": order.get("order_id"),
                        "exchange_order_id": order.get("exchange_order_id"),
                        "parent_order_id": order.get("parent_order_id"),
                        "status": order.get("status"),
                        "status_message": order.get("status_message"),
                        "placed_by": order.get("placed_by"),
                        "variety": order.get("variety"),
                        "exchange": order.get("exchange"),
                        "tradingsymbol": order.get("tradingsymbol"),
                        "instrument_token": order.get("instrument_token"),
                        "order_type": order.get("order_type"),
                        "transaction_type": order.get("transaction_type"),
                        "validity": order.get("validity"),
                        "product": order.get("product"),
                        "quantity": quantity,
                        "price": price,
                        "trigger_price": order.get("trigger_price"),
                        "average_price": average_price,
                        "filled_quantity": order.get("filled_quantity"),
                        "pending_quantity": order.get("pending_quantity"),
                        "cancelled_quantity": order.get("cancelled_quantity"),
                        "order_value": round(order_value, 2),
                        "executed_value": round(executed_value, 2),
                        "order_timestamp": order.get("order_timestamp"),
                        "exchange_timestamp": order.get("exchange_timestamp"),
                        "exchange_update_timestamp": order.get("exchange_update_timestamp"),
                        "tag": order.get("tag"),
                        "guid": order.get("guid"),
                        "modified": order.get("modified", False)
                    }
                    
                    processed_orders.append(processed_order)
                
                return {
                    "orders": processed_orders,
                    "summary": status_summary
                }
            else:
                error_msg = result.get("message", "Unknown error")
                logger.error(f"Failed to fetch orders: {error_msg}")
                raise Exception(f"Failed to fetch orders: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed while fetching orders: {str(e)}")
            raise Exception(f"Orders request failed: {str(e)}")

    def get_order_history(self, order_id: str) -> Dict[str, Any]:
        """
        Get the complete history of an order
        
        This endpoint returns all the stages an order went through from placement to completion
        """
        self._ensure_authenticated()
        print("Getting order history")
        if not order_id:
            raise ValueError("Order ID is required")
        
        url = f"{self.base_url}/orders/{order_id}"
        headers = self._get_auth_header()
        
        try:
            logger.info(f"Fetching order history for order ID: {order_id}")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("status") == "success":
                logger.info(f"Successfully fetched order history for order ID: {order_id}")
                
                # Process order history to show progression
                history = result["data"]
                processed_history = []
                
                for stage in history:
                    processed_stage = {
                        "order_id": stage.get("order_id"),
                        "status": stage.get("status"),
                        "order_timestamp": stage.get("order_timestamp"),
                        "exchange_timestamp": stage.get("exchange_timestamp"),
                        "exchange_order_id": stage.get("exchange_order_id"),
                        "placed_by": stage.get("placed_by"),
                        "variety": stage.get("variety"),
                        "exchange": stage.get("exchange"),
                        "tradingsymbol": stage.get("tradingsymbol"),
                        "instrument_token": stage.get("instrument_token"),
                        "order_type": stage.get("order_type"),
                        "transaction_type": stage.get("transaction_type"),
                        "validity": stage.get("validity"),
                        "product": stage.get("product"),
                        "quantity": stage.get("quantity"),
                        "price": stage.get("price"),
                        "trigger_price": stage.get("trigger_price"),
                        "average_price": stage.get("average_price"),
                        "filled_quantity": stage.get("filled_quantity"),
                        "pending_quantity": stage.get("pending_quantity"),
                        "cancelled_quantity": stage.get("cancelled_quantity"),
                        "disclosed_quantity": stage.get("disclosed_quantity"),
                        "tag": stage.get("tag"),
                        "modified": stage.get("modified", False)
                    }
                    
                    processed_history.append(processed_stage)
                
                # Add summary information
                if processed_history:
                    first_stage = processed_history[0]
                    last_stage = processed_history[-1]
                    
                    summary = {
                        "order_id": order_id,
                        "total_stages": len(processed_history),
                        "first_status": first_stage.get("status"),
                        "current_status": last_stage.get("status"),
                        "first_timestamp": first_stage.get("order_timestamp"),
                        "last_timestamp": last_stage.get("order_timestamp"),
                        "tradingsymbol": first_stage.get("tradingsymbol"),
                        "exchange": first_stage.get("exchange"),
                        "transaction_type": first_stage.get("transaction_type"),
                        "order_type": first_stage.get("order_type"),
                        "quantity": first_stage.get("quantity"),
                        "product": first_stage.get("product")
                    }
                else:
                    summary = {"order_id": order_id, "total_stages": 0}
                
                return {
                    "order_history": processed_history,
                    "summary": summary
                }
            else:
                error_msg = result.get("message", "Unknown error")
                logger.error(f"Failed to fetch order history: {error_msg}")
                raise Exception(f"Failed to fetch order history: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed while fetching order history: {str(e)}")
            raise Exception(f"Order history request failed: {str(e)}")

    def get_trades(self) -> Dict[str, Any]:
        """
        Get all trades for the current day
        
        This endpoint returns a list of all trades generated by all executed orders for the day
        """
        self._ensure_authenticated()
        print("Getting trades")
        url = f"{self.base_url}/trades"
        headers = self._get_auth_header()
        
        try:
            logger.info("Fetching trades")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("status") == "success":
                logger.info("Successfully fetched trades")
                
                # Process trades to add calculated fields and categorize by transaction type
                trades = result["data"]
                processed_trades = []
                summary = {
                    "total_trades": len(trades),
                    "buy_trades": 0,
                    "sell_trades": 0,
                    "total_quantity": 0,
                    "total_value": 0
                }
                
                for trade in trades:
                    # Count trades by transaction type
                    transaction_type = trade.get("transaction_type", "").upper()
                    if transaction_type == "BUY":
                        summary["buy_trades"] += 1
                    elif transaction_type == "SELL":
                        summary["sell_trades"] += 1
                    
                    # Calculate trade value
                    quantity = trade.get("quantity", 0)
                    average_price = trade.get("average_price", 0)
                    trade_value = quantity * average_price
                    
                    summary["total_quantity"] += quantity
                    summary["total_value"] += trade_value
                    
                    processed_trade = {
                        "trade_id": trade.get("trade_id"),
                        "order_id": trade.get("order_id"),
                        "exchange_order_id": trade.get("exchange_order_id"),
                        "exchange": trade.get("exchange"),
                        "tradingsymbol": trade.get("tradingsymbol"),
                        "instrument_token": trade.get("instrument_token"),
                        "product": trade.get("product"),
                        "average_price": average_price,
                        "quantity": quantity,
                        "transaction_type": transaction_type,
                        "trade_value": round(trade_value, 2),
                        "fill_timestamp": trade.get("fill_timestamp"),
                        "order_timestamp": trade.get("order_timestamp"),
                        "exchange_timestamp": trade.get("exchange_timestamp")
                    }
                    
                    processed_trades.append(processed_trade)
                
                # Round summary values
                summary["total_value"] = round(summary["total_value"], 2)
                
                return {
                    "trades": processed_trades,
                    "summary": summary
                }
            else:
                error_msg = result.get("message", "Unknown error")
                logger.error(f"Failed to fetch trades: {error_msg}")
                raise Exception(f"Failed to fetch trades: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed while fetching trades: {str(e)}")
            raise Exception(f"Trades request failed: {str(e)}")

    def get_order_trades(self, order_id: str) -> Dict[str, Any]:
        """
        Get trades for a specific order
        
        This endpoint returns the trades spawned and executed by a particular order
        """
        self._ensure_authenticated()
        print("Getting order trades")
        if not order_id:
            raise ValueError("Order ID is required")
        
        url = f"{self.base_url}/orders/{order_id}/trades"
        headers = self._get_auth_header()
        
        try:
            logger.info(f"Fetching trades for order ID: {order_id}")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("status") == "success":
                logger.info(f"Successfully fetched trades for order ID: {order_id}")
                
                # Process order-specific trades
                trades = result["data"]
                processed_trades = []
                summary = {
                    "order_id": order_id,
                    "total_trades": len(trades),
                    "total_quantity": 0,
                    "total_value": 0,
                    "buy_quantity": 0,
                    "sell_quantity": 0
                }
                
                for trade in trades:
                    # Calculate trade value
                    quantity = trade.get("quantity", 0)
                    average_price = trade.get("average_price", 0)
                    trade_value = quantity * average_price
                    
                    transaction_type = trade.get("transaction_type", "").upper()
                    if transaction_type == "BUY":
                        summary["buy_quantity"] += quantity
                    elif transaction_type == "SELL":
                        summary["sell_quantity"] += quantity
                    
                    summary["total_quantity"] += quantity
                    summary["total_value"] += trade_value
                    
                    processed_trade = {
                        "trade_id": trade.get("trade_id"),
                        "order_id": trade.get("order_id"),
                        "exchange_order_id": trade.get("exchange_order_id"),
                        "exchange": trade.get("exchange"),
                        "tradingsymbol": trade.get("tradingsymbol"),
                        "instrument_token": trade.get("instrument_token"),
                        "product": trade.get("product"),
                        "average_price": average_price,
                        "quantity": quantity,
                        "transaction_type": transaction_type,
                        "trade_value": round(trade_value, 2),
                        "fill_timestamp": trade.get("fill_timestamp"),
                        "order_timestamp": trade.get("order_timestamp"),
                        "exchange_timestamp": trade.get("exchange_timestamp")
                    }
                    
                    processed_trades.append(processed_trade)
                
                # Round summary values
                summary["total_value"] = round(summary["total_value"], 2)
                
                return {
                    "order_trades": processed_trades,
                    "summary": summary
                }
            else:
                error_msg = result.get("message", "Unknown error")
                logger.error(f"Failed to fetch order trades: {error_msg}")
                raise Exception(f"Failed to fetch order trades: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed while fetching order trades: {str(e)}")
            raise Exception(f"Order trades request failed: {str(e)}")

    def get_mutual_fund_holdings(self) -> Dict[str, Any]:
        """
        Get mutual fund holdings from Zerodha
        
        This endpoint returns the user's mutual fund portfolio with details like
        folio number, quantity, average price, current value, and P&L
        """
        self._ensure_authenticated()
        print("Getting mutual fund holdings")
        url = f"{self.base_url}/mf/holdings"
        headers = self._get_auth_header()
        
        try:
            logger.info("Fetching mutual fund holdings")
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("status") == "success":
                logger.info("Successfully fetched mutual fund holdings")
                
                # Process holdings to add calculated fields
                holdings = result["data"]
                processed_holdings = []
                total_investment = 0
                total_current_value = 0
                
                for holding in holdings:
                    # Calculate current value and P&L
                    quantity = holding.get("quantity", 0)
                    avg_price = holding.get("average_price", 0)
                    last_price = holding.get("last_price", 0)
                    
                    current_value = quantity * last_price
                    investment_value = quantity * avg_price
                    pnl = current_value - investment_value
                    pnl_percentage = (pnl / investment_value * 100) if investment_value > 0 else 0
                    
                    processed_holding = {
                        "folio": holding.get("folio"),
                        "fund": holding.get("fund"),
                        "tradingsymbol": holding.get("tradingsymbol"),
                        "quantity": quantity,
                        "average_price": avg_price,
                        "last_price": last_price,
                        "current_value": round(current_value, 2),
                        "investment_value": round(investment_value, 2),
                        "pnl": round(pnl, 2),
                        "pnl_percentage": round(pnl_percentage, 2),
                        "last_price_date": holding.get("last_price_date"),
                        "pledged_quantity": holding.get("pledged_quantity", 0)
                    }
                    
                    processed_holdings.append(processed_holding)
                    total_investment += investment_value
                    total_current_value += current_value
                
                # Calculate summary
                total_pnl = total_current_value - total_investment
                total_pnl_percentage = (total_pnl / total_investment * 100) if total_investment > 0 else 0
                
                summary = {
                    "total_investment": round(total_investment, 2),
                    "current_value": round(total_current_value, 2),
                    "total_pnl": round(total_pnl, 2),
                    "total_pnl_percentage": round(total_pnl_percentage, 2),
                    "total_holdings": len(processed_holdings)
                }
                
                return {
                    "holdings": processed_holdings,
                    "summary": summary
                }
            else:
                error_msg = result.get("message", "Unknown error")
                logger.error(f"Failed to fetch mutual fund holdings: {error_msg}")
                raise Exception(f"Failed to fetch mutual fund holdings: {error_msg}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed while fetching mutual fund holdings: {str(e)}")
            raise Exception(f"Mutual fund holdings request failed: {str(e)}")
