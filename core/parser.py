"""
Screener Alert Parser Module
Parses momentum breakout alerts from text/JSON format
"""

import re
import json
from datetime import datetime

# Import config directly (fix for standalone testing)
try:
    from .config import PARSER_CONFIG
except ImportError:
    # Fallback for standalone testing
    PARSER_CONFIG = {
        'time_format': '%H:%M',
        'default_currency': 'USD',
    }


class ScreenerParser:
    def __init__(self):
        self.time_format = PARSER_CONFIG['time_format']
        
    def parse_alert_line(self, line):
        """
        Parse a single alert line and extract trading signals
        
        Handles multiple formats from the sample data:
        - "04:00  ↑  DHAI  < $.50c  ·  1  ~  :flag_us:  |  Float: 21.4 M  |  RVol: 2,100x"
        - "04:08  ↑  PPCB  < $12  299%  ·  7  NHOD  ~  :flag_au:  |  Float: 11.6 M  |  RVol: 15,500x  |  Vol: 432 k"
        - "04:15  ↑  ADAP  < $.10c  52%  ·  3  NHOD  ~  :flag_gb:  |  Float: 238 M  |  RVol: 45x  |  Vol: 3.8 M"
        """
        try:
            # Skip empty lines or obviously non-alert lines
            line = line.strip()
            if not line or len(line) < 10:
                return None
                
            # Skip header lines, date lines, etc.
            skip_patterns = [
                'Economic Events', 'Market', 'Halted', 'PR -', 
                '— ', 'Screenshot', 'Tweet Link', 'http'
            ]
            if any(pattern in line for pattern in skip_patterns):
                return None
                
            # Initialize with default values
            parsed_data = {
                'timestamp': None,
                'symbol': None,
                'price': 0.0,
                'alert_count': 1,
                'float_size': 0.0,
                'rvol': 0.0,
                'nhod': False,
                'percentage_gain': 0.0,
                'original_line': line
            }
            
            # Extract timestamp (always at start: "04:00", "04:08", etc.)
            time_match = re.search(r'^(\d{2}:\d{2})', line)
            if time_match:
                parsed_data['timestamp'] = self._parse_time(time_match.group(1))
            
            # Extract symbol (3-5 uppercase letters after timestamp and arrow)
            symbol_match = re.search(r'\d{2}:\d{2}\s+.[\s]*([A-Z]{2,5})\s', line)
            if symbol_match:
                parsed_data['symbol'] = symbol_match.group(1)
            
            # Extract price (after < symbol, can be $X.XX or $.XXc)
            price_match = re.search(r'[<]\s+[\$]?([\d\.]+)', line)
            if price_match:
                parsed_data['price'] = float(price_match.group(1))
            
            # Extract percentage gain (XX% pattern)
            gain_match = re.search(r'(\d+)%\s+·', line)
            if gain_match:
                parsed_data['percentage_gain'] = float(gain_match.group(1))
            
            # Extract alert count (number before ~)
            alert_match = re.search(r'·\s+(\d+)\s+~', line)
            if alert_match:
                parsed_data['alert_count'] = int(alert_match.group(1))
            
            # Detect NHOD
            parsed_data['nhod'] = 'NHOD' in line.upper()
            
            # Extract Float size
            float_match = re.search(r'Float:\s+([\d\.]+)\s*[M]?', line)
            if float_match:
                parsed_data['float_size'] = self._parse_float(float_match.group(1))
            
            # Extract RVol (Relative Volume)
            rvol_match = re.search(r'RVol:\s+([\d,]+)x', line)
            if rvol_match:
                parsed_data['rvol'] = self._parse_rvol(rvol_match.group(1))
            
            # Validate we have minimum required data
            if parsed_data['symbol'] and parsed_data['price'] > 0:
                return parsed_data
            else:
                return None
                
        except Exception as e:
            print(f"Error parsing line: {line} - {e}")
            return None
            
    def _parse_time(self, time_str):
        """Convert time string to datetime object"""
        try:
            return datetime.strptime(time_str, self.time_format).time()
        except:
            return time_str
            
    def _parse_float(self, float_str):
        """Convert float string to numeric (handles 'M' for millions)"""
        try:
            if ' M' in float_str:
                return float(float_str.replace(' M', '').strip()) * 1_000_000
            else:
                return float(float_str.strip())
        except:
            return 0.0
            
    def _parse_rvol(self, rvol_str):
        """Convert RVol string to numeric"""
        try:
            return float(rvol_str.replace(',', ''))
        except:
            return 0.0
        
    def parse_file(self, file_path):
        """
        Parse entire screener alert file
        Returns list of valid trading signals
        """
        signals = []
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                for line_num, line in enumerate(file, 1):
                    parsed = self.parse_alert_line(line)
                    if parsed:
                        signals.append(parsed)
            print(f"📊 Successfully parsed {len(signals)} signals from file")
            return signals
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return []


# Quick test function (fixed for standalone testing)
def test_parser():
    """Test the parser with multiple sample data formats"""
    parser = ScreenerParser()
    
    test_lines = [
        "04:00  ↑  DHAI  < $.50c  ·  1  ~  :flag_us:  |  Float: 21.4 M  |  RVol: 2,100x",
        "04:08  ↑  PPCB  < $12  299%  ·  7  NHOD  ~  :flag_au:  |  Float: 11.6 M  |  RVol: 15,500x  |  Vol: 432 k",
        "04:15  ↑  ADAP  < $.10c  52%  ·  3  NHOD  ~  :flag_gb:  |  Float: 238 M  |  RVol: 45x  |  Vol: 3.8 M",
        "09:30  ↑  RUN  < $16  12%  ·  2  NHOD  ~  :flag_us:  |  Float: 222 M  |  RVol: 200x  |  Vol: 2.4 M  |  SI: 24.2%  |  Theme:  Solar"
    ]
    
    print("🧪 Testing Parser with Multiple Formats:")
    print("=" * 50)
    
    for i, line in enumerate(test_lines, 1):
        result = parser.parse_alert_line(line)
        if result:
            print(f"✅ Test {i} PASSED: {result['symbol']} | ${result['price']} | RVol: {result['rvol']}x | Gain: {result['percentage_gain']}% | NHOD: {result['nhod']}")
        else:
            print(f"❌ Test {i} FAILED: {line}")


if __name__ == "__main__":
    test_parser()
