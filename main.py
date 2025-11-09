"""
Momentum Breakout Trading Bot - Main Entry Point
Orchestrates the complete trading pipeline from parsing to execution
Author: Anurag Shukla
"""

import sys
import os

# Add core module to Python path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'core'))

# Import core trading modules
from core.parser import ScreenerParser
from core.analyzer import MomentumAnalyzer
from core.risk_manager import RiskManager


class MomentumBreakoutBot:
    """
    Main trading bot class that orchestrates the complete trading pipeline
    
    This class coordinates the workflow:
    1. Parse screener alerts
    2. Analyze momentum signals  
    3. Assess risk and size positions
    4. Generate trade decisions
    5. Display professional results
    """
    
    def __init__(self, portfolio_value=10000):
        """
        Initialize the trading bot with portfolio configuration
        
        Args:
            portfolio_value (float): Total capital available for trading
        """
        self.parser = ScreenerParser()
        self.analyzer = MomentumAnalyzer()
        self.risk_manager = RiskManager(portfolio_value)
        self.portfolio_value = portfolio_value
        
    def process_screener_file(self, file_path):
        """
        Process a complete screener alert file and generate trade signals
        
        This is the main processing pipeline that transforms raw alerts
        into actionable trading decisions with proper risk management.
        
        Args:
            file_path (str): Path to the screener alert file
            
        Returns:
            list: Complete trade plans for all valid signals
        """
        print("🚀 Momentum Breakout Bot Starting...")
        print(f"📊 Portfolio Value: ${self.portfolio_value:,.2f}")
        print("=" * 60)
        
        # Step 1: Parse the alert file to extract trading signals
        print("📖 Parsing screener alerts...")
        signals = self.parser.parse_file(file_path)
        print(f"✅ Found {len(signals)} potential signals")
        
        if not signals:
            print("❌ No valid signals found in file")
            return []
            
        # Step 2: Analyze each signal for momentum strength
        print("🔍 Analyzing momentum signals...")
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
        
        # Step 3: Risk assessment and trade planning for valid signals
        print("🎯 Generating trade plans...")
        trade_plans = []
        
        for signal in valid_signals:
            trade_plan = self.risk_manager.generate_trade_plan(
                symbol=signal['symbol'],
                entry_price=signal['price'],
                signal_strength=signal['signal_strength'],
                float_size=signal['float_size'],
                rvol=signal['rvol']
            )
            
            # Add original signal info for context in results
            trade_plan['original_signal'] = signal
            trade_plans.append(trade_plan)
            
        return trade_plans
    
    def display_results(self, trade_plans):
        """
        Display trading results in professional, readable format
        
        Creates a comprehensive report showing approved opportunities
        and rejected signals with clear reasoning for each decision.
        
        Args:
            trade_plans (list): Complete trade plans from processing
        """
        print("\n" + "=" * 80)
        print("🎯 TRADING SIGNALS REPORT")
        print("=" * 80)
        
        # Separate approved and rejected trades for clear reporting
        approved_trades = [t for t in trade_plans if t['trade_approved']]
        rejected_trades = [t for t in trade_plans if not t['trade_approved']]
        
        print(f"✅ APPROVED TRADES: {len(approved_trades)}")
        print(f"❌ REJECTED TRADES: {len(rejected_trades)}")
        
        # Display approved trading opportunities with full details
        if approved_trades:
            print("\n💎 HIGH-CONFIDENCE OPPORTUNITIES:")
            print("-" * 60)
            
            for trade in approved_trades:
                symbol = trade['symbol']
                price = trade['entry_price']
                strength = trade['signal_strength']
                position = trade['position_data']
                
                print(f"🎯 {symbol} | ${price:.2f} | Strength: {strength}/100")
                print(f"   📈 Signal: {trade['original_signal']['reason']}")
                print(f"   💰 Position: {position['shares_to_buy']} shares (${position['position_value']:.2f})")
                print(f"   🛡️ Stop Loss: ${position['stop_price']:.2f} (-10%)")
                print(f"   📉 Max Loss: ${position['max_loss_amount']:.2f}")
                print()
                
        # Display rejected signals with risk explanations
        if rejected_trades:
            print("\n⚠️ REJECTED SIGNALS (High Risk):")
            print("-" * 60)
            
            for trade in rejected_trades:
                symbol = trade['symbol']
                price = trade['entry_price']
                strength = trade['signal_strength']
                risk_level = trade['risk_assessment']['risk_level']
                warnings = trade['risk_assessment']['warnings']
                
                print(f"❌ {symbol} | ${price:.2f} | Strength: {strength}/100 | Risk: {risk_level}")
                print(f"   📈 Signal: {trade['original_signal']['reason']}")
                if warnings:
                    print(f"   ⚠️ Reasons: {', '.join(warnings)}")
                print()
    
    def run_file_analysis(self, file_path):
        """
        Complete analysis workflow for a screener file
        
        This is the main method that runs the entire pipeline from
        file processing to results display in one call.
        
        Args:
            file_path (str): Path to screener alert file
            
        Returns:
            list: Trade plans for further processing if needed
        """
        try:
            trade_plans = self.process_screener_file(file_path)
            self.display_results(trade_plans)
            return trade_plans
        except Exception as e:
            print(f"❌ Error processing file: {e}")
            return []


def main():
    """
    Main function to run the Momentum Breakout Bot
    
    Handles command-line execution with proper error handling
    and user-friendly messaging for different scenarios.
    """
    # Create bot instance with default $10,000 portfolio
    bot = MomentumBreakoutBot(portfolio_value=10000)
    
    # Check if sample data exists for demonstration
    sample_file = "data/sample_alerts.txt"
    
    if os.path.exists(sample_file):
        # Run complete analysis on sample data
        print(f"📁 Analyzing sample file: {sample_file}")
        bot.run_file_analysis(sample_file)
    else:
        # Provide helpful instructions if sample data is missing
        print("⚠️ No sample data file found.")
        print("💡 To test with real data:")
        print("   1. Create 'data/sample_alerts.txt' with your screener data")
        print("   2. Run: python3 main.py")
        print("\n🧪 Running parser test instead...")
        
        # Fallback: Test parser functionality with a sample line
        parser = ScreenerParser()
        test_line = "04:08  ↑  PPCB  < $12  299%  ·  7  NHOD  ~  :flag_au:  |  Float: 11.6 M  |  RVol: 15,500x  |  Vol: 432 k"
        
        print(f"\n🔍 Testing with sample line: {test_line}")
        parsed = parser.parse_alert_line(test_line)
        
        if parsed:
            print("✅ Parser working correctly!")
            print(f"   Symbol: {parsed['symbol']}")
            print(f"   Price: ${parsed['price']}")
            print(f"   RVol: {parsed['rvol']}x")
            print(f"   Gain: {parsed['percentage_gain']}%")
            print(f"   NHOD: {parsed['nhod']}")
        else:
            print("❌ Parser test failed")


# Standard Python script execution pattern
if __name__ == "__main__":
    main()
