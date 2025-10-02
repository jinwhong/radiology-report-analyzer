"""
Configuration logging utilities for comprehensive startup diagnostics.
Logs all important configuration values with their sources and validation status.
"""

import logging
import os
from typing import Dict, Any, Optional
from pathlib import Path

from core.logging_utils import ContextLogger

logger = ContextLogger(logging.getLogger(__name__))


def log_comprehensive_configuration(settings):
    """
    Log comprehensive configuration information at application startup.
    
    Args:
        settings: Application settings object
    """
    logger.info("🚀 APPLICATION CONFIGURATION STARTUP REPORT")
    logger.info("=" * 60)
    
    # Application Information
    _log_application_config(settings)
    
    # Environment Configuration
    _log_environment_config(settings)
    
    # LLM Configuration
    _log_llm_config(settings)
    
    # Translation Configuration (NEW - Difficulty Threshold)
    _log_translation_config(settings)
    
    # Database Configuration
    _log_database_config(settings)
    
    # File System Configuration
    _log_filesystem_config(settings)
    
    # Security Configuration
    _log_security_config(settings)
    
    # Performance Configuration
    _log_performance_config(settings)
    
    logger.info("=" * 60)
    logger.info("✅ Configuration logging complete")


def _log_application_config(settings):
    """Log basic application configuration"""
    logger.info("📱 APPLICATION SETTINGS")
    logger.info(f"  App Name: {settings.app_name}")
    logger.info(f"  Version: {settings.app_version}")
    logger.info(f"  Environment: {settings.environment}")
    logger.info(f"  Debug Mode: {settings.debug}")
    logger.info(f"  Log Level: {settings.log_level}")
    logger.info("")


def _log_environment_config(settings):
    """Log environment and runtime configuration"""
    logger.info("🌍 ENVIRONMENT CONFIGURATION")
    
    # Check if running in container
    in_container = os.path.exists('/.dockerenv') or os.environ.get('CONTAINER') == 'true'
    logger.info(f"  Running in Container: {in_container}")
    
    # Environment variables detection
    env_vars_detected = []
    important_env_vars = [
        'ENTITY_DIFFICULTY_THRESHOLD',
        'OPENAI_API_KEY', 
        'ANTHROPIC_API_KEY',
        'DATABASE_URL',
        'TRANSLATION_MODE',
        'LLM_TOP_P'
    ]
    
    for env_var in important_env_vars:
        if os.environ.get(env_var):
            if 'API_KEY' in env_var:
                env_vars_detected.append(f"{env_var}=***")
            else:
                env_vars_detected.append(f"{env_var}={os.environ.get(env_var)}")
    
    if env_vars_detected:
        logger.info(f"  Environment Variables: {', '.join(env_vars_detected)}")
    else:
        logger.info(f"  Environment Variables: None detected")
    
    logger.info(f"  CORS Origins: {settings.backend_cors_origins}")
    logger.info("")


def _log_llm_config(settings):
    """Log LLM service configuration"""
    logger.info("🤖 LLM SERVICE CONFIGURATION")
    
    # Provider availability
    providers_available = []
    if settings.openai_api_key:
        providers_available.append("OpenAI")
    if settings.anthropic_api_key:
        providers_available.append("Anthropic")
    
    logger.info(f"  Available Providers: {', '.join(providers_available) if providers_available else 'None'}")
    logger.info(f"  Default Provider: {settings.default_llm_provider}")
    
    # Model configuration
    logger.info(f"  OpenAI Model: {settings.openai_model}")
    logger.info(f"  Anthropic Model: {settings.anthropic_model}")
    
    # LLM parameters
    logger.info(f"  Temperature: {settings.llm_temperature}")
    logger.info(f"  Top P: {settings.llm_top_p}")
    logger.info(f"  Max Tokens: {settings.llm_max_tokens}")
    logger.info(f"  Timeout: {settings.llm_timeout}s")
    
    # Configuration validation
    if not providers_available:
        logger.warning("  ⚠️  WARNING: No LLM providers configured! Translation will fail.")
    else:
        logger.info(f"  ✅ LLM providers properly configured")
    
    logger.info("")


def _log_translation_config(settings):
    """Log translation service configuration including difficulty threshold"""
    logger.info("🔄 TRANSLATION SERVICE CONFIGURATION")
    
    # Translation modes
    logger.info(f"  Translation Mode: {settings.translation_mode}")
    logger.info(f"  Use Batch Translation (deprecated): {settings.use_batch_translation}")
    
    # NEW: Difficulty threshold configuration
    difficulty_threshold = getattr(settings, 'entity_difficulty_threshold', 6)
    threshold_source = _get_config_source('entity_difficulty_threshold', difficulty_threshold)
    
    logger.info(f"  🎯 Entity Difficulty Threshold: {difficulty_threshold}")
    logger.info(f"  📍 Threshold Source: {threshold_source}")
    
    # Threshold impact analysis
    threshold_impact = _analyze_threshold_impact(difficulty_threshold)
    logger.info(f"  📊 Expected Translation Rate: {threshold_impact}")
    
    # Configuration recommendations
    if difficulty_threshold < 4:
        logger.warning(f"  ⚠️  LOW THRESHOLD: May translate too many simple terms")
    elif difficulty_threshold > 8:
        logger.warning(f"  ⚠️  HIGH THRESHOLD: May skip moderately complex terms")
    else:
        logger.info(f"  ✅ Threshold within recommended range (4-8)")
    
    logger.info("")


def _log_database_config(settings):
    """Log database configuration"""
    logger.info("🗄️  DATABASE CONFIGURATION")
    
    if settings.database_url:
        logger.info(f"  Database Type: {settings.database_type}")
        logger.info(f"  Database URL: {'***' if 'password' in (settings.database_url or '') else settings.database_url}")
        logger.info(f"  Pool Size: {settings.database_pool_size}")
        logger.info(f"  Max Overflow: {settings.database_max_overflow}")
        logger.info(f"  Query Logging: {settings.database_echo}")
        logger.info(f"  ✅ Database enabled")
    else:
        logger.info(f"  Database: Disabled (using JSON file storage)")
        logger.warning(f"  ⚠️  Entity translations will not persist between restarts")
    
    logger.info("")


def _log_filesystem_config(settings):
    """Log file system configuration"""
    logger.info("📁 FILE SYSTEM CONFIGURATION")
    
    logger.info(f"  Base Directory: {settings.base_dir}")
    logger.info(f"  Upload Directory: {settings.upload_dir}")
    logger.info(f"  Processed Directory: {settings.processed_dir}")
    
    # Directory existence and permissions
    directories = [
        ("Upload", settings.upload_dir),
        ("Processed", settings.processed_dir)
    ]
    
    for name, directory in directories:
        if directory.exists():
            logger.info(f"  {name} Dir Status: ✅ Exists")
        else:
            logger.warning(f"  {name} Dir Status: ⚠️  Will be created")
    
    # File limits
    logger.info(f"  Max Upload Size: {settings.max_upload_size / (1024*1024):.1f} MB")
    logger.info(f"  Allowed Extensions: {', '.join(settings.allowed_extensions)}")
    logger.info("")


def _log_security_config(settings):
    """Log security configuration"""
    logger.info("🔒 SECURITY CONFIGURATION")
    
    logger.info(f"  Secret Key: {'***' if settings.secret_key != 'your-secret-key-here' else 'DEFAULT (INSECURE)'}")
    logger.info(f"  Token Expire Minutes: {settings.access_token_expire_minutes}")
    
    # Security warnings
    if settings.secret_key == 'your-secret-key-here':
        logger.warning(f"  ⚠️  WARNING: Using default secret key! Change in production!")
    
    if settings.environment == "production" and settings.debug:
        logger.warning(f"  ⚠️  WARNING: Debug mode enabled in production!")
    
    logger.info("")


def _log_performance_config(settings):
    """Log performance-related configuration"""
    logger.info("⚡ PERFORMANCE CONFIGURATION")
    
    # Translation caching (from enhanced service defaults)
    logger.info(f"  Translation Cache: Enabled (1000 entries, 1h TTL)")
    logger.info(f"  Examples Cache: Enabled (200 entries, 30m TTL)")
    
    # Database connection pooling
    if settings.database_url:
        logger.info(f"  DB Pool Size: {settings.database_pool_size}")
        logger.info(f"  DB Max Overflow: {settings.database_max_overflow}")
    
    logger.info("")


def _get_config_source(setting_name: str, value: Any) -> str:
    """Determine the source of a configuration value"""
    env_var_name = setting_name.upper()
    
    if os.environ.get(env_var_name):
        return f"Environment Variable ({env_var_name})"
    else:
        return "Application Config (config.py)"


def _analyze_threshold_impact(threshold: int) -> str:
    """Analyze the expected impact of difficulty threshold"""
    impact_map = {
        1: "Very High (~90% of entities)",
        2: "High (~80% of entities)", 
        3: "High (~75% of entities)",
        4: "Moderate-High (~70% of entities)",
        5: "Moderate (~60% of entities)",
        6: "Moderate (~50% of entities)",  # Default
        7: "Moderate-Low (~40% of entities)",
        8: "Low (~30% of entities)",
        9: "Very Low (~20% of entities)",
        10: "Minimal (~10% of entities)"
    }
    
    return impact_map.get(threshold, f"Custom ({threshold})")


def log_service_initialization(service_name: str, config: Dict[str, Any]):
    """Log service initialization with its configuration"""
    logger.info(f"🔧 {service_name.upper()} SERVICE INITIALIZED")
    
    for key, value in config.items():
        if 'key' in key.lower() or 'secret' in key.lower():
            value = '***' if value else None
        logger.info(f"  {key}: {value}")
    
    logger.info("")


def log_translation_service_startup(difficulty_threshold: int, translation_mode: str):
    """Log translation service startup with difficulty threshold"""
    logger.info("🔄 TRANSLATION SERVICE STARTUP")
    logger.info(f"  Service: DatabaseEnhancedTranslationService")
    logger.info(f"  Translation Mode: {translation_mode}")
    logger.info(f"  Difficulty Threshold: {difficulty_threshold}")
    logger.info(f"  Cache: Translation (1000 entries), Examples (200 entries)")
    logger.info(f"  ✅ Ready to process translation requests")
    logger.info("")
