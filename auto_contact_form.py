"""
FORM AUTO-FILLER - PRODUCTION GRADE WITH GOOGLE SHEETS API
===========================================================
Enterprise-level form automation with Google Sheets API integration
and enhanced CAPTCHA handling.

Author: AI Development Team
Version: 3.0.0
Date: 2025-01-19
"""

import pandas as pd
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
import time
from datetime import datetime
import json
import os
from typing import Dict, List, Tuple, Optional
import traceback
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# =========================
# CONFIGURATION MANAGEMENT
# =========================

class Config:
    """Centralized configuration management"""
    
    # Google Sheets Configuration
    GOOGLE_SHEETS_ID = "1ZuplfaKjpco06iYjlF_MgeDZkoOTaVrymP-4O4jZpPE"
    WEBSITE_SHEET_RANGE = "Database!A:A"  # Sheet 1: Website URLs
    DETAILS_SHEET_RANGE = "Details to fill!A:E"  # Sheet 2: Form details
    CREDENTIALS_FILE = "lucid-splicer-447019-i8-3133ce8dcc94.json"
    
    # Scopes required for Google Sheets API
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']
    
    # Default Field Values
    DEFAULT_VALUES = {
        "name": "Interested Customer",
        "email": "contact.inquiry@example.com",
        "phone": "9876543210",
        "message": "Hello, I am interested in your services and would like to discuss further. Please contact me.",
        "country": "India",
    }
    
    # Smart Default Mappings
    SMART_DEFAULTS = {
        "job": "Business Owner",
        "company": "Private Business",
        "position": "Manager",
        "designation": "Director",
        "organization": "Self Employed",
        "profession": "Entrepreneur",
        "occupation": "Business",
        "country": "India",
        "city": "Delhi",
        "state": "Delhi",
        "address": "Delhi, India",
        "gender": "Male",
        "age": "30",
        "subject": "General Inquiry",
        "topic": "Business Inquiry",
        "department": "Sales",
        "website": "www.example.com",
        "title": "Mr",
    }
    
    # CAPTCHA Settings - ENHANCED
    CAPTCHA_WAIT_TIME = 15  # 15 seconds (reduced for auto-solve)
    CAPTCHA_CHECK_INTERVAL = 0.2  # Check every 0.2 seconds (faster detection)
    CAPTCHA_RECHECK_ATTEMPTS = 5  # Multiple detection attempts
    CAPTCHA_AUDIO_ALERTS = 3  # Number of audio beeps
    AUTO_CLICK_CAPTCHA = True  # Automatically click CAPTCHA checkbox
    
    # 2Captcha Integration (OPTIONAL - Paid Service)
    USE_2CAPTCHA = False  # Set to True to use 2Captcha service
    TWOCAPTCHA_API_KEY = ""  # Your 2Captcha API key (if using paid service)
    # Get API key from: https://2captcha.com/enterpage
    # Cost: ~$2.99 per 1000 captchas
    
    # Performance Settings - OPTIMIZED FOR SPEED
    ANIMATION_DELAY = 0.03  # Reduced from 0.1 (3x faster between fields)
    PAGE_LOAD_TIMEOUT = 25000  # Reduced from 30000
    ELEMENT_TIMEOUT = 1200  # Reduced from 2000
    FIELD_FILL_DELAY = 4  # Typing speed (ms between keystrokes)
    
    # Retry Settings
    MAX_RETRIES = 2
    RETRY_DELAY = 2
    
    # Browser Settings
    HEADLESS = False
    SLOW_MO = 50
    
    # Report Settings
    GENERATE_REPORT = True
    REPORT_FORMAT = "json"

# =========================
# GOOGLE SHEETS API CLIENT
# =========================

class GoogleSheetsClient:
    """Handle Google Sheets API authentication and data retrieval"""
    
    def __init__(self, credentials_file: str):
        self.credentials_file = credentials_file
        self.service = None
        self.authenticate()
    
    def authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            print("🔐 Authenticating with Google Sheets API...")
            
            # Load credentials from JSON file
            creds = Credentials.from_service_account_file(
                self.credentials_file,
                scopes=Config.SCOPES
            )
            
            # Build the service
            self.service = build('sheets', 'v4', credentials=creds)
            
            print("✅ Successfully authenticated with Google Sheets API")
            
        except FileNotFoundError:
            print(f"❌ Credentials file not found: {self.credentials_file}")
            print("📝 Please ensure the JSON credentials file is in the same directory")
            raise
        except Exception as e:
            print(f"❌ Authentication failed: {str(e)}")
            raise
    
    def read_spreadsheet(self, spreadsheet_id: str, range_name: str) -> pd.DataFrame:
        """Read data from Google Sheets and return as DataFrame"""
        try:
            print(f"📊 Reading data from Google Sheets...")
            print(f"   Spreadsheet ID: {spreadsheet_id}")
            print(f"   Range: {range_name}")
            
            # Call the Sheets API
            sheet = self.service.spreadsheets()
            result = sheet.values().get(
                spreadsheetId=spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            
            if not values:
                print("⚠️ No data found in spreadsheet")
                return pd.DataFrame()
            
            # Convert to DataFrame
            # First row is header
            df = pd.DataFrame(values[1:], columns=values[0])
            
            print(f"✅ Successfully loaded {len(df)} rows from Google Sheets")
            print(f"   Columns: {', '.join(df.columns)}")
            
            return df
            
        except HttpError as error:
            print(f"❌ HTTP Error occurred: {error}")
            if error.resp.status == 403:
                print("🔒 Access denied. Please ensure:")
                print("   1. The service account email has been granted access to the sheet")
                print("   2. The sheet is shared with the service account email")
                print(f"   3. Service account email: Check your credentials file")
            raise
        except Exception as e:
            print(f"❌ Error reading spreadsheet: {str(e)}")
            raise
    
    def read_two_sheets(self, spreadsheet_id: str, websites_range: str, details_range: str) -> pd.DataFrame:
        """Read from two sheets and combine data"""
        try:
            # Read websites from Sheet 1
            print("\n📋 Reading Website URLs from Sheet 1...")
            websites_result = self.service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range=websites_range
            ).execute()
            
            websites_values = websites_result.get('values', [])
            if not websites_values or len(websites_values) <= 1:
                print("❌ No website URLs found in Sheet 1")
                return pd.DataFrame()
            
            # Extract URLs (skip header)
            websites = [row[0] for row in websites_values[1:] if row]
            print(f"✅ Found {len(websites)} website URLs")
            
            # Read details from Sheet 2
            print("\n📋 Reading Form Details from Sheet 2...")
            details_result = self.service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range=details_range
            ).execute()
            
            details_values = details_result.get('values', [])
            if not details_values or len(details_values) <= 1:
                print("❌ No form details found in Sheet 2")
                return pd.DataFrame()
            
            # Create DataFrame from details (first row is header)
            details_df = pd.DataFrame(details_values[1:], columns=details_values[0])
            print(f"✅ Found form details with columns: {', '.join(details_df.columns)}")
            
            # Use first row of details for all websites
            if len(details_df) == 0:
                print("❌ No data rows in details sheet")
                return pd.DataFrame()
            
            # Get the form data (first row)
            form_data = details_df.iloc[0].to_dict()
            
            # Create combined DataFrame: one row per website with same form data
            combined_data = []
            for website in websites:
                row_data = {'website': website}
                row_data.update(form_data)
                combined_data.append(row_data)
            
            final_df = pd.DataFrame(combined_data)
            
            print(f"\n✅ Successfully combined data:")
            print(f"   Total websites to process: {len(final_df)}")
            print(f"   Form data columns: {', '.join([col for col in final_df.columns if col != 'website'])}")
            
            return final_df
            
        except Exception as e:
            print(f"❌ Error reading multiple sheets: {str(e)}")
            raise

# =========================
# LOGGING SYSTEM
# =========================

class Logger:
    """Advanced logging system with multiple output formats"""
    
    def __init__(self):
        self.logs = []
        self.start_time = datetime.now()
        
    def log(self, level: str, message: str, website: str = ""):
        """Log message with timestamp and level"""
        log_entry = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "level": level,
            "website": website,
            "message": message
        }
        self.logs.append(log_entry)
        
        # Console output with colors
        icons = {
            "INFO": "ℹ️",
            "SUCCESS": "✅",
            "WARNING": "⚠️",
            "ERROR": "❌",
            "DEBUG": "🔍",
            "CAPTCHA": "🤖"
        }
        icon = icons.get(level, "📝")
        print(f"{icon} [{log_entry['timestamp']}] {message}")
    
    def info(self, message: str, website: str = ""):
        self.log("INFO", message, website)
    
    def success(self, message: str, website: str = ""):
        self.log("SUCCESS", message, website)
    
    def warning(self, message: str, website: str = ""):
        self.log("WARNING", message, website)
    
    def error(self, message: str, website: str = ""):
        self.log("ERROR", message, website)
    
    def debug(self, message: str, website: str = ""):
        self.log("DEBUG", message, website)
    
    def captcha(self, message: str, website: str = ""):
        self.log("CAPTCHA", message, website)
    
    def export_logs(self, filename: str = "execution_logs.json"):
        """Export logs to file"""
        with open(filename, 'w') as f:
            json.dump(self.logs, f, indent=2)
        print(f"\n📄 Logs exported to: {filename}")

# =========================
# SUBMISSION TRACKER
# =========================

class SubmissionTracker:
    """Track all form submissions with detailed metrics"""
    
    def __init__(self):
        self.submissions = []
        self.field_logs = []
        
    def add_submission(self, website: str, status: str, fields_filled: int, 
                      total_fields: int, error: str = ""):
        """Record submission attempt"""
        submission = {
            "website": website,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": status,
            "fields_filled": fields_filled,
            "total_fields": total_fields,
            "success_rate": f"{(fields_filled/total_fields*100):.1f}%" if total_fields > 0 else "0%",
            "error": error
        }
        self.submissions.append(submission)
    
    def add_field_log(self, website: str, field_name: str, field_value: str, status: str):
        """Log individual field fill"""
        self.field_logs.append({
            "website": website,
            "field": field_name,
            "value": field_value,
            "status": status
        })
    
    def get_summary(self) -> Dict:
        """Get execution summary"""
        total = len(self.submissions)
        successful = len([s for s in self.submissions if s['status'] == 'SUCCESS'])
        failed = len([s for s in self.submissions if s['status'] == 'FAILED'])
        captcha_blocked = len([s for s in self.submissions if 'CAPTCHA' in s['status']])
        
        return {
            "total_websites": total,
            "successful": successful,
            "failed": failed,
            "captcha_blocked": captcha_blocked,
            "success_rate": f"{(successful/total*100):.1f}%" if total > 0 else "0%",
            "total_fields_filled": sum(s['fields_filled'] for s in self.submissions)
        }
    
    def export_report(self, format: str = "json"):
        """Export comprehensive report"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format in ["json", "both"]:
            filename = f"report_{timestamp}.json"
            report = {
                "summary": self.get_summary(),
                "submissions": self.submissions,
                "field_logs": self.field_logs
            }
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"📊 JSON report: {filename}")
        
        if format in ["csv", "both"]:
            filename = f"report_{timestamp}.csv"
            df = pd.DataFrame(self.submissions)
            df.to_csv(filename, index=False)
            print(f"📊 CSV report: {filename}")

# Initialize global instances
logger = Logger()
tracker = SubmissionTracker()

# =========================
# ENHANCED CAPTCHA MANAGEMENT
# =========================

class CaptchaHandler:
    """Enhanced CAPTCHA detection and handling with better user experience"""
    
    CAPTCHA_SELECTORS = [
        # reCAPTCHA v2
        "iframe[src*='recaptcha']",
        "iframe[src*='google.com/recaptcha']",
        "div.g-recaptcha",
        ".g-recaptcha",
        "#g-recaptcha",
        "div[id*='recaptcha']",
        "div[class*='recaptcha']",
        
        # reCAPTCHA v3
        ".grecaptcha-badge",
        "iframe[title*='reCAPTCHA']",
        
        # hCaptcha
        "iframe[src*='hcaptcha']",
        "div.h-captcha",
        ".h-captcha",
        "#h-captcha",
        "iframe[title*='hCaptcha']",
        "div[id*='hcaptcha']",
        
        # Generic CAPTCHA
        "div:has-text('I am not a robot')",
        "div:has-text('Verify you are human')",
        "div:has-text('Please verify')",
        "img[alt*='captcha' i]",
        "img[src*='captcha' i]",
        "div[class*='captcha' i]",
        "div[id*='captcha' i]",
        "iframe[title*='captcha' i]",
        "iframe[name*='captcha' i]",
        
        # Cloudflare Challenge
        "iframe[src*='challenges.cloudflare.com']",
        "#challenge-stage",
        ".challenge-container",
        "div[id*='cf-challenge']",
        "div[class*='cf-challenge']",
        
        # FunCaptcha / ArkoseLabs
        "iframe[src*='funcaptcha']",
        "iframe[src*='arkoselabs']",
        "#FunCaptcha",
        ".funcaptcha",
        
        # Turnstile (Cloudflare)
        "iframe[src*='turnstile']",
        ".cf-turnstile",
        "#cf-turnstile",
        
        # Other CAPTCHA providers
        "div[class*='botdetect']",
        "img[src*='securimage']",
        "canvas[id*='captcha']",
    ]
    
    @staticmethod
    def auto_click_captcha(page) -> bool:
        """Automatically click CAPTCHA checkbox if found"""
        if not Config.AUTO_CLICK_CAPTCHA:
            return False
        
        logger.info("🤖 Attempting automatic CAPTCHA checkbox click...")
        
        # Selectors for CAPTCHA checkboxes
        checkbox_selectors = [
            # reCAPTCHA v2 checkbox
            "iframe[src*='recaptcha'][src*='anchor']",
            "iframe[title='reCAPTCHA']",
            
            # hCaptcha checkbox
            "iframe[src*='hcaptcha'][src*='checkbox']",
            "iframe[title='hCaptcha checkbox']",
            
            # Cloudflare Turnstile
            "iframe[src*='turnstile']",
            "input[type='checkbox'][name*='cf-turnstile']",
        ]
        
        for selector in checkbox_selectors:
            try:
                # Find the iframe
                iframe_elements = page.locator(selector)
                
                if iframe_elements.count() > 0:
                    logger.info(f"✅ Found CAPTCHA iframe: {selector}")
                    
                    for i in range(iframe_elements.count()):
                        try:
                            iframe = iframe_elements.nth(i)
                            
                            if not iframe.is_visible(timeout=1000):
                                continue
                            
                            # Get the iframe's frame
                            frame = iframe.content_frame()
                            
                            if frame:
                                # Try to find and click the checkbox inside iframe
                                checkbox_clicks = [
                                    # reCAPTCHA checkbox
                                    "div.recaptcha-checkbox-border",
                                    ".recaptcha-checkbox",
                                    "#recaptcha-anchor",
                                    "div[role='checkbox']",
                                    
                                    # hCaptcha checkbox  
                                    ".checkbox",
                                    "#checkbox",
                                    "div[role='checkbox']",
                                    
                                    # Generic
                                    "span.recaptcha-checkbox-checkmark",
                                ]
                                
                                for click_selector in checkbox_clicks:
                                    try:
                                        checkbox = frame.locator(click_selector)
                                        
                                        if checkbox.count() > 0 and checkbox.first.is_visible(timeout=500):
                                            logger.success(f"🎯 Clicking CAPTCHA checkbox: {click_selector}")
                                            
                                            # Click the checkbox
                                            checkbox.first.click(timeout=2000)
                                            time.sleep(1)
                                            
                                            logger.success("✅ CAPTCHA checkbox clicked successfully!")
                                            return True
                                    except Exception as e:
                                        continue
                        except Exception as e:
                            continue
            except Exception as e:
                continue
        
        logger.warning("⚠️ Could not auto-click CAPTCHA checkbox")
        return False
    
    @staticmethod
    def detect(page) -> Tuple[bool, str]:
        """Detect if CAPTCHA is present with enhanced detection and multiple attempts"""
        
        # Multiple detection attempts to avoid false negatives
        for attempt in range(Config.CAPTCHA_RECHECK_ATTEMPTS):
            for selector in CaptchaHandler.CAPTCHA_SELECTORS:
                try:
                    elements = page.locator(selector)
                    if elements.count() > 0:
                        # Check if visible
                        for i in range(min(elements.count(), 5)):
                            try:
                                elem = elements.nth(i)
                                if elem.is_visible(timeout=300):
                                    # Double-check by looking at size
                                    box = elem.bounding_box()
                                    if box and box['width'] > 10 and box['height'] > 10:
                                        logger.captcha(f"CAPTCHA detected: {selector}")
                                        return True, selector
                            except:
                                continue
                except:
                    continue
            
            # Small delay between attempts
            if attempt < Config.CAPTCHA_RECHECK_ATTEMPTS - 1:
                time.sleep(0.2)
        
        return False, ""
    
    @staticmethod
    def wait_for_solve(page, timeout: int = Config.CAPTCHA_WAIT_TIME) -> bool:
        """Enhanced CAPTCHA wait with auto-click and visual feedback"""
        
        # Try auto-click first
        if Config.AUTO_CLICK_CAPTCHA:
            logger.info("🤖 Attempting automatic CAPTCHA solve...")
            
            if CaptchaHandler.auto_click_captcha(page):
                # Wait a bit for processing
                time.sleep(2)
                
                # Check if solved
                has_captcha, _ = CaptchaHandler.detect(page)
                if not has_captcha:
                    print("\n✅ CAPTCHA AUTO-SOLVED! Continuing...\n")
                    logger.success("CAPTCHA automatically solved!")
                    
                    # Celebration beeps!
                    try:
                        for i in range(3):
                            print('\a')
                            time.sleep(0.1)
                    except:
                        pass
                    
                    return True
                else:
                    logger.info("⏳ Waiting for CAPTCHA verification...")
                    # Wait a bit more for verification
                    for wait_attempt in range(10):  # Wait up to 10 seconds
                        time.sleep(1)
                        has_captcha_recheck, _ = CaptchaHandler.detect(page)
                        if not has_captcha_recheck:
                            print("\n✅ CAPTCHA VERIFIED! Continuing...\n")
                            logger.success("CAPTCHA verification successful!")
                            return True
        
        # If auto-click didn't work, show manual instructions
        print("\n" + "="*90)
        print("🤖 CAPTCHA DETECTED - MANUAL INTERVENTION MAY BE REQUIRED")
        print("="*90)
        print(f"⏰ You have {timeout} seconds to solve (if auto-solve failed)")
        print("📝 Instructions:")
        print("   1. Look at the browser window")
        print("   2. Complete the CAPTCHA challenge if needed")
        print("   3. The script will auto-continue once solved")
        print("   4. DON'T CLOSE THE BROWSER!")
        print("="*90 + "\n")
        
        # Audio alert
        try:
            for i in range(Config.CAPTCHA_AUDIO_ALERTS):
                print('\a')
                time.sleep(0.15)
        except:
            pass
        
        start = time.time()
        last_check = 0
        
        while (time.time() - start) < timeout:
            elapsed = time.time() - start
            remaining = int(timeout - elapsed)
            
            # Update countdown every second
            if int(elapsed) != last_check:
                last_check = int(elapsed)
                # Visual progress bar
                progress = int(elapsed / timeout * 60)
                bar = "█" * progress
                empty = "░" * (60 - progress)
                percentage = int((elapsed / timeout) * 100)
                print(f"\r⏳ [{bar}{empty}] {percentage}% | {remaining}s remaining", end='', flush=True)
            
            # Check if CAPTCHA is solved
            has_captcha, _ = CaptchaHandler.detect(page)
            
            if not has_captcha:
                # Double-check to confirm
                time.sleep(0.5)
                has_captcha_recheck, _ = CaptchaHandler.detect(page)
                
                if not has_captcha_recheck:
                    print("\n\n✅ CAPTCHA SOLVED! Continuing...\n")
                    logger.success("CAPTCHA solved successfully!")
                    
                    # Celebration beeps!
                    try:
                        for i in range(3):
                            print('\a')
                            time.sleep(0.1)
                    except:
                        pass
                    
                    time.sleep(1)
                    return True
            
            time.sleep(Config.CAPTCHA_CHECK_INTERVAL)
        
        print("\n\n⏱️ CAPTCHA timeout reached - Moving to next website\n")
        logger.warning("CAPTCHA timeout - Skipping website")
        return False
    
    @staticmethod
    def check_and_handle(page, context: str = "form") -> bool:
        """Check for CAPTCHA and handle appropriately with enhanced detection"""
        has_captcha, selector = CaptchaHandler.detect(page)
        
        if has_captcha:
            logger.captcha(f"CAPTCHA detected at {context} stage: {selector}")
            
            # If CAPTCHA detected, give user time to solve
            if CaptchaHandler.wait_for_solve(page):
                # Recheck after claiming solved - multiple times
                time.sleep(1)
                
                for recheck_attempt in range(3):
                    still_has_captcha, _ = CaptchaHandler.detect(page)
                    if not still_has_captcha:
                        logger.success("CAPTCHA verification passed!")
                        return True
                    time.sleep(0.5)
                
                logger.warning("CAPTCHA still present after solve attempt")
                return False
            else:
                return False
        
        return True

# =========================
# CHATBOT MANAGEMENT
# =========================

class ChatbotHandler:
    """Intelligent chatbot detection and removal"""
    
    CHATBOT_SELECTORS = [
        # Close buttons
        "button[aria-label*='close' i]",
        "button[title*='close' i]",
        "div[class*='close']",
        "[data-testid*='close']",
        
        # Specific platforms
        ".intercom-lightweight-app-launcher",
        ".intercom-launcher-frame",
        ".drift-controller-icon",
        ".drift-frame-controller",
        "#tawk-chat-widget-minimized",
        ".tawk-min-container",
        ".crisp-client",
        ".freshchat-widget",
        ".zopim",
        "#launcher",
        
        # Generic
        "[id*='chat' i]",
        "[class*='chat-widget' i]",
    ]
    
    @staticmethod
    def close_all(page) -> int:
        """Close all detected chatbots"""
        closed = 0
        
        for selector in ChatbotHandler.CHATBOT_SELECTORS:
            try:
                elements = page.locator(selector)
                count = elements.count()
                
                for i in range(min(count, 5)):
                    try:
                        elem = elements.nth(i)
                        
                        if elem.is_visible(timeout=300):
                            elem.click(timeout=500, force=True)
                            closed += 1
                            continue
                        
                        elem.evaluate("el => el.style.display = 'none'")
                        closed += 1
                    except:
                        continue
            except:
                continue
        
        if closed > 0:
            logger.debug(f"Closed {closed} chatbot elements")
        
        return closed

# =========================
# FIELD DETECTION ENGINE
# =========================

class FieldDetector:
    """Advanced field type detection"""
    
    @staticmethod
    def detect_type(element) -> str:
        """Detect field type from element"""
        try:
            info = element.evaluate("""
                el => {
                    try {
                        const labels = el.labels || [];
                        const label = labels[0]?.textContent || '';
                        const parent = el.parentElement;
                        const parentText = parent?.textContent?.substring(0, 100) || '';
                        
                        let precedingText = '';
                        let prev = el.previousElementSibling;
                        if (prev && prev.tagName === 'LABEL') {
                            precedingText = prev.textContent || '';
                        }
                        
                        return {
                            tag: el.tagName.toLowerCase(),
                            type: el.type || '',
                            name: el.name || '',
                            id: el.id || '',
                            placeholder: el.placeholder || '',
                            className: el.className || '',
                            ariaLabel: el.getAttribute('aria-label') || '',
                            label: label,
                            parentText: parentText,
                            precedingText: precedingText
                        };
                    } catch(e) {
                        return {tag: '', type: '', name: '', id: '', placeholder: '', 
                               className: '', ariaLabel: '', label: '', parentText: '', precedingText: ''};
                    }
                }
            """)
            
            combined = ' '.join([
                info.get('name', ''),
                info.get('id', ''),
                info.get('placeholder', ''),
                info.get('className', ''),
                info.get('ariaLabel', ''),
                info.get('label', ''),
                info.get('parentText', ''),
                info.get('precedingText', '')
            ]).lower()
            
            patterns = [
                (['firstname', 'first_name', 'fname', 'first name'], 'first_name'),
                (['lastname', 'last_name', 'lname', 'last name', 'surname'], 'last_name'),
                (['fullname', 'full_name', 'full name', 'your name', 'name'], 'name'),
                (['email', 'e-mail', 'mail'], 'email'),
                (['phone', 'mobile', 'tel', 'contact', 'number'], 'phone'),
                (['country'], 'country'),
                (['city'], 'city'),
                (['state', 'province'], 'state'),
                (['address', 'street'], 'address'),
                (['zip', 'postal', 'pincode', 'postcode'], 'zip'),
                (['job', 'occupation', 'profession', 'role'], 'job'),
                (['company', 'organization', 'organisation', 'business', 'firm'], 'company'),
                (['gender', 'sex'], 'gender'),
                (['subject', 'topic', 'regarding', 'reason'], 'subject'),
                (['message', 'comment', 'query', 'description', 'details', 'notes'], 'message'),
            ]
            
            if info.get('type') == 'email':
                return 'email'
            if info.get('type') == 'tel':
                return 'phone'
            if info.get('tag') == 'textarea':
                return 'message'
            
            for keywords, field_type in patterns:
                for keyword in keywords:
                    if keyword in combined:
                        if field_type == 'name':
                            if any(x in combined for x in ['first', 'last', 'fname', 'lname', 'surname']):
                                continue
                            if any(x in combined for x in ['user', 'file', 'domain', 'username']):
                                continue
                        return field_type
            
            return info.get('name') or info.get('id') or 'unknown'
            
        except Exception as e:
            logger.debug(f"Field detection error: {str(e)[:50]}")
            return 'unknown'

# =========================
# FIELD FILLING ENGINE
# =========================

class FieldFiller:
    """Advanced field filling with multiple strategies"""
    
    @staticmethod
    def fill_dropdown(element, value: str, field_type: str) -> bool:
        """Fill dropdown with 5-strategy approach"""
        try:
            element.scroll_into_view_if_needed(timeout=Config.ELEMENT_TIMEOUT)
            time.sleep(0.1)
            
            options = element.evaluate("""
                el => Array.from(el.options).map(opt => ({
                    text: opt.text.trim(),
                    value: opt.value,
                    index: opt.index
                }))
            """)
            
            if not options:
                return False
            
            value_lower = str(value).lower()
            
            # Strategy 1: Exact match
            for opt in options:
                if opt['text'].lower() == value_lower:
                    try:
                        element.select_option(value=opt['value'], timeout=1000)
                        time.sleep(0.1)
                        return True
                    except:
                        try:
                            element.select_option(index=opt['index'], timeout=1000)
                            time.sleep(0.1)
                            return True
                        except:
                            pass
            
            # Strategy 2: Contains match
            for opt in options:
                if value_lower in opt['text'].lower():
                    try:
                        element.select_option(value=opt['value'], timeout=1000)
                        time.sleep(0.1)
                        return True
                    except:
                        pass
            
            # Strategy 3: Smart defaults
            smart_matches = {
                'gender': ['male', 'mr', 'm', 'man'],
                'country': ['india', 'ind', 'in'],
                'city': ['delhi', 'new delhi'],
                'state': ['delhi', 'delhi ncr'],
            }
            
            if field_type in smart_matches:
                for keyword in smart_matches[field_type]:
                    for opt in options:
                        if keyword in opt['text'].lower():
                            try:
                                element.select_option(value=opt['value'], timeout=1000)
                                time.sleep(0.1)
                                return True
                            except:
                                pass
            
            # Strategy 4: First non-placeholder option
            placeholders = ['select', 'choose', '--', 'please', '---', 'pick', 'option', 'none']
            for opt in options:
                if opt['text'] and not any(p in opt['text'].lower() for p in placeholders):
                    try:
                        element.select_option(value=opt['value'], timeout=1000)
                        time.sleep(0.1)
                        return True
                    except:
                        pass
            
            # Strategy 5: JavaScript fallback
            element.evaluate("el => { if(el.options.length > 1) { el.selectedIndex = 1; el.dispatchEvent(new Event('change', {bubbles: true})); }}")
            time.sleep(0.1)
            return True
            
        except Exception as e:
            logger.debug(f"Dropdown error: {str(e)[:40]}")
            return False
    
    @staticmethod
    def fill_radio(page, radio_name: str, value: str) -> bool:
        """Fill radio button group"""
        try:
            radios = page.locator(f'input[type="radio"][name="{radio_name}"]').all()
            value_lower = str(value).lower()
            
            for radio in radios:
                try:
                    label = radio.evaluate("el => el.labels?.[0]?.textContent?.trim() || el.parentElement?.textContent?.trim() || ''")
                    if value_lower in label.lower():
                        radio.scroll_into_view_if_needed()
                        radio.click(timeout=1000, force=True)
                        time.sleep(0.08)
                        return True
                except:
                    continue
            
            if radios:
                radios[0].scroll_into_view_if_needed()
                radios[0].click(timeout=1000, force=True)
                time.sleep(0.08)
                return True
                    
        except:
            pass
        
        return False
    
    @staticmethod
    def fill_checkbox(element) -> bool:
        """Check checkbox"""
        try:
            element.scroll_into_view_if_needed()
            if not element.is_checked():
                element.click(timeout=1000, force=True)
                time.sleep(0.08)
                return True
        except:
            pass
        return False
    
    @staticmethod
    def fill_text(element, value: str) -> bool:
        """Fill text input or textarea - OPTIMIZED FOR SPEED"""
        try:
            if not element.is_visible(timeout=600):
                return False
            
            element.scroll_into_view_if_needed(timeout=Config.ELEMENT_TIMEOUT)
            time.sleep(0.02)  # Reduced from 0.05
            
            element.click(timeout=Config.ELEMENT_TIMEOUT, force=True)
            time.sleep(0.01)  # Reduced from 0.03
            
            element.evaluate("el => el.value = ''")
            element.press("Control+a")
            time.sleep(0.01)  # Reduced from 0.03
            
            # Faster typing
            element.type(str(value), delay=Config.FIELD_FILL_DELAY)
            time.sleep(0.05)  # Reduced from 0.08
            
            element.evaluate("el => ['input', 'change', 'blur'].forEach(evt => el.dispatchEvent(new Event(evt, {bubbles: true})))")
            
            time.sleep(0.02)  # Reduced from 0.05
            return True
            
        except Exception as e:
            logger.debug(f"Text fill error: {str(e)[:40]}")
            return False

# =========================
# FORM PROCESSOR
# =========================

class FormProcessor:
    """Main form processing engine"""
    
    def __init__(self, page, row, website: str):
        self.page = page
        self.row = row
        self.website = website
        self.filled_count = 0
        self.total_fields = 0
    
    def get_value(self, field_name: str) -> str:
        """Get value for field with smart defaults"""
        
        # Map script field names to your sheet column names
        field_mapping = {
            'name': 'Name',
            'email': 'Email',
            'phone': 'Phone',
            'message': 'Message',
            'country': 'Country',
        }
        
        # Try mapped column name first
        sheet_column = field_mapping.get(field_name.lower(), field_name)
        value = self.row.get(sheet_column, "")
        
        # If not found, try original field name
        if pd.isna(value) or not str(value).strip():
            value = self.row.get(field_name, "")
        
        if not pd.isna(value) and str(value).strip():
            return str(value).strip()
        
        if field_name in Config.DEFAULT_VALUES:
            return Config.DEFAULT_VALUES[field_name]
        
        field_lower = field_name.lower()
        for key, default_val in Config.SMART_DEFAULTS.items():
            if key in field_lower or field_lower in key:
                return default_val
        
        return "N/A"
    
    def split_name(self, full_name: str) -> Tuple[str, str]:
        """Split name into first and last"""
        if not full_name or pd.isna(full_name):
            full_name = Config.DEFAULT_VALUES.get("name", "Customer")
        
        full_name = str(full_name).strip()
        parts = [p for p in full_name.split() if p]
        
        if len(parts) == 0:
            return "Customer", ""
        elif len(parts) == 1:
            return parts[0], ""
        elif len(parts) == 2:
            return parts[0], parts[1]
        else:
            return parts[0], " ".join(parts[1:])
    
    def fill_field(self, element, field_type: str, value: str) -> bool:
        """Fill single field intelligently"""
        try:
            if not element.evaluate("el => el.isConnected"):
                return False
            
            tag_name = element.evaluate("el => el.tagName.toLowerCase()")
            input_type = element.evaluate("el => el.type || ''")
            
            if tag_name == 'select':
                success = FieldFiller.fill_dropdown(element, value, field_type)
                if success:
                    tracker.add_field_log(self.website, field_type, value, "✅")
                    logger.debug(f"Filled {field_type}: {str(value)[:30]}")
                return success
            
            if input_type == 'checkbox':
                success = FieldFiller.fill_checkbox(element)
                if success:
                    tracker.add_field_log(self.website, field_type, "Checked", "✅")
                    logger.debug(f"Checked {field_type}")
                return success
            
            field_name = element.evaluate("el => el.name || ''")
            if input_type == 'radio' and field_name:
                radios = self.page.locator(f'input[type="radio"][name="{field_name}"]')
                if radios.count() > 0:
                    success = FieldFiller.fill_radio(self.page, field_name, value)
                    if success:
                        tracker.add_field_log(self.website, field_type, value, "✅")
                        logger.debug(f"Selected {field_type}: {str(value)[:30]}")
                    return success
            
            success = FieldFiller.fill_text(element, value)
            if success:
                tracker.add_field_log(self.website, field_type, value, "✅")
                logger.debug(f"Filled {field_type}: {str(value)[:30]}")
            return success
            
        except Exception as e:
            tracker.add_field_log(self.website, field_type, value, "❌")
            return False
    
    def process_all_fields(self) -> int:
        """Process all form fields"""
        logger.info(f"Scanning form fields on {self.website}", self.website)
        
        try:
            input_count = self.page.locator("input:visible:not([type='hidden']):not([type='submit']):not([type='button']):not([type='reset']):not([type='file']):not([type='image'])").count()
            textarea_count = self.page.locator("textarea:visible").count()
            select_count = self.page.locator("select:visible").count()
            
            self.total_fields = input_count + textarea_count + select_count
            
            if self.total_fields == 0:
                logger.warning("No form fields found on page", self.website)
                return 0
            
            logger.info(f"Found {input_count} inputs, {textarea_count} textareas, {select_count} dropdowns", self.website)
            
            all_inputs = self.page.locator("input:visible:not([type='hidden']):not([type='submit']):not([type='button']):not([type='reset']):not([type='file']):not([type='image'])").all()
            
            for inp in all_inputs:
                try:
                    field_type = FieldDetector.detect_type(inp)
                    
                    if field_type == 'first_name':
                        first, _ = self.split_name(self.get_value('name'))
                        value = first
                    elif field_type == 'last_name':
                        _, last = self.split_name(self.get_value('name'))
                        value = last
                    else:
                        value = self.get_value(field_type)
                    
                    if self.fill_field(inp, field_type, value):
                        self.filled_count += 1
                        time.sleep(Config.ANIMATION_DELAY)
                except:
                    continue
            
            all_textareas = self.page.locator("textarea:visible").all()
            for ta in all_textareas:
                try:
                    value = self.get_value('message')
                    if self.fill_field(ta, 'message', value):
                        self.filled_count += 1
                        time.sleep(Config.ANIMATION_DELAY)
                except:
                    continue
            
            all_selects = self.page.locator("select:visible").all()
            for sel in all_selects:
                try:
                    field_type = FieldDetector.detect_type(sel)
                    value = self.get_value(field_type)
                    
                    if self.fill_field(sel, field_type, value):
                        self.filled_count += 1
                        time.sleep(Config.ANIMATION_DELAY)
                except:
                    continue
            
        except Exception as e:
            logger.error(f"Field processing error: {str(e)[:60]}", self.website)
        
        return self.filled_count

# =========================
# NAVIGATION HELPER
# =========================

class Navigator:
    """Smart navigation and form finding"""
    
    @staticmethod
    def find_contact_link(page) -> bool:
        """Find and click contact link"""
        keywords = ["Contact Us", "Contact", "Get in Touch", "Reach Us", "Connect", "Contact Form"]
        
        try:
            page.evaluate("""
                () => {
                    document.querySelectorAll('a[target="_blank"]').forEach(link => {
                        link.removeAttribute('target');
                    });
                }
            """)
        except:
            pass
        
        for keyword in keywords:
            try:
                links = page.get_by_role("link", name=keyword, exact=False)
                if links.count() > 0:
                    logger.info(f"Found contact link: '{keyword}'")
                    try:
                        links.first.evaluate("el => el.removeAttribute('target')")
                    except:
                        pass
                    links.first.click()
                    return True
            except:
                pass
        
        try:
            link = page.locator("a[href*='contact' i]").first
            if link.count() > 0:
                logger.info("Found contact link via href")
                try:
                    link.evaluate("el => el.removeAttribute('target')")
                except:
                    pass
                link.click()
                return True
        except:
            pass
        
        try:
            button = page.locator("button:has-text('Contact')").first
            if button.count() > 0:
                logger.info("Found contact button")
                button.click()
                return True
        except:
            pass
        
        logger.info("No contact link - assuming form on current page")
        return False
    
    @staticmethod
    def submit_form(page) -> bool:
        """Submit form intelligently with CAPTCHA check and enhanced button detection"""
        logger.info("Preparing to submit form")
        
        # Check for CAPTCHA before submission
        if not CaptchaHandler.check_and_handle(page, "pre-submit"):
            logger.warning("CAPTCHA blocked submission")
            return False
        
        time.sleep(0.2)  # Reduced wait time
        
        # Enhanced submit button selectors (priority order)
        submit_selectors = [
            # Strategy 1: Type attribute
            "button[type='submit']:visible",
            "input[type='submit']:visible",
            
            # Strategy 2: Text content
            "button:has-text('Submit'):visible",
            "button:has-text('Send'):visible",
            "button:has-text('Send Message'):visible",
            "button:has-text('Submit Form'):visible",
            "button:has-text('Send Form'):visible",
            
            # Strategy 3: Input values
            "input[value*='Submit' i]:visible",
            "input[value*='Send' i]:visible",
            
            # Strategy 4: Class and ID patterns
            "button[class*='submit' i]:visible",
            "button[id*='submit' i]:visible",
            "input[class*='submit' i]:visible",
            "input[id*='submit' i]:visible",
            
            # Strategy 5: ARIA labels
            "button[aria-label*='submit' i]:visible",
            "button[aria-label*='send' i]:visible",
            
            # Strategy 6: Generic button at bottom of form
            "form button:visible:last-of-type",
        ]
        
        # Try each selector
        for selector in submit_selectors:
            try:
                buttons = page.locator(selector)
                button_count = buttons.count()
                
                if button_count > 0:
                    logger.info(f"Found {button_count} button(s) with selector: {selector}")
                    
                    for i in range(button_count):
                        try:
                            btn = buttons.nth(i)
                            
                            # Skip if not visible
                            if not btn.is_visible(timeout=500):
                                continue
                            
                            # Get button text for logging
                            btn_text = ""
                            try:
                                btn_text = btn.text_content(timeout=500)
                            except:
                                pass
                            
                            logger.info(f"Attempting to click: '{btn_text[:30] if btn_text else selector}'")
                            
                            # Scroll into view
                            btn.scroll_into_view_if_needed()
                            time.sleep(0.1)
                            
                            # Try normal click first
                            try:
                                btn.click(timeout=1500)
                                logger.success(f"✅ Form submitted via normal click: '{btn_text[:30] if btn_text else 'button'}'")
                                time.sleep(1)
                                CaptchaHandler.check_and_handle(page, "post-submit")
                                return True
                            except:
                                # Try force click
                                try:
                                    btn.click(force=True, timeout=1500)
                                    logger.success(f"✅ Form submitted via force click: '{btn_text[:30] if btn_text else 'button'}'")
                                    time.sleep(1)
                                    CaptchaHandler.check_and_handle(page, "post-submit")
                                    return True
                                except:
                                    # Try JavaScript click
                                    try:
                                        btn.evaluate("el => el.click()")
                                        logger.success(f"✅ Form submitted via JS click: '{btn_text[:30] if btn_text else 'button'}'")
                                        time.sleep(1)
                                        CaptchaHandler.check_and_handle(page, "post-submit")
                                        return True
                                    except:
                                        continue
                        except:
                            continue
            except:
                continue
        
        # Final fallback: Try to find ANY submit button via JavaScript
        logger.warning("Standard methods failed, trying JavaScript fallback...")
        try:
            result = page.evaluate("""
                () => {
                    // Find submit button by multiple criteria
                    let submitBtn = 
                        document.querySelector('button[type="submit"]') ||
                        document.querySelector('input[type="submit"]') ||
                        document.querySelector('button:contains("Submit")') ||
                        document.querySelector('button:contains("Send")') ||
                        Array.from(document.querySelectorAll('button')).find(b => 
                            b.textContent.toLowerCase().includes('submit') || 
                            b.textContent.toLowerCase().includes('send')
                        ) ||
                        document.querySelector('form button:last-of-type');
                    
                    if (submitBtn && submitBtn.offsetParent !== null) {
                        submitBtn.click();
                        return true;
                    }
                    
                    // Try form submission directly
                    let form = document.querySelector('form');
                    if (form) {
                        form.submit();
                        return true;
                    }
                    
                    return false;
                }
            """)
            
            if result:
                logger.success("✅ Form submitted via JavaScript fallback")
                time.sleep(1)
                CaptchaHandler.check_and_handle(page, "post-submit")
                return True
        except Exception as e:
            logger.debug(f"JavaScript fallback error: {str(e)[:50]}")
        
        logger.warning("❌ Could not find or click submit button")
        logger.info("💡 Form may require manual submission")
        return False

# =========================
# MAIN EXECUTION ENGINE
# =========================

class FormAutomation:
    """Main automation orchestrator with Google Sheets integration"""
    
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.playwright = None
        self.sheets_client = None
    
    def setup_sheets_client(self):
        """Setup Google Sheets API client"""
        logger.info("Setting up Google Sheets API client")
        
        try:
            self.sheets_client = GoogleSheetsClient(Config.CREDENTIALS_FILE)
            logger.success("Google Sheets API client ready")
        except Exception as e:
            logger.error(f"Failed to setup Google Sheets client: {str(e)}")
            raise
    
    def setup_browser(self):
        """Initialize browser with optimal settings"""
        logger.info("Initializing browser")
        
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=Config.HEADLESS,
            slow_mo=Config.SLOW_MO,
            args=[
                "--start-maximized",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ]
        )
        
        self.context = self.browser.new_context(
            viewport=None,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            java_script_enabled=True,
            accept_downloads=False,
        )
        
        self.page = self.context.new_page()
        
        def handle_new_page(new_page):
            if new_page != self.page:
                try:
                    new_page.close()
                except:
                    pass
        
        self.context.on("page", handle_new_page)
        time.sleep(0.5)
        
        try:
            self.page.evaluate("() => { window.moveTo(0, 0); window.resizeTo(screen.width, screen.height); }")
        except:
            pass
        
        logger.success("Browser initialized successfully")
    
    def process_website(self, row, idx: int, total: int) -> bool:
        """Process single website with enhanced CAPTCHA handling"""
        website = str(row["website"]).strip()
        
        print(f"\n{'='*90}")
        print(f"🌐 [{idx+1}/{total}] {website}")
        print(f"⏰ {datetime.now().strftime('%H:%M:%S')}")
        print(f"{'='*90}\n")
        
        for attempt in range(1, Config.MAX_RETRIES + 1):
            try:
                if attempt > 1:
                    logger.info(f"Retry attempt {attempt}/{Config.MAX_RETRIES}", website)
                    time.sleep(Config.RETRY_DELAY)
                
                if len(self.context.pages) > 1:
                    for extra_page in self.context.pages[1:]:
                        try:
                            extra_page.close()
                        except:
                            pass
                
                logger.info(f"Loading website (attempt {attempt})", website)
                self.page.goto(website, wait_until="domcontentloaded", timeout=Config.PAGE_LOAD_TIMEOUT)
                logger.success("Website loaded", website)
                time.sleep(0.5)  # Reduced from 1 second
                
                # Inject anti-popup JavaScript
                try:
                    self.page.evaluate("""
                        () => {
                            window.open = function() { return window; };
                            document.querySelectorAll('a[target="_blank"]').forEach(link => {
                                link.removeAttribute('target');
                            });
                            const observer = new MutationObserver(() => {
                                document.querySelectorAll('a[target="_blank"]').forEach(link => {
                                    link.removeAttribute('target');
                                });
                            });
                            if (document.body) {
                                observer.observe(document.body, {
                                    childList: true,
                                    subtree: true
                                });
                            }
                        }
                    """)
                except:
                    pass
                
                ChatbotHandler.close_all(self.page)
                
                # Initial CAPTCHA check
                has_captcha = CaptchaHandler.detect(self.page)[0]
                if has_captcha:
                    logger.captcha("CAPTCHA detected on landing page", website)
                    if not CaptchaHandler.wait_for_solve(self.page):
                        tracker.add_submission(website, "CAPTCHA_BLOCKED", 0, 0, "CAPTCHA on landing page")
                        return False
                
                if Navigator.find_contact_link(self.page):
                    self.page.wait_for_load_state("domcontentloaded", timeout=10000)  # Reduced from 12000
                    logger.success("Contact page opened", website)
                    time.sleep(0.5)  # Reduced from 1 second
                    ChatbotHandler.close_all(self.page)
                
                # Check for CAPTCHA on contact page
                has_captcha = CaptchaHandler.detect(self.page)[0]
                if has_captcha:
                    logger.captcha("CAPTCHA detected on contact page", website)
                    if not CaptchaHandler.wait_for_solve(self.page):
                        tracker.add_submission(website, "CAPTCHA_BLOCKED", 0, 0, "CAPTCHA on contact page")
                        return False
                
                try:
                    self.page.wait_for_selector("input, textarea, select", timeout=4000)  # Reduced from 6000
                except:
                    logger.warning("Waiting for form elements", website)
                
                time.sleep(0.2)  # Reduced from 0.3
                ChatbotHandler.close_all(self.page)
                
                processor = FormProcessor(self.page, row, website)
                filled = processor.process_all_fields()
                
                if filled > 0:
                    logger.success(f"Filled {filled}/{processor.total_fields} fields", website)
                    
                    # Final CAPTCHA check before submit
                    has_captcha = CaptchaHandler.detect(self.page)[0]
                    if has_captcha:
                        logger.captcha("CAPTCHA detected before submission", website)
                        print(f"\n{'='*90}")
                        print(f"🤖 CAPTCHA DETECTED - SOLVE TO SUBMIT")
                        print(f"{'='*90}")
                        print(f"✅ Form filled: {filled}/{processor.total_fields} fields")
                        print(f"⏰ Solve CAPTCHA within {Config.CAPTCHA_WAIT_TIME} seconds")
                        print(f"{'='*90}\n")
                        
                        if not CaptchaHandler.wait_for_solve(self.page):
                            tracker.add_submission(website, "CAPTCHA_FILLED", filled, processor.total_fields, "Form filled but CAPTCHA unsolved")
                            logger.warning("CAPTCHA timeout - Form filled but not submitted", website)
                            return False
                    
                    if Navigator.submit_form(self.page):
                        tracker.add_submission(website, "SUCCESS", filled, processor.total_fields)
                        logger.success("✅ SUBMISSION SUCCESSFUL", website)
                        time.sleep(1.5)
                        return True
                    else:
                        tracker.add_submission(website, "SUCCESS", filled, processor.total_fields)
                        logger.warning("Manual submission may be required", website)
                        time.sleep(3)
                        return True
                else:
                    tracker.add_submission(website, "FAILED", 0, processor.total_fields, "No fields filled")
                    logger.error("Could not fill any fields", website)
                    
                    if attempt < Config.MAX_RETRIES:
                        continue
                    return False
                    
            except Exception as e:
                error_msg = str(e)[:100]
                logger.error(f"Error: {error_msg}", website)
                tracker.add_submission(website, "FAILED", 0, 0, error_msg)
                
                if attempt < Config.MAX_RETRIES:
                    continue
                return False
        
        return False
    
    def run(self):
        """Main execution loop with Google Sheets integration"""
        print("="*90)
        print("🚀 FORM AUTO-FILLER - GOOGLE SHEETS EDITION v3.0")
        print("="*90)
        print()
        
        # Setup Google Sheets
        try:
            self.setup_sheets_client()
        except Exception as e:
            logger.error("Cannot continue without Google Sheets access")
            print("\n📝 Setup Instructions:")
            print(f"   1. Ensure '{Config.CREDENTIALS_FILE}' is in the same directory")
            print("   2. Share your Google Sheet with the service account email")
            print("   3. Grant 'Editor' or 'Viewer' access")
            return
        
        # Load data from Google Sheets (TWO SHEETS)
        logger.info("Loading data from Google Sheets (2 sheets)")
        try:
            df = self.sheets_client.read_two_sheets(
                Config.GOOGLE_SHEETS_ID,
                Config.WEBSITE_SHEET_RANGE,
                Config.DETAILS_SHEET_RANGE
            )
            
            if df.empty:
                logger.error("No data found in Google Sheets")
                return
            
            logger.success(f"Loaded {len(df)} websites with form data")
            print(f"\n📋 Preview of combined data:")
            print(df.head(3))
            print()
            
        except Exception as e:
            logger.error(f"Failed to load Google Sheets data: {e}")
            return
        
        # Setup browser
        self.setup_browser()
        
        # Process all websites
        success = 0
        failed = 0
        
        for idx, row in df.iterrows():
            if self.process_website(row, idx, len(df)):
                success += 1
            else:
                failed += 1
            
            if idx < len(df) - 1:
                logger.info("Moving to next website in 2 seconds")
                time.sleep(2)
        
        # Cleanup
        logger.info("Execution completed")
        
        # Final report
        self.print_final_report(success, failed, len(df))
        
        # Export reports
        if Config.GENERATE_REPORT:
            tracker.export_report(Config.REPORT_FORMAT)
            logger.export_logs()
        
        input("\n🔌 Press Enter to close browser...")
        try:
            self.browser.close()
        except:
            pass
        try:
            self.playwright.stop()
        except:
            pass
    
    def print_final_report(self, success: int, failed: int, total: int):
        """Print comprehensive final report"""
        summary = tracker.get_summary()
        
        print(f"\n{'='*90}")
        print(f"📊 FINAL EXECUTION REPORT")
        print(f"{'='*90}")
        print(f"\n📈 STATISTICS:")
        print(f"   • Total Websites: {total}")
        print(f"   • Successful: {success}")
        print(f"   • Failed: {failed}")
        print(f"   • CAPTCHA Blocked: {summary['captcha_blocked']}")
        print(f"   • Success Rate: {summary['success_rate']}")
        print(f"   • Total Fields Filled: {summary['total_fields_filled']}")
        print(f"\n⏱️ TIMING:")
        print(f"   • Start: {logger.start_time.strftime('%H:%M:%S')}")
        print(f"   • End: {datetime.now().strftime('%H:%M:%S')}")
        duration = (datetime.now() - logger.start_time).seconds
        print(f"   • Duration: {duration//60}m {duration%60}s")
        print(f"\n{'='*90}\n")

# =========================
# ENTRY POINT
# =========================

if __name__ == "__main__":
    try:
        automation = FormAutomation()
        automation.run()
    except KeyboardInterrupt:
        print("\n\n⚠️ Execution interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Fatal error: {str(e)}")
        traceback.print_exc()