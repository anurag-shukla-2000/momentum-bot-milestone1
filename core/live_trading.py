"""
Unified Live Trading Interface
"""
from core.webull_trader import WebullTrader
from core.ibkr_trader import IBRKTrader

class LiveTradingManager:
    def __init__(self):
        self.webull = WebullTrader()
        self.ibkr = IBRKTrader()
        self.active_broker = None
    
    def setup_webull(self, username, password):
        """Setup Webull trading"""
        result = self.webull.login(username, password)
        if result['success']:
            self.active_broker = 'webull'
        return result
    
    def setup_ibkr(self, client_id=0, port=7497):
        """Setup IBKR trading"""
        result = self.ibkr.connect(client_id, port)
        if result['success']:
            self.active_broker = 'ibkr'
        return result
    
    def execute_trade(self, symbol, quantity, entry_price):
        """Execute trade through active broker"""
        if self.active_broker == 'webull':
            return self.webull.place_trade(symbol, quantity, price=entry_price)
        elif self.active_broker == 'ibkr':
            return self.ibkr.place_trade(symbol, quantity, entry_price)
        else:
            return {"success": False, "message": "No broker configured"}