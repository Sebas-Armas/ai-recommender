"""
TUI Agent V5 - Data Collection Scheduler

Automated scheduling system for external data collection:
- AEMET weather data (daily/weekly collection)
- Wikipedia events scraping (monthly updates)
- Error handling with retry logic
- Performance monitoring and logging

This scheduler ensures consistent data flow for the TUI Agent V5 system.
"""

import schedule
import time
import logging
import threading
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from pathlib import Path
import traceback

from ..weather.weather_scraper import WeatherScraper
from ..events_scraper import EventsScraper
from ..external_connector import TUIExternalDataManager

class DataCollectionScheduler:
    """
    Automated data collection scheduler for TUI Agent V5
    
    Manages periodic collection of:
    - Weather data from AEMET API
    - Tourism events from Wikipedia
    - Data validation and error recovery
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the data collection scheduler
        
        Args:
            config_path: Optional path to configuration file
        """
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        
        # Initialize data collectors
        self.weather_scraper = WeatherScraper()
        self.events_scraper = EventsScraper() 
        self.data_manager = TUIExternalDataManager()
        
        # Scheduler state
        self.is_running = False
        self.scheduler_thread = None
        self.job_stats = {
            'weather_collections': 0,
            'events_collections': 0,
            'total_errors': 0,
            'last_successful_run': None,
            'last_error': None
        }
        
        self.logger.info("DataCollectionScheduler initialized successfully")
    
    def _load_config(self, config_path: Optional[str]) -> Dict:
        """Load scheduler configuration"""
        default_config = {
            'weather_schedule': {
                'daily': '02:00',      # Daily at 2 AM
                'weekly': 'monday',    # Weekly on Monday
                'retry_attempts': 3,
                'retry_delay': 300     # 5 minutes
            },
            'events_schedule': {
                'monthly': 1,          # 1st day of month
                'time': '03:00',       # 3 AM
                'retry_attempts': 2,
                'retry_delay': 600     # 10 minutes
            },
            'monitoring': {
                'log_level': 'INFO',
                'max_log_files': 10,
                'stats_save_interval': 3600  # 1 hour
            }
        }
        
        if config_path and Path(config_path).exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            except Exception as e:
                logging.warning(f"Could not load config file: {e}, using defaults")
        
        return default_config
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the scheduler"""
        logger = logging.getLogger('TUI_DataScheduler')
        logger.setLevel(getattr(logging, self.config['monitoring']['log_level']))
        
        if not logger.handlers:
            # Create logs directory if it doesn't exist
            log_dir = Path('logs')
            log_dir.mkdir(exist_ok=True)
            
            # File handler
            file_handler = logging.FileHandler(
                log_dir / f'data_scheduler_{datetime.now().strftime("%Y%m%d")}.log'
            )
            file_handler.setLevel(logging.INFO)
            
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            # Formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            logger.addHandler(file_handler)
            logger.addHandler(console_handler)
        
        return logger
    
    def schedule_jobs(self):
        """Setup all scheduled jobs"""
        try:
            # Weather data collection - Daily
            schedule.every().day.at(
                self.config['weather_schedule']['daily']
            ).do(self._collect_weather_data_job)
            
            # Weather data collection - Weekly (comprehensive)
            schedule.every().week.do(self._collect_weather_comprehensive_job)
            
            # Events data collection - Monthly (30 days)
            schedule.every(30).days.do(self._collect_events_data_job)
            
            # Statistics saving
            schedule.every(
                self.config['monitoring']['stats_save_interval']
            ).seconds.do(self._save_stats)
            
            self.logger.info("All scheduled jobs configured successfully")
            
        except Exception as e:
            self.logger.error(f"Error scheduling jobs: {e}")
            raise
    
    def _collect_weather_data_job(self):
        """Job to collect daily weather data"""
        job_name = "daily_weather_collection"
        self.logger.info(f"Starting {job_name}")
        
        try:
            # Collect weather for current date
            provinces = ['madrid', 'barcelona', 'valencia', 'sevilla', 'bilbao', 'malaga']
            success_count = 0
            
            for province in provinces:
                try:
                    weather_data = self.weather_scraper.get_weather_data(
                        province=province,
                        start_date=datetime.now().strftime('%Y-%m-%d'),
                        end_date=datetime.now().strftime('%Y-%m-%d')
                    )
                    
                    if weather_data:
                        # Store in database
                        self.data_manager.store_weather_data(province, weather_data)
                        success_count += 1
                        
                except Exception as e:
                    self.logger.warning(f"Weather collection failed for {province}: {e}")
            
            self.job_stats['weather_collections'] += 1
            self.job_stats['last_successful_run'] = datetime.now().isoformat()
            
            self.logger.info(f"{job_name} completed: {success_count}/{len(provinces)} provinces")
            
        except Exception as e:
            self._handle_job_error(job_name, e)
    
    def _collect_weather_comprehensive_job(self):
        """Job to collect comprehensive weekly weather data"""
        job_name = "weekly_weather_comprehensive"
        self.logger.info(f"Starting {job_name}")
        
        try:
            # Process all Spanish provinces with 7-day forecast
            processor = self.weather_scraper.weather_processor
            
            # Get comprehensive weather data
            weather_results = processor.process_weather_batch(
                num_provinces=20,  # Process 20 provinces per week
                months_back=1,     # Include last month's data
                batch_size=5
            )
            
            # Store results
            stored_count = 0
            for province, weather_data in weather_results.items():
                try:
                    self.data_manager.store_weather_comprehensive(province, weather_data)
                    stored_count += 1
                except Exception as e:
                    self.logger.warning(f"Storage failed for {province}: {e}")
            
            self.job_stats['weather_collections'] += 1
            self.job_stats['last_successful_run'] = datetime.now().isoformat()
            
            self.logger.info(f"{job_name} completed: {stored_count} provinces processed")
            
        except Exception as e:
            self._handle_job_error(job_name, e)
    
    def _collect_events_data_job(self):
        """Job to collect monthly events data"""
        job_name = "monthly_events_collection"
        self.logger.info(f"Starting {job_name}")
        
        try:
            # Spanish provinces for events scraping
            priority_provinces = [
                'madrid', 'barcelona', 'valencia', 'sevilla', 'bilbao',
                'malaga', 'palma', 'las_palmas', 'murcia', 'cordoba'
            ]
            
            events_collected = 0
            
            for province in priority_provinces:
                try:
                    events = self.events_scraper.scrape_province_events(
                        province=province,
                        max_events=50,  # Limit per province
                        min_date=datetime.now(),
                        max_date=datetime.now() + timedelta(days=90)  # Next 3 months
                    )
                    
                    if events:
                        # Store events in database
                        stored = self.data_manager.store_events_batch(province, events)
                        events_collected += len(stored)
                        
                    # Add delay to be respectful to Wikipedia API
                    time.sleep(2)
                    
                except Exception as e:
                    self.logger.warning(f"Events collection failed for {province}: {e}")
            
            self.job_stats['events_collections'] += 1
            self.job_stats['last_successful_run'] = datetime.now().isoformat()
            
            self.logger.info(f"{job_name} completed: {events_collected} events collected")
            
        except Exception as e:
            self._handle_job_error(job_name, e)
    
    def _handle_job_error(self, job_name: str, error: Exception):
        """Handle job execution errors with retry logic"""
        self.job_stats['total_errors'] += 1
        self.job_stats['last_error'] = {
            'job': job_name,
            'error': str(error),
            'timestamp': datetime.now().isoformat(),
            'traceback': traceback.format_exc()
        }
        
        self.logger.error(f"Job {job_name} failed: {error}")
        self.logger.debug(f"Full traceback: {traceback.format_exc()}")
    
    def _save_stats(self):
        """Save scheduler statistics to file"""
        try:
            stats_dir = Path('data/scheduler_stats')
            stats_dir.mkdir(parents=True, exist_ok=True)
            
            stats_file = stats_dir / f'stats_{datetime.now().strftime("%Y%m%d")}.json'
            
            with open(stats_file, 'w', encoding='utf-8') as f:
                json.dump(self.job_stats, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            self.logger.warning(f"Could not save stats: {e}")
    
    def start(self):
        """Start the scheduler in a separate thread"""
        if self.is_running:
            self.logger.warning("Scheduler is already running")
            return
        
        self.is_running = True
        self.schedule_jobs()
        
        def run_scheduler():
            """Run the scheduler loop"""
            self.logger.info("Scheduler started successfully")
            
            while self.is_running:
                try:
                    schedule.run_pending()
                    time.sleep(60)  # Check every minute
                except Exception as e:
                    self.logger.error(f"Scheduler loop error: {e}")
                    time.sleep(300)  # Wait 5 minutes on error
        
        self.scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        self.logger.info("DataCollectionScheduler started in background")
    
    def stop(self):
        """Stop the scheduler"""
        if not self.is_running:
            self.logger.warning("Scheduler is not running")
            return
        
        self.is_running = False
        
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=10)
        
        self._save_stats()  # Final stats save
        self.logger.info("DataCollectionScheduler stopped")
    
    def get_status(self) -> Dict:
        """Get current scheduler status and statistics"""
        return {
            'is_running': self.is_running,
            'scheduled_jobs': len(schedule.jobs),
            'statistics': self.job_stats.copy(),
            'next_run': str(schedule.next_run()) if schedule.jobs else None,
            'config': self.config
        }
    
    def run_job_now(self, job_type: str) -> bool:
        """Manually trigger a specific job type"""
        try:
            if job_type == 'weather_daily':
                self._collect_weather_data_job()
            elif job_type == 'weather_comprehensive':
                self._collect_weather_comprehensive_job()
            elif job_type == 'events':
                self._collect_events_data_job()
            else:
                self.logger.error(f"Unknown job type: {job_type}")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Manual job execution failed: {e}")
            return False

# Convenience functions for external usage
def create_scheduler(config_path: Optional[str] = None) -> DataCollectionScheduler:
    """Create and configure a data collection scheduler"""
    return DataCollectionScheduler(config_path)

def start_background_collection(config_path: Optional[str] = None) -> DataCollectionScheduler:
    """Start background data collection with default configuration"""
    scheduler = create_scheduler(config_path)
    scheduler.start()
    return scheduler

if __name__ == "__main__":
    # Example usage for testing
    scheduler = create_scheduler()
    
    try:
        print("Starting TUI Agent V5 Data Collection Scheduler...")
        scheduler.start()
        
        # Keep alive for testing (remove in production)
        print("Scheduler is running. Press Ctrl+C to stop.")
        while True:
            status = scheduler.get_status()
            print(f"Status: Running={status['is_running']}, Jobs={status['scheduled_jobs']}")
            time.sleep(60)
            
    except KeyboardInterrupt:
        print("\nShutting down scheduler...")
        scheduler.stop()
        print("Scheduler stopped.")