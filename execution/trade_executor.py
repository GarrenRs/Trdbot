"""
محرك تنفيذ الصفقات وإدارة المخاطر
"""
from typing import Dict, List
from datetime import datetime
import sys
sys.path.append('..')
from utils.config_loader import config, logger

class TradeExecutor:
    """فئة لإدارة الصفقات والمخاطر"""
    
    def __init__(self):
        self.config = config
        self.logger = logger
        self.active_trades = []
        self.closed_trades = []
        
        # إعدادات المخاطر
        self.max_risk_per_trade = 0.02  # 2% من رأس المال
        self.max_open_trades = 3
        
        self.logger.info("✅ تم إنشاء Trade Executor")
    
    def validate_signal(self, signal: Dict) -> bool:
        """التحقق من صلاحية الإشارة"""
        if not signal.get('is_valid', False):
            self.logger.info(f"❌ إشارة غير صالحة: {signal.get('reason', 'unknown')}")
            return False
        
        if len(self.active_trades) >= self.max_open_trades:
            self.logger.warning(f"⚠️ وصلنا للحد الأقصى من الصفقات المفتوحة ({self.max_open_trades})")
            return False
        
        return True
    
    def calculate_position_size(self, account_balance: float, risk_pips: int) -> float:
        """حساب حجم المركز بناءً على المخاطر"""
        # المبلغ المعرض للخطر
        risk_amount = account_balance * self.max_risk_per_trade
        
        # حساب حجم اللوت (تقريبي)
        # pip_value = lot_size * 0.0001 (for EUR/USD)
        # lot_size = risk_amount / (risk_pips * 0.0001)
        
        pip_value_per_lot = 10  # تقريبي لـ EUR/USD
        lot_size = risk_amount / (risk_pips * pip_value_per_lot)
        
        # تقريب إلى أقرب mini lot (0.01)
        lot_size = round(lot_size, 2)
        
        return max(0.01, min(lot_size, 1.0))  # بين 0.01 و 1.0 لوت
    
    def open_trade(self, signal: Dict, account_balance: float = 10000) -> Dict:
        """فتح صفقة جديدة"""
        if not self.validate_signal(signal):
            return {'success': False, 'message': 'Signal validation failed'}
        
        try:
            # حساب حجم المركز
            risk_reward = signal.get('risk_reward', {})
            stop_loss_pips = risk_reward.get('stop_loss_pips', 10)
            take_profit_pips = risk_reward.get('take_profit_pips', 20)
            
            lot_size = self.calculate_position_size(account_balance, stop_loss_pips)
            
            # إنشاء الصفقة
            trade = {
                'id': len(self.active_trades) + len(self.closed_trades) + 1,
                'pair': signal['pair'],
                'direction': signal['direction'],
                'entry_price': 1.0850,  # سعر افتراضي - في الواقع يجب الحصول عليه من السوق
                'lot_size': lot_size,
                'stop_loss_pips': stop_loss_pips,
                'take_profit_pips': take_profit_pips,
                'opened_at': datetime.now(),
                'confidence': signal['confidence'],
                'status': 'open'
            }
            
            self.active_trades.append(trade)
            
            self.logger.info(f"✅ تم فتح صفقة #{trade['id']} - {trade['pair']} {trade['direction']} - {trade['lot_size']} لوت")
            
            return {
                'success': True,
                'trade': trade,
                'message': f"صفقة #{trade['id']} مفتوحة"
            }
            
        except Exception as e:
            self.logger.error(f"❌ خطأ في فتح الصفقة: {e}")
            return {'success': False, 'message': str(e)}
    
    def close_trade(self, trade_id: int, exit_price: float, reason: str = 'manual') -> Dict:
        """إغلاق صفقة"""
        trade = next((t for t in self.active_trades if t['id'] == trade_id), None)
        
        if not trade:
            return {'success': False, 'message': f'Trade #{trade_id} not found'}
        
        try:
            # حساب الربح/الخسارة
            entry_price = trade['entry_price']
            lot_size = trade['lot_size']
            direction = trade['direction']
            
            # حساب الفرق بالنقاط
            price_diff = exit_price - entry_price if direction == 'up' else entry_price - exit_price
            pips = price_diff * 10000  # تحويل إلى pips
            
            # حساب الربح/الخسارة بالدولار
            profit = pips * 10 * lot_size  # تقريبي
            
            # تحديث الصفقة
            trade['exit_price'] = exit_price
            trade['closed_at'] = datetime.now()
            trade['pips'] = pips
            trade['profit'] = profit
            trade['reason'] = reason
            trade['status'] = 'closed'
            
            # نقل إلى الصفقات المغلقة
            self.active_trades.remove(trade)
            self.closed_trades.append(trade)
            
            result_emoji = "💰" if profit > 0 else "📉"
            self.logger.info(f"{result_emoji} تم إغلاق صفقة #{trade_id} - الربح: {profit:.2f}$ ({pips:.1f} pips)")
            
            return {
                'success': True,
                'trade': trade,
                'message': f"صفقة #{trade_id} مغلقة - {profit:.2f}$"
            }
            
        except Exception as e:
            self.logger.error(f"❌ خطأ في إغلاق الصفقة: {e}")
            return {'success': False, 'message': str(e)}
    
    def check_stop_loss_take_profit(self, current_prices: Dict):
        """التحقق من Stop Loss و Take Profit للصفقات المفتوحة"""
        for trade in self.active_trades[:]:  # نسخة للتكرار الآمن
            pair = trade['pair']
            current_price = current_prices.get(pair)
            
            if not current_price:
                continue
            
            entry_price = trade['entry_price']
            direction = trade['direction']
            sl_pips = trade['stop_loss_pips']
            tp_pips = trade['take_profit_pips']
            
            # حساب مستويات SL و TP
            pip_value = 0.0001
            if direction == 'up':
                stop_loss = entry_price - (sl_pips * pip_value)
                take_profit = entry_price + (tp_pips * pip_value)
                
                if current_price <= stop_loss:
                    self.close_trade(trade['id'], current_price, 'stop_loss')
                elif current_price >= take_profit:
                    self.close_trade(trade['id'], current_price, 'take_profit')
            else:  # down
                stop_loss = entry_price + (sl_pips * pip_value)
                take_profit = entry_price - (tp_pips * pip_value)
                
                if current_price >= stop_loss:
                    self.close_trade(trade['id'], current_price, 'stop_loss')
                elif current_price <= take_profit:
                    self.close_trade(trade['id'], current_price, 'take_profit')
    
    def get_active_trades(self) -> List[Dict]:
        """الحصول على الصفقات المفتوحة"""
        return self.active_trades
    
    def get_closed_trades(self) -> List[Dict]:
        """الحصول على الصفقات المغلقة"""
        return self.closed_trades
    
    def get_performance_summary(self) -> Dict:
        """الحصول على ملخص الأداء"""
        total_profit = sum(t['profit'] for t in self.closed_trades if 'profit' in t)
        winning_trades = [t for t in self.closed_trades if t.get('profit', 0) > 0]
        losing_trades = [t for t in self.closed_trades if t.get('profit', 0) < 0]
        
        win_rate = len(winning_trades) / len(self.closed_trades) if self.closed_trades else 0
        
        return {
            'total_trades': len(self.closed_trades),
            'active_trades': len(self.active_trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': win_rate,
            'total_profit': total_profit,
            'average_profit': total_profit / len(self.closed_trades) if self.closed_trades else 0
        }

# دالة مساعدة للاختبار
def main():
    executor = TradeExecutor()
    
    # إشارة تجريبية
    test_signal = {
        'pair': 'EUR/USD',
        'direction': 'up',
        'confidence': 0.85,
        'is_valid': True,
        'risk_reward': {
            'stop_loss_pips': 10,
            'take_profit_pips': 20
        }
    }
    
    # فتح صفقة
    result = executor.open_trade(test_signal, account_balance=10000)
    print(f"\n✅ فتح صفقة: {result}")
    
    # عرض الصفقات المفتوحة
    active = executor.get_active_trades()
    print(f"\n📊 الصفقات المفتوحة: {len(active)}")
    
    # إغلاق الصفقة
    if active:
        close_result = executor.close_trade(active[0]['id'], 1.0870)
        print(f"\n✅ إغلاق صفقة: {close_result}")
    
    # ملخص الأداء
    summary = executor.get_performance_summary()
    print(f"\n📈 ملخص الأداء:")
    for key, value in summary.items():
        print(f"  {key}: {value}")

if __name__ == "__main__":
    main()
