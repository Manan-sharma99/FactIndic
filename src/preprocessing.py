"""Unicode-aware preprocessing; script ID is an approximation, not language ID."""
import unicodedata as ud
from collections import Counter
from decimal import Decimal
import regex as re

def normalize_text(text):
    return re.sub(r'\s+', ' ', ud.normalize('NFC', str(text))).strip()

def tokens(text):
    return re.findall(r'[\p{L}\p{M}]+(?:[’\'-][\p{L}\p{M}]+)*|\p{Nd}+(?:[.,]\p{Nd}+)*', normalize_text(text))

def word_count(text): return len(tokens(text))

def cmi(text):
    a=b=0
    for t in tokens(text):
        if re.search(r'\p{Script=Devanagari}\p{L}|[\u0904-\u0939\u0958-\u0961]',t): a+=1
        elif re.search(r'\p{Script=Latin}',t): b+=1
    return {'indic':a,'english':b,'cmi':100*min(a,b)/(a+b) if a else None}

def safe_cmi(text, romanized=False): return None if romanized else cmi(text)['cmi']

def comparison_form(text):
    return normalize_text(''.join(str(ud.decimal(c)) if c.isdecimal() else c for c in str(text))).casefold()

SCALES={'crore':10**7,'करोड़':10**7,'करोड':10**7,'कोटी':10**7,'lakh':10**5,'लाख':10**5,'million':10**6,'मिलियन':10**6,'billion':10**9,'अरब':10**9,'हजार':1000,'हज़ार':1000,'thousand':1000}
NUMBER=re.compile(r'(?<![\p{Nd}.,])([+-]?\d+(?:,\d+)*(?:\.\d+)?)(?:\s*('+ '|'.join(SCALES)+r'))?(?!\d)',re.I)

def extract_numbers(text):
    out=Counter()
    for m in NUMBER.finditer(comparison_form(text)):
        n=Decimal(m[1].replace(',',''))*SCALES.get(m[2] or '',1)
        out[format(n.normalize(),'f')]+=1
    return out

def number_sentences(text):
    # Avoid splitting decimal points; punctuation/newlines are otherwise approximate boundaries.
    parts=re.split(r'(?<=[।!?])\s*|(?<=\.)\s+|\n+',normalize_text(text))
    return [{'id':f'S{i}','text':s} for i,s in enumerate((normalize_text(p) for p in parts if p.strip()),1)]

def format_numbered(text): return '\n'.join(f"[{s['id']}] {s['text']}" for s in number_sentences(text))

def validate_evidence(sentences, ids, quote):
    lookup={s['id']:s['text'] for s in sentences}
    if not ids or any(i not in lookup for i in ids): return False,'missing or unknown sentence ID'
    if not str(quote).strip(): return False,'empty quote'
    ok=normalize_text(quote) in normalize_text(' '.join(lookup[i] for i in ids))
    return ok,'' if ok else 'quote not found in cited sentences'


def summary_checks(text, language, words):
    n=word_count(text); script=cmi(text); a,b=script['indic'],script['english']; flags=[]
    if not words[0]<=n<=words[1]: flags.append('outside requested word range')
    if language in ('Hindi','Marathi','Nepali') and (a==0 or a < b): flags.append('unexpected output script; cannot distinguish Indic languages sharing Devanagari')
    if language=='English' and a>b: flags.append('unexpected output script')
    return {'word_count':n,'script_counts':script,'flags':flags}
