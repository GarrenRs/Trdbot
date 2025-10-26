# Forex AI Telegram Bot

## Overview
This is an advanced AI-powered Telegram bot for Forex market analysis and trading signal generation. The bot uses multiple AI models (Gemini AI, XGBoost, and LSTM) to analyze forex data from multiple free sources and provide high-accuracy trading signals.

## Recent Changes
- **2025-10-26**: Project imported from GitHub and configured for Replit environment
- Configured workflow to run the Telegram bot
- Set up environment variable management for API keys

## Project Architecture

### Core Components
- **bot/**: Telegram bot interface with interactive buttons
  - `telegram_bot.py`: Main bot implementation
  - `message_formatter.py`: Message formatting utilities
  
- **data_pipeline/**: Data collection from 5 free sources
  - Alpha Vantage API
  - Twelve Data API  
  - Yahoo Finance (yfinance)
  - FastForex.io
  - RSS Feeds (Investing.com + Reuters)

- **features/**: Technical indicator calculations (20+ indicators)
  - RSI, MACD, EMA, Bollinger Bands, ATR, etc.

- **models/**: AI/ML models
  - `gemini_integration.py`: Gemini AI integration
  - `lstm_model.py`: LSTM neural network
  - `xgboost_model.py`: XGBoost classifier
  - `ensemble.py`: Voting system combining all three models

- **execution/**: Trade execution (simulation)
- **monitoring/**: Performance tracking
- **utils/**: Configuration and utilities

### Technology Stack
- **Language**: Python 3.12+
- **Package Manager**: uv (via pyproject.toml)
- **Database**: DuckDB (local file-based)
- **Dependencies**: See pyproject.toml

### Configuration
- `config.yaml`: Bot settings, trading parameters, model configuration
- Environment variables (secrets) for API keys

## Required API Keys

### Essential (Required)
1. **TELEGRAM_BOT_TOKEN**: Get from [@BotFather](https://t.me/BotFather) on Telegram
   - Send `/newbot` and follow instructions
   
2. **GEMINI_API_KEY**: Get from [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Free tier available

### Recommended (Optional but improves accuracy)
3. **ALPHA_VANTAGE_API_KEY**: [Alpha Vantage](https://www.alphavantage.co/support/#api-key)
4. **TWELVE_DATA_API_KEY**: [Twelve Data](https://twelvedata.com/)
5. **FASTFOREX_API_KEY**: [FastForex](https://www.fastforex.io/)

## How It Works

1. **Data Collection** (5-10 seconds)
   - Aggregates forex data from multiple sources
   - Collects news from RSS feeds
   
2. **Feature Engineering** (2-3 seconds)
   - Calculates 20+ technical indicators
   
3. **AI Analysis** (5-10 seconds)
   - **Gemini AI**: Comprehensive market analysis
   - **XGBoost**: Direction classification
   - **LSTM**: Time series analysis
   
4. **Voting System**
   - Combines predictions from all three models
   - Only sends signals when:
     - Confidence ≥ 75%
     - At least 2 models agree

5. **Signal Delivery**
   - Professional formatting
   - Includes Stop Loss and Take Profit levels
   - Risk management recommendations

## Bot Commands

- `/start` - Start bot and show interactive buttons
- `/help` - Show help information

### Interactive Buttons
- 📊 **New Signal**: Get latest trading analysis
- 📈 **Statistics**: View performance metrics  
- 💱 **Available Pairs**: Select currency pair
- ⚙️ **Settings**: View current settings
- ❓ **Help**: Show instructions

## Target Performance
- **Accuracy**: ≥70%
- **Valid Signals**: ~60-70% of total
- **Analysis Time**: 15-30 seconds
- **Supported Pairs**: EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CAD

## Important Notes
- This is an **educational project** - not for real trading without thorough testing
- Trading carries significant risk
- Free API sources have rate limits
- No accuracy guarantees in trading

## Running the Bot
The bot runs continuously via the configured workflow. It connects to Telegram's servers and responds to user commands and button interactions.
