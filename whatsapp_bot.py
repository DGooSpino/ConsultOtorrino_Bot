from fastapi import FastAPI, Form
from fastapi.responses import Response
from twilio.twiml.messaging_response import MessagingResponse
from bot_logic import inicializar_csvs, procesar_mensaje

app = FastAPI(title="Bot WhatsApp Consultorio ORL")


@app.on_event("startup")
def startup_event():
    inicializar_csvs()


@app.get("/")
def healthcheck():
    return {"status": "ok", "servicio": "Bot Consultorio ORL"}


@app.post("/webhook/whatsapp")
async def webhook_whatsapp(From: str = Form(""), Body: str = Form("")):
    respuesta_texto = procesar_mensaje(From, Body)
    twiml = MessagingResponse()
    twiml.message(respuesta_texto)
    return Response(content=str(twiml), media_type="application/xml")