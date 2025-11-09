"""
Risk Management Module - FIXED FOR WEB UI INTEGRATION
Handles position sizing, stop-loss calculation, and trade risk assessment
Author: Anurag Shukla
"""

class RiskManager:
    """
    FIXED: Now properly handles web UI configuration
    """
    
    def __init__(self, portfolio_value=10000, web_ui_config=None):
        """
        Initialize with web UI configuration
        
        Args:
            portfolio_value (float): Total portfolio value
            web_ui_config (dict): Configuration from web UI
        """
        self.portfolio_value = portfolio_value
        self.web_ui_config = web_ui_config or {}
        
        # Set default configuration
        self.config = {
            'stop_loss_percent': -10,
            'max_position_size': 0.1,
            'allow_penny_stocks': False,
            'allow_low_float': False,
            'max_volatility_rvol': 5000,
        }
        
        # Apply web UI config if provided
        if web_ui_config:
            self._apply_web_ui_config(web_ui_config)
    
    def _apply_web_ui_config(self, web_config):
        """Apply configuration from web UI - FIXED PARAMETER MAPPING"""
        print(f"🔧 Applying Web UI config: {web_config}")  # Debug
        
        # Map web UI parameter names to internal config
        if 'stop_loss_percent' in web_config:
            self.config['stop_loss_percent'] = float(web_config['stop_loss_percent'])
        
        if 'max_position_size' in web_config:
            # Web UI sends percentage (e.g., 10), convert to decimal (0.1)
            self.config['max_position_size'] = float(web_config['max_position_size']) / 100.0
        
        # Set risk tolerance based on other parameters
        # If NHOD is not required and RVol is low, be more aggressive
        require_nhod = web_config.get('require_nhod', 'true').lower() == 'true'
        min_rvol = float(web_config.get('min_rvol', 50))
        
        # Auto-detect risk profile based on settings
        if not require_nhod and min_rvol < 30:
            # Aggressive settings - allow more risk
            self.config['allow_penny_stocks'] = True
            self.config['allow_low_float'] = True
            self.config['max_volatility_rvol'] = 10000
        elif not require_nhod or min_rvol < 50:
            # Moderate settings
            self.config['allow_penny_stocks'] = True
            self.config['allow_low_float'] = False
            self.config['max_volatility_rvol'] = 5000
        else:
            # Conservative settings (default)
            self.config['allow_penny_stocks'] = False
            self.config['allow_low_float'] = False
            self.config['max_volatility_rvol'] = 1000
    
    def assess_trade_risk(self, symbol, entry_price, float_size, rvol):
        """
        FIXED: Proper risk assessment with web UI integration
        """
        reasons = []
        warnings = []
        risk_level = 'LOW'  # Start with low risk
        
        # Debug info
        print(f"🔍 Assessing {symbol}: ${entry_price}, Float: {float_size:,.0f}, RVol: {rvol}x")
        print(f"   Config: Penny stocks allowed: {self.config['allow_penny_stocks']}, Low float allowed: {self.config['allow_low_float']}")
        
        # 1. Price Risk Assessment
        if entry_price < 1.0:
            if not self.config['allow_penny_stocks']:
                risk_level = 'HIGH'
                warnings.append("Penny stock - high volatility")
            else:
                risk_level = 'MEDIUM'
                reasons.append("Penny stock - trading enabled")
        elif entry_price < 5.0:
            risk_level = max(['MEDIUM', risk_level], key=['LOW', 'MEDIUM', 'HIGH'].index)
            reasons.append("Low price stock - moderate risk")
        else:
            reasons.append("Standard price - lower risk")
            
        # 2. Float Risk Assessment
        if float_size < 5_000_000:
            if not self.config['allow_low_float']:
                risk_level = 'HIGH'
                warnings.append("Very low float - extreme volatility")
            else:
                risk_level = max(['HIGH', risk_level], key=['LOW', 'MEDIUM', 'HIGH'].index)
                reasons.append("Very low float - trading enabled")
        elif float_size < 20_000_000:
            risk_level = max(['MEDIUM', risk_level], key=['LOW', 'MEDIUM', 'HIGH'].index)
            reasons.append("Low float - higher volatility")
        else:
            reasons.append("Adequate float size")
            
        # 3. Volume Risk Assessment
        if rvol > self.config['max_volatility_rvol']:
            risk_level = 'HIGH'
            warnings.append(f"Extreme volume ({rvol}x) - may be pump/dump")
        elif rvol > 1000:
            risk_level = max(['HIGH', risk_level], key=['LOW', 'MEDIUM', 'HIGH'].index)
            reasons.append("Very high volume - increased risk")
        elif rvol > 100:
            reasons.append("Good volume - healthy momentum")
            
        # Final risk determination
        # Only reject if we have specific warnings (not just conservative settings)
        has_high_risk_warnings = any('extreme' in warning.lower() or 'pump/dump' in warning.lower() for warning in warnings)
        acceptable_risk = risk_level != 'HIGH' or not has_high_risk_warnings
        
        print(f"   Result: Risk {risk_level}, Approved: {acceptable_risk}, Warnings: {warnings}")
        
        return {
            'acceptable_risk': acceptable_risk,
            'risk_level': risk_level,
            'reasons': reasons,
            'warnings': warnings
        }
    
    def calculate_position_size(self, entry_price, signal_strength):
        """Position sizing logic"""
        risk_multiplier = signal_strength / 100.0
        max_position_value = self.portfolio_value * self.config['max_position_size'] * risk_multiplier
        stop_price = entry_price * (1 + self.config['stop_loss_percent'] / 100.0)
        shares_to_buy = max(1, int(max_position_value / entry_price))
        actual_position_value = shares_to_buy * entry_price
        position_percent = (actual_position_value / self.portfolio_value) * 100
        
        return {
            'shares_to_buy': shares_to_buy,
            'position_value': round(actual_position_value, 2),
            'position_percent': round(position_percent, 2),
            'stop_price': round(stop_price, 4),
            'risk_per_trade': round(self.config['max_position_size'] * risk_multiplier * 100, 2),
            'max_loss_amount': round((entry_price - stop_price) * shares_to_buy, 2)
        }
    
    def generate_trade_plan(self, symbol, entry_price, signal_strength, float_size, rvol, web_ui_config=None):
        """
        Generate complete trade plan
        """
        # Update config if new web UI config provided
        if web_ui_config:
            self._apply_web_ui_config(web_ui_config)
        
        risk_assessment = self.assess_trade_risk(symbol, entry_price, float_size, rvol)
        
        if risk_assessment['acceptable_risk']:
            position_data = self.calculate_position_size(entry_price, signal_strength)
        else:
            position_data = {
                'shares_to_buy': 0, 
                'position_value': 0, 
                'position_percent': 0,
                'stop_price': 0, 
                'risk_per_trade': 0, 
                'max_loss_amount': 0
            }
            
        return {
            'symbol': symbol,
            'entry_price': entry_price,
            'signal_strength': signal_strength,
            'trade_approved': risk_assessment['acceptable_risk'],
            'risk_assessment': risk_assessment,
            'position_data': position_data,
            'recommendation': 'APPROVE' if risk_assessment['acceptable_risk'] else 'REJECT'
        }


def test_risk_manager():
    """Test the risk manager with different scenarios"""
    print("🧪 Testing Risk Manager:")
    print("=" * 50)
    
    # Test with aggressive web UI settings
    aggressive_config = {
        'min_rvol': '20',
        'require_nhod': 'false',
        'stop_loss_percent': '-15',
        'max_position_size': '12'
    }
    
    rm = RiskManager(10000, aggressive_config)
    
    # Test PPCB (should approve with aggressive settings)
    plan = rm.generate_trade_plan('PPCB', 12.0, 95, 11_600_000, 15000)
    print(f"PPCB: {plan['recommendation']} - {plan['risk_assessment']['warnings']}")
    
    # Test RUN (should approve)
    plan2 = rm.generate_trade_plan('RUN', 15.0, 70, 222_000_000, 200)
    print(f"RUN: {plan2['recommendation']} - {plan2['risk_assessment']['reasons']}")


if __name__ == "__main__":
    test_risk_manager()
