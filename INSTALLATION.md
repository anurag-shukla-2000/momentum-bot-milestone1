# Installation Guide

## Quick Setup
1. Install dependencies: `pip install -r requirements.txt`
2. Test the bot: `python3 main.py`
3. Add your screener alerts to `data/` folder

## File Structure
MomentumBot/
├── core/           # Core modules
├── data/           # Alert files  
├── main.py         # Entry point
└── requirements.txt

## Verification
Run these tests:
- `python3 core/parser.py`
- `python3 core/analyzer.py` 
- `python3 main.py`
