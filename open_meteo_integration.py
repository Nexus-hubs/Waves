#!/usr/bin/env python3
"""
Open-Meteo Marine Weather API Integration
Connects to Open-Meteo API to fetch wave forecast data and stores it in a SQLite database with proper indexing.
"""

import sqlite3
import requests
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class WaveForecast:
    """Data class for wave forecast information"""
    timestamp: str
    latitude: float
    longitude: float
    wave_height: Optional[float]
    wave_direction: Optional[float]
    wave_period: Optional[float]
    wind_wave_height: Optional[float]
    wind_wave_direction: Optional[float]
    wind_wave_period: Optional[float]
    swell_wave_height: Optional[float]
    swell_wave_direction: Optional[float]
    swell_wave_period: Optional[float]


class OpenMeteoClient:
    """Client for interacting with Open-Meteo Marine Weather API"""

    BASE_URL = "https://marine-api.open-meteo.com/v1/marine"

    def __init__(self, db_path: str = "wave_forecasts.db"):
        """
        Initialize the Open-Meteo client

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'WaveForecast/1.0'
        })
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database with proper schema and indexes"""
        logger.info(f"Initializing database at {self.db_path}")

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create forecasts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS wave_forecasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                wave_height REAL,
                wave_direction REAL,
                wave_period REAL,
                wind_wave_height REAL,
                wind_wave_direction REAL,
                wind_wave_period REAL,
                swell_wave_height REAL,
                swell_wave_direction REAL,
                swell_wave_period REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(timestamp, latitude, longitude)
            )
        ''')

        # Create indexes for efficient querying
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp
            ON wave_forecasts(timestamp)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_location
            ON wave_forecasts(latitude, longitude)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp_location
            ON wave_forecasts(timestamp, latitude, longitude)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_created_at
            ON wave_forecasts(created_at)
        ''')

        # Create metadata table for tracking API calls
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS api_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                last_fetched TEXT NOT NULL,
                forecast_days INTEGER,
                status TEXT,
                UNIQUE(latitude, longitude)
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_metadata_location
            ON api_metadata(latitude, longitude)
        ''')

        conn.commit()
        conn.close()

        logger.info("Database initialized successfully with indexes")

    def fetch_wave_forecast(
        self,
        latitude: float,
        longitude: float,
        forecast_days: int = 7,
        past_days: int = 0
    ) -> Dict:
        """
        Fetch wave forecast data from Open-Meteo API

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            forecast_days: Number of forecast days (0-16)
            past_days: Number of past days (0-92)

        Returns:
            Dictionary containing forecast data
        """
        logger.info(f"Fetching wave forecast for lat={latitude}, lon={longitude}")

        params = {
            'latitude': latitude,
            'longitude': longitude,
            'forecast_days': forecast_days,
            'past_days': past_days,
            'hourly': ','.join([
                'wave_height',
                'wave_direction',
                'wave_period',
                'wind_wave_height',
                'wind_wave_direction',
                'wind_wave_period',
                'swell_wave_height',
                'swell_wave_direction',
                'swell_wave_period'
            ])
        }

        try:
            response = self.session.get(self.BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            logger.info(f"Successfully fetched forecast data")
            return data

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching data from Open-Meteo API: {e}")
            raise

    def store_forecast_data(self, data: Dict, latitude: float, longitude: float) -> int:
        """
        Store forecast data in the database

        Args:
            data: Forecast data from API
            latitude: Latitude coordinate
            longitude: Longitude coordinate

        Returns:
            Number of records inserted
        """
        logger.info("Storing forecast data in database")

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        hourly_data = data.get('hourly', {})
        timestamps = hourly_data.get('time', [])

        records_inserted = 0

        for i, timestamp in enumerate(timestamps):
            forecast = WaveForecast(
                timestamp=timestamp,
                latitude=latitude,
                longitude=longitude,
                wave_height=self._get_value(hourly_data, 'wave_height', i),
                wave_direction=self._get_value(hourly_data, 'wave_direction', i),
                wave_period=self._get_value(hourly_data, 'wave_period', i),
                wind_wave_height=self._get_value(hourly_data, 'wind_wave_height', i),
                wind_wave_direction=self._get_value(hourly_data, 'wind_wave_direction', i),
                wind_wave_period=self._get_value(hourly_data, 'wind_wave_period', i),
                swell_wave_height=self._get_value(hourly_data, 'swell_wave_height', i),
                swell_wave_direction=self._get_value(hourly_data, 'swell_wave_direction', i),
                swell_wave_period=self._get_value(hourly_data, 'swell_wave_period', i)
            )

            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO wave_forecasts
                    (timestamp, latitude, longitude, wave_height, wave_direction, wave_period,
                     wind_wave_height, wind_wave_direction, wind_wave_period,
                     swell_wave_height, swell_wave_direction, swell_wave_period)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    forecast.timestamp, forecast.latitude, forecast.longitude,
                    forecast.wave_height, forecast.wave_direction, forecast.wave_period,
                    forecast.wind_wave_height, forecast.wind_wave_direction, forecast.wind_wave_period,
                    forecast.swell_wave_height, forecast.swell_wave_direction, forecast.swell_wave_period
                ))
                records_inserted += 1
            except sqlite3.Error as e:
                logger.warning(f"Error inserting record for timestamp {timestamp}: {e}")

        # Update metadata
        cursor.execute('''
            INSERT OR REPLACE INTO api_metadata
            (latitude, longitude, last_fetched, forecast_days, status)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            latitude,
            longitude,
            datetime.utcnow().isoformat(),
            len(timestamps),
            'success'
        ))

        conn.commit()
        conn.close()

        logger.info(f"Stored {records_inserted} forecast records")
        return records_inserted

    def _get_value(self, data: Dict, key: str, index: int) -> Optional[float]:
        """Safely get value from hourly data"""
        values = data.get(key, [])
        if index < len(values):
            return values[index]
        return None

    def get_forecast(
        self,
        latitude: float,
        longitude: float,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> List[Dict]:
        """
        Retrieve forecast data from database

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            start_time: Start timestamp (ISO format)
            end_time: End timestamp (ISO format)

        Returns:
            List of forecast records
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = '''
            SELECT * FROM wave_forecasts
            WHERE latitude = ? AND longitude = ?
        '''
        params = [latitude, longitude]

        if start_time:
            query += ' AND timestamp >= ?'
            params.append(start_time)

        if end_time:
            query += ' AND timestamp <= ?'
            params.append(end_time)

        query += ' ORDER BY timestamp'

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def get_latest_forecast(self, latitude: float, longitude: float, hours: int = 24) -> List[Dict]:
        """
        Get the latest forecast for the next N hours

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            hours: Number of hours to fetch

        Returns:
            List of forecast records
        """
        now = datetime.utcnow().isoformat()
        end_time = (datetime.utcnow() + timedelta(hours=hours)).isoformat()

        return self.get_forecast(latitude, longitude, start_time=now, end_time=end_time)

    def update_forecast(
        self,
        latitude: float,
        longitude: float,
        forecast_days: int = 7
    ) -> Tuple[Dict, int]:
        """
        Fetch and store forecast data (convenience method)

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            forecast_days: Number of forecast days

        Returns:
            Tuple of (API response data, number of records inserted)
        """
        data = self.fetch_wave_forecast(latitude, longitude, forecast_days)
        records_inserted = self.store_forecast_data(data, latitude, longitude)
        return data, records_inserted

    def cleanup_old_data(self, days_to_keep: int = 30) -> int:
        """
        Remove old forecast data from database

        Args:
            days_to_keep: Number of days to keep in database

        Returns:
            Number of records deleted
        """
        cutoff_date = (datetime.utcnow() - timedelta(days=days_to_keep)).isoformat()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            DELETE FROM wave_forecasts
            WHERE created_at < ?
        ''', (cutoff_date,))

        deleted = cursor.rowcount
        conn.commit()
        conn.close()

        logger.info(f"Cleaned up {deleted} old records")
        return deleted

    def get_database_stats(self) -> Dict:
        """Get statistics about the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM wave_forecasts')
        total_records = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(DISTINCT latitude || "," || longitude) FROM wave_forecasts')
        unique_locations = cursor.fetchone()[0]

        cursor.execute('SELECT MIN(timestamp), MAX(timestamp) FROM wave_forecasts')
        time_range = cursor.fetchone()

        cursor.execute('SELECT COUNT(*) FROM api_metadata')
        metadata_count = cursor.fetchone()[0]

        conn.close()

        return {
            'total_records': total_records,
            'unique_locations': unique_locations,
            'time_range': {
                'start': time_range[0],
                'end': time_range[1]
            },
            'tracked_locations': metadata_count
        }


def main():
    """Example usage of the Open-Meteo client"""
    # Initialize client
    client = OpenMeteoClient()

    # Example coordinates (California coast)
    latitude = 36.95
    longitude = -122.0

    logger.info(f"Starting wave forecast update for coordinates: {latitude}, {longitude}")

    # Fetch and store forecast
    try:
        data, records = client.update_forecast(latitude, longitude, forecast_days=7)
        logger.info(f"Successfully stored {records} forecast records")

        # Get latest 24-hour forecast
        forecast = client.get_latest_forecast(latitude, longitude, hours=24)
        logger.info(f"Retrieved {len(forecast)} records for next 24 hours")

        # Display some forecast data
        if forecast:
            print("\n=== Wave Forecast (Next 24 Hours) ===")
            for i, record in enumerate(forecast[:5]):  # Show first 5 hours
                print(f"\nTime: {record['timestamp']}")
                print(f"  Wave Height: {record['wave_height']} m")
                print(f"  Wave Period: {record['wave_period']} s")
                print(f"  Wave Direction: {record['wave_direction']}°")

        # Show database statistics
        stats = client.get_database_stats()
        print("\n=== Database Statistics ===")
        print(f"Total Records: {stats['total_records']}")
        print(f"Unique Locations: {stats['unique_locations']}")
        print(f"Tracked Locations: {stats['tracked_locations']}")
        print(f"Time Range: {stats['time_range']['start']} to {stats['time_range']['end']}")

    except Exception as e:
        logger.error(f"Error during forecast update: {e}")
        raise


if __name__ == "__main__":
    main()
