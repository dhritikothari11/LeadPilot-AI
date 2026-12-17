import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import ValidationError
from .workflow import Workflow
load_dotenv()
app=FastAPI(title='LeadPilot AI',version='0.1.0')
workflow=Workflow(os.getenv('LEADPILOT_DB','leadpilot.db'),os.getenv('LEADPILOT_MODE','offline'),os.getenv('PROMPT_VERSION','v2'))
@app.get('/',response_class=HTMLResponse)
def dashboard():return (Path(__file__).parent/'dashboard.html').read_text()
@app.post('/webhooks/{source}')
def webhook(source:str,payload:dict):
    if source not in ('instagram','website'):raise HTTPException(404,'Unknown source')
    try:return workflow.ingest(source,payload)
    except (ValidationError,AttributeError,TypeError,ValueError) as e:raise HTTPException(422,'Invalid source payload') from e
    except RuntimeError as e:raise HTTPException(503,str(e)) from e
@app.get('/leads')
def leads():return workflow.leads()
@app.get('/leads/{lead_id}/history')
def history(lead_id:str):return workflow.history(lead_id)
@app.get('/outbox')
def outbox():return workflow.outbox()
@app.get('/errors')
def errors():return workflow.errors()
@app.post('/webhooks/{source}/no-reply')
def no_reply(source:str,payload:dict):
    if source not in ('instagram','website'):raise HTTPException(404,'Unknown source')
    try:return workflow.ingest(source,payload,no_reply=True)
    except (ValidationError,AttributeError,TypeError,ValueError) as e:raise HTTPException(422,'Invalid source payload') from e
