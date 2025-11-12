import requests
import pandas as pd
import numpy as np
import ta
from datetime import datetime, timedelta
import time
import json
import warnings
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
import threading
import schedule
import logging
from telegram import Bot
from telegram.ext import Updater
import os
from bs4 import BeautifulSoup
import re

warnings.filterwarnings('ignore')

class UltimateCryptoMonitor:
    def __init__(self):
        self.base_url = 'https://api.binance.com/api/v3'
        self.supported_symbols = self.get_all_symbols()
        
        # تنظیمات ایمیل
        self.email_config = {
            'sender_email': 'karamigorgan64@gmail.com',
            'receiver_email': 'karamigorgan64@gmail.com',
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'email_enabled': True  # قابلیت غیرفعال کردن ایمیل
        }
        
        # تنظیمات تلگرام
        self.telegram_config = {
            'bot_token': 'YOUR_TELEGRAM_BOT_TOKEN',  # توکن ربات خود را وارد کنید
            'chat_id': 'YOUR_CHAT_ID',  # چت آیدی خود را وارد کنید
            'telegram_enabled': False  # ابتدا غیرفعال
        }
        
        # تنظیمات خبر
        self.news_config = {
            'send_news_emails': True,
            'send_news_telegram': True,
            'instant_important_news': True
        }
        
        # لیست ارزهای تحت نظر
        self.monitored_symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'XRPUSDT', 'ADAUSDT',
                                 'DOGEUSDT', 'SOLUSDT', 'MATICUSDT', 'DOTUSDT', 'LTCUSDT']
        
        self.setup_logging()
    
    def setup_logging(self):
        """تنظیم سیستم لاگ‌گیری"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('crypto_monitor.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger()
    
    def setup_email_password(self, password):
        """تنظیم پسورد ایمیل"""
        self.email_config['password'] = password
        self.logger.info("پسورد ایمیل تنظیم شد")
    
    def setup_telegram(self, bot_token, chat_id):
        """تنظیم ربات تلگرام"""
        self.telegram_config['bot_token'] = bot_token
        self.telegram_config['chat_id'] = chat_id
        self.telegram_config['telegram_enabled'] = True
        self.logger.info("ربات تلگرام تنظیم شد")
    
    def toggle_email(self, status):
        """غیرفعال/فعال کردن ایمیل"""
        self.email_config['email_enabled'] = status
        status_text = "فعال" if status else "غیرفعال"
        self.logger.info(f"ارسال ایمیل {status_text} شد")
    
    def toggle_telegram(self, status):
        """غیرفعال/فعال کردن تلگرام"""
        self.telegram_config['telegram_enabled'] = status
        status_text = "فعال" if status else "غیرفعال"
        self.logger.info(f"ارسال تلگرام {status_text} شد")
    
    def toggle_news_emails(self, status):
        """غیرفعال/فعال کردن ایمیل اخبار"""
        self.news_config['send_news_emails'] = status
        status_text = "فعال" if status else "غیرفعال"
        self.logger.info(f"ایمیل اخبار {status_text} شد")
    
    def toggle_news_telegram(self, status):
        """غیرفعال/فعال کردن تلگرام اخبار"""
        self.news_config['send_news_telegram'] = status
        status_text = "فعال" if status else "غیرفعال"
        self.logger.info(f"تلگرام اخبار {status_text} شد")

    def send_email_alert(self, subject, message):
        """ارسال هشدار از طریق ایمیل"""
        if not self.email_config['email_enabled']:
            return False
            
        try:
            if 'password' not in self.email_config:
                self.logger.error("پسورد ایمیل تنظیم نشده است!")
                return False
                
            msg = MimeMultipart()
            msg['From'] = self.email_config['sender_email']
            msg['To'] = self.email_config['receiver_email']
            msg['Subject'] = subject
            
            body = f"""
            ⚠️ هشدار تحلیل ارزهای دیجیتال ⚠️
            
            {message}
            
            زمان: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            
            با احترام،
            ربات تحلیلگر ارز دیجیتال
            """
            msg.attach(MimeText(body, 'plain', 'utf-8'))
            
            server = smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port'])
            server.starttls()
            server.login(self.email_config['sender_email'], self.email_config['password'])
            text = msg.as_string()
            server.sendmail(self.email_config['sender_email'], self.email_config['receiver_email'], text)
            server.quit()
            
            self.logger.info(f"ایمیل ارسال شد: {subject}")
            return True
            
        except Exception as e:
            self.logger.error(f"خطا در ارسال ایمیل: {e}")
            return False

    def send_telegram_alert(self, message):
        """ارسال هشدار از طریق تلگرام"""
        if not self.telegram_config['telegram_enabled']:
            return False
            
        try:
            bot = Bot(token=self.telegram_config['bot_token'])
            bot.send_message(chat_id=self.telegram_config['chat_id'], text=message)
            self.logger.info("پیام تلگرام ارسال شد")
            return True
        except Exception as e:
            self.logger.error(f"خطا در ارسال تلگرام: {e}")
            return False

    def get_all_symbols(self):
        """دریافت لیست تمام ارزهای قابل معامله"""
        try:
            url = f"{self.base_url}/exchangeInfo"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            symbols = []
            for symbol_info in data['symbols']:
                if symbol_info['quoteAsset'] == 'USDT' and symbol_info['status'] == 'TRADING':
                    symbols.append(symbol_info['symbol'])
            
            return sorted(symbols)
        except Exception as e:
            self.logger.error(f"خطا در دریافت لیست ارزها: {e}")
            return ['BTCUSDT', 'ETHUSDT', 'ADAUSDT', 'DOTUSDT', 'LINKUSDT']

    def get_technical_data(self, symbol, interval='1d', limit=100):
        """دریافت داده‌های تکنیکال"""
        try:
            url = f"{self.base_url}/klines"
            params = {
                'symbol': symbol,
                'interval': interval,
                'limit': limit
            }
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_asset_volume', 'number_of_trades',
                'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
            ])
            
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = pd.to_numeric(df[col])
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            return df
            
        except Exception as e:
            self.logger.error(f"خطا در دریافت داده‌های {symbol}: {e}")
            return None

    def calculate_technical_indicators(self, df):
        """محاسبه اندیکاتورهای تکنیکال"""
        if df is None or len(df) < 50:
            return None
            
        try:
            # RSI
            df['rsi'] = ta.momentum.RSIIndicator(df['close']).rsi()
            
            # MACD
            macd = ta.trend.MACD(df['close'])
            df['macd'] = macd.macd()
            df['macd_signal'] = macd.macd_signal()
            df['macd_histogram'] = macd.macd_diff()
            
            # Moving Averages
            df['ema_20'] = ta.trend.EMAIndicator(df['close'], window=20).ema_indicator()
            df['ema_50'] = ta.trend.EMAIndicator(df['close'], window=50).ema_indicator()
            df['sma_200'] = ta.trend.SMAIndicator(df['close'], window=200).sma_indicator()
            
            # Bollinger Bands
            bollinger = ta.volatility.BollingerBands(df['close'])
            df['bb_upper'] = bollinger.bollinger_hband()
            df['bb_lower'] = bollinger.bollinger_lband()
            df['bb_middle'] = bollinger.bollinger_mavg()
            
            # Volume indicators
            df['volume_sma'] = df['volume'].rolling(window=20).mean()
            df['volume_ratio'] = df['volume'] / df['volume_sma']
            
            return df
            
        except Exception as e:
            self.logger.error(f"خطا در محاسبه اندیکاتورها: {e}")
            return None

    def detect_pump_dump(self, symbol):
        """تشخیص پامپ و دامپ"""
        try:
            # دریافت داده‌های کوتاه‌مدت
            df_5m = self.get_technical_data(symbol, '5m', 48)  # 4 ساعت داده
            if df_5m is None or len(df_5m) < 10:
                return False, False, "داده ناکافی"
            
            df_5m = self.calculate_technical_indicators(df_5m)
            
            current_price = df_5m['close'].iloc[-1]
            current_volume = df_5m['volume'].iloc[-1]
            
            # محاسبه میانگین‌ها
            avg_volume_4h = df_5m['volume'].tail(48).mean()
            avg_price_4h = df_5m['close'].tail(48).mean()
            
            volume_ratio = current_volume / avg_volume_4h
            price_change_5m = ((current_price - df_5m['close'].iloc[-2]) / df_5m['close'].iloc[-2]) * 100
            price_change_1h = ((current_price - df_5m['close'].iloc[-12]) / df_5m['close'].iloc[-12]) * 100
            
            pump_detected = False
            dump_detected = False
            message = ""
            
            # شرایط پامپ
            if (volume_ratio > 4 and price_change_5m > 5) or (volume_ratio > 3 and price_change_1h > 8):
                pump_detected = True
                message = f"🚨 پامپ شناسایی شد! {symbol} - حجم: {volume_ratio:.1f}x - تغییر 1h: {price_change_1h:+.1f}%"
            
            # شرایط دامپ
            elif (volume_ratio > 3 and price_change_5m < -5) or (volume_ratio > 2.5 and price_change_1h < -8):
                dump_detected = True
                message = f"🔻 دامپ شناسایی شد! {symbol} - حجم: {volume_ratio:.1f}x - تغییر 1h: {price_change_1h:+.1f}%"
            
            # حجم مشکوک
            elif volume_ratio > 5:
                message = f"⚠️ حجم مشکوک در {symbol} - حجم: {volume_ratio:.1f}x میانگین"
            
            return pump_detected, dump_detected, message
            
        except Exception as e:
            self.logger.error(f"خطا در تشخیص پامپ/دامپ {symbol}: {e}")
            return False, False, f"خطا: {e}"

    def fetch_crypto_news(self):
        """دریافت اخبار ارزهای دیجیتال"""
        try:
            news_items = []
            
            # منبع 1: CoinDesk (RSS)
            try:
                url = "https://www.coindesk.com/arc/outboundfeeds/rss/"
                response = requests.get(url, timeout=10)
                soup = BeautifulSoup(response.content, 'xml')
                
                for item in soup.find_all('item')[:5]:
                    title = item.title.text
                    link = item.link.text
                    pub_date = item.pubDate.text if item.pubDate else ""
                    
                    news_items.append({
                        'title': title,
                        'link': link,
                        'source': 'CoinDesk',
                        'pub_date': pub_date,
                        'importance': 'high' if any(keyword in title.lower() for keyword in 
                                                  ['bitcoin', 'ethereum', 'regulation', 'sec', 'fed', 'adoption']) else 'medium'
                    })
            except Exception as e:
                self.logger.error(f"خطا در دریافت اخبار CoinDesk: {e}")
            
            # منبع 2: Cointelegraph
            try:
                url = "https://cointelegraph.com/rss"
                response = requests.get(url, timeout=10)
                soup = BeautifulSoup(response.content, 'xml')
                
                for item in soup.find_all('item')[:5]:
                    title = item.title.text
                    link = item.link.text
                    pub_date = item.pubDate.text if item.pubDate else ""
                    
                    news_items.append({
                        'title': title,
                        'link': link,
                        'source': 'Cointelegraph',
                        'pub_date': pub_date,
                        'importance': 'high' if any(keyword in title.lower() for keyword in 
                                                  ['bullish', 'bearish', 'crash', 'surge', 'breakthrough']) else 'medium'
                    })
            except Exception as e:
                self.logger.error(f"خطا در دریافت اخبار Cointelegraph: {e}")
            
            return news_items
            
        except Exception as e:
            self.logger.error(f"خطا در دریافت اخبار: {e}")
            return []

    def fetch_general_news(self):
        """دریافت اخبار عمومی مؤثر بر بازار"""
        try:
            general_news = []
            
            # اخبار اقتصادی (نمونه - در عمل نیاز به API دارید)
            important_keywords = [
                'inflation', 'interest rate', 'fed', 'ecb', 'stock market',
                'gold', 'oil price', 'economic', 'recession', 'employment'
            ]
            
            # اینجا می‌توانید از NewsAPI یا سایر سرویس‌ها استفاده کنید
            # برای نمونه، اخبار از یک منبع عمومی
            
            sample_news = [
                {
                    'title': 'تغییرات نرخ بهره فدرال رزرو',
                    'source': 'Economic Times',
                    'importance': 'high',
                    'category': 'اقتصادی'
                },
                {
                    'title': 'تورم آمریکا بالاتر از預期',
                    'source': 'Bloomberg',
                    'importance': 'high',
                    'category': 'اقتصادی'
                }
            ]
            
            general_news.extend(sample_news)
            return general_news
            
        except Exception as e:
            self.logger.error(f"خطا در دریافت اخبار عمومی: {e}")
            return []

    def send_news_report(self):
        """ارسال گزارش اخبار"""
        try:
            crypto_news = self.fetch_crypto_news()
            general_news = self.fetch_general_news()
            
            if not crypto_news and not general_news:
                self.logger.info("هیچ خبر جدیدی یافت نشد")
                return
            
            # ساخت گزارش
            report = "📰 **گزارش اخبار بازار**\n\n"
            report += f"⏰ زمان: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
            
            # اخبار ارزهای دیجیتال
            if crypto_news:
                report += "**🔗 اخبار ارزهای دیجیتال:**\n"
                for i, news in enumerate(crypto_news[:5], 1):
                    importance_icon = "🔴" if news['importance'] == 'high' else "🟡"
                    report += f"{i}. {importance_icon} {news['title']}\n"
                    report += f"   📰 منبع: {news['source']}\n\n"
            
            # اخبار عمومی
            if general_news:
                report += "**🌍 اخبار عمومی مؤثر:**\n"
                for i, news in enumerate(general_news[:3], 1):
                    importance_icon = "🔴" if news['importance'] == 'high' else "🟡"
                    report += f"{i}. {importance_icon} {news['title']}\n"
                    report += f"   🏷️ دسته: {news['category']}\n\n"
            
            # ارسال از طریق ایمیل
            if self.news_config['send_news_emails']:
                self.send_email_alert("📰 گزارش اخبار روزانه", report)
            
            # ارسال از طریق تلگرام
            if self.news_config['send_news_telegram']:
                # تلگرام محدودیت 4096 کاراکتر دارد
                if len(report) > 4000:
                    report = report[:4000] + "\n... (متن کامل در ایمیل ارسال شد)"
                self.send_telegram_alert(report)
            
            self.logger.info("گزارش اخبار ارسال شد")
            
            # بررسی اخبار بسیار مهم برای ارسال فوری
            if self.news_config['instant_important_news']:
                important_news = [news for news in crypto_news if news['importance'] == 'high']
                for news in important_news[:2]:  # حداکثر 2 خبر بسیار مهم
                    instant_message = f"🚨 خبر بسیار مهم:\n{news['title']}\nمنبع: {news['source']}"
                    
                    if self.news_config['send_news_emails']:
                        self.send_email_alert("🚨 خبر فوری مهم", instant_message)
                    
                    if self.news_config['send_news_telegram']:
                        self.send_telegram_alert(instant_message)
                        
        except Exception as e:
            self.logger.error(f"خطا در ارسال گزارش اخبار: {e}")

    def monitor_pump_dump_continuous(self):
        """مانیتورینگ پیوسته پامپ و دامپ"""
        self.logger.info("شروع مانیتورینگ پامپ و دامپ...")
        
        for symbol in self.monitored_symbols:
            try:
                pump_detected, dump_detected, message = self.detect_pump_dump(symbol)
                
                if pump_detected or dump_detected:
                    self.logger.warning(message)
                    
                    # ارسال هشدار از طریق تمام کانال‌های فعال
                    alert_type = "پامپ" if pump_detected else "دامپ"
                    full_message = f"{message}\n\nزمان: {datetime.now().strftime('%H:%M:%S')}"
                    
                    if self.email_config['email_enabled']:
                        self.send_email_alert(f"🚨 هشدار {alert_type}", full_message)
                    
                    if self.telegram_config['telegram_enabled']:
                        self.send_telegram_alert(full_message)
                
                time.sleep(1)  # فاصله بین چک ارزها
                
            except Exception as e:
                self.logger.error(f"خطا در مانیتورینگ {symbol}: {e}")
                time.sleep(2)

    def setup_scheduler(self):
        """تنظیم زمان‌بندی کارها"""
        # اخبار سه بار در روز
        schedule.every().day.at("08:00").do(self.send_news_report)
        schedule.every().day.at("13:00").do(self.send_news_report)
        schedule.every().day.at("20:00").do(self.send_news_report)
        
        # مانیتورینگ پیوسته پامپ/دامپ هر 2 دقیقه
        schedule.every(2).minutes.do(self.monitor_pump_dump_continuous)
        
        # لاگ وضعیت هر ساعت
        schedule.every().hour.do(lambda: self.logger.info("سرویس فعال - مانیتورینگ ادامه دارد..."))

    def start_24_7_service(self):
        """شروع سرویس 24/7"""
        self.logger.info("🚀 شروع سرویس مانیتورینگ 24/7")
        
        # تنظیم زمان‌بندی
        self.setup_scheduler()
        
        # اجرای اولیه
        self.send_news_report()
        
        # حلقه اصلی
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # چک هر 1 دقیقه
            except KeyboardInterrupt:
                self.logger.info("سرویس توسط کاربر متوقف شد")
                break
            except Exception as e:
                self.logger.error(f"خطا در حلقه اصلی: {e}")
                time.sleep(300)  # انتظار 5 دقیقه در صورت خطا

    def show_control_panel(self):
        """نمایش پنل کنترل"""
        print("\n" + "="*70)
        print("🎮 پنل کنترل ربات مانیتورینگ 24/7")
        print("="*70)
        print(f"📧 ایمیل: {'🟢 فعال' if self.email_config['email_enabled'] else '🔴 غیرفعال'}")
        print(f"📱 تلگرام: {'🟢 فعال' if self.telegram_config['telegram_enabled'] else '🔴 غیرفعال'}")
        print(f"📰 ایمیل اخبار: {'🟢 فعال' if self.news_config['send_news_emails'] else '🔴 غیرفعال'}")
        print(f"📱 تلگرام اخبار: {'🟢 فعال' if self.news_config['send_news_telegram'] else '🔴 غیرفعال'}")
        print(f"🚨 اخبار فوری: {'🟢 فعال' if self.news_config['instant_important_news'] else '🔴 غیرفعال'}")
        print("\nارزهای تحت نظر:", ", ".join(self.monitored_symbols))
        print("="*70)

def main():
    """تابع اصلی"""
    print("🎯 ربات مانیتورینگ پیشرفته ارزهای دیجیتال")
    print("✉️ ایمیل: karamigorgan64@gmail.com")
    
    monitor = UltimateCryptoMonitor()
    
    # تنظیمات اولیه
    print("\n🔧 تنظیمات اولیه:")
    
    # تنظیم ایمیل
    email_password = input("پسورد ایمیل Gmail (App Password): ").strip()
    if email_password:
        monitor.setup_email_password(email_password)
    
    # تنظیم تلگرام (اختیاری)
    setup_telegram = input("آیا می‌خواهید تلگرام را تنظیم کنید؟ (y/n): ").strip().lower()
    if setup_telegram == 'y':
        bot_token = input("توکن ربات تلگرام: ").strip()
        chat_id = input("چت آیدی شما: ").strip()
        monitor.setup_telegram(bot_token, chat_id)
    
    # نمایش پنل کنترل
    monitor.show_control_panel()
    
    # شروع سرویس
    input("\n🌀 Enter بزنید برای شروع مانیتورینگ 24/7...")
    
    try:
        monitor.start_24_7_service()
    except KeyboardInterrupt:
        print("\n👋 برنامه متوقف شد")
    except Exception as e:
        print(f"\n❌ خطا: {e}")

if __name__ == "__main__":
    main()
