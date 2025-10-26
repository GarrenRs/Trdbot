"""
نموذج LSTM للتنبؤ بالسلاسل الزمنية
"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import pickle
import os
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
import sys
sys.path.append('..')
from utils.config_loader import config, logger

class LSTMModel(nn.Module):
    """شبكة LSTM للتنبؤ"""

    def __init__(self, input_size, hidden_size=128, num_layers=2, dropout=0.2):
        super(LSTMModel, self).__init__()

        self.hidden_size = hidden_size
        self.num_layers = num_layers

        # بناء نموذج LSTM محسّن ضد overfitting
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=dropout if num_layers > 1 else 0)
        self.dropout1 = nn.Dropout(0.3)
        self.fc1 = nn.Linear(hidden_size, 64)
        self.dropout2 = nn.Dropout(0.3)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(64, 2)


    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """التمرير الأمامي مع dropout متعدد"""
        lstm_out, _ = self.lstm(x)
        last_out = lstm_out[:, -1, :]
        out = self.dropout1(last_out)
        out = self.fc1(out)
        out = self.relu(out)
        out = self.dropout2(out)
        out = self.fc2(out)
        return out

class LSTMPredictor:
    """فئة للتنبؤ باستخدام LSTM"""

    def __init__(self, model_path: str = "lstm_forex_model.pth", pair: str = "EUR/USD"):
        self.config = config
        self.logger = logger
        self.pair = pair.replace('/', '_')  # EUR/USD -> EUR_USD
        
        # مسارات منفصلة لكل زوج
        base_path = model_path.replace('.pth', '')
        self.model_path = f"{base_path}_{self.pair}.pth"
        self.scaler_path = self.model_path.replace('.pth', '_scaler.pkl')

        lstm_config = config.get('models.lstm', {})
        self.sequence_length = lstm_config.get('sequence_length', 60)
        self.hidden_size = lstm_config.get('hidden_size', 128)
        self.num_layers = lstm_config.get('num_layers', 2)
        self.dropout = lstm_config.get('dropout', 0.2)
        self.is_trained = False

        self.model = None
        self.scaler = MinMaxScaler()
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        self.logger.info(f"🔧 جهاز LSTM ({self.pair}): {self.device}")

        self.load_model()

    def create_sequences(self, features: np.ndarray, prices: np.ndarray, seq_length: int):
        """
        إنشاء sequences للتدريب
        
        Args:
            features: المؤشرات الفنية (scaled)
            prices: أسعار الإغلاق الحقيقية (unscaled)
            seq_length: طول sequence
        """
        X, y = [], []

        for i in range(len(features) - seq_length):
            X.append(features[i:i + seq_length])
            # الهدف: هل السعر سيرتفع في الخطوة التالية؟
            future_price = prices[i + seq_length]
            current_price = prices[i + seq_length - 1]
            y.append(1 if future_price > current_price else 0)

        return np.array(X), np.array(y)

    def train(self, X: np.ndarray, y: np.ndarray = None, prices: np.ndarray = None, epochs: int = 50, batch_size: int = 32):
        """
        تدريب النموذج مع validation split وearly stopping
        
        Args:
            X: المؤشرات الفنية
            y: (غير مستخدم - للتوافق)
            prices: أسعار الإغلاق الحقيقية
            epochs: عدد epochs
            batch_size: حجم batch
        """
        self.logger.info(f"🎯 بدء تدريب LSTM لـ {self.pair}...")

        try:
            if X.ndim == 3:
                self.logger.warning(f"⚠️ البيانات ثلاثية الأبعاد {X.shape}، سيتم أخذ البُعد الأول فقط")
                X = X[0] if X.shape[0] == 1 else X.reshape(-1, X.shape[-1])

            if prices is None:
                self.logger.error("❌ يجب تمرير أسعار الإغلاق الحقيقية!")
                return 0.0

            # تقسيم البيانات إلى train/validation زمنياً
            split_idx = int(len(X) * 0.8)
            X_train, X_val = X[:split_idx], X[split_idx:]
            prices_train, prices_val = prices[:split_idx], prices[split_idx:]

            # تطبيع البيانات (فقط على train!)
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_val_scaled = self.scaler.transform(X_val)

            # إنشاء sequences مع الأسعار الحقيقية
            X_seq_train, y_seq_train = self.create_sequences(X_train_scaled, prices_train, self.sequence_length)
            X_seq_val, y_seq_val = self.create_sequences(X_val_scaled, prices_val, self.sequence_length)

            if len(X_seq_train) == 0:
                self.logger.error("❌ البيانات قصيرة جداً لإنشاء sequences")
                return 0.0

            self.logger.info(f"📊 تقسيم البيانات: Train={len(X_seq_train)}, Val={len(X_seq_val)}")

            # تحويل إلى tensors
            X_train_tensor = torch.FloatTensor(X_seq_train).to(self.device)
            y_train_tensor = torch.LongTensor(y_seq_train).to(self.device)
            X_val_tensor = torch.FloatTensor(X_seq_val).to(self.device)
            y_val_tensor = torch.LongTensor(y_seq_val).to(self.device)

            # إنشاء النموذج
            input_size = X_seq_train.shape[2]
            self.model = LSTMModel(
                input_size=input_size,
                hidden_size=self.hidden_size,
                num_layers=self.num_layers,
                dropout=self.dropout
            ).to(self.device)

            criterion = nn.CrossEntropyLoss()
            optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001, weight_decay=1e-5)

            # Early stopping
            best_val_loss = float('inf')
            patience = 10
            patience_counter = 0

            # التدريب
            for epoch in range(epochs):
                # Training
                self.model.train()
                total_loss = 0
                correct = 0
                total = 0

                for i in range(0, len(X_train_tensor), batch_size):
                    batch_X = X_train_tensor[i:i + batch_size]
                    batch_y = y_train_tensor[i:i + batch_size]

                    outputs = self.model(batch_X)
                    loss = criterion(outputs, batch_y)

                    optimizer.zero_grad()
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                    optimizer.step()

                    # حساب الدقة
                    _, predicted = torch.max(outputs.data, 1)
                    total += batch_y.size(0)
                    correct += (predicted == batch_y).sum().item()
                    total_loss += loss.item()

                train_accuracy = correct / total
                train_loss = total_loss / (len(X_train_tensor) / batch_size)

                # Validation
                self.model.eval()
                with torch.no_grad():
                    val_outputs = self.model(X_val_tensor)
                    val_loss = criterion(val_outputs, y_val_tensor).item()
                    _, val_predicted = torch.max(val_outputs.data, 1)
                    val_accuracy = (val_predicted == y_val_tensor).sum().item() / len(y_val_tensor)

                if (epoch + 1) % 5 == 0:
                    self.logger.info(f"Epoch [{epoch+1}/{epochs}] - Train Loss: {train_loss:.4f}, Train Acc: {train_accuracy:.2%}, Val Loss: {val_loss:.4f}, Val Acc: {val_accuracy:.2%}")

                # Early stopping
                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                    # حفظ أفضل نموذج
                    best_model_state = self.model.state_dict().copy()
                else:
                    patience_counter += 1
                    if patience_counter >= patience:
                        self.logger.info(f"⏹️ Early stopping at epoch {epoch+1}")
                        self.model.load_state_dict(best_model_state)
                        break

            self.is_trained = True
            self.logger.info(f"✅ تم تدريب LSTM بنجاح - Train Acc: {train_accuracy:.2%}, Val Acc: {val_accuracy:.2%}")

            self.save_model()

            return val_accuracy

        except Exception as e:
            self.logger.error(f"❌ خطأ في تدريب LSTM: {e}")
            import traceback
            self.logger.debug(traceback.format_exc())
            return 0.0

    def predict(self, X: np.ndarray) -> dict:
        """التنبؤ باتجاه السوق مع softmax صحيح"""
        if not self.is_trained and self.model is None:
            self.logger.warning("⚠️ النموذج غير مدرب")
            return {'direction': 'neutral', 'confidence': 0.0}

        try:
            if len(X) < self.sequence_length:
                self.logger.warning(f"⚠️ البيانات قصيرة ({len(X)} < {self.sequence_length})")
                return {'direction': 'neutral', 'confidence': 0.0}

            # تطبيع البيانات
            X_scaled = self.scaler.transform(X)

            # أخذ آخر sequence
            X_seq = X_scaled[-self.sequence_length:].reshape(1, self.sequence_length, -1)
            X_tensor = torch.FloatTensor(X_seq).to(self.device)

            # التنبؤ
            self.model.eval()
            with torch.no_grad():
                logits = self.model(X_tensor)
                # استخدام softmax للحصول على احتماليات حقيقية
                probabilities = F.softmax(logits, dim=1)
                probabilities = probabilities.cpu().numpy()[0]

            prediction = np.argmax(probabilities)
            confidence = probabilities[prediction]
            direction = 'up' if prediction == 1 else 'down'

            self.logger.info(f"📊 LSTM التفصيل: prediction={prediction}, proba_down={probabilities[0]:.3f}, proba_up={probabilities[1]:.3f}")
            self.logger.debug(f"LSTM prediction: {direction} ({confidence:.2%})")

            # تحذير إذا كانت الثقة عالية جدًا
            if confidence >= 0.95:
                self.logger.warning(f"⚠️ LSTM ثقة عالية جدًا ({confidence:.1%})! قد يكون النموذج overconfident")

            return {
                'direction': direction,
                'confidence': float(confidence),
                'probabilities': {
                    'down': float(probabilities[0]),
                    'up': float(probabilities[1])
                }
            }

        except Exception as e:
            self.logger.error(f"❌ خطأ في التنبؤ LSTM: {e}")
            return {'direction': 'neutral', 'confidence': 0.0}

    def save_model(self):
        """حفظ النموذج"""
        if self.model is None:
            self.logger.warning("⚠️ لا يوجد نموذج لحفظه.")
            return

        try:
            torch.save(self.model.state_dict(), self.model_path)

            with open(self.scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)

            self.is_trained = True
            self.logger.info(f"💾 تم حفظ نموذج LSTM ({self.pair}) في {self.model_path}")
        except Exception as e:
            self.logger.error(f"❌ خطأ في حفظ النموذج: {e}")

    def load_model(self):
        """تحميل النموذج المحفوظ"""
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            try:
                with open(self.scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)

                input_size = self.scaler.n_features_in_ if hasattr(self.scaler, 'n_features_in_') else 20

                self.model = LSTMModel(
                    input_size=input_size,
                    hidden_size=self.hidden_size,
                    num_layers=self.num_layers,
                    dropout=self.dropout
                ).to(self.device)

                self.model.load_state_dict(torch.load(self.model_path, map_location=self.device))
                self.model.eval()

                self.is_trained = True
                self.logger.info(f"✅ تم تحميل نموذج LSTM ({self.pair}) من {self.model_path}")
            except Exception as e:
                self.logger.error(f"❌ خطأ في تحميل النموذج: {e}")
                self.is_trained = False
        else:
            self.logger.info("ℹ️ لم يتم العثور على نموذج محفوظ - سيتم التدريب عند الحاجة")

def main():
    """دالة مساعدة للاختبار"""
    np.random.seed(42)
    
    # بيانات تجريبية - محاكاة مؤشرات فنية وأسعار
    features = np.random.randn(200, 5)
    prices = np.cumsum(np.random.randn(200)) + 100  # أسعار وهمية

    predictor = LSTMPredictor()
    accuracy = predictor.train(features, prices=prices, epochs=30)

    print(f"\n✅ دقة النموذج: {accuracy:.2%}")

    result = predictor.predict(features)
    print(f"\n🔮 التنبؤ: {result}")

if __name__ == "__main__":
    main()
