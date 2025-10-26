"""
إدارة المستخدمين المشتركين في البوت
"""
import json
import os
from typing import Set, List
from datetime import datetime
import sys
sys.path.append('..')
from utils.config_loader import logger

class UserManager:
    """إدارة المستخدمين المشتركين"""
    
    def __init__(self, file_path: str = "users.json"):
        self.file_path = file_path
        self.users: Set[int] = set()
        self.load_users()
    
    def load_users(self):
        """تحميل المستخدمين من الملف"""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.users = set(data.get('users', []))
                logger.info(f"✅ تم تحميل {len(self.users)} مستخدم")
            except Exception as e:
                logger.error(f"❌ خطأ في تحميل المستخدمين: {e}")
                self.users = set()
        else:
            logger.info("ℹ️ ملف المستخدمين غير موجود - سيتم إنشاؤه")
            self.save_users()
    
    def save_users(self):
        """حفظ المستخدمين إلى الملف"""
        try:
            data = {
                'users': list(self.users),
                'last_updated': datetime.now().isoformat()
            }
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"💾 تم حفظ {len(self.users)} مستخدم")
        except Exception as e:
            logger.error(f"❌ خطأ في حفظ المستخدمين: {e}")
    
    def add_user(self, user_id: int) -> bool:
        """إضافة مستخدم جديد"""
        if user_id not in self.users:
            self.users.add(user_id)
            self.save_users()
            logger.info(f"➕ تمت إضافة مستخدم جديد: {user_id}")
            return True
        return False
    
    def remove_user(self, user_id: int) -> bool:
        """إزالة مستخدم"""
        if user_id in self.users:
            self.users.remove(user_id)
            self.save_users()
            logger.info(f"➖ تمت إزالة مستخدم: {user_id}")
            return True
        return False
    
    def is_subscribed(self, user_id: int) -> bool:
        """التحقق من اشتراك المستخدم"""
        return user_id in self.users
    
    def get_all_users(self) -> List[int]:
        """الحصول على جميع المستخدمين"""
        return list(self.users)
    
    def get_users_count(self) -> int:
        """عدد المستخدمين المشتركين"""
        return len(self.users)
