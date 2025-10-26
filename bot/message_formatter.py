"""
تنسيق الرسائل للبوت
"""
from datetime import datetime
from typing import Dict
import sys
sys.path.append('..')
from utils.config_loader import logger

class MessageFormatter:
    """فئة لتنسيق رسائل البوت"""
    
    @staticmethod
    def format_signal(signal: Dict) -> str:
        """تنسيق إشارة التداول"""
        pair = signal.get('pair', 'N/A')
        direction = signal.get('direction', 'neutral')
        confidence = signal.get('confidence', 0.0)
        agreement = signal.get('agreement', 0)
        is_valid = signal.get('is_valid', False)
        
        # الرموز التعبيرية
        direction_emoji = "🔺" if direction == 'up' else "🔻" if direction == 'down' else "➖"
        status_emoji = "✅" if is_valid else "⚠️"
        
        # تنسيق الرسالة
        message = f"""
{status_emoji} **إشارة تداول جديدة**
━━━━━━━━━━━━━━━━━━━━━━

💱 **الزوج:** {pair}
{direction_emoji} **الاتجاه:** {'صعود' if direction == 'up' else 'هبوط' if direction == 'down' else 'محايد'}
🎯 **الثقة:** {confidence:.1%}
🤝 **التوافق:** {agreement}/3 نماذج

⏱️ **الوقت:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        
        # إضافة معلومات إدارة المخاطر إذا كانت الإشارة صالحة
        if is_valid and 'risk_reward' in signal:
            rr = signal['risk_reward']
            message += f"""
━━━━━━━━━━━━━━━━━━━━━━
💰 **إدارة المخاطر:**
🛑 Stop Loss: {rr.get('stop_loss_pips', 0)} pips
🎯 Take Profit: {rr.get('take_profit_pips', 0)} pips
📊 Risk/Reward: 1:{rr.get('risk_reward_ratio', 0):.1f}
"""
        
        # إضافة سبب الرفض إذا كانت غير صالحة
        if not is_valid:
            reason = signal.get('reason', 'غير محدد')
            message += f"\n❌ **السبب:** {reason}\n"
        
        message += "\n━━━━━━━━━━━━━━━━━━━━━━"
        
        return message
    
    @staticmethod
    def format_auto_signal(signal: Dict, timeframe: int = 15) -> str:
        """تنسيق إشارة آلية للبث"""
        pair = signal.get('pair', 'N/A')
        direction = signal.get('direction', 'neutral')
        confidence = signal.get('confidence', 0.0)
        
        # الرموز التعبيرية
        direction_emoji = "🔺" if direction == 'up' else "🔻"
        direction_text = "صعود" if direction == 'up' else "هبوط"
        
        # وقت الدخول
        entry_time = datetime.now()
        entry_time_str = entry_time.strftime('%H:%M:%S')
        entry_date_str = entry_time.strftime('%Y-%m-%d')
        
        # تنسيق منظم ومباشر
        message = f"""
╔═══════════════════════════════════╗
║  🚨 إشارة تداول آلية جديدة  🚨   ║
╚═══════════════════════════════════╝

💱 **الزوج:** {pair}

{direction_emoji} **الاتجاه:** {direction_text}

🎯 **الثقة:** {confidence:.1%}

⏰ **المدة:** {timeframe} دقيقة

🕐 **وقت الدخول:** {entry_time_str}
📅 **التاريخ:** {entry_date_str}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
        
        # إضافة معلومات إدارة المخاطر
        if 'risk_reward' in signal:
            rr = signal['risk_reward']
            message += f"""
💰 **إدارة المخاطر:**
🛑 Stop Loss: {rr.get('stop_loss_pips', 0)} pips
🎯 Take Profit: {rr.get('take_profit_pips', 0)} pips
📊 Risk/Reward: 1:{rr.get('risk_reward_ratio', 0):.1f}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
        
        message += "\n⚡ **إشارة تلقائية - تم التحليل بواسطة 3 نماذج AI**"
        
        return message
    
    @staticmethod
    def format_detailed_analysis(signal: Dict) -> str:
        """تنسيق التحليل المفصل"""
        models = signal.get('models_predictions', {})
        
        message = "📊 **تحليل مفصل من النماذج:**\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        for model_name, pred in models.items():
            direction = pred.get('direction', 'neutral')
            confidence = pred.get('confidence', 0.0)
            
            emoji = "🔺" if direction == 'up' else "🔻" if direction == 'down' else "➖"
            
            message += f"{emoji} **{model_name.upper()}**\n"
            message += f"   الاتجاه: {direction}\n"
            message += f"   الثقة: {confidence:.1%}\n"
            
            if 'reasoning' in pred:
                message += f"   التحليل: {pred['reasoning']}\n"
            
            message += "\n"
        
        return message
    
    @staticmethod
    def format_stats(stats: Dict) -> str:
        """تنسيق الإحصائيات"""
        message = "📈 **إحصائيات الأداء**\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        message += f"📊 إجمالي الإشارات: {stats.get('total_signals', 0)}\n"
        message += f"✅ إشارات صحيحة: {stats.get('correct_signals', 0)}\n"
        message += f"❌ إشارات خاطئة: {stats.get('wrong_signals', 0)}\n"
        message += f"🎯 نسبة الدقة: {stats.get('accuracy', 0):.1%}\n\n"
        
        message += f"💰 الأرباح/الخسائر:\n"
        message += f"   ربح: {stats.get('total_profit', 0):.2f} pips\n"
        message += f"   خسارة: {stats.get('total_loss', 0):.2f} pips\n"
        message += f"   صافي: {stats.get('net_profit', 0):.2f} pips\n\n"
        
        message += f"⏱️ آخر تحديث: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        return message
    
    @staticmethod
    def format_welcome() -> str:
        """رسالة الترحيب"""
        return """
🤖 **مرحباً بك في بوت الفوركس AI**

أنا بوت ذكاء اصطناعي متقدم لتحليل سوق الفوركس وتوليد إشارات التداول.

**المميزات:**
✨ تحليل باستخدام Gemini AI + XGBoost + LSTM
📊 مؤشرات فنية متقدمة
🎯 نظام تصويت ذكي
⚡ إشارات فورية عالية الدقة

**الأزرار المتاحة:**
📊 إشارة جديدة - احصل على آخر تحليل
📈 الإحصائيات - عرض الأداء
💱 الأزواج المتاحة - قائمة الأزواج
⚙️ الإعدادات - تخصيص البوت

اضغط على أي زر للبدء!
"""
    
    @staticmethod
    def format_pairs_list(pairs: list) -> str:
        """تنسيق قائمة الأزواج المتاحة"""
        message = "💱 **الأزواج المتاحة:**\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        for i, pair in enumerate(pairs, 1):
            message += f"{i}. {pair}\n"
        
        return message
    
    @staticmethod
    def format_settings(settings: Dict) -> str:
        """تنسيق الإعدادات"""
        message = "⚙️ **الإعدادات الحالية:**\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        message += f"🎯 الثقة الدنيا: {settings.get('min_confidence', 0.75):.0%}\n"
        message += f"🤝 الاتفاق الأدنى: {settings.get('min_agreement', 2)}/3 نماذج\n"
        message += f"⏱️ الإطار الزمني: {settings.get('min_timeframe', 1)}-{settings.get('max_timeframe', 15)} دقيقة\n"
        message += f"🛑 Stop Loss: {settings.get('stop_loss_pips', 10)} pips\n"
        message += f"🎯 Take Profit: {settings.get('take_profit_pips', 20)} pips\n"
        
        return message
    
    @staticmethod
    def format_error(error_message: str) -> str:
        """تنسيق رسالة خطأ"""
        return f"""
❌ **حدث خطأ**

{error_message}

الرجاء المحاولة مرة أخرى أو التواصل مع الدعم.
"""

# دالة مساعدة للاختبار
def main():
    formatter = MessageFormatter()
    
    # اختبار تنسيق الإشارة
    test_signal = {
        'pair': 'EUR/USD',
        'direction': 'up',
        'confidence': 0.85,
        'agreement': 3,
        'is_valid': True,
        'risk_reward': {
            'stop_loss_pips': 12,
            'take_profit_pips': 24,
            'risk_reward_ratio': 2.0
        }
    }
    
    print(formatter.format_signal(test_signal))
    print("\n" + "="*50 + "\n")
    print(formatter.format_welcome())

if __name__ == "__main__":
    main()
