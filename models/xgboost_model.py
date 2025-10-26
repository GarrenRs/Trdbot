"""
نموذج XGBoost للتنبؤ باتجاه السوق
"""
import numpy as np
import pickle
import os
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report
import xgboost as xgb
import sys
sys.path.append('..')
from utils.config_loader import config, logger
import pandas as pd # استيراد pandas

class XGBoostPredictor:
    """فئة للتنبؤ باستخدام XGBoost"""

    def __init__(self, model_path: str = "xgboost_forex_model.pkl"):
        self.config = config
        self.logger = logger
        self.model_path = model_path
        self.scaler_path = model_path.replace('.pkl', '_scaler.pkl')

        xgb_config = config.get('models.xgboost', {})
        self.params = {
            'max_depth': xgb_config.get('max_depth', 6),
            'learning_rate': xgb_config.get('learning_rate', 0.1),
            'n_estimators': xgb_config.get('n_estimators', 100),
            'objective': 'binary:logistic',
            'eval_metric': 'logloss',
            'random_state': 42
        }

        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False

        # تحميل النموذج إذا كان موجوداً
        self.load_model()

    def train(self, X: pd.DataFrame, y: pd.Series = None):
        """
        تدريب النموذج

        Args:
            X: البيانات التدريبية (الميزات)
            y: التسميات (اختياري - سيتم توليدها تلقائياً إذا لم توجد)
        """
        try:
            self.logger.info(f"🎓 بدء تدريب XGBoost بـ {len(X)} عينة...")

            # إذا لم يتم توفير y، نولدها بناءً على حركة السعر
            if y is None:
                if 'close' not in X.columns:
                    raise ValueError("يجب توفير عمود 'close' لتوليد التسميات")

                # حساب التغير في السعر
                price_change = X['close'].pct_change()

                # توليد التسميات: 1 للصعود، 0 للنزول
                y = (price_change > 0).astype(int)

                # إزالة القيم المفقودة
                valid_idx = ~y.isna()
                X = X[valid_idx]
                y = y[valid_idx]

                self.logger.info(f"📊 تم توليد {len(y)} تسمية تلقائياً")

            # تقسيم البيانات
            # التحقق من أن لدينا بيانات كافية بعد إزالة القيم المفقودة
            if len(X) < 2 or len(y) < 2:
                self.logger.error("❌ بيانات غير كافية للتدريب بعد معالجة القيم المفقودة.")
                return 0.0

            # تأكد من أن test_size لا يتجاوز نصف البيانات المتاحة
            test_size_actual = min(0.2, len(y) * 0.4) # استخدام 20% أو 40% من البيانات إذا كانت أقل بكثير

            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size_actual, random_state=42, stratify=y
            )

            # التحقق من أن مجموعات التدريب والاختبار ليست فارغة
            if len(X_train) == 0 or len(X_test) == 0:
                self.logger.error("❌ فشل تقسيم البيانات إلى مجموعات تدريب واختبار.")
                return 0.0

            # تطبيع البيانات
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)

            # إنشاء وتدريب النموذج
            self.model = xgb.XGBClassifier(**self.params)

            # التحقق من أن y_train و y_test تحتويان على كلا الفئتين
            if len(np.unique(y_train)) < 2 or len(np.unique(y_test)) < 2:
                self.logger.warning("⚠️ قد تكون إحدى الفئات مفقودة في مجموعات التدريب أو الاختبار.")
                # يمكن إضافة منطق هنا لمعالجة هذه الحالة إذا لزم الأمر، مثل استخدام تقنيات إعادة التوازن

            self.model.fit(
                X_train_scaled, y_train,
                eval_set=[(X_test_scaled, y_test)],
                verbose=False
            )

            # تقييم النموذج
            y_pred = self.model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)

            # حفظ النموذج
            self.save_model()

            self.is_trained = True
            self.logger.info(f"✅ تم تدريب XGBoost بنجاح - الدقة: {accuracy:.2%}")
            self.logger.debug(f"\n{classification_report(y_test, y_pred)}")

            return accuracy

        except ValueError as ve:
            self.logger.error(f"❌ خطأ في قيمة بيانات التدريب: {ve}")
            return 0.0
        except Exception as e:
            self.logger.error(f"❌ خطأ في تدريب XGBoost: {e}", exc_info=True)
            return 0.0

    def predict(self, features: np.ndarray) -> dict:
        """التنبؤ بالاتجاه"""
        if self.model is None or not self.is_trained:
            self.logger.warning("⚠️ النموذج غير مدرب، لا يمكن التنبؤ.")
            return {'direction': 'neutral', 'confidence': 0.0}

        try:
            # التأكد من أن X هي مصفوفة numpy أو DataFrame
            if isinstance(features, pd.DataFrame):
                X_np = features.values
            elif isinstance(features, np.ndarray):
                X_np = features
            else:
                try:
                    X_np = np.array(features)
                except Exception as e:
                    self.logger.error(f"❌ خطأ في تحويل المدخلات إلى numpy array: {e}")
                    return {'direction': 'neutral', 'confidence': 0.0}

            # التأكد من أن شكل المدخلات صحيح
            expected_features = self.scaler.n_features_in_ if hasattr(self.scaler, 'n_features_in_') else None
            if expected_features is not None:
                if X_np.ndim == 1 and X_np.shape[0] == expected_features:
                    X_np = X_np.reshape(1, -1)
                elif X_np.ndim == 1: # إذا كان متجه واحد ولكن بأبعاد خاطئة
                    raise ValueError(f"عدد الميزات المدخلة ({X_np.shape[0]}) لا يتطابق مع عدد الميزات المتوقع ({expected_features})")
                elif X_np.ndim > 1 and X_np.shape[1] != expected_features: # إذا كان مصفوفة بأبعاد خاطئة
                     raise ValueError(f"عدد الميزات في المدخلات ({X_np.shape[1]}) لا يتطابق مع عدد الميزات المتوقع ({expected_features})")
                elif X_np.ndim == 0: # إذا كان قيمة واحدة
                     raise ValueError("المدخلات يجب أن تكون مصفوفة أو متجه.")

            # تطبيع البيانات
            X_scaled = self.scaler.transform(X_np)

            # التنبؤ
            prediction = self.model.predict(X_scaled)
            probability = self.model.predict_proba(X_scaled)

            # التعامل مع النتائج سواء كانت لعينة واحدة أو عدة عينات
            if prediction.ndim == 0: # حالة عينة واحدة
                prediction_val = prediction.item()
                probability_vals = probability[0]
            else: # حالة عينات متعددة، نأخذ تنبؤات وأحتمالات أول عينة
                prediction_val = prediction[0]
                probability_vals = probability[0]

            confidence = max(probability_vals)
            direction = 'up' if prediction_val == 1 else 'down'

            self.logger.info(f"📊 XGBoost التفصيل: prediction={prediction_val}, proba_down={probability_vals[0]:.3f}, proba_up={probability_vals[1]:.3f}")
            self.logger.debug(f"XGBoost prediction: {direction} ({confidence:.2%})")

            return {
                'direction': direction,
                'confidence': float(confidence),
                'probabilities': {
                    'down': float(probability_vals[0]),
                    'up': float(probability_vals[1])
                }
            }

        except ValueError as ve:
            self.logger.error(f"❌ خطأ في قيمة بيانات التنبؤ: {ve}")
            return {'direction': 'neutral', 'confidence': 0.0}
        except Exception as e:
            self.logger.error(f"❌ خطأ في التنبؤ XGBoost: {e}", exc_info=True)
            return {'direction': 'neutral', 'confidence': 0.0}

    def save_model(self):
        """حفظ النموذج"""
        if self.model is None:
            self.logger.warning("⚠️ لا يوجد نموذج لحفظه.")
            return

        try:
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)

            with open(self.scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)

            self.logger.info(f"💾 تم حفظ نموذج XGBoost و Scaler في {self.model_path}")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حفظ النموذج أو Scaler: {e}", exc_info=True)

    def load_model(self):
        """تحميل النموذج المحفوظ"""
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            try:
                with open(self.model_path, 'rb') as f:
                    self.model = pickle.load(f)

                with open(self.scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)

                # التحقق من أن النموذج تم تحميله بنجاح وأن scaler لديه n_features_in_
                if self.model is not None and hasattr(self.scaler, 'n_features_in_'):
                    self.is_trained = True
                    self.logger.info(f"✅ تم تحميل نموذج XGBoost و Scaler من {self.model_path}")
                else:
                    self.logger.error("❌ فشل تحميل النموذج أو Scaler بشكل صحيح.")
                    self.is_trained = False
                    # في حالة فشل التحميل، قم بتعيين النموذج والـ scaler إلى None
                    self.model = None
                    self.scaler = StandardScaler() # إعادة تهيئة الـ scaler

            except (pickle.UnpicklingError, EOFError, FileNotFoundError, AttributeError, Exception) as e:
                self.logger.error(f"❌ خطأ في تحميل النموذج أو Scaler: {e}", exc_info=True)
                self.is_trained = False
                # في حالة حدوث خطأ أثناء التحميل، تأكد من إعادة تهيئة النموذج والـ scaler
                self.model = None
                self.scaler = StandardScaler()
        else:
            self.logger.info("ℹ️ لم يتم العثور على نموذج XGBoost أو Scaler محفوظ - سيتم التدريب عند الحاجة")
            self.is_trained = False
            self.model = None # تأكد من أن النموذج فارغ إذا لم يتم تحميله
            self.scaler = StandardScaler() # تهيئة scaler جديد

    def get_feature_importance(self) -> dict:
        """الحصول على أهمية الميزات"""
        if not self.is_trained or self.model is None:
            self.logger.warning("⚠️ النموذج غير مدرب أو لم يتم تحميله، لا يمكن الحصول على أهمية الميزات.")
            return {}

        try:
            importance = self.model.feature_importances_
            # قد تحتاج إلى ربط هذه الأهميات بأسماء الميزات إذا كانت متوفرة
            return dict(enumerate(importance))
        except AttributeError:
             self.logger.error("❌ لا يبدو أن النموذج يحتوي على 'feature_importances_'. قد لا يكون نموذج XGBoost.")
             return {}
        except Exception as e:
            self.logger.error(f"❌ خطأ في الحصول على أهمية الميزات: {e}", exc_info=True)
            return {}

# دالة مساعدة للاختبار
def main():
    # بيانات تجريبية
    np.random.seed(42)
    # زيادة عدد الميزات ليكون أكثر واقعية
    X_np = np.random.randn(1000, 20)
    # تغيير بسيط في توليد y لجعله يعتمد على أكثر من ميزتين
    y_np = (X_np[:, 0]*0.5 + X_np[:, 1]*0.3 + np.random.randn(1000) * 0.2 > 0).astype(int)

    # تحويل البيانات إلى DataFrame و Series لكي تتوافق مع التعديل الجديد في دالة train
    X_df = pd.DataFrame(X_np, columns=[f'feature_{i}' for i in range(X_np.shape[1])])
    # إضافة عمود 'close' وهمي لغرض الاختبار (حيث أن train() يتوقع وجوده إذا لم يتم توفير y)
    X_df['close'] = X_np[:, 0] # افتراض أن الميزة الأولى تمثل سعر الإغلاق تقريباً
    y_series = pd.Series(y_np)

    # إنشاء وتدريب النموذج
    predictor = XGBoostPredictor()
    accuracy = predictor.train(X_df, y_series)

    print(f"\n✅ دقة النموذج: {accuracy:.2%}")

    # تجربة التنبؤ
    X_new_np = np.random.randn(20)
    X_new_df = pd.DataFrame([X_new_np], columns=[f'feature_{i}' for i in range(X_np.shape[1])])
    X_new_df['close'] = X_new_np[0] # إضافة عمود 'close' وهمي للتنبؤ

    # يجب أن يعمل predict الآن مع DataFrame أو numpy array
    # سنختبر مع numpy array أولاً
    result_np = predictor.predict(X_new_np)
    print(f"\n🔮 التنبؤ (من numpy array): {result_np}")

    # سنختبر مع DataFrame أيضاً
    result_df = predictor.predict(X_new_df)
    print(f"\n🔮 التنبؤ (من DataFrame): {result_df}")

    # اختبار التنبؤ بدون تدريب
    print("\n--- اختبار التنبؤ بدون تدريب ---")
    # استخدام مسار غير موجود لضمان عدم تحميل نموذج موجود
    predictor_untrained = XGBoostPredictor(model_path="non_existent_model.pkl")
    result_untrained = predictor_untrained.predict(X_new_np)
    print(f"🔮 التنبؤ (نموذج غير مدرب): {result_untrained}")

    # اختبار التدريب بدون توفير y (يجب أن يولدها تلقائياً)
    print("\n--- اختبار التدريب بدون y ---")
    # نحتاج إلى بيانات جديدة لضمان عدم استخدام النموذج المدرب سابقًا
    X_train_no_y_np = np.random.randn(500, 20)
    X_train_no_y_df = pd.DataFrame(X_train_no_y_np, columns=[f'feature_{i}' for i in range(X_train_no_y_np.shape[1])])
    X_train_no_y_df['close'] = X_train_no_y_np[:, 0] # إضافة عمود 'close'
    predictor_no_y = XGBoostPredictor() # استخدم مسار نموذج افتراضي أو مختلف
    accuracy_no_y = predictor_no_y.train(X_train_no_y_df)
    print(f"✅ دقة النموذج المدرب بدون y: {accuracy_no_y:.2%}")
    if accuracy_no_y > 0:
        # التنبؤ بأول عينة، وتحويلها إلى numpy array إذا لزم الأمر
        first_sample = X_train_no_y_df.iloc[0]
        if isinstance(first_sample, pd.Series):
            result_no_y = predictor_no_y.predict(first_sample.values)
        else:
            result_no_y = predictor_no_y.predict(first_sample)

        print(f"🔮 التنبؤ (بعد التدريب بدون y): {result_no_y}")


if __name__ == "__main__":
    main()