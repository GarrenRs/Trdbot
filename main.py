#!/usr/bin/env python3
"""
بوت الفوركس AI - الملف الرئيسي للتشغيل
"""
import sys
import os

# إضافة المسار الحالي لـ PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.telegram_bot import main

if __name__ == "__main__":
    print("""
    ╔═══════════════════════════════════════════╗
    ║   🤖 بوت الفوركس AI - مدعوم بالذكاء     ║
    ║        الاصطناعي المتقدم                 ║
    ╠═══════════════════════════════════════════╣
    ║  المميزات:                               ║
    ║  ✨ Gemini AI + XGBoost + LSTM          ║
    ║  📊 20+ مؤشر فني                         ║
    ║  💾 5 مصادر بيانات مجانية                ║
    ║  🎯 دقة عالية ≥70%                       ║
    ╚═══════════════════════════════════════════╝
    """)
    
    print("🚀 بدء تشغيل البوت...\n")
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  تم إيقاف البوت بواسطة المستخدم")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ خطأ فادح: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
