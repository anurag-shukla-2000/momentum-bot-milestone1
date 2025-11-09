"""
Momentum Signal Analyzer Module
Implements scoring system for momentum breakout detection
Author: Anurag Shukla
"""

# Import configuration for momentum parameters
try:
    from .config import MOMENTUM_CONFIG
except ImportError:
    # Default configuration if import fails
    MOMENTUM_CONFIG = {
        'min_rvol': 50,           # Minimum Relative Volume threshold
        'min_percentage_gain': 5, # Minimum percentage gain required
        'require_nhod': True,     # Whether NHOD is mandatory
        'max_float': 500_000_000, # Maximum float size to consider
    }


class MomentumAnalyzer:
    """
    Analyzes parsed alert data to identify valid momentum breakout signals
    
    This class implements a scoring system that evaluates multiple technical
    factors to determine the strength of momentum opportunities.
    """
    
    def __init__(self):
        """Initialize analyzer with configuration parameters"""
        self.config = MOMENTUM_CONFIG
        
    def analyze_signal(self, parsed_data):
        """
        Analyze a single parsed alert and determine momentum strength
        
        Uses a weighted scoring system (0-100 points) based on:
        - Relative Volume (RVol) strength
        - New High of Day (NHOD) confirmation  
        - Percentage gain magnitude
        - Float size for liquidity assessment
        
        Args:
            parsed_data (dict): Parsed alert data from ScreenerParser
            
        Returns:
            dict: Analysis results with validity, score, and reasoning
        """
        if not parsed_data:
            return self._create_result(False, 0, "No data provided")
            
        # Extract key metrics for analysis
        symbol = parsed_data['symbol']
        rvol = parsed_data['rvol']
        nhod = parsed_data['nhod']
        percentage_gain = parsed_data['percentage_gain']
        float_size = parsed_data['float_size']
        
        # Initialize scoring system
        score = 0
        reasons = []
        
        # 1. RVol Analysis - Most Important Factor (40 points max)
        # Relative Volume indicates unusual trading activity
        if rvol >= 1000:
            score += 40
            reasons.append(f"Extreme RVol: {rvol}x")  # Very high attention
        elif rvol >= 500:
            score += 30
            reasons.append(f"High RVol: {rvol}x")     # Significant attention
        elif rvol >= self.config['min_rvol']:
            score += 20
            reasons.append(f"Good RVol: {rvol}x")     # Above average attention
        else:
            return self._create_result(False, 0, f"RVol too low: {rvol}x")
        
        # 2. NHOD Analysis - Price Momentum Confirmation (25 points)
        # New High of Day indicates strong buying pressure
        if nhod:
            score += 25
            reasons.append("NHOD confirmed")  # Strong bullish signal
        elif self.config['require_nhod']:
            return self._create_result(False, 0, "NHOD required but not present")
        else:
            score += 10
            reasons.append("No NHOD but proceeding")  # Optional signal
            
        # 3. Percentage Gain Analysis - Move Strength (25 points max)
        # Measures the magnitude of the price movement
        if percentage_gain >= 50:
            score += 25
            reasons.append(f"Strong gain: {percentage_gain}%")  # Very strong move
        elif percentage_gain >= 20:
            score += 20
            reasons.append(f"Good gain: {percentage_gain}%")    # Strong move
        elif percentage_gain >= self.config['min_percentage_gain']:
            score += 15
            reasons.append(f"Minimum gain: {percentage_gain}%") # Meets threshold
        else:
            reasons.append(f"Low gain: {percentage_gain}%")     # Below threshold
            
        # 4. Float Size Analysis - Liquidity Assessment (10 points)
        # Smaller floats often have higher volatility and potential
        if float_size > self.config['max_float']:
            return self._create_result(False, 0, f"Float too large: {float_size:,.0f}")
        elif float_size <= 10_000_000:  # Under 10M float
            score += 10
            reasons.append(f"Low float: {float_size:,.0f}")    # High volatility potential
        else:
            score += 5
            reasons.append(f"Standard float: {float_size:,.0f}") # Normal liquidity
            
        # Determine if signal meets minimum threshold for trading
        is_valid = score >= 50  # 50/100 minimum score required
        
        # Create detailed analysis breakdown
        analysis = {
            'symbol': symbol,
            'final_score': score,
            'rvol_score': self._get_rvol_score(rvol),
            'nhod_score': 25 if nhod else 0,
            'gain_score': self._get_gain_score(percentage_gain),
            'float_score': 10 if float_size <= 10_000_000 else 5,
            'price': parsed_data['price'],
            'alert_count': parsed_data['alert_count']
        }
        
        # Combine reasons into readable format
        reason_text = " | ".join(reasons)
        
        return self._create_result(is_valid, score, reason_text, analysis)
    
    def _get_rvol_score(self, rvol):
        """
        Calculate RVol component score based on volume strength
        
        Args:
            rvol (float): Relative Volume value
            
        Returns:
            int: RVol score component
        """
        if rvol >= 1000: return 40
        if rvol >= 500: return 30
        if rvol >= 50: return 20
        return 0
        
    def _get_gain_score(self, gain):
        """
        Calculate percentage gain component score
        
        Args:
            gain (float): Percentage gain value
            
        Returns:
            int: Gain score component
        """
        if gain >= 50: return 25
        if gain >= 20: return 20
        if gain >= 5: return 15
        return 0
        
    def _create_result(self, valid, score, reason, analysis=None):
        """
        Create standardized analysis result format
        
        Args:
            valid (bool): Whether signal is valid for trading
            score (int): Momentum score (0-100)
            reason (str): Human-readable reasoning
            analysis (dict): Detailed breakdown
            
        Returns:
            dict: Standardized result object
        """
        return {
            'valid_signal': valid,
            'signal_strength': score,
            'reason': reason,
            'analysis': analysis or {}
        }
    
    def analyze_multiple_signals(self, signals_list):
        """
        Analyze multiple signals and return sorted by strength
        
        Useful for processing batches of alerts and identifying the
        strongest opportunities first.
        
        Args:
            signals_list (list): List of parsed alert data
            
        Returns:
            list: Valid signals sorted by strength (highest first)
        """
        analyzed_signals = []
        
        for signal in signals_list:
            result = self.analyze_signal(signal)
            if result['valid_signal']:
                analyzed_signals.append({
                    'symbol': signal['symbol'],
                    'signal_strength': result['signal_strength'],
                    'price': signal['price'],
                    'rvol': signal['rvol'],
                    'reason': result['reason'],
                    'analysis': result['analysis']
                })
                
        # Sort by signal strength (highest first) for priority trading
        return sorted(analyzed_signals, key=lambda x: x['signal_strength'], reverse=True)


# Test function for analyzer verification
def test_analyzer():
    """
    Test the momentum analyzer with sample data
    """
    analyzer = MomentumAnalyzer()
    
    # Test with strong signal data (PPCB from sample)
    test_data = {
        'symbol': 'PPCB',
        'price': 10.0,
        'rvol': 15000,      # Very high RVol
        'nhod': True,       # New High of Day
        'percentage_gain': 299,  # Strong gain
        'float_size': 11_600_000,  # Low float
        'alert_count': 7,
        'timestamp': '04:08',
        'original_line': 'test'
    }
    
    result = analyzer.analyze_signal(test_data)
    
    print("🔍 Momentum Analyzer Test Results:")
    print(f"Valid Signal: {result['valid_signal']}")
    print(f"Signal Strength: {result['signal_strength']}/100")
    print(f"Reason: {result['reason']}")
    
    if result['analysis']:
        print("\n📊 Detailed Analysis:")
        for key, value in result['analysis'].items():
            print(f"  {key}: {value}")


# Run tests if module is executed directly
if __name__ == "__main__":
    test_analyzer()
