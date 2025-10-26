"""
التكامل مع Gemini AI لتحليل بيانات الفوركس
"""
import google.generativeai as genai
import json
import sys
sys.path.append('..')
from utils.config_loader import config, logger

class GeminiAnalyzer:
    """فئة للتحليل باستخدام Gemini AI"""
    
    def __init__(self):
        self.config = config
        self.logger = logger
        self.api_key = config.get_api_keys().get('gemini_api_key')
        
        if not self.api_key:
            self.logger.error("❌ GEMINI_API_KEY غير موجود")
            self.model = None
            return
        
        # إعداد Gemini
        genai.configure(api_key=self.api_key)
        
        model_config = config.get('models.gemini', {})
        model_name = model_config.get('model', 'gemini-pro')
        
        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config={
                'temperature': model_config.get('temperature', 0.3),
                'max_output_tokens': model_config.get('max_tokens', 2048),
            }
        )
        
        self.logger.info(f"✅ تم تكوين Gemini AI ({model_name})")
    
    def analyze_market_data(self, features_dict: dict, pair: str) -> dict:
        """تحليل بيانات السوق باستخدام Gemini"""
        if not self.model:
            return {'direction': 'neutral', 'confidence': 0.0, 'reasoning': 'Gemini غير متاح'}
        
        try:
            prompt = self._create_analysis_prompt(features_dict, pair)
            
            self.logger.info(f"🤖 إرسال طلب تحليل إلى Gemini لـ {pair}...")
            response = self.model.generate_content(prompt)
            
            # استخراج النتيجة
            result = self._parse_gemini_response(response.text)
            
            self.logger.info(f"✅ تحليل Gemini: {result['direction']} (ثقة: {result['confidence']:.2%})")
            return result
            
        except Exception as e:
            self.logger.error(f"❌ خطأ في Gemini analysis: {e}")
            return {'direction': 'neutral', 'confidence': 0.0, 'reasoning': str(e)}
    
    def _create_analysis_prompt(self, features: dict, pair: str) -> str:
        """إنشاء البرومبت للتحليل"""
        prompt = f"""
أنت خبير في تحليل أسواق الفوركس. قم بتحليل البيانات التالية للزوج {pair} وحدد الاتجاه المتوقع خلال الدقائق القادمة (1-15 دقيقة).

**البيانات الفنية:**

**مؤشرات الزخم:**
- RSI: {features.get('rsi', 'N/A')}
- MACD: {features.get('macd', 'N/A')}
- MACD Signal: {features.get('macd_signal', 'N/A')}
- MACD Diff: {features.get('macd_diff', 'N/A')}

**المتوسطات المتحركة:**
- EMA 9: {features.get('ema_9', 'N/A')}
- EMA 21: {features.get('ema_21', 'N/A')}
- EMA 50: {features.get('ema_50', 'N/A')}

**نطاقات بولينجر:**
- BB High: {features.get('bb_high', 'N/A')}
- BB Mid: {features.get('bb_mid', 'N/A')}
- BB Low: {features.get('bb_low', 'N/A')}
- BB Width: {features.get('bb_width', 'N/A')}

**التقلب:**
- ATR: {features.get('atr', 'N/A')}
- Volatility (5): {features.get('volatility_5', 'N/A')}
- Volatility (10): {features.get('volatility_10', 'N/A')}

**حركة السعر:**
- Price Change: {features.get('price_change', 'N/A')}
- Momentum (5): {features.get('momentum_5', 'N/A')}
- Momentum (10): {features.get('momentum_10', 'N/A')}

**المطلوب:**
قدم تحليلك بتنسيق JSON صارم كالتالي:
{{
  "direction": "up" أو "down" أو "neutral",
  "confidence": رقم بين 0 و 1,
  "reasoning": "تفسير قصير ومختصر للقرار (جملة واحدة)",
  "timeframe": رقم بين 1 و 15 (الدقائق المتوقعة)
}}

**ملاحظات مهمة:**
1. استخدم JSON فقط في الرد - لا تضف نصوص إضافية
2. "up" تعني توقع صعود السعر
3. "down" تعني توقع هبوط السعر
4. "neutral" تعني عدم وجود إشارة واضحة
5. confidence يجب أن يكون بين 0.0 و 1.0
6. لا تقبل إشارة إذا كانت الثقة أقل من 0.75
"""
        return prompt
    
    def _parse_gemini_response(self, response_text: str) -> dict:
        """استخراج JSON من رد Gemini"""
        try:
            # محاولة استخراج JSON من الرد
            response_text = response_text.strip()
            
            # إزالة markdown code blocks إذا وجدت
            if response_text.startswith('```'):
                lines = response_text.split('\n')
                response_text = '\n'.join(lines[1:-1]) if len(lines) > 2 else response_text
                response_text = response_text.replace('```json', '').replace('```', '')
            
            result = json.loads(response_text.strip())
            
            # التحقق من الصحة
            if 'direction' not in result:
                result['direction'] = 'neutral'
            if 'confidence' not in result:
                result['confidence'] = 0.5
            if 'reasoning' not in result:
                result['reasoning'] = 'تحليل عام'
            if 'timeframe' not in result:
                result['timeframe'] = 5
            
            # تطبيع القيم
            result['confidence'] = max(0.0, min(1.0, float(result['confidence'])))
            result['direction'] = str(result['direction']).lower()
            
            if result['direction'] not in ['up', 'down', 'neutral']:
                result['direction'] = 'neutral'
            
            return result
            
        except json.JSONDecodeError as e:
            self.logger.error(f"❌ خطأ في تحليل JSON من Gemini: {e}")
            self.logger.debug(f"Response text: {response_text}")
            
            # محاولة استخراج المعلومات يدوياً
            direction = 'neutral'
            confidence = 0.5
            
            text_lower = response_text.lower()
            if 'up' in text_lower or 'صعود' in text_lower or 'شراء' in text_lower:
                direction = 'up'
                confidence = 0.7
            elif 'down' in text_lower or 'هبوط' in text_lower or 'بيع' in text_lower:
                direction = 'down'
                confidence = 0.7
            
            return {
                'direction': direction,
                'confidence': confidence,
                'reasoning': 'تم استخراج التحليل يدوياً',
                'timeframe': 5
            }
    
    def get_risk_assessment(self, features: dict) -> dict:
        """تقييم المخاطر بناءً على التقلب"""
        atr = features.get('atr', 0)
        volatility = features.get('volatility_10', 0)
        bb_width = features.get('bb_width', 0)
        
        # تقييم مستوى المخاطر
        risk_score = 0
        
        # التقلب العالي = مخاطر عالية
        if atr > 0.001:
            risk_score += 1
        if volatility > 0.002:
            risk_score += 1
        if bb_width > 0.01:
            risk_score += 1
        
        risk_level = 'low'
        if risk_score >= 2:
            risk_level = 'high'
        elif risk_score == 1:
            risk_level = 'medium'
        
        return {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'atr': atr,
            'volatility': volatility
        }

# دالة مساعدة للاختبار
def main():
    analyzer = GeminiAnalyzer()
    
    # بيانات تجريبية
    test_features = {
        'rsi': 65.5,
        'macd': 0.0012,
        'macd_signal': 0.0010,
        'macd_diff': 0.0002,
        'ema_9': 1.0850,
        'ema_21': 1.0840,
        'ema_50': 1.0830,
        'bb_high': 1.0860,
        'bb_mid': 1.0850,
        'bb_low': 1.0840,
        'bb_width': 0.0020,
        'atr': 0.0005,
        'volatility_5': 0.0003,
        'volatility_10': 0.0004,
        'price_change': 0.0002,
        'momentum_5': 0.0010,
        'momentum_10': 0.0015,
    }
    
    result = analyzer.analyze_market_data(test_features, "EUR/USD")
    print(f"\n✅ نتيجة التحليل:")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    risk = analyzer.get_risk_assessment(test_features)
    print(f"\n⚠️ تقييم المخاطر:")
    print(json.dumps(risk, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
