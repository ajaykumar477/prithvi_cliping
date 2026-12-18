import os

DEFAULT_MODEL='gemini-3.8-flash'
RETIRED_MODELS={'gemini-2.5-flash':DEFAULT_MODEL}

def model_name():
 configured=os.environ.get('GEMINI_MODEL','').strip()
 return RETIRED_MODELS.get(configured,configured) or DEFAULT_MODEL
