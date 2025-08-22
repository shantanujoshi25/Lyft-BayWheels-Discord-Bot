# BayWheelsBot

A Discord bot that monitors Bay Wheels (Lyft bike share) station availability around San Jose State University. Built to help with daily commute planning by providing real-time updates on e-bikes, regular bikes, and dock availability.

## Features

- **Real-time data** from Lyft's official GBFS API
- **Automated scheduling** - weekday updates at 7:45 AM, 12:55 PM, 1:50 PM, and 4:55 PM
- **Interactive commands** with Discord slash commands and dropdowns
- **Custom station nicknames** for easy identification around SJSU campus
- **Rich embeds** with emoji indicators and live status

## Commands

### Automatic Triggers
- `bike` - Shows main 2 stations when mentioned in any message
- `.` - Quick shortcut to show main 2 stations

### Bot Commands
- `!bikes` - Display main 2 stations
- `!check` - Interactive dropdown to select any monitored station
- `!spots` - Same as !check with different styling
- `!locations` - List all monitored locations
- `!schedule` - Show scheduled update times
- `!setchannel` - Set current channel for scheduled updates
- `!ping` - Bot latency check

## Monitored Stations (SJSU Area)

- 🏠 **Near Housing Building** - San Salvador St at 9th St
- 🌮 **Near LaVictoria** - 4th St at San Carlos St
- 🌮 **Super Taqueria** - William St at 10th St
- 🏪 **Housing 7-11** - 5th St at San Salvador St
- 📚 **Library** - San Fernando St at 4th St
- 🔧 **Engineering Building** - San Fernando St at 7th St
- 🛒 **Grocery Outlet** - Santa Clara St at 7th St

## Setup

### Prerequisites
- Python 3.7+
- Discord Bot Token
- Required packages: `discord.py`, `requests`

### Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install discord.py requests
```

3. Set up environment variable:
```bash
export DISCORD_BOT_TOKEN="your_bot_token_here"
```

4. Run the bot:
```bash
python DiscordBot.py
```

## Files

- `DiscordBot.py` - Main Discord bot with full functionality
- `main.py` - Basic API wrapper for testing main stations
- `testing.py` - Enhanced API testing with station search capabilities

## Configuration

### Scheduled Updates
- **Times**: 7:45 AM, 12:55 PM, 1:50 PM, 4:55 PM
- **Days**: Weekdays only (Monday-Friday)
- **Content**: Shows main 2 stations only

## API Information

Uses Lyft's General Bikeshare Feed Specification (GBFS) v2.3:
- Base URL: `https://gbfs.lyft.com/gbfs/2.3/bay/en`
- Endpoints: `station_status.json`, `station_information.json`
- Update frequency: Real-time data