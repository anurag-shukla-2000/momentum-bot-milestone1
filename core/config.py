"""
Configuration settings for Momentum Breakout Bot
Centralized location for all tunable parameters
"""

# Signal Detection Parameters
MOMENTUM_CONFIG = {
    'min_rvol': 50,           # Minimum Relative Volume
    'min_percentage_gain': 5,  # Minimum percentage gain threshold
    'require_nhod': True,      # Require New High of Day
    'max_float': 500_000_000,  # Maximum float size (filter out large caps)
}

# Risk Management Parameters
RISK_CONFIG = {
    'stop_loss_percent': -10,  # -10% stop loss
    'max_position_size': 0.1,  # Maximum 10% of portfolio per trade
    'volatility_threshold': 0.15,  # Maximum allowed volatility
}

# Parser Configuration
PARSER_CONFIG = {
    'time_format': '%H:%M',    # Time format in your alerts
    'default_currency': 'USD',
}

# Trading Hours (for future use)
TRADING_HOURS = {
    'pre_market_start': '04:00',
    'market_open': '09:30',
    'market_close': '16:00',
    'after_hours_end': '20:00',
}
