"""
TUI Agent V5 - Main Data Pipeline Orchestrator

Main orchestrator that coordinates all data pipeline operations:
- Unified entry point for all external data operations
- Orchestrates scheduler, coordinator, and monitor components
- Provides high-level API for data pipeline management
- Handles system lifecycle and error recovery

This is the primary interface for managing the entire data pipeline.
"""

import asyncio
import logging
import json
import signal
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from pathlib import Path
from contextlib import asynccontextmanager
import threading
import time
from dataclasses import dataclass, asdict

from .scheduler import DataCollectionScheduler
from .coordinator import DataCoordinator, ProvinceDataPackage
from .monitor import PipelineMonitor

@dataclass
class PipelineConfig:
    """Configuration for the data pipeline"""
    monitoring_enabled: bool = True
    monitoring_interval: int = 60  # seconds
    scheduling_enabled: bool = True
    cache_ttl: int = 3600  # 1 hour
    alert_thresholds: Optional[Dict] = None
    data_retention_days: int = 30
    max_concurrent_requests: int = 10
    enable_auto_recovery: bool = True

@dataclass
class PipelineStatus:
    """Current status of the data pipeline"""
    timestamp: str
    overall_status: str  # 'healthy', 'degraded', 'critical', 'stopped'
    scheduler_running: bool
    coordinator_active: bool
    monitor_active: bool
    active_alerts: int
    data_sources_status: Dict[str, str]
    uptime_seconds: int
    last_error: Optional[str] = None

class TUIDataPipeline:
    """
    Main orchestrator for TUI Agent V5 data pipeline
    
    This class provides a unified interface to manage all data pipeline
    operations including scheduling, coordination, and monitoring.
    
    Features:
    - Automated data collection scheduling
    - Real-time data coordination between sources
    - Comprehensive system monitoring and alerting
    - Error recovery and fault tolerance
    - REST API compatible interface
    - Graceful shutdown handling
    """
    
    def __init__(self, config: Optional[PipelineConfig] = None):
        """
        Initialize the data pipeline orchestrator
        
        Args:
            config: Pipeline configuration (uses defaults if None)
        """
        self.config = config or PipelineConfig()
        self.logger = self._setup_logging()
        self.start_time = datetime.now()
        
        # Initialize core components
        self.scheduler = None
        self.coordinator = None
        self.monitor = None
        
        # Pipeline state
        self.is_running = False
        self.shutdown_event = threading.Event()
        self.main_loop_thread = None
        
        # Error tracking
        self.last_error = None
        self.error_count = 0
        self.recovery_attempts = 0
        
        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()
        
        self.logger.info("TUIDataPipeline initialized successfully")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the pipeline"""
        logger = logging.getLogger('TUI_DataPipeline')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # Create logs directory
            log_dir = Path('logs')
            log_dir.mkdir(exist_ok=True)
            
            # File handler
            file_handler = logging.FileHandler(
                log_dir / f'data_pipeline_{datetime.now().strftime("%Y%m%d")}.log'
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
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            self.shutdown()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def start(self) -> bool:
        """
        Start the complete data pipeline
        
        Returns:
            True if pipeline started successfully, False otherwise
        """
        if self.is_running:
            self.logger.warning("Pipeline is already running")
            return True
        
        self.logger.info("Starting TUI Agent V5 Data Pipeline...")
        
        try:
            # Initialize components
            await self._initialize_components()
            
            # Start monitoring if enabled
            if self.config.monitoring_enabled and self.monitor:
                self.monitor.start_monitoring(self.config.monitoring_interval)
                self.logger.info("Pipeline monitoring started")
            
            # Start scheduling if enabled
            if self.config.scheduling_enabled and self.scheduler:
                self.scheduler.start()
                self.logger.info("Data collection scheduling started")
            
            # Set running flag
            self.is_running = True
            
            # Start main loop in separate thread
            self._start_main_loop()
            
            self.logger.info("🚀 TUI Agent V5 Data Pipeline started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start pipeline: {e}")
            self.last_error = str(e)
            await self._cleanup_on_error()
            return False
    
    async def _initialize_components(self):
        """Initialize all pipeline components"""
        try:
            # Initialize coordinator
            self.coordinator = DataCoordinator(cache_ttl=self.config.cache_ttl)
            self.logger.info("Data coordinator initialized")
            
            # Initialize scheduler
            if self.config.scheduling_enabled:
                self.scheduler = DataCollectionScheduler()
                self.logger.info("Data scheduler initialized")
            
            # Initialize monitor
            if self.config.monitoring_enabled:
                self.monitor = PipelineMonitor(
                    alert_thresholds=self.config.alert_thresholds
                )
                self.logger.info("Pipeline monitor initialized")
            
        except Exception as e:
            self.logger.error(f"Component initialization failed: {e}")
            raise
    
    def _start_main_loop(self):
        """Start the main pipeline loop in a separate thread"""
        def main_loop():
            """Main pipeline management loop"""
            self.logger.info("Main pipeline loop started")
            
            while self.is_running and not self.shutdown_event.is_set():
                try:
                    # Check component health
                    self._check_component_health()
                    
                    # Handle any recovery needs
                    if self.config.enable_auto_recovery:
                        self._handle_auto_recovery()
                    
                    # Sleep with shutdown check
                    self.shutdown_event.wait(timeout=30)  # Check every 30 seconds
                    
                except Exception as e:
                    self.logger.error(f"Main loop error: {e}")
                    self.last_error = str(e)
                    self.error_count += 1
                    
                    # Back off on repeated errors
                    backoff_time = min(300, self.error_count * 30)  # Max 5 minutes
                    self.shutdown_event.wait(timeout=backoff_time)
            
            self.logger.info("Main pipeline loop stopped")
        
        self.main_loop_thread = threading.Thread(target=main_loop, daemon=True)
        self.main_loop_thread.start()
    
    def _check_component_health(self):
        """Check health of all pipeline components"""
        try:
            # Check scheduler health
            if self.scheduler and self.config.scheduling_enabled:
                scheduler_status = self.scheduler.get_status()
                if not scheduler_status['is_running']:
                    self.logger.warning("Scheduler is not running")
            
            # Check monitor health
            if self.monitor and self.config.monitoring_enabled:
                if not self.monitor.is_monitoring:
                    self.logger.warning("Monitor is not active")
            
            # Reset error count on successful health check
            if self.error_count > 0:
                self.error_count = max(0, self.error_count - 1)
                
        except Exception as e:
            self.logger.warning(f"Health check failed: {e}")
            self.error_count += 1
    
    def _handle_auto_recovery(self):
        """Handle automatic recovery from errors"""
        try:
            if self.error_count > 3 and self.recovery_attempts < 3:
                self.logger.info("Attempting automatic recovery...")
                self.recovery_attempts += 1
                
                # Restart failed components
                if self.scheduler and not self.scheduler.is_running:
                    self.scheduler.start()
                    self.logger.info("Scheduler restarted")
                
                if self.monitor and not self.monitor.is_monitoring:
                    self.monitor.start_monitoring(self.config.monitoring_interval)
                    self.logger.info("Monitor restarted")
                
                # Reset error count after recovery attempt
                self.error_count = 0
                
        except Exception as e:
            self.logger.error(f"Auto recovery failed: {e}")
    
    def shutdown(self) -> bool:
        """
        Gracefully shutdown the data pipeline
        
        Returns:
            True if shutdown was successful, False otherwise
        """
        if not self.is_running:
            self.logger.info("Pipeline is not running")
            return True
        
        self.logger.info("Shutting down TUI Agent V5 Data Pipeline...")
        
        try:
            # Signal shutdown
            self.is_running = False
            self.shutdown_event.set()
            
            # Stop components in reverse order
            if self.monitor:
                self.monitor.stop_monitoring()
                self.logger.info("Monitor stopped")
            
            if self.scheduler:
                self.scheduler.stop()
                self.logger.info("Scheduler stopped")
            
            # Wait for main loop to finish
            if self.main_loop_thread:
                self.main_loop_thread.join(timeout=10)
            
            # Clear coordinator cache
            if self.coordinator:
                self.coordinator.clear_cache()
                self.logger.info("Coordinator cache cleared")
            
            self.logger.info("✅ TUI Agent V5 Data Pipeline shutdown completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Shutdown error: {e}")
            return False
    
    async def _cleanup_on_error(self):
        """Clean up resources after an error"""
        try:
            if self.monitor:
                self.monitor.stop_monitoring()
            if self.scheduler:
                self.scheduler.stop()
        except Exception as e:
            self.logger.error(f"Cleanup error: {e}")
    
    def get_status(self) -> PipelineStatus:
        """Get comprehensive pipeline status"""
        try:
            uptime = (datetime.now() - self.start_time).total_seconds()
            
            # Determine overall status
            if not self.is_running:
                overall_status = 'stopped'
            elif self.error_count > 5:
                overall_status = 'critical'
            elif self.error_count > 2:
                overall_status = 'degraded'
            else:
                overall_status = 'healthy'
            
            # Get active alerts count
            active_alerts = 0
            if self.monitor:
                alerts_summary = self.monitor.get_alerts_summary()
                active_alerts = alerts_summary.get('total_active', 0)
            
            # Check data sources status
            data_sources_status = {}
            if self.coordinator:
                system_status = self.coordinator.get_system_status()
                data_sources_status = system_status.get('data_sources', {})
            
            status = PipelineStatus(
                timestamp=datetime.now().isoformat(),
                overall_status=overall_status,
                scheduler_running=self.scheduler.is_running if self.scheduler else False,
                coordinator_active=bool(self.coordinator),
                monitor_active=self.monitor.is_monitoring if self.monitor else False,
                active_alerts=active_alerts,
                data_sources_status=data_sources_status,
                uptime_seconds=int(uptime),
                last_error=self.last_error
            )
            
            return status
            
        except Exception as e:
            self.logger.error(f"Status check failed: {e}")
            return PipelineStatus(
                timestamp=datetime.now().isoformat(),
                overall_status='unknown',
                scheduler_running=False,
                coordinator_active=False,
                monitor_active=False,
                active_alerts=0,
                data_sources_status={},
                uptime_seconds=0,
                last_error=str(e)
            )
    
    async def get_province_data(self, province: str, month: Optional[int] = None) -> ProvinceDataPackage:
        """
        Get comprehensive data for a province (high-level API)
        
        Args:
            province: Province name or code
            month: Optional month filter
            
        Returns:
            Complete province data package
        """
        if not self.coordinator:
            raise RuntimeError("Pipeline not initialized - call start() first")
        
        try:
            # Track request start time
            start_time = time.time()
            
            # Get data through coordinator
            data_package = await self.coordinator.get_province_complete_data(province, month)
            
            # Track request performance
            duration = time.time() - start_time
            if self.monitor:
                self.monitor.track_request('province_data', duration, True)
            
            self.logger.info(f"Province data retrieved for {province}: "
                           f"{len(data_package.events)} events, score: {data_package.tourism_score}")
            
            return data_package
            
        except Exception as e:
            # Track failed request
            duration = time.time() - start_time if 'start_time' in locals() else 0
            if self.monitor:
                self.monitor.track_request('province_data', duration, False)
            
            self.logger.error(f"Failed to get province data for {province}: {e}")
            raise
    
    async def trigger_data_collection(self, job_type: str = 'all') -> Dict[str, bool]:
        """
        Manually trigger data collection
        
        Args:
            job_type: Type of collection ('weather', 'events', 'all')
            
        Returns:
            Results of triggered jobs
        """
        if not self.scheduler:
            raise RuntimeError("Scheduler not available")
        
        results = {}
        
        try:
            if job_type in ['all', 'weather']:
                results['weather'] = self.scheduler.run_job_now('weather_daily')
            
            if job_type in ['all', 'events']:
                results['events'] = self.scheduler.run_job_now('events')
            
            self.logger.info(f"Manual data collection triggered: {job_type}")
            return results
            
        except Exception as e:
            self.logger.error(f"Manual collection failed: {e}")
            raise
    
    def get_dashboard_data(self) -> Dict:
        """Get comprehensive dashboard data"""
        try:
            dashboard_data = {
                'pipeline_status': asdict(self.get_status()),
                'timestamp': datetime.now().isoformat()
            }
            
            # Add monitoring data if available
            if self.monitor:
                dashboard_data['monitoring'] = self.monitor.get_dashboard_data()
            
            # Add scheduler data if available
            if self.scheduler:
                dashboard_data['scheduler'] = self.scheduler.get_status()
            
            # Add coordinator data if available
            if self.coordinator:
                dashboard_data['coordinator'] = self.coordinator.get_system_status()
            
            return dashboard_data
            
        except Exception as e:
            self.logger.error(f"Dashboard data generation failed: {e}")
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat(),
                'pipeline_status': {'overall_status': 'error'}
            }
    
    def export_metrics(self, hours_back: int = 24, format: str = 'json') -> str:
        """
        Export metrics for the specified time period
        
        Args:
            hours_back: Hours of data to export
            format: Export format ('json' or 'csv')
            
        Returns:
            Path to exported file
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_dir = Path('data/exports')
            export_dir.mkdir(parents=True, exist_ok=True)
            
            if format == 'json':
                export_file = export_dir / f'metrics_export_{timestamp}.json'
                
                export_data = {
                    'export_timestamp': datetime.now().isoformat(),
                    'hours_back': hours_back,
                    'pipeline_status': asdict(self.get_status()),
                    'dashboard_data': self.get_dashboard_data()
                }
                
                with open(export_file, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            else:
                raise ValueError(f"Unsupported export format: {format}")
            
            self.logger.info(f"Metrics exported to: {export_file}")
            return str(export_file)
            
        except Exception as e:
            self.logger.error(f"Metrics export failed: {e}")
            raise

# Convenience functions for common use cases
async def create_and_start_pipeline(config: Optional[PipelineConfig] = None) -> TUIDataPipeline:
    """Create and start a data pipeline with default or custom configuration"""
    pipeline = TUIDataPipeline(config)
    success = await pipeline.start()
    
    if not success:
        raise RuntimeError("Failed to start data pipeline")
    
    return pipeline

async def get_province_tourism_data(province: str, month: Optional[int] = None) -> ProvinceDataPackage:
    """Convenience function to get province tourism data"""
    pipeline = TUIDataPipeline()
    await pipeline.start()
    
    try:
        return await pipeline.get_province_data(province, month)
    finally:
        pipeline.shutdown()

@asynccontextmanager
async def pipeline_context(config: Optional[PipelineConfig] = None):
    """Context manager for pipeline lifecycle"""
    pipeline = TUIDataPipeline(config)
    
    try:
        await pipeline.start()
        yield pipeline
    finally:
        pipeline.shutdown()

if __name__ == "__main__":
    # Main execution example
    import argparse
    
    parser = argparse.ArgumentParser(description='TUI Agent V5 Data Pipeline')
    parser.add_argument('--config', help='Configuration file path')
    parser.add_argument('--province', help='Get data for specific province')
    parser.add_argument('--month', type=int, help='Filter by month (1-12)')
    parser.add_argument('--daemon', action='store_true', help='Run as daemon')
    
    args = parser.parse_args()
    
    async def main():
        # Load configuration if provided
        config = PipelineConfig()
        if args.config and Path(args.config).exists():
            with open(args.config, 'r') as f:
                config_data = json.load(f)
                config = PipelineConfig(**config_data)
        
        if args.province:
            # Single province data request
            print(f"Getting data for province: {args.province}")
            data = await get_province_tourism_data(args.province, args.month)
            print(f"Results: {len(data.events)} events, tourism score: {data.tourism_score}")
        
        elif args.daemon:
            # Run as daemon
            print("Starting TUI Agent V5 Data Pipeline as daemon...")
            pipeline = await create_and_start_pipeline(config)
            
            try:
                # Keep running until interrupted
                while pipeline.is_running:
                    await asyncio.sleep(60)
                    status = pipeline.get_status()
                    print(f"Pipeline status: {status.overall_status}, "
                          f"alerts: {status.active_alerts}, "
                          f"uptime: {status.uptime_seconds}s")
            
            except KeyboardInterrupt:
                print("\nReceived interrupt signal, shutting down...")
            
            finally:
                pipeline.shutdown()
                print("Pipeline stopped.")
        
        else:
            # Interactive mode
            print("TUI Agent V5 Data Pipeline - Interactive Mode")
            pipeline = await create_and_start_pipeline(config)
            
            try:
                print("Pipeline started successfully!")
                print("Commands: status, dashboard, export, province <name>, quit")
                
                while True:
                    command = input("\n> ").strip().lower()
                    
                    if command == 'quit':
                        break
                    elif command == 'status':
                        status = pipeline.get_status()
                        print(json.dumps(asdict(status), indent=2))
                    elif command == 'dashboard':
                        dashboard = pipeline.get_dashboard_data()
                        print(json.dumps(dashboard, indent=2))
                    elif command == 'export':
                        export_file = pipeline.export_metrics()
                        print(f"Metrics exported to: {export_file}")
                    elif command.startswith('province '):
                        province_name = command[9:].strip()
                        if province_name:
                            data = await pipeline.get_province_data(province_name)
                            print(f"Province: {data.province_name}")
                            print(f"Events: {len(data.events)}")
                            print(f"Weather records: {len(data.weather_data)}")
                            print(f"Tourism score: {data.tourism_score}")
                    else:
                        print("Unknown command. Try: status, dashboard, export, province <name>, quit")
            
            except KeyboardInterrupt:
                print("\nExiting...")
            
            finally:
                pipeline.shutdown()
    
    # Run the async main function
    asyncio.run(main())