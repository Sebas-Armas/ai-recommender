"""
TUI Agent V5 - External Data Pipeline Module

This module provides automated data collection, coordination, and monitoring
for the TUI Agent V5 system, integrating Events, Weather, and Forecasting data.

Components:
- scheduler.py: Automated collection jobs (AEMET API + Wikipedia)
- coordinator.py: Data integration and consistency management
- monitor.py: Performance metrics and alerting system
- data_pipeline.py: Main orchestrator for all data operations

Author: TUI Agent Development Team
Version: 5.0
Date: September 2025
"""

# Main pipeline components
from .scheduler import DataCollectionScheduler
from .coordinator import DataCoordinator
from .monitor import PipelineMonitor
from .data_pipeline import TUIDataPipeline

__all__ = [
    'DataCollectionScheduler',
    'DataCoordinator', 
    'PipelineMonitor',
    'TUIDataPipeline'
]

__version__ = "5.0.0"
__author__ = "TUI Agent Development Team"