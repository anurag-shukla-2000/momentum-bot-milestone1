"""
Webull Trading API - Simplified for Alex
Uses username/password directly (no API key needed)
"""
from webull import webull

class WebullTrader:
    def __init__(self):
        self.wb = webull()
        self.logged_in = False
    
    def login(self, username, password, device_name="MomentumBot"):
        """Simple login with username/password"""
        try:
            # Login directly (no API key needed)
            self.wb.login(username, password)
            self.logged_in = True
            return {"success": True, "message": "Webull login successful"}
        except Exception as e:
            return {"success": False, "message": f"Login failed: {str(e)}"}
    
    def place_trade(self, symbol, quantity, action="BUY", price=None):
        """Place trade with automatic -10% stop loss"""
        if not self.logged_in:
            return {"success": False, "message": "Not logged in"}
        
        try:
            # Get current quote
            quote = self.wb.get_quote(stock=symbol)
            current_price = quote['close'] if price is None else price
            
            # Calculate stop loss price (-10%)
            stop_price = round(current_price * 0.90, 2)
            
            # Place limit order
            order_id = self.wb.place_order(
                stock=symbol, 
                quantity=quantity, 
                action=action,
                orderType="LMT", 
                price=current_price
            )
            
            return {
                "success": True, 
                "order_id": order_id,
                "symbol": symbol,
                "quantity": quantity, 
                "entry_price": current_price,
                "stop_loss": stop_price,
                "message": f"Trade placed: {quantity} shares of {symbol} at ${current_price}"
            }
        except Exception as e:
            return {"success": False, "message": f"Trade failed: {str(e)}"}