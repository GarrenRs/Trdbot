"""
مدير تحميل الإعدادات والمتغيرات البيئية
"""
import os
import yaml
from typing import Dict, Any
from pathlib import Path
from dotenv import load_dotenv
import colorlog
import logging

# تحميل المتغيرات البيئية
load_dotenv()

class ConfigLoader:
    """فئة لتحميل وإدارة إعدادات التطبيق"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        self.logger = self._setup_logger()
        
    def _load_config(self) -> Dict[str, Any]:
        """تحميل ملف الإعدادات YAML"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"⚠️ لم يتم العثور على ملف الإعدادات: {self.config_path}")
            return {}
        except Exception as e:
            print(f"❌ خطأ في تحميل الإعدادات: {e}")
            return {}
    
    def _setup_logger(self) -> logging.Logger:
        """إعداد نظام السجلات مع ألوان"""
        logger = logging.getLogger('ForexBot')
        
        # التحقق إذا كان logger مُعد مسبقاً
        if logger.handlers:
            return logger
            
        log_config = self.config.get('logging', {})
        log_level = getattr(logging, log_config.get('level', 'INFO'))
        logger.setLevel(log_level)
        
        # إعداد console handler مع ألوان
        console_handler = colorlog.StreamHandler()
        console_handler.setLevel(log_level)
        
        # تنسيق ملون
        formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # إعداد file handler
        log_file = log_config.get('file', 'forex_bot.log')
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(log_level)
        file_formatter = logging.Formatter(log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        return logger
    
    def get(self, key: str, default: Any = None) -> Any:
        """الحصول على قيمة من الإعدادات"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        
        return value if value is not None else default
    
    def get_env(self, key: str, default: str = None) -> str:
        """الحصول على متغير بيئي"""
        return os.getenv(key, default)
    
    def get_api_keys(self) -> Dict[str, str]:
        """الحصول على جميع مفاتيح API"""
        return {
            'telegram_bot_token': self.get_env('TELEGRAM_BOT_TOKEN'),
            'gemini_api_key': self.get_env('GEMINI_API_KEY'),
            'alpha_vantage_api_key': self.get_env('ALPHA_VANTAGE_API_KEY'),
            'twelve_data_api_key': self.get_env('TWELVE_DATA_API_KEY'),
            'fastforex_api_key': self.get_env('FASTFOREX_API_KEY'),
            'fixer_api_key': self.get_env('FIXER_API_KEY'),
        }
    
    def validate_api_keys(self) -> bool:
        """التحقق من توفر المفاتيح المطلوبة"""
        api_keys = self.get_api_keys()
        required_keys = ['telegram_bot_token', 'gemini_api_key']
        
        missing_keys = []
        for key in required_keys:
            if not api_keys.get(key):
                missing_keys.append(key.upper())
        
        if missing_keys:
            self.logger.error(f"❌ مفاتيح API مفقودة: {', '.join(missing_keys)}")
            return False
        
        return True

# إنشاء instance عام
config = ConfigLoader()
logger = config.logger
