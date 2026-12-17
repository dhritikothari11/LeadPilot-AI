"""Configure a local secret without echoing it or committing it."""
from getpass import getpass
from pathlib import Path
from dotenv import set_key
import os
p=Path(__file__).resolve().parent/'.env'
key=getpass('Enter a Gemini API key (hidden): ').strip()
if not key: raise SystemExit('Invalid key format')
if not p.exists(): p.touch(mode=0o600)
if os.name!='nt': p.chmod(0o600)
for name,value in {'GEMINI_API_KEY':key,'GEMINI_MODEL':'gemini-2.5-flash','LEADPILOT_MODE':'gemini','PROMPT_VERSION':'v2'}.items(): set_key(str(p),name,value)
print('Local configuration saved. Run: python -m eval.run --mode gemini')
