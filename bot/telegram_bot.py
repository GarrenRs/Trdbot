"""
بوت Telegram الآلي للفوركس - يعمل كل 10 دقائق
"""
import asyncio
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.error import TelegramError
import numpy as np
from datetime import datetime
import sys
sys.path.append('..')

from utils.config_loader import config, logger
from data_pipeline.data_collector import ForexDataCollector
from features.feature_engineering import FeatureEngineer
from models.ensemble import EnsemblePredictor
from bot.message_formatter import MessageFormatter
from bot.user_manager import UserManager
from monitoring.performance_tracker import PerformanceTracker

class ForexTelegramBot:
    """بوت Telegram للفوركس مع AI - نظام آلي"""
    
    def __init__(self):
        self.config = config
        self.logger = logger
        
        # الحصول على token
        self.token = config.get_api_keys().get('telegram_bot_token')
        if not self.token:
            raise ValueError("❌ TELEGRAM_BOT_TOKEN غير موجود")
        
        # المكونات
        self.data_collector = ForexDataCollector()
        self.feature_engineer = FeatureEngineer()
        self.ensemble = EnsemblePredictor()
        self.formatter = MessageFormatter()
        self.tracker = PerformanceTracker()
        self.user_manager = UserManager()
        
        # الأزواج المتاحة
        self.pairs = config.get('currency_pairs', ['EUR/USD', 'GBP/USD', 'USD/JPY'])
        self.current_pair = self.pairs[0]
        
        # الإطار الزمني (بالدقائق)
        self.timeframe = config.get('trading.max_timeframe', 15)
        
        # الحد الأدنى للثقة لإرسال الإشارات
        self.min_confidence = config.get('trading.min_confidence', 0.75)
        
        # التحليل الآلي
        self.auto_analysis_enabled = True
        self.analysis_interval = 600  # 10 دقائق بالثواني
        
        # إنشاء التطبيق
        self.app = Application.builder().token(self.token).build()
        
        # تسجيل المعالجات
        self._register_handlers()
        
        self.logger.info("✅ تم إنشاء Telegram Bot (نظام آلي)")
    
    def _register_handlers(self):
        """تسجيل معالجات الأوامر والرسائل"""
        # الأوامر الأساسية
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("help", self.help_command))
        self.app.add_handler(CommandHandler("subscribe", self.subscribe_command))
        self.app.add_handler(CommandHandler("unsubscribe", self.unsubscribe_command))
        self.app.add_handler(CommandHandler("status", self.status_command))
        
        # معالج الرسائل النصية (للأزرار)
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        self.logger.info("✅ تم تسجيل المعالجات")
    
    def get_keyboard(self, subscribed: bool = False) -> ReplyKeyboardMarkup:
        """إنشاء لوحة المفاتيح الخارجية"""
        if subscribed:
            keyboard = [
                [KeyboardButton("🔕 إلغاء الاشتراك"), KeyboardButton("📈 الإحصائيات")],
                [KeyboardButton("💱 الأزواج المتاحة"), KeyboardButton("📊 إشارة يدوية")],
                [KeyboardButton("❓ مساعدة")]
            ]
        else:
            keyboard = [
                [KeyboardButton("🔔 اشترك في الإشارات"), KeyboardButton("📈 الإحصائيات")],
                [KeyboardButton("💱 الأزواج المتاحة"), KeyboardButton("📊 إشارة يدوية")],
                [KeyboardButton("❓ مساعدة")]
            ]
        
        return ReplyKeyboardMarkup(
            keyboard,
            resize_keyboard=True,
            one_time_keyboard=False
        )
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """معالج أمر /start"""
        user = update.effective_user
        user_id = user.id
        self.logger.info(f"👤 مستخدم جديد: {user.username or user.first_name} (ID: {user_id})")
        
        # إضافة المستخدم تلقائياً
        is_new = self.user_manager.add_user(user_id)
        
        welcome_message = f"""
╔══════════════════════════════════════╗
║  🤖 بوت الفوركس AI - نظام آلي     ║
╚══════════════════════════════════════╝

مرحباً بك {'مجدداً' if not is_new else ''} {user.first_name}! 👋

**🚀 النظام الآلي:**
• تحليل تلقائي كل 10 دقائق
• إشارات فورية عند ثقة ≥75%
• 3 نماذج AI متقدمة
• 5 مصادر بيانات مباشرة

**✨ المميزات:**
🔔 إشارات تلقائية مباشرة
📊 تحليل 20+ مؤشر فني
🎯 دقة عالية بواسطة AI
⚡ إشعارات فورية

{'✅ أنت مشترك بالفعل!' if is_new else ''}

**الأوامر:**
/subscribe - اشترك في الإشارات
/unsubscribe - إلغاء الاشتراك
/status - حالة الاشتراك
/help - المساعدة

البوت يعمل الآن بشكل آلي! 🔥
"""
        
        await update.message.reply_text(
            welcome_message,
            reply_markup=self.get_keyboard(subscribed=True),
            parse_mode='Markdown'
        )
    
    async def subscribe_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """الاشتراك في الإشارات"""
        user_id = update.effective_user.id
        
        if self.user_manager.add_user(user_id):
            message = """
✅ **تم الاشتراك بنجاح!**

ستصلك الإشارات تلقائياً كل 10 دقائق عندما:
• الثقة ≥75%
• توافق النماذج AI
• جودة البيانات عالية

📊 التحليل الآلي نشط الآن!
"""
        else:
            message = "ℹ️ أنت مشترك بالفعل في الإشارات!"
        
        await update.message.reply_text(
            message,
            parse_mode='Markdown',
            reply_markup=self.get_keyboard(subscribed=True)
        )
    
    async def unsubscribe_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """إلغاء الاشتراك"""
        user_id = update.effective_user.id
        
        if self.user_manager.remove_user(user_id):
            message = """
🔕 **تم إلغاء الاشتراك**

لن تصلك الإشارات التلقائية بعد الآن.
يمكنك إعادة الاشتراك في أي وقت بـ /subscribe
"""
        else:
            message = "ℹ️ أنت غير مشترك أصلاً."
        
        await update.message.reply_text(
            message,
            parse_mode='Markdown',
            reply_markup=self.get_keyboard(subscribed=False)
        )
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """عرض حالة الاشتراك"""
        user_id = update.effective_user.id
        is_subscribed = self.user_manager.is_subscribed(user_id)
        total_users = self.user_manager.get_users_count()
        
        message = f"""
📊 **حالة البوت**

👤 **اشتراكك:** {'✅ مفعّل' if is_subscribed else '❌ غير مفعّل'}
👥 **إجمالي المشتركين:** {total_users}
🤖 **التحليل الآلي:** ✅ نشط
⏱️ **الفاصل الزمني:** 10 دقائق
🎯 **الحد الأدنى للثقة:** {self.min_confidence:.0%}
💱 **الأزواج النشطة:** {len(self.pairs)}

**آخر فحص:**
{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""
        
        await update.message.reply_text(
            message,
            parse_mode='Markdown',
            reply_markup=self.get_keyboard(subscribed=is_subscribed)
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """معالج أمر /help"""
        help_text = """
❓ **دليل الاستخدام**

**🔔 النظام الآلي:**
البوت يعمل بشكل تلقائي كل 10 دقائق ويرسل إشارات عند تحقق الشروط:
• ثقة ≥75%
• توافق بين النماذج
• جودة بيانات عالية

**الأوامر المتاحة:**
/subscribe - الاشتراك في الإشارات
/unsubscribe - إلغاء الاشتراك
/status - عرض حالة الاشتراك
/help - هذه المساعدة

**الأزرار:**
🔔 اشترك - فعّل الإشارات
📊 إشارة يدوية - احصل على تحليل فوري
📈 الإحصائيات - عرض الأداء
💱 الأزواج - قائمة الأزواج

**كيف يعمل؟**
1️⃣ جمع البيانات من 5 مصادر
2️⃣ حساب 20+ مؤشر فني
3️⃣ تحليل بـ Gemini + XGBoost + LSTM
4️⃣ إرسال تلقائي عند ثقة ≥75%

🔥 البوت يعمل 24/7 بشكل آلي!
"""
        
        await update.message.reply_text(
            help_text,
            parse_mode='Markdown',
            reply_markup=self.get_keyboard(
                subscribed=self.user_manager.is_subscribed(update.effective_user.id)
            )
        )
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """معالج الرسائل النصية (الأزرار)"""
        text = update.message.text
        user_id = update.effective_user.id
        is_subscribed = self.user_manager.is_subscribed(user_id)
        
        self.logger.info(f"📩 رسالة من {user_id}: {text}")
        
        if "🔔 اشترك" in text or "اشترك" in text.lower():
            await self.subscribe_command(update, context)
        
        elif "🔕 إلغاء" in text or "الغاء" in text.lower():
            await self.unsubscribe_command(update, context)
        
        elif "📊 إشارة يدوية" in text or "إشارة" in text:
            await self.generate_manual_signal(update, context)
        
        elif "📈 الإحصائيات" in text or "إحصائيات" in text:
            await self.show_stats(update, context)
        
        elif "💱 الأزواج" in text or "أزواج" in text:
            await self.show_pairs(update, context)
        
        elif "❓ مساعدة" in text or "مساعدة" in text:
            await self.help_command(update, context)
        
        # اختيار زوج من القائمة
        elif any(pair in text for pair in self.pairs):
            for pair in self.pairs:
                if pair in text:
                    self.current_pair = pair
                    await update.message.reply_text(
                        f"✅ تم اختيار الزوج: {pair}\n\nسيتم تحليله في الجولة القادمة.",
                        parse_mode='Markdown',
                        reply_markup=self.get_keyboard(subscribed=is_subscribed)
                    )
                    break
        
        else:
            await update.message.reply_text(
                "⚠️ لم أفهم طلبك. استخدم الأزرار أدناه أو /help للمساعدة.",
                reply_markup=self.get_keyboard(subscribed=is_subscribed)
            )
    
    async def generate_manual_signal(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """توليد إشارة يدوية بناءً على طلب المستخدم"""
        user_id = update.effective_user.id
        is_subscribed = self.user_manager.is_subscribed(user_id)
        
        await update.message.reply_text("⏳ جاري التحليل اليدوي...")
        
        try:
            signal = await self._analyze_pair(self.current_pair)
            
            if signal:
                # إرسال الإشارة
                signal_message = self.formatter.format_signal(signal)
                await update.message.reply_text(
                    signal_message,
                    parse_mode='Markdown',
                    reply_markup=self.get_keyboard(subscribed=is_subscribed)
                )
                
                # إرسال التحليل المفصل للإشارات الصالحة
                if signal['is_valid']:
                    detailed = self.formatter.format_detailed_analysis(signal)
                    await update.message.reply_text(
                        detailed,
                        parse_mode='Markdown'
                    )
            else:
                await update.message.reply_text(
                    "❌ لم نتمكن من توليد إشارة. الرجاء المحاولة لاحقاً.",
                    reply_markup=self.get_keyboard(subscribed=is_subscribed)
                )
        
        except Exception as e:
            self.logger.error(f"❌ خطأ في التحليل اليدوي: {e}")
            error_message = self.formatter.format_error(f"حدث خطأ: {str(e)}")
            await update.message.reply_text(
                error_message,
                parse_mode='Markdown',
                reply_markup=self.get_keyboard(subscribed=is_subscribed)
            )
    
    async def _analyze_pair(self, pair: str) -> dict:
        """تحليل زوج عملات واحد"""
        try:
            # جمع البيانات
            self.logger.info(f"🔄 جمع بيانات {pair}...")
            df = await self.data_collector.collect_all_data(pair)
            
            if df.empty:
                self.logger.warning(f"⚠️ لا توجد بيانات لـ {pair}")
                return None
            
            # حساب المؤشرات
            self.logger.info(f"🔄 حساب المؤشرات الفنية لـ {pair}...")
            df_features = self.feature_engineer.calculate_all_features(df)
            
            if df_features.empty:
                self.logger.warning(f"⚠️ فشل حساب المؤشرات لـ {pair}")
                return None
            
            # الحصول على آخر صف
            latest = df_features.iloc[-1]
            
            # تحضير البيانات للنماذج
            features_dict = latest.to_dict()
            X, y = self.feature_engineer.prepare_features_for_ml(df_features)
            
            # استخراج أسعار الإغلاق الحقيقية لـ LSTM
            prices = df['close'].values if 'close' in df.columns else None
            
            if X is None or len(X) == 0:
                self.logger.warning(f"⚠️ فشل تحضير البيانات لـ {pair}")
                return None
            
            # الحصول على نموذج LSTM الخاص بهذا الزوج
            lstm_model = self.ensemble.get_lstm_for_pair(pair)
            
            # التحقق من تدريب النماذج وتدريبها إذا لزم الأمر
            if not self.ensemble.xgboost.is_trained and y is not None:
                self.logger.info("🎓 تدريب XGBoost...")
                self.ensemble.xgboost.train(X, y)
            
            if not lstm_model.is_trained and prices is not None:
                self.logger.info(f"🎓 تدريب LSTM لـ {pair}...")
                lstm_model.train(X, prices=prices, epochs=50)
            
            # التنبؤ باستخدام Ensemble
            self.logger.info(f"🤖 التنبؤ لـ {pair}...")
            features_last_row = X[-1]
            signal = self.ensemble.predict(features_dict, features_last_row, pair, X)
            
            # إضافة معلومات Risk/Reward
            if signal['is_valid']:
                atr = features_dict.get('atr', 0.0005)
                signal['risk_reward'] = self.ensemble.calculate_risk_reward(atr, signal['direction'])
            
            # تسجيل الإشارة
            self.tracker.record_signal(signal)
            
            return signal
        
        except Exception as e:
            self.logger.error(f"❌ خطأ في تحليل {pair}: {e}")
            import traceback
            self.logger.debug(traceback.format_exc())
            return None
    
    async def auto_analysis_loop(self):
        """حلقة التحليل الآلي - تعمل كل 10 دقائق"""
        self.logger.info("🔄 بدء حلقة التحليل الآلي (كل 10 دقائق)")
        
        while self.auto_analysis_enabled:
            try:
                self.logger.info("="*50)
                self.logger.info(f"🔍 بدء جولة تحليل آلي جديدة - {datetime.now().strftime('%H:%M:%S')}")
                self.logger.info("="*50)
                
                # تحليل جميع الأزواج
                for pair in self.pairs:
                    self.logger.info(f"📊 تحليل {pair}...")
                    signal = await self._analyze_pair(pair)
                    
                    if signal and signal['is_valid'] and signal['confidence'] >= self.min_confidence:
                        # إرسال الإشارة لجميع المشتركين
                        await self.broadcast_signal(signal)
                    else:
                        if signal:
                            self.logger.info(f"⚠️ {pair}: ثقة منخفضة ({signal.get('confidence', 0):.1%}) أو غير صالح")
                        else:
                            self.logger.info(f"❌ {pair}: فشل التحليل")
                
                self.logger.info(f"✅ انتهت جولة التحليل - الانتظار {self.analysis_interval} ثانية...")
                
                # الانتظار 10 دقائق
                await asyncio.sleep(self.analysis_interval)
            
            except Exception as e:
                self.logger.error(f"❌ خطأ في حلقة التحليل الآلي: {e}")
                import traceback
                self.logger.debug(traceback.format_exc())
                # الانتظار قبل المحاولة مرة أخرى
                await asyncio.sleep(60)
    
    async def broadcast_signal(self, signal: dict):
        """بث الإشارة لجميع المستخدمين المشتركين"""
        users = self.user_manager.get_all_users()
        
        if not users:
            self.logger.info("ℹ️ لا يوجد مستخدمون مشتركون")
            return
        
        # تنسيق الإشارة
        message = self.formatter.format_auto_signal(signal, timeframe=self.timeframe)
        
        self.logger.info(f"📢 بث إشارة لـ {len(users)} مستخدم...")
        
        success_count = 0
        fail_count = 0
        
        for user_id in users:
            try:
                await self.app.bot.send_message(
                    chat_id=user_id,
                    text=message,
                    parse_mode='Markdown'
                )
                success_count += 1
                await asyncio.sleep(0.05)  # تجنب حدود Telegram
            
            except TelegramError as e:
                fail_count += 1
                self.logger.warning(f"⚠️ فشل إرسال لـ {user_id}: {e}")
                
                # إزالة المستخدمين المحظورين
                if "bot was blocked" in str(e).lower():
                    self.user_manager.remove_user(user_id)
                    self.logger.info(f"🗑️ تمت إزالة المستخدم المحظور: {user_id}")
        
        self.logger.info(f"✅ تم البث: {success_count} نجح، {fail_count} فشل")
    
    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """عرض الإحصائيات"""
        stats = self.tracker.get_stats()
        stats_message = self.formatter.format_stats(stats)
        
        await update.message.reply_text(
            stats_message,
            parse_mode='Markdown',
            reply_markup=self.get_keyboard(
                subscribed=self.user_manager.is_subscribed(update.effective_user.id)
            )
        )
    
    async def show_pairs(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """عرض الأزواج المتاحة"""
        pairs_message = self.formatter.format_pairs_list(self.pairs)
        pairs_message += f"\n📌 **الزوج الحالي للتحليل اليدوي:** {self.current_pair}\n"
        pairs_message += f"\n🔄 **جميع الأزواج تُحلل تلقائياً كل 10 دقائق**"
        
        await update.message.reply_text(
            pairs_message,
            parse_mode='Markdown',
            reply_markup=self.get_keyboard(
                subscribed=self.user_manager.is_subscribed(update.effective_user.id)
            )
        )
    
    async def post_init(self, app: Application):
        """تنفيذ بعد تهيئة التطبيق"""
        # بدء حلقة التحليل الآلي
        asyncio.create_task(self.auto_analysis_loop())
        self.logger.info("✅ تم بدء التحليل الآلي")
    
    def run(self):
        """تشغيل البوت"""
        self.logger.info("🚀 بدء تشغيل Telegram Bot (نظام آلي)...")
        
        # إضافة مهمة post_init
        self.app.post_init = self.post_init
        
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)
    
    def cleanup(self):
        """تنظيف الموارد"""
        self.auto_analysis_enabled = False
        self.data_collector.close()
        self.logger.info("🔒 تم إغلاق الموارد")

# دالة التشغيل الرئيسية
def main():
    # التحقق من المفاتيح
    if not config.validate_api_keys():
        logger.error("❌ بعض المفاتيح المطلوبة غير موجودة. الرجاء التحقق من ملف .env")
        return
    
    try:
        bot = ForexTelegramBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("⏹️ تم إيقاف البوت")
    except Exception as e:
        logger.error(f"❌ خطأ فادح: {e}")
        import traceback
        logger.debug(traceback.format_exc())
    finally:
        if 'bot' in locals():
            bot.cleanup()

if __name__ == "__main__":
    main()
