"""
حساب المؤشرات الفنية وبناء الميزات للتعلم الآلي
"""
import pandas as pd
import numpy as np
from ta import add_all_ta_features
from ta.utils import dropna
from ta.volatility import BollingerBands, AverageTrueRange
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator
import sys
sys.path.append('..')
from utils.config_loader import config, logger

class FeatureEngineer:
    """فئة لحساب المؤشرات الفنية وبناء الميزات"""
    
    def __init__(self):
        self.config = config
        self.logger = logger
        self.indicator_config = config.get('indicators', {})
    
    def calculate_rsi(self, df: pd.DataFrame, period: int = None) -> pd.DataFrame:
        """حساب مؤشر RSI"""
        if period is None:
            period = self.indicator_config.get('rsi', {}).get('period', 14)
        
        try:
            rsi_indicator = RSIIndicator(close=df['close'], window=period)
            df['rsi'] = rsi_indicator.rsi()
            self.logger.info(f"✅ تم حساب RSI (period={period})")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حساب RSI: {e}")
        
        return df
    
    def calculate_macd(self, df: pd.DataFrame) -> pd.DataFrame:
        """حساب مؤشر MACD"""
        macd_config = self.indicator_config.get('macd', {})
        fast = macd_config.get('fast_period', 12)
        slow = macd_config.get('slow_period', 26)
        signal = macd_config.get('signal_period', 9)
        
        try:
            macd = MACD(
                close=df['close'],
                window_slow=slow,
                window_fast=fast,
                window_sign=signal
            )
            
            df['macd'] = macd.macd()
            df['macd_signal'] = macd.macd_signal()
            df['macd_diff'] = macd.macd_diff()
            
            self.logger.info(f"✅ تم حساب MACD (fast={fast}, slow={slow}, signal={signal})")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حساب MACD: {e}")
        
        return df
    
    def calculate_ema(self, df: pd.DataFrame) -> pd.DataFrame:
        """حساب المتوسطات المتحركة الأسية (EMA)"""
        periods = self.indicator_config.get('ema', {}).get('periods', [9, 21, 50])
        
        try:
            for period in periods:
                ema = EMAIndicator(close=df['close'], window=period)
                df[f'ema_{period}'] = ema.ema_indicator()
            
            self.logger.info(f"✅ تم حساب EMA للفترات: {periods}")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حساب EMA: {e}")
        
        return df
    
    def calculate_bollinger_bands(self, df: pd.DataFrame) -> pd.DataFrame:
        """حساب نطاقات بولينجر"""
        bb_config = self.indicator_config.get('bollinger_bands', {})
        period = bb_config.get('period', 20)
        std_dev = bb_config.get('std_dev', 2)
        
        try:
            bollinger = BollingerBands(
                close=df['close'],
                window=period,
                window_dev=std_dev
            )
            
            df['bb_high'] = bollinger.bollinger_hband()
            df['bb_mid'] = bollinger.bollinger_mavg()
            df['bb_low'] = bollinger.bollinger_lband()
            df['bb_width'] = bollinger.bollinger_wband()
            df['bb_pband'] = bollinger.bollinger_pband()
            
            self.logger.info(f"✅ تم حساب Bollinger Bands (period={period}, std={std_dev})")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حساب Bollinger Bands: {e}")
        
        return df
    
    def calculate_atr(self, df: pd.DataFrame, period: int = None) -> pd.DataFrame:
        """حساب Average True Range"""
        if period is None:
            period = self.indicator_config.get('atr', {}).get('period', 14)
        
        try:
            atr = AverageTrueRange(
                high=df['high'],
                low=df['low'],
                close=df['close'],
                window=period
            )
            df['atr'] = atr.average_true_range()
            
            self.logger.info(f"✅ تم حساب ATR (period={period})")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حساب ATR: {e}")
        
        return df
    
    def calculate_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """حساب ميزات السعر الإضافية"""
        try:
            # نسبة التغير
            df['price_change'] = df['close'].pct_change()
            df['price_change_5'] = df['close'].pct_change(periods=5)
            df['price_change_10'] = df['close'].pct_change(periods=10)
            
            # نطاق السعر
            df['high_low_range'] = df['high'] - df['low']
            df['close_open_range'] = df['close'] - df['open']
            
            # متوسط السعر
            df['typical_price'] = (df['high'] + df['low'] + df['close']) / 3
            df['weighted_price'] = (df['high'] + df['low'] + 2*df['close']) / 4
            
            # الزخم
            df['momentum_5'] = df['close'] - df['close'].shift(5)
            df['momentum_10'] = df['close'] - df['close'].shift(10)
            
            # التقلب
            df['volatility_5'] = df['close'].rolling(window=5).std()
            df['volatility_10'] = df['close'].rolling(window=10).std()
            
            self.logger.info("✅ تم حساب ميزات السعر الإضافية")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حساب ميزات السعر: {e}")
        
        return df
    
    def calculate_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """حساب ميزات الحجم"""
        if 'volume' not in df.columns or df['volume'].sum() == 0:
            self.logger.warning("⚠️ بيانات الحجم غير متوفرة")
            return df
        
        try:
            # متوسط الحجم
            df['volume_ma_5'] = df['volume'].rolling(window=5).mean()
            df['volume_ma_10'] = df['volume'].rolling(window=10).mean()
            
            # نسبة الحجم
            df['volume_ratio'] = df['volume'] / df['volume_ma_10']
            
            # حجم مرجح بالسعر
            df['volume_price'] = df['volume'] * df['close']
            
            self.logger.info("✅ تم حساب ميزات الحجم")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حساب ميزات الحجم: {e}")
        
        return df
    
    def calculate_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """حساب جميع المؤشرات والميزات"""
        self.logger.info("🔄 بدء حساب جميع المؤشرات الفنية...")
        
        if df.empty:
            self.logger.error("❌ DataFrame فارغ")
            return df
        
        # التأكد من وجود الأعمدة المطلوبة
        required_columns = ['open', 'high', 'low', 'close']
        if not all(col in df.columns for col in required_columns):
            self.logger.error(f"❌ الأعمدة المطلوبة غير موجودة: {required_columns}")
            return df
        
        # حساب المؤشرات
        df = self.calculate_rsi(df)
        df = self.calculate_macd(df)
        df = self.calculate_ema(df)
        df = self.calculate_bollinger_bands(df)
        df = self.calculate_atr(df)
        df = self.calculate_price_features(df)
        df = self.calculate_volume_features(df)
        
        # إزالة القيم المفقودة
        initial_len = len(df)
        df = df.dropna()
        dropped = initial_len - len(df)
        
        if dropped > 0:
            self.logger.info(f"🗑️ تم حذف {dropped} صف يحتوي على قيم مفقودة")
        
        self.logger.info(f"✅ اكتملت جميع المؤشرات الفنية - البيانات النهائية: {len(df)} صف")
        
        return df
    
    def prepare_features_for_ml(self, df: pd.DataFrame) -> tuple:
        """تحضير الميزات للتعلم الآلي"""
        # إنشاء نسخة صريحة من DataFrame لتجنب SettingWithCopyWarning
        df = df.copy()
        
        # تحديد الميزات
        feature_columns = [
            'rsi', 'macd', 'macd_signal', 'macd_diff',
            'ema_9', 'ema_21', 'ema_50',
            'bb_high', 'bb_mid', 'bb_low', 'bb_width', 'bb_pband',
            'atr', 'price_change', 'price_change_5', 'price_change_10',
            'high_low_range', 'close_open_range',
            'momentum_5', 'momentum_10',
            'volatility_5', 'volatility_10'
        ]
        
        # تصفية الميزات الموجودة فقط
        available_features = [col for col in feature_columns if col in df.columns]
        
        if not available_features:
            self.logger.error("❌ لا توجد ميزات متاحة")
            return None, None
        
        X = df[available_features].values
        
        # إنشاء الهدف (1 = صعود، 0 = هبوط)
        if 'close' in df.columns:
            df['target'] = (df['close'].shift(-1) > df['close']).astype(int)
            y = df['target'].iloc[:-1].values
            X = X[:-1]
        else:
            y = None
        
        self.logger.info(f"📊 تم تحضير {len(available_features)} ميزة للتعلم الآلي")
        self.logger.info(f"   الميزات: {', '.join(available_features[:5])}...")
        
        return X, y

# دالة مساعدة للاختبار
def main():
    import asyncio
    import sys
    sys.path.append('..')
    from data_pipeline.data_collector import ForexDataCollector
    
    async def test():
        # جمع البيانات
        collector = ForexDataCollector()
        pair = "EUR/USD"
        df = await collector.collect_all_data(pair)
        collector.close()
        
        if df.empty:
            print("❌ لم يتم جمع أي بيانات")
            return
        
        # حساب المؤشرات
        engineer = FeatureEngineer()
        df_with_features = engineer.calculate_all_features(df)
        
        print(f"\n✅ عدد الصفوف: {len(df_with_features)}")
        print(f"✅ عدد الأعمدة: {len(df_with_features.columns)}")
        print(f"\nأول 5 صفوف:")
        print(df_with_features.head())
        
        # تحضير للتعلم الآلي
        X, y = engineer.prepare_features_for_ml(df_with_features)
        if X is not None:
            print(f"\n✅ شكل البيانات: X={X.shape}, y={y.shape if y is not None else None}")
    
    asyncio.run(test())

if __name__ == "__main__":
    main()
