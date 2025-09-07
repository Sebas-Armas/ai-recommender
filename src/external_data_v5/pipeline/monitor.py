"""
TUI Agent V5 - Pipeline Monitoring & Metrics System

Comprehensive monitoring system for the data pipeline:
- Performance metrics collection and analysis
- Data quality validation and reporting
- Real-time alerting for system issues
- Dashboard data generation for visualization

Provides insights into system health and data pipeline performance.
"""

import time
import json
import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from pathlib import Path
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
import statistics
import psutil
import traceback

@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: str
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    network_io: Dict[str, int]
    active_threads: int
    system_load: float

@dataclass
class DataQualityMetrics:
    """Data quality assessment metrics"""
    timestamp: str
    events_quality_score: float
    weather_quality_score: float
    forecasting_quality_score: float
    overall_quality_score: float
    data_freshness_scores: Dict[str, float]
    completeness_scores: Dict[str, float]
    consistency_issues: List[str]

@dataclass
class PerformanceMetrics:
    """Pipeline performance metrics"""
    timestamp: str
    collection_times: Dict[str, float]
    processing_speeds: Dict[str, float]  # records/second
    error_rates: Dict[str, float]
    success_rates: Dict[str, float]
    average_response_time: float
    throughput: float  # requests/minute

@dataclass
class Alert:
    """System alert"""
    timestamp: str
    severity: str  # 'low', 'medium', 'high', 'critical'
    component: str
    message: str
    details: Dict[str, Any]
    resolved: bool = False
    resolution_time: Optional[str] = None

class PipelineMonitor:
    """
    Comprehensive monitoring system for TUI Agent V5 data pipeline
    
    Features:
    - Real-time system metrics collection
    - Data quality assessment and scoring
    - Performance monitoring and optimization suggestions
    - Alert system with configurable thresholds
    - Dashboard data export for visualization
    """
    
    def __init__(self, 
                 metrics_retention_hours: int = 24,
                 alert_thresholds: Optional[Dict] = None):
        """
        Initialize the pipeline monitor
        
        Args:
            metrics_retention_hours: How long to retain metrics in memory
            alert_thresholds: Custom alert threshold configuration
        """
        self.metrics_retention_hours = metrics_retention_hours
        self.logger = self._setup_logging()
        
        # Metrics storage (in-memory circular buffers)
        self.system_metrics = deque(maxlen=1440)  # 24 hours at 1-minute intervals
        self.data_quality_metrics = deque(maxlen=144)  # 24 hours at 10-minute intervals
        self.performance_metrics = deque(maxlen=288)   # 24 hours at 5-minute intervals
        
        # Alerts system
        self.active_alerts = []
        self.alert_history = deque(maxlen=1000)
        self.alert_thresholds = alert_thresholds or self._default_alert_thresholds()
        
        # Monitoring state
        self.is_monitoring = False
        self.monitoring_thread = None
        self.last_collection_times = {}
        
        # Performance tracking
        self.request_times = deque(maxlen=1000)
        self.error_counts = defaultdict(int)
        self.success_counts = defaultdict(int)
        
        self.logger.info("PipelineMonitor initialized successfully")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for the monitor"""
        logger = logging.getLogger('TUI_PipelineMonitor')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # File handler for monitor logs
            log_dir = Path('logs')
            log_dir.mkdir(exist_ok=True)
            
            file_handler = logging.FileHandler(
                log_dir / f'pipeline_monitor_{datetime.now().strftime("%Y%m%d")}.log'
            )
            file_handler.setLevel(logging.INFO)
            
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        return logger
    
    def _default_alert_thresholds(self) -> Dict:
        """Default alert thresholds configuration"""
        return {
            'cpu_usage_high': 80.0,          # CPU > 80%
            'memory_usage_high': 85.0,        # Memory > 85%
            'disk_usage_high': 90.0,          # Disk > 90%
            'error_rate_high': 0.05,          # Error rate > 5%
            'response_time_slow': 5.0,        # Response time > 5 seconds
            'data_quality_low': 70.0,         # Data quality < 70%
            'collection_failure_threshold': 3, # 3 consecutive failures
            'system_load_high': 2.0           # System load > 2.0
        }
    
    def start_monitoring(self, collection_interval: int = 60):
        """
        Start continuous monitoring
        
        Args:
            collection_interval: Metrics collection interval in seconds
        """
        if self.is_monitoring:
            self.logger.warning("Monitoring is already running")
            return
        
        self.is_monitoring = True
        
        def monitoring_loop():
            """Main monitoring loop"""
            self.logger.info("Pipeline monitoring started")
            
            while self.is_monitoring:
                try:
                    # Collect system metrics
                    self._collect_system_metrics()
                    
                    # Collect data quality metrics (every 10 minutes)
                    if int(time.time()) % 600 == 0:
                        self._collect_data_quality_metrics()
                    
                    # Collect performance metrics (every 5 minutes)
                    if int(time.time()) % 300 == 0:
                        self._collect_performance_metrics()
                    
                    # Check for alerts
                    self._check_alert_conditions()
                    
                    # Save metrics to disk periodically
                    if int(time.time()) % 3600 == 0:  # Every hour
                        self._save_metrics_to_disk()
                    
                    time.sleep(collection_interval)
                    
                except Exception as e:
                    self.logger.error(f"Monitoring loop error: {e}")
                    time.sleep(collection_interval * 2)  # Back off on error
        
        self.monitoring_thread = threading.Thread(target=monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        self.logger.info(f"Monitoring started with {collection_interval}s interval")
    
    def stop_monitoring(self):
        """Stop continuous monitoring"""
        if not self.is_monitoring:
            self.logger.warning("Monitoring is not running")
            return
        
        self.is_monitoring = False
        
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=10)
        
        # Final metrics save
        self._save_metrics_to_disk()
        
        self.logger.info("Pipeline monitoring stopped")
    
    def _collect_system_metrics(self):
        """Collect current system performance metrics"""
        try:
            # System resource usage
            cpu_usage = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            network = psutil.net_io_counters()
            
            # System load and threads
            system_load = psutil.getloadavg()[0] if hasattr(psutil, 'getloadavg') else 0.0
            active_threads = threading.active_count()
            
            metrics = SystemMetrics(
                timestamp=datetime.now().isoformat(),
                cpu_usage=cpu_usage,
                memory_usage=memory.percent,
                disk_usage=disk.percent,
                network_io={
                    'bytes_sent': network.bytes_sent,
                    'bytes_recv': network.bytes_recv
                },
                active_threads=active_threads,
                system_load=system_load
            )
            
            self.system_metrics.append(metrics)
            
        except Exception as e:
            self.logger.warning(f"System metrics collection failed: {e}")
    
    def _collect_data_quality_metrics(self):
        """Collect data quality assessment metrics"""
        try:
            from .coordinator import DataCoordinator
            
            coordinator = DataCoordinator()
            
            # Test data quality for key provinces
            test_provinces = ['madrid', 'barcelona', 'valencia']
            quality_scores = {}
            freshness_scores = {}
            completeness_scores = {}
            consistency_issues = []
            
            for province in test_provinces:
                try:
                    # Get comprehensive data
                    import asyncio
                    data_package = asyncio.run(
                        coordinator.get_province_complete_data(province)
                    )
                    
                    # Calculate quality scores
                    events_quality = self._calculate_events_quality(data_package.events)
                    weather_quality = self._calculate_weather_quality(data_package.weather_data)
                    forecasting_quality = self._calculate_forecasting_quality(data_package.forecasting_data)
                    
                    quality_scores[province] = {
                        'events': events_quality,
                        'weather': weather_quality,
                        'forecasting': forecasting_quality
                    }
                    
                    # Calculate freshness and completeness
                    freshness_scores[province] = self._calculate_data_freshness(data_package)
                    completeness_scores[province] = self._calculate_data_completeness(data_package)
                    
                except Exception as e:
                    consistency_issues.append(f"Data quality check failed for {province}: {str(e)}")
            
            # Calculate overall scores
            events_avg = statistics.mean([q['events'] for q in quality_scores.values()]) if quality_scores else 0
            weather_avg = statistics.mean([q['weather'] for q in quality_scores.values()]) if quality_scores else 0
            forecasting_avg = statistics.mean([q['forecasting'] for q in quality_scores.values()]) if quality_scores else 0
            overall_avg = (events_avg + weather_avg + forecasting_avg) / 3
            
            metrics = DataQualityMetrics(
                timestamp=datetime.now().isoformat(),
                events_quality_score=events_avg,
                weather_quality_score=weather_avg,
                forecasting_quality_score=forecasting_avg,
                overall_quality_score=overall_avg,
                data_freshness_scores=dict(freshness_scores),
                completeness_scores=dict(completeness_scores),
                consistency_issues=consistency_issues
            )
            
            self.data_quality_metrics.append(metrics)
            
        except Exception as e:
            self.logger.warning(f"Data quality metrics collection failed: {e}")
    
    def _collect_performance_metrics(self):
        """Collect pipeline performance metrics"""
        try:
            # Calculate performance metrics from tracked data
            collection_times = dict(self.last_collection_times)
            
            # Calculate processing speeds (placeholder - would be calculated from actual operations)
            processing_speeds = {
                'events_scraping': 50.0,    # events per minute
                'weather_processing': 100.0, # records per minute  
                'forecasting_calculation': 20.0  # provinces per minute
            }
            
            # Calculate error and success rates
            error_rates = {}
            success_rates = {}
            
            for component in ['events', 'weather', 'forecasting']:
                total_requests = self.error_counts[component] + self.success_counts[component]
                if total_requests > 0:
                    error_rates[component] = self.error_counts[component] / total_requests
                    success_rates[component] = self.success_counts[component] / total_requests
                else:
                    error_rates[component] = 0.0
                    success_rates[component] = 1.0
            
            # Calculate average response time
            avg_response_time = statistics.mean(self.request_times) if self.request_times else 0.0
            
            # Calculate throughput (requests per minute)
            recent_requests = len([t for t in self.request_times if time.time() - t < 60])
            throughput = recent_requests
            
            metrics = PerformanceMetrics(
                timestamp=datetime.now().isoformat(),
                collection_times=collection_times,
                processing_speeds=processing_speeds,
                error_rates=error_rates,
                success_rates=success_rates,
                average_response_time=avg_response_time,
                throughput=throughput
            )
            
            self.performance_metrics.append(metrics)
            
        except Exception as e:
            self.logger.warning(f"Performance metrics collection failed: {e}")
    
    def _calculate_events_quality(self, events: List[Dict]) -> float:
        """Calculate events data quality score"""
        if not events:
            return 0.0
        
        score = 100.0
        required_fields = ['name', 'date', 'province']
        
        for event in events:
            for field in required_fields:
                if field not in event or not event[field]:
                    score -= 5.0  # Deduct 5 points per missing required field
        
        return max(0.0, min(100.0, score))
    
    def _calculate_weather_quality(self, weather_data: List[Dict]) -> float:
        """Calculate weather data quality score"""
        if not weather_data:
            return 0.0
        
        score = 100.0
        required_fields = ['temperature', 'date', 'province']
        
        for record in weather_data:
            for field in required_fields:
                if field not in record or record[field] is None:
                    score -= 3.0  # Deduct 3 points per missing field
        
        return max(0.0, min(100.0, score))
    
    def _calculate_forecasting_quality(self, forecasting_data: Dict) -> float:
        """Calculate forecasting data quality score"""
        if not forecasting_data:
            return 0.0
        
        score = 100.0
        required_fields = ['demand_trend', 'province']
        
        for field in required_fields:
            if field not in forecasting_data:
                score -= 20.0  # Deduct 20 points per missing field
        
        return max(0.0, min(100.0, score))
    
    def _calculate_data_freshness(self, data_package) -> float:
        """Calculate data freshness score (0-100)"""
        # Placeholder implementation - would calculate based on actual timestamps
        return 85.0
    
    def _calculate_data_completeness(self, data_package) -> float:
        """Calculate data completeness score (0-100)"""
        # Placeholder implementation - would calculate based on expected vs actual data
        return 90.0
    
    def _check_alert_conditions(self):
        """Check all alert conditions and create alerts if necessary"""
        try:
            # Get latest metrics
            if not self.system_metrics:
                return
            
            latest_system = self.system_metrics[-1]
            latest_quality = self.data_quality_metrics[-1] if self.data_quality_metrics else None
            latest_performance = self.performance_metrics[-1] if self.performance_metrics else None
            
            # Check system alerts
            self._check_system_alerts(latest_system)
            
            # Check quality alerts
            if latest_quality:
                self._check_quality_alerts(latest_quality)
            
            # Check performance alerts
            if latest_performance:
                self._check_performance_alerts(latest_performance)
            
        except Exception as e:
            self.logger.error(f"Alert checking failed: {e}")
    
    def _check_system_alerts(self, metrics: SystemMetrics):
        """Check system-level alert conditions"""
        thresholds = self.alert_thresholds
        
        if metrics.cpu_usage > thresholds['cpu_usage_high']:
            self._create_alert('high', 'system', 
                             f"High CPU usage: {metrics.cpu_usage:.1f}%",
                             {'cpu_usage': metrics.cpu_usage})
        
        if metrics.memory_usage > thresholds['memory_usage_high']:
            self._create_alert('high', 'system',
                             f"High memory usage: {metrics.memory_usage:.1f}%",
                             {'memory_usage': metrics.memory_usage})
        
        if metrics.system_load > thresholds['system_load_high']:
            self._create_alert('medium', 'system',
                             f"High system load: {metrics.system_load:.2f}",
                             {'system_load': metrics.system_load})
    
    def _check_quality_alerts(self, metrics: DataQualityMetrics):
        """Check data quality alert conditions"""
        threshold = self.alert_thresholds['data_quality_low']
        
        if metrics.overall_quality_score < threshold:
            self._create_alert('medium', 'data_quality',
                             f"Low overall data quality: {metrics.overall_quality_score:.1f}%",
                             {'quality_score': metrics.overall_quality_score})
        
        if metrics.consistency_issues:
            self._create_alert('low', 'data_consistency',
                             f"Data consistency issues detected: {len(metrics.consistency_issues)} issues",
                             {'issues': metrics.consistency_issues})
    
    def _check_performance_alerts(self, metrics: PerformanceMetrics):
        """Check performance alert conditions"""
        thresholds = self.alert_thresholds
        
        if metrics.average_response_time > thresholds['response_time_slow']:
            self._create_alert('medium', 'performance',
                             f"Slow response times: {metrics.average_response_time:.2f}s",
                             {'response_time': metrics.average_response_time})
        
        # Check error rates
        for component, error_rate in metrics.error_rates.items():
            if error_rate > thresholds['error_rate_high']:
                self._create_alert('high', f'{component}_errors',
                                 f"High error rate in {component}: {error_rate:.2%}",
                                 {'component': component, 'error_rate': error_rate})
    
    def _create_alert(self, severity: str, component: str, message: str, details: Dict):
        """Create a new alert"""
        # Check if similar alert already exists
        similar_alert = any(
            alert.component == component and not alert.resolved
            for alert in self.active_alerts
        )
        
        if similar_alert:
            return  # Don't create duplicate alerts
        
        alert = Alert(
            timestamp=datetime.now().isoformat(),
            severity=severity,
            component=component,
            message=message,
            details=details
        )
        
        self.active_alerts.append(alert)
        self.alert_history.append(alert)
        
        self.logger.warning(f"ALERT [{severity.upper()}] {component}: {message}")
    
    def resolve_alert(self, alert_index: int) -> bool:
        """
        Resolve an active alert
        
        Args:
            alert_index: Index of alert in active_alerts list
            
        Returns:
            True if alert was resolved, False otherwise
        """
        try:
            if 0 <= alert_index < len(self.active_alerts):
                alert = self.active_alerts[alert_index]
                alert.resolved = True
                alert.resolution_time = datetime.now().isoformat()
                
                # Remove from active alerts
                self.active_alerts.pop(alert_index)
                
                self.logger.info(f"Alert resolved: {alert.component} - {alert.message}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error resolving alert: {e}")
            return False
    
    def get_dashboard_data(self) -> Dict:
        """
        Get comprehensive dashboard data for visualization
        
        Returns:
            Dictionary with all dashboard metrics and status
        """
        try:
            # Latest metrics
            latest_system = self.system_metrics[-1] if self.system_metrics else None
            latest_quality = self.data_quality_metrics[-1] if self.data_quality_metrics else None
            latest_performance = self.performance_metrics[-1] if self.performance_metrics else None
            
            # Historical data (last 6 hours)
            now = datetime.now()
            six_hours_ago = now - timedelta(hours=6)
            
            recent_system = [
                m for m in self.system_metrics 
                if datetime.fromisoformat(m.timestamp) > six_hours_ago
            ]
            
            dashboard_data = {
                'timestamp': now.isoformat(),
                'system_status': {
                    'overall_health': self._calculate_overall_health(),
                    'active_alerts_count': len(self.active_alerts),
                    'critical_alerts': len([a for a in self.active_alerts if a.severity == 'critical']),
                    'monitoring_active': self.is_monitoring
                },
                'current_metrics': {
                    'system': asdict(latest_system) if latest_system else None,
                    'data_quality': asdict(latest_quality) if latest_quality else None,
                    'performance': asdict(latest_performance) if latest_performance else None
                },
                'historical_trends': {
                    'system_metrics': [asdict(m) for m in recent_system],
                    'cpu_trend': [m.cpu_usage for m in recent_system],
                    'memory_trend': [m.memory_usage for m in recent_system]
                },
                'alerts': {
                    'active': [asdict(alert) for alert in self.active_alerts],
                    'recent_resolved': [
                        asdict(alert) for alert in list(self.alert_history)[-10:]
                        if alert.resolved
                    ]
                },
                'data_sources_status': {
                    'events': self._get_data_source_status('events'),
                    'weather': self._get_data_source_status('weather'),
                    'forecasting': self._get_data_source_status('forecasting')
                }
            }
            
            return dashboard_data
            
        except Exception as e:
            self.logger.error(f"Dashboard data generation failed: {e}")
            return {'error': str(e), 'timestamp': datetime.now().isoformat()}
    
    def _calculate_overall_health(self) -> str:
        """Calculate overall system health status"""
        try:
            critical_alerts = len([a for a in self.active_alerts if a.severity == 'critical'])
            high_alerts = len([a for a in self.active_alerts if a.severity == 'high'])
            
            if critical_alerts > 0:
                return 'critical'
            elif high_alerts > 2:
                return 'degraded'
            elif len(self.active_alerts) > 5:
                return 'warning'
            else:
                return 'healthy'
                
        except:
            return 'unknown'
    
    def _get_data_source_status(self, source: str) -> Dict:
        """Get status information for a data source"""
        return {
            'status': 'operational',  # Would check actual source health
            'last_update': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'success_rate': self.success_counts.get(source, 0) / max(1, self.success_counts.get(source, 0) + self.error_counts.get(source, 0)),
            'error_count': self.error_counts.get(source, 0)
        }
    
    def _save_metrics_to_disk(self):
        """Save metrics to disk for persistence"""
        try:
            metrics_dir = Path('data/monitoring')
            metrics_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M")
            
            # Save system metrics
            with open(metrics_dir / f'system_metrics_{timestamp}.json', 'w') as f:
                json.dump([asdict(m) for m in list(self.system_metrics)], f, indent=2)
            
            # Save data quality metrics  
            with open(metrics_dir / f'quality_metrics_{timestamp}.json', 'w') as f:
                json.dump([asdict(m) for m in list(self.data_quality_metrics)], f, indent=2)
            
            # Save performance metrics
            with open(metrics_dir / f'performance_metrics_{timestamp}.json', 'w') as f:
                json.dump([asdict(m) for m in list(self.performance_metrics)], f, indent=2)
            
            self.logger.debug(f"Metrics saved to disk: {timestamp}")
            
        except Exception as e:
            self.logger.warning(f"Failed to save metrics to disk: {e}")
    
    def track_request(self, component: str, duration: float, success: bool):
        """
        Track a request for performance monitoring
        
        Args:
            component: Component name ('events', 'weather', 'forecasting')
            duration: Request duration in seconds
            success: Whether the request was successful
        """
        try:
            self.request_times.append(duration)
            self.last_collection_times[component] = duration
            
            if success:
                self.success_counts[component] += 1
            else:
                self.error_counts[component] += 1
                
        except Exception as e:
            self.logger.warning(f"Request tracking failed: {e}")
    
    def get_alerts_summary(self) -> Dict:
        """Get summary of current alerts"""
        return {
            'total_active': len(self.active_alerts),
            'by_severity': {
                'critical': len([a for a in self.active_alerts if a.severity == 'critical']),
                'high': len([a for a in self.active_alerts if a.severity == 'high']),
                'medium': len([a for a in self.active_alerts if a.severity == 'medium']),
                'low': len([a for a in self.active_alerts if a.severity == 'low'])
            },
            'by_component': {
                component: len([a for a in self.active_alerts if a.component == component])
                for component in set(alert.component for alert in self.active_alerts)
            },
            'recent_alerts': [asdict(alert) for alert in self.active_alerts[-5:]]
        }

# Convenience functions
def create_monitor(**kwargs) -> PipelineMonitor:
    """Create a pipeline monitor instance"""
    return PipelineMonitor(**kwargs)

def start_monitoring(collection_interval: int = 60) -> PipelineMonitor:
    """Start pipeline monitoring with default settings"""
    monitor = create_monitor()
    monitor.start_monitoring(collection_interval)
    return monitor

if __name__ == "__main__":
    # Testing example
    monitor = create_monitor()
    
    try:
        print("Starting TUI Agent V5 Pipeline Monitor...")
        monitor.start_monitoring(30)  # 30-second collection interval for testing
        
        # Test request tracking
        import random
        for i in range(10):
            component = random.choice(['events', 'weather', 'forecasting'])
            duration = random.uniform(0.5, 3.0)
            success = random.random() > 0.1  # 90% success rate
            
            monitor.track_request(component, duration, success)
            time.sleep(1)
        
        # Show dashboard data
        print("\nDashboard Data:")
        dashboard = monitor.get_dashboard_data()
        print(json.dumps(dashboard, indent=2))
        
        print("\nMonitoring active. Press Ctrl+C to stop.")
        while True:
            time.sleep(60)
            alerts_summary = monitor.get_alerts_summary()
            print(f"Active alerts: {alerts_summary['total_active']}")
            
    except KeyboardInterrupt:
        print("\nStopping monitor...")
        monitor.stop_monitoring()
        print("Monitor stopped.")