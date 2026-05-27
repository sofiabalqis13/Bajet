import pdfplumber
import re
import os
import platform
from datetime import datetime
from decimal import Decimal, InvalidOperation
from PIL import Image

POPPLER_PATH = None

try:
    from pdf2image import convert_from_path
    import pytesseract
    if platform.system() == 'Windows':
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        POPPLER_PATH = r'C:\Users\user\Downloads\poppler\poppler-25.12.0\Library\bin'
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp'}


def parse_amex_pdf(file_path):
    ext = os.path.splitext(file_path)[1].lower()

    if ext in IMAGE_EXTENSIONS:
        text = extract_text_from_image(file_path)
    else:
        text = extract_text_pdfplumber(file_path)
        if not text or len(text.strip()) < 50:
            text = extract_text_ocr_pdf(file_path)

    if not text:
        return []

    return universal_parse(text)


def extract_text_pdfplumber(file_path):
    try:
        full_text = ''
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    full_text += t + '\n'
        return full_text
    except Exception as e:
        print(f"pdfplumber error: {e}")
        return ''


def extract_text_ocr_pdf(file_path):
    if not OCR_AVAILABLE:
        return ''
    try:
        images = convert_from_path(file_path, dpi=250, poppler_path=POPPLER_PATH)
        full_text = ''
        for image in images:
            t = pytesseract.image_to_string(image, lang='eng')
            full_text += t + '\n'
        return full_text
    except Exception as e:
        print(f"OCR PDF error: {e}")
        return ''


def extract_text_from_image(file_path):
    if not OCR_AVAILABLE:
        return ''
    try:
        image = Image.open(file_path)
        text = pytesseract.image_to_string(image, lang='eng')
        return text
    except Exception as e:
        print(f"OCR image error: {e}")
        return ''


def universal_parse(text):
    """
    Universal parser — tries every known date format.
    Returns the best result (most transactions found).
    """
    all_results = []

    # Try every parser
    parsers = [
        parse_ddmmm_year,       # BSN: 01APR2025 or 01APR (with year detection)
        parse_ddslashmm,        # DD/MM/YYYY or DD/MM/YY
        parse_dddashmm,         # DD-MM-YYYY
        parse_yyyymmdd,         # YYYY-MM-DD
        parse_dd_mon_yyyy,      # 01 Apr 2025
        parse_mon_dd_yyyy,      # Apr 01 2025
        parse_mmslashdd,        # MM/DD/YYYY (US format)
    ]

    for parser in parsers:
        try:
            result = parser(text)
            if result:
                all_results.append(result)
        except Exception as e:
            print(f"Parser error {parser.__name__}: {e}")
            continue

    if not all_results:
        return []

    # Return the parser that found most transactions
    return max(all_results, key=len)


def parse_ddmmm_year(text):
    """BSN and similar: 01APR desc terminal amount- balance (all on one line)"""
    transactions = []
    lines = text.split('\n')
    year = detect_year(text)

    for line in lines:
        line = line.strip()
        # Single line format: 01APR Description 08914 65.00- 322.44
        m = re.match(r'^(\d{1,2}[A-Z]{3})\s+(.+?)\s+(\d{3,6})\s+([\d,]+\.\d{2})(-?)\s+[\d,]+\.\d{2}\s*$', line)
        if m:
            date_str = m.group(1) + year
            try:
                parsed_date = datetime.strptime(date_str, '%d%b%Y').date()
            except ValueError:
                continue
            desc = re.sub(r'\s+', ' ', m.group(2)).strip()
            amount = clean_amount(m.group(4))
            is_credit = m.group(5) != '-'
            # Override with keyword detection
            dl = desc.lower()
            if any(k in dl for k in ['receive', 'credit transfer', 'qr p2p', 'ibg inc', 'crr ']):
                is_credit = True
            elif any(k in dl for k in ['debit transfer', 'transfer to', 'fpx to', 'purchase', 'dct ']):
                is_credit = False
            if amount and len(desc) >= 2:
                transactions.append({
                    'date': parsed_date,
                    'description': desc[:200],
                    'amount': amount,
                    'is_credit': is_credit
                })
        else:
            # Multi-line fallback: DDMMM on its own line
            dm = re.match(r'^(\d{1,2}[A-Z]{3})\s+(.*)', line)
            if dm:
                date_str = dm.group(1) + year
                try:
                    parsed_date = datetime.strptime(date_str, '%d%b%Y').date()
                except ValueError:
                    continue
                desc = dm.group(2).strip()
                m2 = re.search(r'([\d,]+\.\d{2})(-?)\s+[\d,]+\.\d{2}\s*$', line)
                if m2 and desc:
                    amount = clean_amount(m2.group(1))
                    is_credit = m2.group(2) != '-'
                    if amount and len(desc) >= 2:
                        transactions.append({
                            'date': parsed_date,
                            'description': desc[:200],
                            'amount': amount,
                            'is_credit': is_credit
                        })
    return transactions

def parse_ddslashmm(text):
    """DD/MM/YYYY or DD/MM/YY — most Malaysian banks"""
    transactions = []
    lines = text.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        # Fix OCR errors: 1103/2026 → 11/03/2026
        line = re.sub(r'(\d{2})(\d{2})/(\d{4})', r'\1/\2/\3', line)
        m = re.match(r'^(\d{2}/\d{2}/\d{2,4})\s*(.*)', line)
        if m:
            parsed_date = try_parse_date(m.group(1))
            if parsed_date:
                desc = m.group(2).strip()
                amount = None
                is_credit = False
                j = i + 1
                while j < len(lines) and j < i + 8:
                    next_line = lines[j].strip()
                    next_line = re.sub(r'(\d{2})(\d{2})/(\d{4})', r'\1/\2/\3', next_line)
                    if re.match(r'^\d{2}/\d{2}/\d{2,4}', next_line):
                        break
                    # Lone amount
                    lone = re.match(r'^([\d,]+\.\d{2})\s*(CR|DR)?$', next_line)
                    if lone:
                        amount = clean_amount(lone.group(1))
                        cr_dr = lone.group(2) or ''
                        is_credit = cr_dr.upper() == 'CR'
                        break
                    # Amount with CR/DR at end
                    end_amt = re.search(r'\s+([\d,]+\.\d{2})\s*(CR|DR)?$', next_line)
                    if end_amt:
                        val = clean_amount(end_amt.group(1))
                        if val and val < 100000:
                            amount = val
                            cr_dr = end_amt.group(2) or ''
                            is_credit = cr_dr.upper() == 'CR'
                            part = next_line[:end_amt.start()].strip()
                            if part and not re.match(r'^[\d\s\.,]+$', part):
                                desc += ' ' + part
                            break
                    # Amount with negative sign
                    neg_amt = re.search(r'([\d,]+\.\d{2})(-)\s+([\d,]+\.\d{2})', next_line)
                    if neg_amt:
                        amount = clean_amount(neg_amt.group(1))
                        is_credit = False
                        break
                    if next_line and not re.match(r'^[\d\s\.,]+$', next_line):
                        desc += ' ' + next_line
                    j += 1

                if not amount:
                    for k in range(i+1, min(i+5, len(lines))):
                        lone = re.match(r'^([\d,]+\.\d{2})$', lines[k].strip())
                        if lone:
                            amount = clean_amount(lone.group(1))
                            break

                desc = re.sub(r'\s+', ' ', desc).strip()
                # Detect credit from keywords
                if any(kw in desc.lower() for kw in ['crr ', 'credit transfer', 'receive', 'qr p2p', 'ibg inc', 'gaji', 'salary']):
                    is_credit = True

                if amount and len(desc) >= 2:
                    transactions.append({
                        'date': parsed_date,
                        'description': desc[:200],
                        'amount': amount,
                        'is_credit': is_credit
                    })
        i += 1
    return transactions


def parse_dddashmm(text):
    """DD-MM-YYYY"""
    transactions = []
    pattern = r'(\d{2}-\d{2}-\d{4})\s+(.+?)\s+([\d,]+\.\d{2})\s*(CR|DR)?'
    for m in re.finditer(pattern, text, re.MULTILINE):
        parsed_date = try_parse_date(m.group(1))
        if not parsed_date:
            continue
        amount = clean_amount(m.group(3))
        if not amount:
            continue
        cr_dr = m.group(4) or ''
        is_credit = cr_dr.upper() == 'CR'
        desc = re.sub(r'\s+', ' ', m.group(2)).strip()
        if len(desc) >= 2:
            transactions.append({'date': parsed_date, 'description': desc[:200], 'amount': amount, 'is_credit': is_credit})
    return transactions


def parse_yyyymmdd(text):
    """YYYY-MM-DD"""
    transactions = []
    pattern = r'(\d{4}-\d{2}-\d{2})\s+(.+?)\s+([\d,]+\.\d{2})\s*(CR|DR)?'
    for m in re.finditer(pattern, text, re.MULTILINE):
        parsed_date = try_parse_date(m.group(1))
        if not parsed_date:
            continue
        amount = clean_amount(m.group(3))
        if not amount:
            continue
        cr_dr = m.group(4) or ''
        is_credit = cr_dr.upper() == 'CR'
        desc = re.sub(r'\s+', ' ', m.group(2)).strip()
        if len(desc) >= 2:
            transactions.append({'date': parsed_date, 'description': desc[:200], 'amount': amount, 'is_credit': is_credit})
    return transactions


def parse_dd_mon_yyyy(text):
    """01 Apr 2025"""
    transactions = []
    pattern = r'(\d{1,2}\s+\w{3,9}\s+\d{4})\s+(.+?)\s+([\d,]+\.\d{2})\s*(CR|DR)?'
    for m in re.finditer(pattern, text, re.MULTILINE):
        parsed_date = try_parse_date(m.group(1))
        if not parsed_date:
            continue
        amount = clean_amount(m.group(3))
        if not amount:
            continue
        cr_dr = m.group(4) or ''
        is_credit = cr_dr.upper() == 'CR'
        desc = re.sub(r'\s+', ' ', m.group(2)).strip()
        if len(desc) >= 2:
            transactions.append({'date': parsed_date, 'description': desc[:200], 'amount': amount, 'is_credit': is_credit})
    return transactions


def parse_mon_dd_yyyy(text):
    """Apr 01 2025 or Apr 01, 2025"""
    transactions = []
    pattern = r'(\w{3,9}\s+\d{1,2}[,]?\s+\d{4})\s+(.+?)\s+([\d,]+\.\d{2})'
    for m in re.finditer(pattern, text, re.MULTILINE):
        parsed_date = try_parse_date(m.group(1).replace(',', ''))
        if not parsed_date:
            continue
        amount = clean_amount(m.group(3))
        if not amount:
            continue
        desc = re.sub(r'\s+', ' ', m.group(2)).strip()
        if len(desc) >= 2:
            transactions.append({'date': parsed_date, 'description': desc[:200], 'amount': amount, 'is_credit': False})
    return transactions


def parse_mmslashdd(text):
    """MM/DD/YYYY (US/Amex format)"""
    transactions = []
    pattern = r'(\d{2}/\d{2}/\d{4})\s+(.+?)\s+(\-?\$?[\d,]+\.\d{2})'
    for m in re.finditer(pattern, text, re.MULTILINE):
        date_str = m.group(1)
        try:
            parsed_date = datetime.strptime(date_str, '%m/%d/%Y').date()
        except ValueError:
            continue
        amount_str = m.group(3).replace('$', '').replace(',', '').strip()
        try:
            amount = Decimal(amount_str)
            is_credit = amount < 0
            amount = abs(amount)
        except InvalidOperation:
            continue
        if amount == 0:
            continue
        desc = re.sub(r'\s+', ' ', m.group(2)).strip()
        if len(desc) >= 2:
            transactions.append({'date': parsed_date, 'description': desc[:200], 'amount': amount, 'is_credit': is_credit})
    return transactions


def detect_year(text):
    """Extract year from statement text."""
    m = re.search(r'20\d{2}', text)
    if m:
        return m.group(0)
    return str(datetime.now().year)


def try_parse_date(date_str):
    date_str = date_str.strip()
    formats = [
        '%d/%m/%Y', '%d-%m-%Y', '%d/%m/%y', '%d-%m-%y',
        '%Y-%m-%d', '%d %b %Y', '%d %B %Y',
        '%b %d %Y', '%B %d %Y', '%b %d, %Y', '%B %d, %Y',
    ]
    for fmt in formats:
        try:
            parsed = datetime.strptime(date_str, fmt)
            if parsed.year < 2000:
                parsed = parsed.replace(year=parsed.year + 2000)
            return parsed.date()
        except ValueError:
            continue
    return None


def clean_amount(amount_str):
    try:
        cleaned = str(amount_str).replace(',', '').replace(' ', '').strip()
        if not cleaned or cleaned == 'None':
            return None
        amount = Decimal(cleaned)
        return amount if amount > 0 else None
    except (InvalidOperation, Exception):
        return None


def auto_categorize(description):
    desc = description.lower()
    rules = [
        (['netflix', 'spotify', 'hbo', 'hulu', 'disney', 'apple music',
          'amazon prime', 'youtube premium', 'iflix', 'viu', 'astro'], 'subscriptions'),
        (['grab food', 'grabfood', 'foodpanda', 'shopeefood', 'mcdonalds', 'mcd',
          'kfc', 'pizza', 'starbucks', 'oldtown', 'secret recipe', 'nando',
          'marrybrown', 'burger king', 'restaurant', 'cafe', 'mamak', 'kopitiam',
          'food', 'dining', 'sushi', 'dim sum', 'tealive', 'chatime',
          'gong cha', 'bakery', 'kedai makan'], 'food_dining'),
        (['grab', 'mycar', 'maxim', 'mrt', 'lrt', 'rapidkl',
          'parking', 'petronas', 'shell', 'bpetrol', 'petron', 'caltex',
          'plus highway', 'touch n go', 'tng', 'smarttag', 'duitnow qr',
          'taxi', 'uber', 'lalamove', 'airasia ride'], 'transportation'),
        (['shopee', 'lazada', 'zalora', 'amazon', 'ebay', 'aeon', 'tesco',
          'mydin', 'giant', 'lotus', 'parkson', 'sogo', 'isetan',
          'uniqlo', 'h&m', 'zara', 'cotton on', 'padini', 'bonia',
          'guardian', 'watsons', 'caring pharmacy', 'ikea', 'tiktok shop',
          'fpxpay shopee', 'fpxpay tiktok', 'shopeepay'], 'shopping'),
        (['tgv', 'gsc', 'mbo cinema', 'cinema', 'movie', 'concert',
          'bowling', 'karaoke', 'escape room', 'theme park',
          'sunway lagoon', 'genting', 'legoland'], 'entertainment'),
        (['tenaga', 'tnb', 'syabas', 'air selangor', 'indah water',
          'unifi', 'maxis', 'celcom', 'digi', 'umobile', 'yes 4g',
          'streamyx', 'time fibre', 'telekom', 'electric',
          'water bill', 'internet', 'phone bill'], 'bills_utilities'),
        (['hospital', 'clinic', 'klinik', 'pharmacy', 'farmasi',
          'doctor', 'dentist', 'pergigian', 'health', 'medical', 'dental'], 'health'),
        (['airasia', 'malaysia airlines', 'mas ', 'malindo', 'batik air',
          'hotel', 'resort', 'airbnb', 'agoda', 'booking.com', 'expedia',
          'flight', 'airport', 'klia', 'travel', 'vacation'], 'travel'),
        (['mr diy', 'mrdiy', 'ikea', 'ace hardware', 'renovation',
          'hardware', 'furniture', 'perabot', 'garden'], 'home_garden'),
        (['refund', 'credit', 'cashback', 'rebate', 'return',
          'reversal', 'pulangan', 'i-payment cr', 'crr '], 'credits_refunds'),
        (['donation', 'derma', 'charity', 'zakat', 'infaq',
          'masjid', 'mosque', 'tabung', 'wakaf'], 'charity'),
        (['gaji', 'salary', 'duitnow to account', 'amanah saham',
          'asb', 'ptptn', 'tabung haji', 'kwsp', 'epf', 'mara'], 'other'),
    ]
    for keywords, category in rules:
        for kw in keywords:
            if kw in desc:
                return category
    return 'other'