"""
جامع بيانات الفوركس من مصادر متعددة
يدعم: Alpha Vantage, Twelve Data, Yahoo Finance, FastForex, RSS Feeds
"""
import asyncio
import aiohttp
import yfinance as yf
import feedparser
from alpha_vantage.foreignexchange import ForeignExchange
from twelvedata import TDClient
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
import duckdb
import sys
sys.path.append('..')
from utils.config_loader import config, logger

class ForexDataCollector:
    """فئة لجمع بيانات الفوركس من مصادر متعددة"""
    
    def __init__(self):
        self.config = config
        self.logger = logger
        self.api_keys = config.get_api_keys()
        
        # إعداد الاتصالات بمصادر البيانات
        self._setup_data_sources()
        
        # قاعدة البيانات
        self.db_path = config.get('database.path', 'forex_data.duckdb')
        self.conn = duckdb.connect(self.db_path)
        self._create_tables()
    
    def _setup_data_sources(self):
        """إعداد الاتصالات بمصادر البيانات"""
        # Alpha Vantage
        if self.api_keys.get('alpha_vantage_api_key'):
            self.alpha_vantage = ForeignExchange(
                key=self.api_keys['alpha_vantage_api_key']
            )
            self.logger.info("✅ تم الاتصال بـ Alpha Vantage")
        else:
            self.alpha_vantage = None
            self.logger.warning("⚠️ Alpha Vantage API key غير موجود")
        
        # Twelve Data
        if self.api_keys.get('twelve_data_api_key'):
            self.twelve_data = TDClient(
                apikey=self.api_keys['twelve_data_api_key']
            )
            self.logger.info("✅ تم الاتصال بـ Twelve Data")
        else:
            self.twelve_data = None
            self.logger.warning("⚠️ Twelve Data API key غير موجود")
    
    def _create_tables(self):
        """إنشاء جداول قاعدة البيانات"""
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS forex_prices (
                id INTEGER PRIMARY KEY,
                pair VARCHAR,
                timestamp TIMESTAMP,
                open DOUBLE,
                high DOUBLE,
                low DOUBLE,
                close DOUBLE,
                volume BIGINT,
                source VARCHAR,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS news_events (
                id INTEGER PRIMARY KEY,
                title VARCHAR,
                description TEXT,
                published TIMESTAMP,
                source VARCHAR,
                link VARCHAR,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.logger.info("✅ تم إنشاء جداول قاعدة البيانات")
    
    async def get_alpha_vantage_data(self, pair: str, interval: str = '1min') -> Optional[pd.DataFrame]:
        """جمع بيانات من Alpha Vantage"""
        if not self.alpha_vantage:
            return None
        
        try:
            # تحويل الزوج من EUR/USD إلى EUR USD
            from_currency, to_currency = pair.replace('/', ' ').split()
            
            data, _ = self.alpha_vantage.get_currency_exchange_intraday(
                from_symbol=from_currency,
                to_symbol=to_currency,
                interval=interval,
                outputsize='compact'
            )
            
            if data:
                df = pd.DataFrame(data).T
                df.columns = ['open', 'high', 'low', 'close']
                df['volume'] = 0
                df['source'] = 'alpha_vantage'
                df['pair'] = pair
                df.index = pd.to_datetime(df.index)
                
                # إزالة timezone awareness
                if df.index.tz is not None:
                    df.index = df.index.tz_localize(None)
                
                self.logger.info(f"✅ تم جمع بيانات {pair} من Alpha Vantage: {len(df)} سجل")
                return df
        except Exception as e:
            error_msg = str(e)
            # تجاهل أخطاء Premium endpoint بصمت
            if 'premium' in error_msg.lower():
                self.logger.debug(f"ℹ️ Alpha Vantage: تتطلب اشتراك مدفوع")
            else:
                self.logger.error(f"❌ خطأ في Alpha Vantage ({pair}): {e}")
        
        return None
    
    async def get_twelve_data(self, pair: str, interval: str = '1min') -> Optional[pd.DataFrame]:
        """جمع بيانات من Twelve Data"""
        if not self.twelve_data:
            return None
        
        try:
            # تحويل EUR/USD إلى EUR/USD (نفس التنسيق)
            ts = self.twelve_data.time_series(
                symbol=pair,
                interval=interval,
                outputsize=100,
                timezone='UTC'
            )
            
            df = ts.as_pandas()
            if not df.empty:
                df['source'] = 'twelve_data'
                df['pair'] = pair
                df.columns = [col.lower() for col in df.columns]
                
                # إزالة timezone awareness لتوافق البيانات
                if df.index.tz is not None:
                    df.index = df.index.tz_localize(None)
                
                self.logger.info(f"✅ تم جمع بيانات {pair} من Twelve Data: {len(df)} سجل")
                return df
        except Exception as e:
            self.logger.error(f"❌ خطأ في Twelve Data ({pair}): {e}")
        
        return None
    
    def get_yfinance_data(self, pair: str, period: str = '1d', interval: str = '1m') -> Optional[pd.DataFrame]:
        """جمع بيانات من Yahoo Finance"""
        try:
            # تحويل EUR/USD إلى EURUSD=X
            symbol = pair.replace('/', '') + '=X'
            
            df = yf.download(
                symbol,
                period=period,
                interval=interval,
                progress=False,
                auto_adjust=True
            )
            
            if not df.empty:
                # إعادة تعيين الأعمدة لتجنب MultiIndex
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                
                # تحويل أسماء الأعمدة إلى lowercase
                df.columns = [str(col).lower() for col in df.columns]
                
                # إزالة timezone awareness إن وجدت
                if df.index.tz is not None:
                    df.index = df.index.tz_localize(None)
                
                df['source'] = 'yfinance'
                df['pair'] = pair
                
                self.logger.info(f"✅ تم جمع بيانات {pair} من Yahoo Finance: {len(df)} سجل")
                return df
        except Exception as e:
            self.logger.error(f"❌ خطأ في Yahoo Finance ({pair}): {e}")
            import traceback
            self.logger.debug(traceback.format_exc())
        
        return None
    
    async def get_fastforex_data(self, pair: str) -> Optional[pd.DataFrame]:
        """جمع بيانات لحظية من FastForex"""
        if not self.api_keys.get('fastforex_api_key'):
            return None
        
        try:
            from_currency, to_currency = pair.split('/')
            url = f"https://api.fastforex.io/fetch-one?from={from_currency}&to={to_currency}&api_key={self.api_keys['fastforex_api_key']}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if 'result' in data and to_currency in data['result']:
                            rate = data['result'][to_currency]
                            timestamp = datetime.now()
                            
                            # إنشاء DataFrame بصف واحد للسعر الحالي
                            df = pd.DataFrame({
                                'open': [rate],
                                'high': [rate],
                                'low': [rate],
                                'close': [rate],
                                'volume': [0],
                                'source': ['fastforex'],
                                'pair': [pair]
                            }, index=[timestamp])
                            
                            self.logger.info(f"✅ تم جمع بيانات {pair} من FastForex: {rate}")
                            return df
        except Exception as e:
            self.logger.error(f"❌ خطأ في FastForex ({pair}): {e}")
        
        return None
    
    async def get_exchangerate_data(self, pair: str) -> Optional[pd.DataFrame]:
        """جمع بيانات من Exchangerate API (مجاني 100% - بديل لـ Alpha Vantage)"""
        try:
            from_currency, to_currency = pair.split('/')
            # استخدام API المجاني (لا يحتاج مفتاح API)
            url = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if 'rates' in data and to_currency in data['rates']:
                            rate = data['rates'][to_currency]
                            timestamp = datetime.now()
                            
                            # إنشاء DataFrame بصف واحد للسعر الحالي
                            df = pd.DataFrame({
                                'open': [rate],
                                'high': [rate],
                                'low': [rate],
                                'close': [rate],
                                'volume': [0],
                                'source': ['exchangerate_api'],
                                'pair': [pair]
                            }, index=[timestamp])
                            
                            self.logger.info(f"✅ تم جمع بيانات {pair} من Exchangerate API: {rate}")
                            return df
        except Exception as e:
            self.logger.error(f"❌ خطأ في Exchangerate API ({pair}): {e}")
        
        return None
    
    async def get_fixer_data(self, pair: str) -> Optional[pd.DataFrame]:
        """جمع بيانات من Fixer.io (مجاني مع حد 100 طلب/شهر)"""
        fixer_key = self.api_keys.get('fixer_api_key')
        if not fixer_key:
            return None
        
        try:
            from_currency, to_currency = pair.split('/')
            url = f"https://api.fixer.io/latest?access_key={fixer_key}&base={from_currency}&symbols={to_currency}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if 'rates' in data and to_currency in data['rates']:
                            rate = data['rates'][to_currency]
                            timestamp = datetime.now()
                            
                            df = pd.DataFrame({
                                'open': [rate],
                                'high': [rate],
                                'low': [rate],
                                'close': [rate],
                                'volume': [0],
                                'source': ['fixer_io'],
                                'pair': [pair]
                            }, index=[timestamp])
                            
                            self.logger.info(f"✅ تم جمع بيانات {pair} من Fixer.io: {rate}")
                            return df
        except Exception as e:
            self.logger.error(f"❌ خطأ في Fixer.io ({pair}): {e}")
        
        return None
    
    def get_rss_news(self) -> List[Dict]:
        """جمع الأخبار من RSS feeds"""
        news_list = []
        feeds = self.config.get('data_sources.rss_feeds.feeds', [])
        
        for feed_url in feeds:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:5]:  # آخر 5 أخبار من كل مصدر
                    news_list.append({
                        'title': entry.get('title', ''),
                        'description': entry.get('summary', ''),
                        'published': entry.get('published', ''),
                        'link': entry.get('link', ''),
                        'source': feed_url
                    })
                
                self.logger.info(f"✅ تم جمع أخبار من {feed_url}")
            except Exception as e:
                self.logger.error(f"❌ خطأ في RSS feed ({feed_url}): {e}")
        
        return news_list
    
    async def collect_all_data(self, pair: str) -> pd.DataFrame:
        """جمع البيانات من جميع المصادر ودمجها"""
        self.logger.info(f"🔄 بدء جمع بيانات {pair} من جميع المصادر...")
        
        tasks = []
        
        # جمع البيانات بشكل غير متزامن
        if self.alpha_vantage:
            tasks.append(self.get_alpha_vantage_data(pair))
        if self.twelve_data:
            tasks.append(self.get_twelve_data(pair))
        
        # إضافة المصادر المجانية الجديدة كبديل لـ Alpha Vantage
        tasks.append(self.get_exchangerate_data(pair))  # مجاني 100%
        
        # FastForex (اختياري - يحتاج مفتاح مجاني)
        if self.api_keys.get('fastforex_api_key'):
            tasks.append(self.get_fastforex_data(pair))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # جمع بيانات Yahoo Finance (متزامن)
        yf_data = self.get_yfinance_data(pair, period='1d', interval='1m')
        if yf_data is not None:
            results.append(yf_data)
        
        # دمج البيانات
        valid_dfs = [df for df in results if isinstance(df, pd.DataFrame) and not df.empty]
        
        if valid_dfs:
            # التأكد من إزالة timezone من جميع DataFrames قبل الدمج
            for i, df in enumerate(valid_dfs):
                if df.index.tz is not None:
                    valid_dfs[i].index = df.index.tz_localize(None)
            
            combined_df = pd.concat(valid_dfs, ignore_index=False)
            combined_df = combined_df.sort_index()
            
            # إزالة التكرارات
            combined_df = combined_df[~combined_df.index.duplicated(keep='first')]
            
            self.logger.info(f"✅ تم دمج {len(valid_dfs)} مصادر بيانات لـ {pair}: {len(combined_df)} سجل")
            return combined_df
        
        self.logger.warning(f"⚠️ لم يتم جمع أي بيانات لـ {pair}")
        return pd.DataFrame()
    
    def save_to_database(self, df: pd.DataFrame):
        """حفظ البيانات في قاعدة البيانات"""
        if df.empty:
            return
        
        try:
            # تحويل DataFrame إلى السجلات
            df_copy = df.copy()
            df_copy['timestamp'] = df_copy.index
            df_copy = df_copy.reset_index(drop=True)
            
            # حفظ في قاعدة البيانات
            self.conn.execute("""
                INSERT INTO forex_prices (pair, timestamp, open, high, low, close, volume, source)
                SELECT pair, timestamp, open, high, low, close, volume, source FROM df_copy
            """)
            
            self.logger.info(f"💾 تم حفظ {len(df)} سجل في قاعدة البيانات")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حفظ البيانات: {e}")
    
    def get_recent_data(self, pair: str, hours: int = 24) -> pd.DataFrame:
        """الحصول على البيانات الأخيرة من قاعدة البيانات"""
        try:
            since = datetime.now() - timedelta(hours=hours)
            
            query = f"""
                SELECT * FROM forex_prices 
                WHERE pair = '{pair}' AND timestamp >= '{since}'
                ORDER BY timestamp DESC
            """
            
            df = self.conn.execute(query).fetchdf()
            self.logger.info(f"📊 تم استرجاع {len(df)} سجل لـ {pair}")
            return df
        except Exception as e:
            self.logger.error(f"❌ خطأ في استرجاع البيانات: {e}")
            return pd.DataFrame()
    
    def close(self):
        """إغلاق الاتصال بقاعدة البيانات"""
        if self.conn:
            self.conn.close()
            self.logger.info("🔒 تم إغلاق الاتصال بقاعدة البيانات")

# دالة مساعدة للاختبار
async def main():
    collector = ForexDataCollector()
    
    # اختبار جمع البيانات
    pair = "EUR/USD"
    data = await collector.collect_all_data(pair)
    
    if not data.empty:
        print(f"\n✅ تم جمع {len(data)} سجل لـ {pair}")
        print(data.head())
        
        # حفظ في قاعدة البيانات
        collector.save_to_database(data)
    
    # جمع الأخبار
    news = collector.get_rss_news()
    print(f"\n📰 تم جمع {len(news)} خبر")
    
    collector.close()

if __name__ == "__main__":
    asyncio.run(main())
