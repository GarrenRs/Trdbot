# 🤖 بوت الفوركس AI - مدعوم بالذكاء الاصطناعي

بوت Telegram متقدم لتحليل سوق الفوركس وتوليد إشارات تداول ذكية باستخدام الذكاء الاصطناعي.

## ✨ المميزات

- **🧠 ذكاء اصطناعي متقدم**: يجمع بين Gemini AI + XGBoost + LSTM
- **📊 تحليل شامل**: أكثر من 20 مؤشر فني (RSI, MACD, EMA, Bollinger Bands, ATR, وغيرها)
- **💾 مصادر متعددة**: جمع البيانات من 5 مصادر مجانية
  - Alpha Vantage API
  - Twelve Data API
  - Yahoo Finance (yfinance)
  - FastForex.io
  - RSS Feeds (Investing.com + Reuters)
- **🎯 دقة عالية**: نظام تصويت ذكي يضمن دقة ≥70%
- **⚡ سرعة فائقة**: تحليل فوري للبيانات اللحظية
- **🔒 إدارة مخاطر**: حساب تلقائي لـ Stop Loss و Take Profit
- **📱 واجهة سهلة**: أزرار تفاعلية خارجية في Telegram

## 🎯 الهدف

توفير إشارات تداول عالية الدقة للصفقات قصيرة المدى (1-15 دقيقة) في سوق الفوركس.

## 🏗️ هيكل المشروع

```
project_root/
│
├── data_pipeline/
│   └── data_collector.py        # جمع البيانات من المصادر
│
├── features/
│   └── feature_engineering.py   # حساب المؤشرات الفنية
│
├── models/
│   ├── gemini_integration.py    # تكامل Gemini AI
│   ├── lstm_model.py            # نموذج LSTM
│   ├── xgboost_model.py         # نموذج XGBoost
│   └── ensemble.py              # نظام الجمع بين النماذج
│
├── bot/
│   ├── telegram_bot.py          # البوت الرئيسي
│   └── message_formatter.py     # تنسيق الرسائل
│
├── execution/
│   └── trade_executor.py        # تنفيذ الصفقات (محاكاة)
│
├── monitoring/
│   └── performance_tracker.py   # تتبع الأداء
│
├── utils/
│   └── config_loader.py         # إدارة الإعدادات
│
├── config.yaml                  # ملف الإعدادات
├── .env.example                 # مثال للمفاتيح المطلوبة
└── main.py                      # نقطة البداية
```

## 📋 المتطلبات

- Python 3.12+
- المكتبات المثبتة (انظر قسم التثبيت)

## 🚀 التثبيت

### 1. استنساخ المشروع

```bash
git clone <repository-url>
cd forex-ai-bot
```

### 2. إنشاء بيئة افتراضية (اختياري لكن موصى به)

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# أو
venv\Scripts\activate     # Windows
```

### 3. تثبيت المكتبات

جميع المكتبات المطلوبة مثبتة مسبقاً في بيئة Replit.

### 4. إعداد المفاتيح السرية

انسخ ملف `.env.example` إلى `.env`:

```bash
cp .env.example .env
```

ثم قم بتحرير ملف `.env` وأدخل مفاتيحك:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
GEMINI_API_KEY=your_gemini_api_key_here
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here
TWELVE_DATA_API_KEY=your_twelve_data_key_here
FASTFOREX_API_KEY=your_fastforex_key_here
```

#### كيف تحصل على المفاتيح؟

1. **Telegram Bot Token** (مطلوب)
   - افتح Telegram وابحث عن `@BotFather`
   - أرسل `/newbot` واتبع التعليمات
   - احفظ الـ token الذي يعطيك إياه

2. **Gemini API Key** (مطلوب)
   - اذهب إلى [Google AI Studio](https://makersuite.google.com/app/apikey)
   - سجل دخول بحساب Google
   - اضغط "Create API Key"

3. **Alpha Vantage** (موصى به)
   - اذهب إلى [Alpha Vantage](https://www.alphavantage.co/support/#api-key)
   - أدخل بريدك الإلكتروني
   - احصل على المفتاح مجاناً

4. **Twelve Data** (موصى به)
   - اذهب إلى [Twelve Data](https://twelvedata.com/)
   - سجل حساب مجاني
   - احصل على API key

5. **FastForex** (اختياري)
   - اذهب إلى [FastForex](https://www.fastforex.io/)
   - سجل للحصول على خطة مجانية

## 🎮 التشغيل

### تشغيل البوت

```bash
python main.py
```

أو:

```bash
python bot/telegram_bot.py
```

## 📱 استخدام البوت

### الأوامر المتاحة

- `/start` - بدء البوت وعرض الأزرار
- `/help` - عرض المساعدة

### الأزرار التفاعلية

- **📊 إشارة جديدة**: احصل على آخر تحليل وإشارة تداول
- **📈 الإحصائيات**: عرض إحصائيات الأداء والدقة
- **💱 الأزواج المتاحة**: اختيار زوج عملات للتحليل
- **⚙️ الإعدادات**: عرض الإعدادات الحالية
- **❓ مساعدة**: عرض التعليمات

### مثال على استخدام البوت

1. افتح البوت في Telegram
2. اضغط `/start`
3. اضغط "📊 إشارة جديدة"
4. انتظر التحليل (10-30 ثانية)
5. ستحصل على إشارة تحتوي على:
   - الاتجاه (صعود/هبوط)
   - مستوى الثقة
   - Stop Loss و Take Profit
   - تحليل مفصل من النماذج الثلاثة

## ⚙️ الإعدادات

يمكن تخصيص الإعدادات في ملف `config.yaml`:

```yaml
trading:
  min_confidence: 0.75        # الحد الأدنى للثقة (75%)
  min_model_agreement: 2      # عدد النماذج المتفقة (2 من 3)
  min_timeframe: 1            # دقيقة
  max_timeframe: 15           # دقيقة
  stop_loss_pips: 10
  take_profit_pips: 20
```

## 🧪 الاختبارات

لاختبار المكونات بشكل منفصل:

```bash
# اختبار جمع البيانات
python data_pipeline/data_collector.py

# اختبار المؤشرات الفنية
python features/feature_engineering.py

# اختبار Gemini AI
python models/gemini_integration.py

# اختبار XGBoost
python models/xgboost_model.py

# اختبار LSTM
python models/lstm_model.py

# اختبار Ensemble
python models/ensemble.py
```

## 📊 كيف يعمل البوت؟

### عملية التحليل

1. **جمع البيانات** (5-10 ثواني)
   - جمع من Alpha Vantage, Twelve Data, Yahoo Finance
   - جمع الأخبار من RSS feeds
   - دمج البيانات من جميع المصادر

2. **حساب المؤشرات** (2-3 ثواني)
   - RSI, MACD, EMA, Bollinger Bands, ATR
   - 20+ مؤشر فني ومؤشرات مخصصة

3. **التحليل بالذكاء الاصطناعي** (5-10 ثواني)
   - **Gemini AI**: تحليل شامل للسوق
   - **XGBoost**: تصنيف الاتجاه
   - **LSTM**: تحليل السلاسل الزمنية

4. **نظام التصويت**
   - جمع تنبؤات النماذج الثلاثة
   - حساب الثقة المرجحة
   - قبول الإشارة فقط إذا:
     - ثقة ≥ 75%
     - اتفاق ≥ 2 نماذج

5. **إرسال النتيجة**
   - تنسيق احترافي
   - معلومات كاملة عن الإشارة
   - توصيات إدارة المخاطر

## 📈 الأداء المتوقع

- **الدقة**: ≥70% (هدف)
- **الإشارات الصالحة**: ~60-70% من الإجمالي
- **وقت التحليل**: 15-30 ثانية
- **المخاطر**: محسوبة تلقائياً

## ⚠️ تحذيرات

1. **هذا البوت تعليمي**: لا تستخدمه للتداول الحقيقي دون اختبار شامل
2. **التداول محفوف بالمخاطر**: قد تخسر رأس مالك
3. **البيانات المجانية محدودة**: قد تواجه قيود على عدد الطلبات
4. **الدقة غير مضمونة**: لا توجد ضمانات في التداول

## 🛠️ المشاكل الشائعة

### المشكلة: "TELEGRAM_BOT_TOKEN غير موجود"
**الحل**: تأكد من إنشاء ملف `.env` ووضع token صحيح

### المشكلة: "لم نتمكن من جمع البيانات"
**الحل**: 
- تحقق من اتصال الإنترنت
- تأكد من صحة API keys
- قد تكون وصلت لحد الطلبات اليومي

### المشكلة: "خطأ في Gemini AI"
**الحل**:
- تحقق من GEMINI_API_KEY
- تأكد من تفعيل Gemini API في حسابك

## 🤝 المساهمة

نرحب بمساهماتكم! الرجاء:
1. Fork المشروع
2. إنشاء branch جديد
3. Commit تغييراتك
4. Push إلى branch
5. إنشاء Pull Request

## 📄 الترخيص

هذا المشروع للأغراض التعليمية فقط.

## 📞 الدعم

إذا واجهت أي مشاكل، يرجى فتح issue في المستودع.

---

**تنويه**: هذا البوت مخصص للأغراض التعليمية فقط. التداول في أسواق المال محفوف بالمخاطر، واستخدام هذا البوت للتداول الحقيقي على مسؤوليتك الشخصية.
