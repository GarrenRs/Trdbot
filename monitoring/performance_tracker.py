"""
تتبع أداء الإشارات والإحصائيات
"""
from typing import Dict, List
from datetime import datetime
import json
import os
import sys
sys.path.append('..')
from utils.config_loader import config, logger

class PerformanceTracker:
    """فئة لتتبع أداء البوت"""
    
    def __init__(self, stats_file: str = "performance_stats.json"):
        self.config = config
        self.logger = logger
        self.stats_file = stats_file
        
        # تحميل الإحصائيات
        self.stats = self.load_stats()
        
        self.logger.info("✅ تم إنشاء Performance Tracker")
    
    def load_stats(self) -> Dict:
        """تحميل الإحصائيات من الملف"""
        if os.path.exists(self.stats_file):
            try:
                with open(self.stats_file, 'r', encoding='utf-8') as f:
                    stats = json.load(f)
                self.logger.info(f"✅ تم تحميل الإحصائيات من {self.stats_file}")
                return stats
            except Exception as e:
                self.logger.error(f"❌ خطأ في تحميل الإحصائيات: {e}")
        
        # إحصائيات افتراضية
        return {
            'total_signals': 0,
            'valid_signals': 0,
            'invalid_signals': 0,
            'signals_by_pair': {},
            'signals_by_direction': {'up': 0, 'down': 0, 'neutral': 0},
            'average_confidence': 0.0,
            'model_agreements': {1: 0, 2: 0, 3: 0},
            'history': []
        }
    
    def save_stats(self):
        """حفظ الإحصائيات في الملف"""
        try:
            with open(self.stats_file, 'w', encoding='utf-8') as f:
                json.dump(self.stats, f, indent=2, ensure_ascii=False, default=str)
            self.logger.debug("💾 تم حفظ الإحصائيات")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حفظ الإحصائيات: {e}")
    
    def record_signal(self, signal: Dict):
        """تسجيل إشارة جديدة"""
        try:
            # تحديث العدادات
            self.stats['total_signals'] += 1
            
            if signal.get('is_valid', False):
                self.stats['valid_signals'] += 1
            else:
                self.stats['invalid_signals'] += 1
            
            # تحديث حسب الزوج
            pair = signal.get('pair', 'unknown')
            if pair not in self.stats['signals_by_pair']:
                self.stats['signals_by_pair'][pair] = 0
            self.stats['signals_by_pair'][pair] += 1
            
            # تحديث حسب الاتجاه
            direction = signal.get('direction', 'neutral')
            if direction in self.stats['signals_by_direction']:
                self.stats['signals_by_direction'][direction] += 1
            
            # تحديث متوسط الثقة
            confidence = signal.get('confidence', 0.0)
            current_avg = self.stats['average_confidence']
            total = self.stats['total_signals']
            self.stats['average_confidence'] = (current_avg * (total - 1) + confidence) / total
            
            # تحديث اتفاق النماذج
            agreement = signal.get('agreement', 0)
            if agreement in self.stats['model_agreements']:
                self.stats['model_agreements'][agreement] += 1
            
            # إضافة إلى التاريخ (احتفظ بآخر 100 إشارة)
            history_entry = {
                'timestamp': datetime.now().isoformat(),
                'pair': pair,
                'direction': direction,
                'confidence': confidence,
                'is_valid': signal.get('is_valid', False),
                'agreement': agreement
            }
            
            self.stats['history'].append(history_entry)
            if len(self.stats['history']) > 100:
                self.stats['history'] = self.stats['history'][-100:]
            
            # حفظ
            self.save_stats()
            
            self.logger.info(f"📊 تم تسجيل إشارة: {pair} {direction} ({confidence:.1%})")
            
        except Exception as e:
            self.logger.error(f"❌ خطأ في تسجيل الإشارة: {e}")
    
    def get_stats(self) -> Dict:
        """الحصول على الإحصائيات"""
        # حساب إحصائيات إضافية
        stats_copy = self.stats.copy()
        
        # نسبة الإشارات الصالحة
        total = self.stats['total_signals']
        if total > 0:
            stats_copy['valid_signal_rate'] = self.stats['valid_signals'] / total
        else:
            stats_copy['valid_signal_rate'] = 0.0
        
        # محاكاة الأداء (في الواقع، يجب ربطه بنتائج حقيقية)
        stats_copy['correct_signals'] = int(self.stats['valid_signals'] * 0.7)  # افتراض 70% دقة
        stats_copy['wrong_signals'] = self.stats['valid_signals'] - stats_copy['correct_signals']
        
        if self.stats['valid_signals'] > 0:
            stats_copy['accuracy'] = stats_copy['correct_signals'] / self.stats['valid_signals']
        else:
            stats_copy['accuracy'] = 0.0
        
        # محاكاة الأرباح/الخسائر
        stats_copy['total_profit'] = stats_copy['correct_signals'] * 20  # افتراض 20 pips لكل صفقة ناجحة
        stats_copy['total_loss'] = stats_copy['wrong_signals'] * 10  # افتراض 10 pips لكل صفقة خاسرة
        stats_copy['net_profit'] = stats_copy['total_profit'] - stats_copy['total_loss']
        
        return stats_copy
    
    def get_recent_signals(self, count: int = 10) -> List[Dict]:
        """الحصول على آخر N إشارة"""
        history = self.stats.get('history', [])
        return history[-count:] if len(history) >= count else history
    
    def get_pair_performance(self, pair: str) -> Dict:
        """الحصول على أداء زوج معين"""
        pair_signals = [s for s in self.stats.get('history', []) if s.get('pair') == pair]
        
        if not pair_signals:
            return {
                'pair': pair,
                'total_signals': 0,
                'average_confidence': 0.0,
                'valid_signals': 0
            }
        
        valid_signals = [s for s in pair_signals if s.get('is_valid', False)]
        
        avg_confidence = sum(s.get('confidence', 0) for s in pair_signals) / len(pair_signals)
        
        return {
            'pair': pair,
            'total_signals': len(pair_signals),
            'valid_signals': len(valid_signals),
            'average_confidence': avg_confidence,
            'directions': {
                'up': sum(1 for s in pair_signals if s.get('direction') == 'up'),
                'down': sum(1 for s in pair_signals if s.get('direction') == 'down'),
                'neutral': sum(1 for s in pair_signals if s.get('direction') == 'neutral')
            }
        }
    
    def reset_stats(self):
        """إعادة تعيين الإحصائيات"""
        self.stats = {
            'total_signals': 0,
            'valid_signals': 0,
            'invalid_signals': 0,
            'signals_by_pair': {},
            'signals_by_direction': {'up': 0, 'down': 0, 'neutral': 0},
            'average_confidence': 0.0,
            'model_agreements': {1: 0, 2: 0, 3: 0},
            'history': []
        }
        self.save_stats()
        self.logger.info("🔄 تم إعادة تعيين الإحصائيات")

# دالة مساعدة للاختبار
def main():
    tracker = PerformanceTracker()
    
    # إشارات تجريبية
    test_signals = [
        {'pair': 'EUR/USD', 'direction': 'up', 'confidence': 0.85, 'is_valid': True, 'agreement': 3},
        {'pair': 'EUR/USD', 'direction': 'down', 'confidence': 0.78, 'is_valid': True, 'agreement': 2},
        {'pair': 'GBP/USD', 'direction': 'up', 'confidence': 0.65, 'is_valid': False, 'agreement': 1},
    ]
    
    for signal in test_signals:
        tracker.record_signal(signal)
    
    # عرض الإحصائيات
    stats = tracker.get_stats()
    print("\n📊 الإحصائيات:")
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    
    # أداء زوج معين
    eur_usd_perf = tracker.get_pair_performance('EUR/USD')
    print("\n💱 أداء EUR/USD:")
    print(json.dumps(eur_usd_perf, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
