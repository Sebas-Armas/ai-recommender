"""
TUI Agent V5 Bot Orchestrator - CLEAN VERSION
Simplified orchestrator with only essential components
"""
import logging
from typing import Dict, Any, Optional

# Only essential import
from src.forecasting_v5.anti_saturation_engine_v3 import AntiSaturationEngineV3

logger = logging.getLogger(__name__)

class TUIAgentV5Orchestrator:
    """
    V5 Bot Orchestrator - CLEAN VERSION
    Only Anti-Saturation Engine V3.0 - everything else is pre-processed in MongoDB
    """

    def __init__(self):
        """Initialize V5 orchestrator with only essential components"""
        # Only what we actually need
        self.anti_saturation_v3 = None

        logger.info("🚀 TUI Agent V5 Orchestrator (CLEAN) initialized")

    async def initialize(self):
        """Initialize only essential components"""
        logger.info("⚡ Initializing V5 Orchestrator (CLEAN - 5s vs 90s)...")

        try:
            # Initialize only AntiSaturationV3 - everything else pre-processed
            self.anti_saturation_v3 = AntiSaturationEngineV3()

            logger.info("✅ V5 Orchestrator (CLEAN) ready - Ultra fast initialization")
            return True

        except Exception as e:
            logger.error(f"❌ V5 Orchestrator initialization failed: {e}")
            return False

    async def get_anti_saturation_recommendations(self,
                                                provincia: Optional[str] = None,
                                                mes: Optional[str] = None,
                                                clima: Optional[str] = None,
                                                experiencia: Optional[str] = None) -> Dict[str, Any]:
        """Get anti-saturation recommendations using V3.0 engine"""
        try:
            if not self.anti_saturation_v3:
                return {
                    'status': 'error',
                    'message': 'Anti-Saturation engine not initialized'
                }

            # Direct call to V3.0 engine
            result = self.anti_saturation_v3.recommend_anti_saturation(
                provincia=provincia,
                mes=mes,
                clima=clima,
                experiencia=experiencia
            )

            return result

        except Exception as e:
            logger.error(f"Error getting anti-saturation recommendations: {e}")
            return {
                'status': 'error',
                'message': f'Error procesando recomendación: {str(e)}'
            }

    async def get_system_status(self) -> Dict[str, Any]:
        """Get system status - simplified version"""
        return {
            'orchestrator': '✅ TUI Agent V5 Orchestrator (CLEAN)',
            'api_mode': False,  # No API endpoints needed
            'local_fallback': True,
            'components': {
                'absa_analyzer': True,  # Pre-processed in MongoDB
                'forecasting_engine': True,  # Pre-processed in MongoDB
                'multilingual_system': True,  # Handled by LLM_NLP_Parser
                'data_coordinator': True,  # Direct MongoDB access
                'api_endpoints': False  # Not needed
            },
            'api_health': 'N/A - Direct MongoDB access'
        }

    async def shutdown(self):
        """Shutdown orchestrator"""
        logger.info("🔒 V5 Orchestrator (CLEAN) shutdown")

async def create_v5_orchestrator() -> TUIAgentV5Orchestrator:
    """Create and initialize V5 orchestrator"""
    orchestrator = TUIAgentV5Orchestrator()
    success = await orchestrator.initialize()

    if not success:
        logger.warning("⚠️ V5 Orchestrator initialization had issues, but continuing...")

    return orchestrator