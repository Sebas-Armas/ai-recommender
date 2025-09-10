"""
TUI Agent V5 - External Data Pipeline Module

This module provides data integration and orchestration
for the TUI Agent V5 system, integrating Events, Weather, and Forecasting data.

Components:
- coordinator.py: Data integration and consistency management
- data_pipeline.py: Main orchestrator for all data operations

Author: TUI Agent Development Team
Version: 5.0
Date: September 2025
"""

# Main pipeline components
from .coordinator import DataCoordinator
from .data_pipeline import TUIDataPipeline

__all__ = [
    'DataCoordinator', 
    'TUIDataPipeline'
]

__version__ = "5.0.0"
__author__ = "TUI Agent Development Team"