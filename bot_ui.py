"""
Momentum Breakout Bot - Premium UI - WITH BROKER INTEGRATION
Professional trading interface with live trading capabilities
"""

import sys
import os
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
import socket

# Add core module to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'core'))

from core.parser import ScreenerParser
from core.analyzer import MomentumAnalyzer
from core.risk_manager import RiskManager
from core.live_trading import LiveTradingManager  # NEW: Live trading import


class BotUI:
    def __init__(self):
        self.parser = ScreenerParser()
        self.analyzer = MomentumAnalyzer()
        self.risk_manager = None
        self.live_trading = LiveTradingManager()  # NEW: Live trading manager
        self.broker_connected = False
        
    def update_config(self, config_data):
        """Update bot configuration based on UI inputs"""
        print(f"🎛️ Updating config with: {config_data}")
        
        # Update analyzer config
        self.analyzer.config.update({
            'min_rvol': float(config_data.get('min_rvol', 50)),
            'min_percentage_gain': float(config_data.get('min_percentage_gain', 5)),
            'require_nhod': config_data.get('require_nhod', 'true').lower() == 'true',
            'max_float': float(config_data.get('max_float', 500)) * 1000000
        })
        
        # Update risk manager with web UI config
        portfolio_value = float(config_data.get('portfolio_value', 10000))
        self.risk_manager = RiskManager(
            portfolio_value=portfolio_value, 
            web_ui_config=config_data
        )
    
    def setup_broker(self, broker_config):
        """Setup broker connection - NEW METHOD"""
        try:
            broker_type = broker_config.get('broker_type', 'webull')
            
            if broker_type == 'webull':
                username = broker_config.get('username', '')
                password = broker_config.get('password', '')
                
                if not username or not password:
                    return {"success": False, "message": "Username and password required"}
                
                result = self.live_trading.setup_webull(username, password)
                if result['success']:
                    self.broker_connected = True
                return result
                
            elif broker_type == 'ibkr':
                client_id = int(broker_config.get('client_id', 0))
                port = int(broker_config.get('port', 7497))
                
                result = self.live_trading.setup_ibkr(client_id, port)
                if result['success']:
                    self.broker_connected = True
                return result
            else:
                return {"success": False, "message": "Unknown broker type"}
                
        except Exception as e:
            return {"success": False, "message": f"Broker setup error: {str(e)}"}
    
    def execute_live_trade(self, trade_data):
        """Execute live trade through connected broker - NEW METHOD"""
        if not self.broker_connected:
            return {"success": False, "message": "No broker connected"}
        
        try:
            symbol = trade_data['symbol']
            quantity = trade_data['shares_to_buy']
            entry_price = trade_data['entry_price']
            
            result = self.live_trading.execute_trade(symbol, quantity, entry_price)
            return result
        except Exception as e:
            return {"success": False, "message": f"Trade execution error: {str(e)}"}

    def process_file(self, file_path, config_data):
        """Process file with current configuration - UPDATED with live trading"""
        try:
            self.update_config(config_data)
            
            # Parse and analyze
            print("📖 Parsing file...")
            signals = self.parser.parse_file(file_path)
            if not signals:
                return {"error": "No signals found in file"}
            
            print(f"✅ Found {len(signals)} signals")
            
            # Analyze momentum
            valid_signals = []
            for signal in signals:
                analysis = self.analyzer.analyze_signal(signal)
                if analysis['valid_signal']:
                    valid_signals.append({
                        'symbol': signal['symbol'],
                        'price': signal['price'],
                        'rvol': signal['rvol'],
                        'float_size': signal['float_size'],
                        'signal_strength': analysis['signal_strength'],
                        'reason': analysis['reason'],
                        'original_data': signal
                    })
            
            print(f"📈 Found {len(valid_signals)} valid momentum signals")
            
            # Generate trade plans
            trade_plans = []
            for signal in valid_signals:
                trade_plan = self.risk_manager.generate_trade_plan(
                    symbol=signal['symbol'],
                    entry_price=signal['price'],
                    signal_strength=signal['signal_strength'],
                    float_size=signal['float_size'],
                    rvol=signal['rvol'],
                    web_ui_config=config_data
                )
                trade_plan['original_signal'] = signal
                
                # NEW: Execute live trade if broker connected and trade approved
                if (self.broker_connected and 
                    trade_plan['trade_approved'] and 
                    config_data.get('live_trading', 'false').lower() == 'true'):
                    
                    live_result = self.execute_live_trade({
                        'symbol': trade_plan['symbol'],
                        'shares_to_buy': trade_plan['position_data']['shares_to_buy'],
                        'entry_price': trade_plan['entry_price']
                    })
                    trade_plan['live_trade_result'] = live_result
                
                trade_plans.append(trade_plan)
            
            # Count approved trades
            approved_count = len([t for t in trade_plans if t['trade_approved']])
            print(f"🎯 Approved {approved_count} trades")
            
            # Prepare results for JSON serialization
            approved_trades = []
            for trade in trade_plans:
                if trade['trade_approved']:
                    trade_data = {
                        'symbol': trade['symbol'],
                        'entry_price': float(trade['entry_price']),
                        'signal_strength': int(trade['signal_strength']),
                        'position_data': {
                            'shares_to_buy': int(trade['position_data']['shares_to_buy']),
                            'position_value': float(trade['position_data']['position_value']),
                            'stop_price': float(trade['position_data']['stop_price']),
                            'max_loss_amount': float(trade['position_data']['max_loss_amount'])
                        },
                        'original_signal': {
                            'symbol': trade['original_signal']['symbol'],
                            'reason': trade['original_signal']['reason']
                        }
                    }
                    
                    # NEW: Add live trade result if available
                    if 'live_trade_result' in trade:
                        trade_data['live_trade_result'] = trade['live_trade_result']
                    
                    approved_trades.append(trade_data)
            
            rejected_trades = []
            for trade in trade_plans[:10]:
                if not trade['trade_approved']:
                    rejected_trades.append({
                        'symbol': trade['symbol'],
                        'entry_price': float(trade['entry_price']),
                        'signal_strength': int(trade['signal_strength']),
                        'risk_assessment': {
                            'risk_level': trade['risk_assessment']['risk_level'],
                            'warnings': trade['risk_assessment']['warnings']
                        },
                        'original_signal': {
                            'symbol': trade['original_signal']['symbol'],
                            'reason': trade['original_signal']['reason']
                        }
                    })
            
            return {
                'total_signals': len(signals),
                'valid_signals': len(valid_signals),
                'approved_trades': approved_count,
                'rejected_trades': len(trade_plans) - approved_count,
                'approved_trades_list': approved_trades[:20],
                'rejected_trades_list': rejected_trades[:10],
                'config_used': config_data,
                'broker_connected': self.broker_connected,  # NEW: Broker status
                'active_broker': self.live_trading.active_broker  # NEW: Active broker
            }
            
        except Exception as e:
            print(f"❌ Error in process_file: {e}")
            return {"error": str(e)}


# Create UI instance
bot_ui = BotUI()


class BotRequestHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/analyze':
            self.handle_analysis()
        elif self.path == '/setup_broker':  # NEW: Broker setup endpoint
            self.handle_broker_setup()
        else:
            super().do_GET()
    
    def handle_analysis(self):
        """Handle analysis requests"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            config_data = json.loads(post_data.decode('utf-8'))
            
            print(f"🌐 Received analysis request with config: {config_data}")
            
            file_path = "data/sample_alerts.txt"
            if os.path.exists(file_path):
                result = bot_ui.process_file(file_path, config_data)
                self.send_json_response(200, result)
            else:
                self.send_json_response(404, {"error": "File not found"})
                
        except Exception as e:
            print(f"❌ Server error: {e}")
            self.send_json_response(500, {"error": str(e)})
    
    def handle_broker_setup(self):
        """NEW: Handle broker setup requests"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            broker_config = json.loads(post_data.decode('utf-8'))
            
            print(f"🔗 Setting up broker: {broker_config.get('broker_type', 'unknown')}")
            
            result = bot_ui.setup_broker(broker_config)
            self.send_json_response(200, result)
            
        except Exception as e:
            print(f"❌ Broker setup error: {e}")
            self.send_json_response(500, {"error": str(e)})
    
    def send_json_response(self, status_code, data):
        """Helper to send JSON responses"""
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def do_GET(self):
        if self.path == '/':
            self.path = '/bot_ui.html'
        return super().do_GET()

    def log_message(self, format, *args):
        # Suppress default logging
        pass


def create_ui_html():
    """Create premium HTML interface WITH BROKER CONTROLS"""
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Quantum Momentum Bot - LIVE TRADING</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #0c0c0c 0%, #1a1a2e 50%, #16213e 100%);
            color: #ffffff;
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(255, 255, 255, 0.05);
            border-radius: 15px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        .header h1 {
            font-size: 2.5em;
            background: linear-gradient(45deg, #00ff88, #00ccff);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }
        .header .subtitle {
            color: #8899aa;
            font-size: 1.1em;
        }
        .tabs {
            display: flex;
            background: rgba(255, 255, 255, 0.05);
            border-radius: 10px;
            padding: 5px;
            margin-bottom: 20px;
        }
        .tab {
            padding: 12px 24px;
            cursor: pointer;
            border-radius: 8px;
            transition: all 0.3s ease;
            font-weight: 600;
        }
        .tab.active {
            background: linear-gradient(45deg, #00ff88, #00ccff);
            color: #0c0c0c;
        }
        .tab-content {
            display: none;
            padding: 20px;
            background: rgba(255, 255, 255, 0.05);
            border-radius: 15px;
            margin-bottom: 20px;
        }
        .tab-content.active {
            display: block;
        }
        .control-group {
            background: rgba(255, 255, 255, 0.03);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 15px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }
        .control-title {
            font-size: 1.2em;
            margin-bottom: 15px;
            color: #00ccff;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .slider-container {
            margin-bottom: 15px;
        }
        .slider-label {
            display: flex;
            justify-content: between;
            margin-bottom: 8px;
        }
        .slider-value {
            color: #00ff88;
            font-weight: bold;
        }
        input[type="range"] {
            width: 100%;
            height: 6px;
            border-radius: 3px;
            background: rgba(255, 255, 255, 0.1);
            outline: none;
        }
        .toggle-switch {
            position: relative;
            display: inline-block;
            width: 50px;
            height: 24px;
        }
        .toggle-switch input {
            opacity: 0;
            width: 0;
            height: 0;
        }
        .toggle-slider {
            position: absolute;
            cursor: pointer;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-color: #ccc;
            transition: .4s;
            border-radius: 24px;
        }
        .toggle-slider:before {
            position: absolute;
            content: "";
            height: 16px;
            width: 16px;
            left: 4px;
            bottom: 4px;
            background-color: white;
            transition: .4s;
            border-radius: 50%;
        }
        input:checked + .toggle-slider {
            background: linear-gradient(45deg, #00ff88, #00ccff);
        }
        input:checked + .toggle-slider:before {
            transform: translateX(26px);
        }
        .button {
            background: linear-gradient(45deg, #00ff88, #00ccff);
            color: #0c0c0c;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.3s ease;
            margin: 5px;
        }
        .button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0, 255, 136, 0.3);
        }
        .button.secondary {
            background: rgba(255, 255, 255, 0.1);
            color: white;
        }
        .results {
            margin-top: 20px;
        }
        .trade-card {
            background: rgba(255, 255, 255, 0.05);
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 10px;
            border-left: 4px solid #00ff88;
        }
        .trade-card.rejected {
            border-left-color: #ff4444;
        }
        .trade-symbol {
            font-size: 1.3em;
            font-weight: bold;
            color: #00ff88;
        }
        .trade-card.rejected .trade-symbol {
            color: #ff4444;
        }
        .status-indicator {
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 8px;
        }
        .status-connected {
            background: #00ff88;
            box-shadow: 0 0 10px #00ff88;
        }
        .status-disconnected {
            background: #ff4444;
        }
        .broker-form {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-bottom: 20px;
        }
        .form-group {
            display: flex;
            flex-direction: column;
        }
        .form-group label {
            margin-bottom: 5px;
            color: #8899aa;
        }
        .form-group input {
            padding: 10px;
            border-radius: 5px;
            border: 1px solid rgba(255, 255, 255, 0.2);
            background: rgba(255, 255, 255, 0.05);
            color: white;
        }
        .live-trade-badge {
            background: linear-gradient(45deg, #ff4444, #ffaa00);
            color: white;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.8em;
            margin-left: 10px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 QUANTUM MOMENTUM BOT</h1>
            <div class="subtitle">Professional Breakout Trading with Live Execution</div>
            <div id="brokerStatus" style="margin-top: 10px;">
                <span class="status-indicator status-disconnected"></span>
                Broker: Disconnected
            </div>
        </div>

        <div class="tabs">
            <div class="tab active" onclick="switchTab('trading')">🎯 Trading</div>
            <div class="tab" onclick="switchTab('broker')">🔗 Broker Setup</div>
            <div class="tab" onclick="switchTab('results')">📊 Results</div>
        </div>

        <!-- Trading Tab -->
        <div id="trading" class="tab-content active">
            <div class="control-group">
                <div class="control-title">📈 Signal Filters</div>
                <div class="slider-container">
                    <div class="slider-label">
                        <span>Minimum Relative Volume:</span>
                        <span class="slider-value" id="rvolValue">2.0x</span>
                    </div>
                    <input type="range" id="minRvol" min="1" max="10" step="0.1" value="2.0" oninput="updateSlider('rvol', this.value)">
                </div>
                <div class="slider-container">
                    <div class="slider-label">
                        <span>Minimum Percentage Gain:</span>
                        <span class="slider-value" id="gainValue">5%</span>
                    </div>
                    <input type="range" id="minGain" min="1" max="20" step="0.5" value="5" oninput="updateSlider('gain', this.value)">
                </div>
                <div class="slider-container">
                    <div class="slider-label">
                        <span>Maximum Float (Millions):</span>
                        <span class="slider-value" id="floatValue">500M</span>
                    </div>
                    <input type="range" id="maxFloat" min="10" max="1000" step="10" value="500" oninput="updateSlider('float', this.value)">
                </div>
                <div style="display: flex; align-items: center; gap: 10px; margin-top: 15px;">
                    <label class="toggle-switch">
                        <input type="checkbox" id="requireNHOD" checked onchange="updateToggle('nhod', this.checked)">
                        <span class="toggle-slider"></span>
                    </label>
                    <span>Require New High of Day (NHOD)</span>
                </div>
            </div>

            <div class="control-group">
                <div class="control-title">💰 Risk Management</div>
                <div class="slider-container">
                    <div class="slider-label">
                        <span>Portfolio Value:</span>
                        <span class="slider-value" id="portfolioValue">$10,000</span>
                    </div>
                    <input type="range" id="portfolio" min="1000" max="50000" step="1000" value="10000" oninput="updateSlider('portfolio', this.value)">
                </div>
                <div class="slider-container">
                    <div class="slider-label">
                        <span>Maximum Position Size (%):</span>
                        <span class="slider-value" id="positionSizeValue">20%</span>
                    </div>
                    <input type="range" id="positionSize" min="5" max="50" step="1" value="20" oninput="updateSlider('positionSize', this.value)">
                </div>
                <div class="slider-container">
                    <div class="slider-label">
                        <span>Maximum Risk Per Trade (%):</span>
                        <span class="slider-value" id="riskPerTradeValue">2%</span>
                    </div>
                    <input type="range" id="riskPerTrade" min="0.5" max="5" step="0.1" value="2" oninput="updateSlider('riskPerTrade', this.value)">
                </div>
            </div>

            <div class="control-group">
                <div class="control-title">⚡ Live Trading</div>
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 15px;">
                    <label class="toggle-switch">
                        <input type="checkbox" id="liveTrading" onchange="updateToggle('liveTrading', this.checked)">
                        <span class="toggle-slider"></span>
                    </label>
                    <span>Enable Live Trading</span>
                    <span class="live-trade-badge" id="liveTradeStatus">DISABLED</span>
                </div>
                <div style="color: #8899aa; font-size: 0.9em;">
                    When enabled, approved trades will automatically execute through your connected broker
                </div>
            </div>

            <button class="button" onclick="analyzeSignals()" style="width: 100%; padding: 15px; font-size: 1.1em;">
                🚀 ANALYZE & TRADE
            </button>
        </div>

        <!-- Broker Setup Tab -->
        <div id="broker" class="tab-content">
            <div class="control-group">
                <div class="control-title">🔗 Connect Your Broker</div>
                
                <div style="margin-bottom: 20px;">
                    <select id="brokerType" onchange="showBrokerForm()" style="padding: 10px; border-radius: 5px; background: rgba(255,255,255,0.05); color: white; border: 1px solid rgba(255,255,255,0.2); width: 100%;">
                        <option value="webull">Webull</option>
                        <option value="ibkr">Interactive Brokers</option>
                    </select>
                </div>

                <!-- Webull Form -->
                <div id="webullForm" class="broker-form">
                    <div class="form-group">
                        <label>Webull Username/Email</label>
                        <input type="text" id="webullUsername" placeholder="your@email.com">
                    </div>
                    <div class="form-group">
                        <label>Webull Password</label>
                        <input type="password" id="webullPassword" placeholder="••••••••">
                    </div>
                </div>

                <!-- IBKR Form -->
                <div id="ibkrForm" class="broker-form" style="display: none;">
                    <div class="form-group">
                        <label>Client ID</label>
                        <input type="number" id="ibkrClientId" value="0" placeholder="0">
                    </div>
                    <div class="form-group">
                        <label>Port Number</label>
                        <input type="number" id="ibkrPort" value="7497" placeholder="7497">
                    </div>
                    <div class="form-group">
                        <label>Host</label>
                        <input type="text" id="ibkrHost" value="127.0.0.1" placeholder="127.0.0.1">
                    </div>
                </div>

                <button class="button" onclick="connectBroker()" style="width: 100%;">
                    🔗 CONNECT BROKER
                </button>

                <div id="brokerResult" style="margin-top: 15px; padding: 10px; border-radius: 5px; display: none;"></div>
            </div>
        </div>

        <!-- Results Tab -->
        <div id="results" class="tab-content">
            <div id="resultsContent">
                <div style="text-align: center; color: #8899aa; padding: 40px;">
                    Run analysis to see trading results here...
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentConfig = {
            min_rvol: 2.0,
            min_percentage_gain: 5,
            require_nhod: true,
            max_float: 500,
            portfolio_value: 10000,
            max_position_size: 20,
            max_risk_per_trade: 2,
            live_trading: false
        };

        function switchTab(tabName) {
            document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
            
            event.target.classList.add('active');
            document.getElementById(tabName).classList.add('active');
        }

        function updateSlider(type, value) {
            const valueElements = {
                rvol: { element: 'rvolValue', format: v => v + 'x' },
                gain: { element: 'gainValue', format: v => v + '%' },
                float: { element: 'floatValue', format: v => v + 'M' },
                portfolio: { element: 'portfolioValue', format: v => '$' + parseInt(v).toLocaleString() },
                positionSize: { element: 'positionSizeValue', format: v => v + '%' },
                riskPerTrade: { element: 'riskPerTradeValue', format: v => v + '%' }
            };

            if (valueElements[type]) {
                document.getElementById(valueElements[type].element).textContent = valueElements[type].format(value);
            }

            const configMap = {
                rvol: 'min_rvol',
                gain: 'min_percentage_gain', 
                float: 'max_float',
                portfolio: 'portfolio_value',
                positionSize: 'max_position_size',
                riskPerTrade: 'max_risk_per_trade'
            };

            if (configMap[type]) {
                currentConfig[configMap[type]] = parseFloat(value);
            }
        }

        function updateToggle(type, checked) {
            const configMap = {
                nhod: 'require_nhod',
                liveTrading: 'live_trading'
            };

            if (configMap[type]) {
                currentConfig[configMap[type]] = checked;
                if (type === 'liveTrading') {
                    document.getElementById('liveTradeStatus').textContent = checked ? 'LIVE' : 'DISABLED';
                }
            }
        }

        function showBrokerForm() {
            const brokerType = document.getElementById('brokerType').value;
            document.getElementById('webullForm').style.display = brokerType === 'webull' ? 'grid' : 'none';
            document.getElementById('ibkrForm').style.display = brokerType === 'ibkr' ? 'grid' : 'none';
        }

        function connectBroker() {
            const brokerType = document.getElementById('brokerType').value;
            let brokerConfig = { broker_type: brokerType };

            if (brokerType === 'webull') {
                brokerConfig.username = document.getElementById('webullUsername').value;
                brokerConfig.password = document.getElementById('webullPassword').value;
            } else if (brokerType === 'ibkr') {
                brokerConfig.client_id = document.getElementById('ibkrClientId').value;
                brokerConfig.port = document.getElementById('ibkrPort').value;
                brokerConfig.host = document.getElementById('ibkrHost').value;
            }

            fetch('/setup_broker', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(brokerConfig)
            })
            .then(response => response.json())
            .then(data => {
                const resultDiv = document.getElementById('brokerResult');
                resultDiv.style.display = 'block';
                resultDiv.style.background = data.success ? 'rgba(0, 255, 136, 0.1)' : 'rgba(255, 68, 68, 0.1)';
                resultDiv.style.border = data.success ? '1px solid #00ff88' : '1px solid #ff4444';
                resultDiv.style.color = data.success ? '#00ff88' : '#ff4444';
                resultDiv.innerHTML = data.success ? 
                    '✅ ' + data.message : 
                    '❌ ' + data.message;

                if (data.success) {
                    updateBrokerStatus(true, brokerType);
                }
            })
            .catch(error => {
                const resultDiv = document.getElementById('brokerResult');
                resultDiv.style.display = 'block';
                resultDiv.style.background = 'rgba(255, 68, 68, 0.1)';
                resultDiv.style.border = '1px solid #ff4444';
                resultDiv.style.color = '#ff4444';
                resultDiv.innerHTML = '❌ Connection failed: ' + error;
            });
        }

        function updateBrokerStatus(connected, broker) {
            const statusElement = document.getElementById('brokerStatus');
            const indicator = statusElement.querySelector('.status-indicator');
            
            if (connected) {
                indicator.className = 'status-indicator status-connected';
                statusElement.innerHTML = '<span class="status-indicator status-connected"></span> Broker: Connected to ' + broker.toUpperCase();
            } else {
                indicator.className = 'status-indicator status-disconnected';
                statusElement.innerHTML = '<span class="status-indicator status-disconnected"></span> Broker: Disconnected';
            }
        }

        function analyzeSignals() {
            const analyzeButton = event.target;
            analyzeButton.innerHTML = '⏳ ANALYZING...';
            analyzeButton.disabled = true;

            fetch('/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(currentConfig)
            })
            .then(response => response.json())
            .then(data => {
                analyzeButton.innerHTML = '🚀 ANALYZE & TRADE';
                analyzeButton.disabled = false;
                displayResults(data);
                
                if (data.broker_connected !== undefined) {
                    updateBrokerStatus(data.broker_connected, data.active_broker || 'unknown');
                }
            })
            .catch(error => {
                analyzeButton.innerHTML = '🚀 ANALYZE & TRADE';
                analyzeButton.disabled = false;
                alert('Analysis failed: ' + error);
            });
        }

        function displayResults(data) {
            const resultsDiv = document.getElementById('resultsContent');
            
            if (data.error) {
                resultsDiv.innerHTML = `<div style="color: #ff4444; text-align: center; padding: 20px;">❌ ${data.error}</div>`;
                return;
            }

            let html = `
                <div style="margin-bottom: 20px;">
                    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; text-align: center;">
                        <div class="control-group">
                            <div>Total Signals</div>
                            <div style="font-size: 1.5em; color: #00ccff;">${data.total_signals}</div>
                        </div>
                        <div class="control-group">
                            <div>Valid Signals</div>
                            <div style="font-size: 1.5em; color: #00ff88;">${data.valid_signals}</div>
                        </div>
                        <div class="control-group">
                            <div>Approved Trades</div>
                            <div style="font-size: 1.5em; color: #00ff88;">${data.approved_trades}</div>
                        </div>
                        <div class="control-group">
                            <div>Rejected Trades</div>
                            <div style="font-size: 1.5em; color: #ff4444;">${data.rejected_trades}</div>
                        </div>
                    </div>
                </div>
            `;

            if (data.approved_trades_list && data.approved_trades_list.length > 0) {
                html += `<h3 style="margin: 20px 0 10px 0; color: #00ff88;">✅ APPROVED TRADES</h3>`;
                data.approved_trades_list.forEach(trade => {
                    const liveResult = trade.live_trade_result;
                    html += `
                        <div class="trade-card">
                            <div class="trade-symbol">${trade.symbol}</div>
                            <div>Entry: $${trade.entry_price.toFixed(2)} | Strength: ${trade.signal_strength}/100</div>
                            <div>Shares: ${trade.position_data.shares_to_buy} | Value: $${trade.position_data.position_value.toFixed(2)}</div>
                            <div>Stop Loss: $${trade.position_data.stop_price.toFixed(2)} | Max Loss: $${trade.position_data.max_loss_amount.toFixed(2)}</div>
                            <div>Signal: ${trade.original_signal.reason}</div>
                            ${liveResult ? `
                                <div style="margin-top: 8px; padding: 8px; background: ${liveResult.success ? 'rgba(0, 255, 136, 0.1)' : 'rgba(255, 68, 68, 0.1)'}; border-radius: 5px;">
                                    <strong>${liveResult.success ? '✅ LIVE TRADE EXECUTED' : '❌ LIVE TRADE FAILED'}:</strong> ${liveResult.message}
                                </div>
                            ` : ''}
                        </div>
                    `;
                });
            }

            if (data.rejected_trades_list && data.rejected_trades_list.length > 0) {
                html += `<h3 style="margin: 20px 0 10px 0; color: #ff4444;">❌ REJECTED TRADES</h3>`;
                data.rejected_trades_list.forEach(trade => {
                    html += `
                        <div class="trade-card rejected">
                            <div class="trade-symbol">${trade.symbol}</div>
                            <div>Price: $${trade.entry_price.toFixed(2)} | Strength: ${trade.signal_strength}/100</div>
                            <div>Risk Level: ${trade.risk_assessment.risk_level}</div>
                            <div>Warnings: ${trade.risk_assessment.warnings.join(', ')}</div>
                            <div>Signal: ${trade.original_signal.reason}</div>
                        </div>
                    `;
                });
            }

            resultsDiv.innerHTML = html;
            switchTab('results');
        }

        // Initialize sliders
        document.querySelectorAll('input[type="range"]').forEach(slider => {
            slider.dispatchEvent(new Event('input'));
        });
    </script>
</body>
</html>
    """
    
    with open('bot_ui.html', 'w', encoding='utf-8') as f:
        f.write(html_content)


def find_available_port(start_port=8000, max_port=8010):
    """Find an available port"""
    for port in range(start_port, max_port + 1):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('localhost', port))
                return port
        except OSError:
            continue
    return start_port

def start_ui():
    """Start the premium web UI with live trading"""
    create_ui_html()
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    port = find_available_port()
    server = HTTPServer(('localhost', port), BotRequestHandler)
    
    print("🚀 QUANTUM MOMENTUM BOT UI STARTED!")
    print(f"📱 Open your browser: http://localhost:{port}")
    print("💎 Premium trading interface ready")
    print("🔗 LIVE TRADING: Webull & IBKR integration active")
    print("🎯 Milestone 2: API Integration Complete!")
    print("🛑 Press Ctrl+C to stop")
    
    webbrowser.open(f'http://localhost:{port}')
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
        server.shutdown()


if __name__ == "__main__":
    start_ui()