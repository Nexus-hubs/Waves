# Waves
Wave Forecast using Open-Meteo Marine Weather API

A Python application that fetches and stores wave forecast data from the Open-Meteo Marine Weather API with SQLite database indexing for efficient querying.

## Features

- 🌊 Fetch wave forecast data (height, direction, period)
- 🌐 Interactive web interface with real-time visualizations
- 🗄️ SQLite database storage with optimized indexes
- 📊 Track both wind waves and swell waves
- 🔍 Query forecasts by location and time range
- 📈 Chart visualizations for 7-day forecasts
- 🧹 Automatic data cleanup
- 📱 Responsive design for mobile and desktop
- 🗺️ Pre-configured locations for popular surf spots

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd Waves
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Web Interface

Open `wave_claude_forecast.html` in your web browser for an interactive wave forecast dashboard:

- Real-time wave height, direction, and period data
- Interactive charts showing 7-day forecast trends
- Separate views for total waves, wind waves, and swell waves
- Pre-configured locations (California, Hawaii, Sydney, etc.)
- Mobile-responsive design

Simply open the file in any modern web browser - no server required!

### Python CLI

Run the example script:
```bash
python open_meteo_integration.py
```

### Programmatic Usage

```python
from open_meteo_integration import OpenMeteoClient

# Initialize client
client = OpenMeteoClient(db_path="wave_forecasts.db")

# Fetch and store forecast for a location
latitude = 36.95
longitude = -122.0
data, records = client.update_forecast(latitude, longitude, forecast_days=7)

# Get latest 24-hour forecast
forecast = client.get_latest_forecast(latitude, longitude, hours=24)

# Query specific time range
from datetime import datetime, timedelta
start = datetime.utcnow().isoformat()
end = (datetime.utcnow() + timedelta(days=3)).isoformat()
results = client.get_forecast(latitude, longitude, start_time=start, end_time=end)

# Clean up old data
deleted = client.cleanup_old_data(days_to_keep=30)

# Get database statistics
stats = client.get_database_stats()
print(f"Total records: {stats['total_records']}")
```

## Database Schema

### wave_forecasts Table
Stores hourly wave forecast data with the following indexes:
- `idx_timestamp` - For time-based queries
- `idx_location` - For location-based queries
- `idx_timestamp_location` - For combined queries
- `idx_created_at` - For data cleanup operations

### api_metadata Table
Tracks API call history and status per location.

## API Data

The integration fetches the following marine weather parameters:
- Wave height, direction, and period
- Wind wave height, direction, and period
- Swell wave height, direction, and period

## Data Source

Data provided by [Open-Meteo Marine Weather API](https://open-meteo.com/en/docs/marine-weather-api)

## License

MIT
