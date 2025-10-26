"""
نظام Ensemble يجمع بين Gemini AI، XGBoost، وLSTM
"""
import numpy as np
from typing import Dict, List
import sys
sys.path.append('..')
from utils.config_loader import config, logger
from models.gemini_integration import GeminiAnalyzer
from models.xgboost_model import XGBoostPredictor
from models.lstm_model import LSTMPredictor

class EnsemblePredictor:
    """فئة للجمع بين عدة نماذج للحصول على تنبؤ أفضل"""

    def __init__(self):
        self.config = config
        self.logger = logger

        # إنشاء النماذج المشتركة
        self.gemini = GeminiAnalyzer()
        self.xgboost = XGBoostPredictor()
        
        # نماذج LSTM منفصلة لكل زوج (سيتم إنشاؤها عند الحاجة)
        self.lstm_models = {}

        # الأوزان لكل نموذج
        self.weights = {
            'gemini': 0.4,
            'xgboost': 0.35,
            'lstm': 0.25
        }

        self.min_confidence = config.get('trading.min_confidence', 0.75)
        self.min_agreement = config.get('trading.min_model_agreement', 2)

        self.logger.info("✅ تم إنشاء Ensemble Predictor")
    
    def get_lstm_for_pair(self, pair: str) -> LSTMPredictor:
        """الحصول على نموذج LSTM للزوج المحدد (أو إنشاؤه)"""
        if pair not in self.lstm_models:
            self.logger.info(f"🔧 إنشاء نموذج LSTM جديد لـ {pair}")
            self.lstm_models[pair] = LSTMPredictor(pair=pair)
        return self.lstm_models[pair]

    def predict(self, features_dict: Dict, features_array: np.ndarray, pair: str, full_data: np.ndarray = None) -> Dict:
        """
        التنبؤ باستخدام جميع النماذج

        Args:
            features_dict: قاموس الميزات لـ Gemini
            features_array: مصفوفة الميزات (صف واحد) لـ XGBoost
            pair: الزوج المراد التحليل
            full_data: البيانات الكاملة لـ LSTM (اختياري)

        Returns:
            dict: نتيجة التنبؤ النهائية
        """
        self.logger.info(f"🤖 بدء Ensemble prediction لـ {pair}...")

        predictions = {}

        # الحصول على تنبؤات من جميع النماذج
        self.logger.info(f"🔍 تنبؤ Gemini...")
        predictions['gemini'] = self.gemini.analyze_market_data(features_dict, pair)
        self.logger.info(f"   → Gemini: {predictions['gemini']['direction']} ({predictions['gemini']['confidence']:.2%})")
        
        self.logger.info(f"🔍 تنبؤ XGBoost...")
        predictions['xgboost'] = self.xgboost.predict(features_array)
        self.logger.info(f"   → XGBoost: {predictions['xgboost']['direction']} ({predictions['xgboost']['confidence']:.2%})")
        
        # الحصول على نموذج LSTM الخاص بهذا الزوج
        lstm_model = self.get_lstm_for_pair(pair)
        
        # تمرير آخر 60 صف فقط لـ LSTM (أو كل البيانات إذا كانت أقل)
        if full_data is not None:
            seq_length = lstm_model.sequence_length
            lstm_data = full_data[-seq_length:] if len(full_data) >= seq_length else full_data
        else:
            lstm_data = features_array
        
        self.logger.info(f"🔍 تنبؤ LSTM ({pair}) (بيانات: {len(lstm_data)} صف من أصل {len(full_data) if full_data is not None else 1})...")
        predictions['lstm'] = lstm_model.predict(lstm_data)
        self.logger.info(f"   → LSTM ({pair}): {predictions['lstm']['direction']} ({predictions['lstm']['confidence']:.2%})")

        # تحليل النتائج
        result = self._ensemble_vote(predictions, pair)

        self.logger.info(f"✅ Ensemble نتيجة: {result['direction']} (ثقة: {result['confidence']:.2%}, اتفاق: {result['agreement']}/3)")

        return result

    def _ensemble_vote(self, predictions: Dict, pair: str) -> Dict:
        """التصويت بين النماذج"""
        # حساب الأصوات
        votes = {'up': 0, 'down': 0, 'neutral': 0}
        confidences = {'up': [], 'down': [], 'neutral': []}

        for model_name, pred in predictions.items():
            direction = pred.get('direction', 'neutral')
            confidence = pred.get('confidence', 0.0)
            weight = self.weights.get(model_name, 1.0)

            # تسجيل الصوت
            votes[direction] += weight
            confidences[direction].append(confidence * weight)

            self.logger.debug(f"  {model_name}: {direction} ({confidence:.2%})")

        # تحديد الاتجاه النهائي
        final_direction = max(votes, key=votes.get)

        # حساب الثقة المرجحة
        if confidences[final_direction]:
            final_confidence = sum(confidences[final_direction]) / sum(self.weights.values())
        else:
            final_confidence = 0.0

        # حساب عدد النماذج المتفقة
        agreement_count = sum(1 for pred in predictions.values() if pred.get('direction') == final_direction)

        # التحقق من شروط القبول
        is_valid = (
            final_confidence >= self.min_confidence and
            agreement_count >= self.min_agreement and
            final_direction != 'neutral'
        )

        return {
            'pair': pair,
            'direction': final_direction if is_valid else 'neutral',
            'confidence': final_confidence,
            'agreement': agreement_count,
            'models_predictions': predictions,
            'is_valid': is_valid,
            'reason': self._get_rejection_reason(final_confidence, agreement_count, final_direction) if not is_valid else 'valid'
        }

    def _get_rejection_reason(self, confidence: float, agreement: int, direction: str) -> str:
        """الحصول على سبب رفض الإشارة"""
        reasons = []

        if confidence < self.min_confidence:
            reasons.append(f"ثقة منخفضة ({confidence:.1%} < {self.min_confidence:.1%})")

        if agreement < self.min_agreement:
            reasons.append(f"اتفاق منخفض ({agreement} < {self.min_agreement} نماذج)")

        if direction == 'neutral':
            reasons.append("اتجاه محايد")

        return " | ".join(reasons) if reasons else "غير محدد"

    def get_detailed_analysis(self, predictions: Dict) -> str:
        """الحصول على تحليل مفصل نصي"""
        lines = ["📊 **تحليل مفصل:**\n"]

        for model_name, pred in predictions.items():
            direction = pred.get('direction', 'neutral')
            confidence = pred.get('confidence', 0.0)

            emoji = "🔺" if direction == 'up' else "🔻" if direction == 'down' else "➖"

            lines.append(f"{emoji} **{model_name.upper()}**: {direction} ({confidence:.1%})")

            # إضافة تفاصيل إضافية
            if 'reasoning' in pred:
                lines.append(f"   ↳ {pred['reasoning']}")

        return "\n".join(lines)

    def calculate_risk_reward(self, atr: float, direction: str) -> Dict:
        """حساب Stop Loss و Take Profit بناءً على ATR"""
        # استخدام ATR لتحديد المستويات
        sl_pips = config.get('trading.stop_loss_pips', 10)
        tp_pips = config.get('trading.take_profit_pips', 20)

        # تعديل بناءً على التقلب
        if atr > 0:
            volatility_multiplier = min(max(atr * 10000, 0.5), 2.0)  # تحويل إلى pips
            sl_pips = int(sl_pips * volatility_multiplier)
            tp_pips = int(tp_pips * volatility_multiplier)

        return {
            'stop_loss_pips': sl_pips,
            'take_profit_pips': tp_pips,
            'risk_reward_ratio': tp_pips / sl_pips if sl_pips > 0 else 2.0
        }

# دالة مساعدة للاختبار
def main():
    ensemble = EnsemblePredictor()

    # بيانات تجريبية
    features_dict = {
        'rsi': 68.5,
        'macd': 0.0015,
        'macd_signal': 0.0012,
        'macd_diff': 0.0003,
        'ema_9': 1.0855,
        'ema_21': 1.0845,
        'ema_50': 1.0835,
        'bb_high': 1.0865,
        'bb_mid': 1.0855,
        'bb_low': 1.0845,
        'bb_width': 0.0020,
        'atr': 0.0006,
        'volatility_5': 0.0004,
        'volatility_10': 0.0005,
        'price_change': 0.0003,
        'momentum_5': 0.0012,
        'momentum_10': 0.0018,
    }

    features_array = np.array([v for v in features_dict.values()])

    # التنبؤ
    result = ensemble.predict(features_dict, features_array, "EUR/USD")

    print(f"\n{'='*50}")
    print(f"نتيجة Ensemble:")
    print(f"  الاتجاه: {result['direction']}")
    print(f"  الثقة: {result['confidence']:.2%}")
    print(f"  الاتفاق: {result['agreement']}/3 نماذج")
    print(f"  صالح: {'✅' if result['is_valid'] else '❌'}")
    if not result['is_valid']:
        print(f"  السبب: {result['reason']}")
    print(f"{'='*50}\n")

    # تحليل مفصل
    analysis = ensemble.get_detailed_analysis(result['models_predictions'])
    print(analysis)

    # حساب Risk/Reward
    rr = ensemble.calculate_risk_reward(features_dict['atr'], result['direction'])
    print(f"\n💰 إدارة المخاطر:")
    print(f"  Stop Loss: {rr['stop_loss_pips']} pips")
    print(f"  Take Profit: {rr['take_profit_pips']} pips")
    print(f"  Risk/Reward: 1:{rr['risk_reward_ratio']:.1f}")

if __name__ == "__main__":
    main()