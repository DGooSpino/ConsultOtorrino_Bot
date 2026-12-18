import os
import re
from datetime import datetime
import pandas as pd
from dotenv import load_dotenv
from google import genai

load_dotenv()

CITAS_CSV = "citas_registradas.csv"
HISTORIAL_CSV = "historial_clinico_orl.csv"

COLUMNAS_CITAS = [
    "dni",
    "paciente",
    "fecha",
    "hora",
    "sintomas",
    "prioridad_ia",
    "especialidad_triage",
    "estado",
]

COLUMNAS_HISTORIAL = [
    "dni",
    "paciente",
    "fecha",
    "diagnostico",
    "examenes",
    "tratamiento_receta",
    "derivacion",
    "estado_atencion",
]

sesiones: dict[str, dict] = {}


def inicializar_csvs() -> None:
    if not os.path.exists(CITAS_CSV) or os.path.getsize(CITAS_CSV) == 0:
        pd.DataFrame(columns=COLUMNAS_CITAS).to_csv(CITAS_CSV, index=False)
    if not os.path.exists(HISTORIAL_CSV) or os.path.getsize(HISTORIAL_CSV) == 0:
        pd.DataFrame(columns=COLUMNAS_HISTORIAL).to_csv(HISTORIAL_CSV, index=False)


def menu_principal() -> str:
    return (
        "¡Hola! Bienvenido al *Consultorio de Otorrinolaringología*.\n"
        "¿Qué deseas hacer? Escribe el número:\n\n"
        "1. *Agendar cita*\n"
        "2. *Consultar cita*\n"
        "3. *Ver recetas / indicaciones*\n"
        "4. *Cancelar cita*\n\n"
        "(Escribe *menu* en cualquier momento para volver aquí)"
    )


def tipificar_sintomas_orl(sintomas: str) -> tuple[str, str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return "Media", "ORL General"

    prompt = (
        "Eres un asistente de pre-triaje de Otorrinolaringología (ORL). "
        "Analiza estos síntomas y responde SOLO en este formato exacto:\n"
        "PRIORIDAD: [Baja|Media|Alta]\n"
        "AREA: [Otología|Rinología|Laringología/Faringología|ORL General]\n"
        f"Síntomas: {sintomas}"
    )
    try:
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        texto = (resp.text or "").strip()
        prioridad = "Media"
        area = "ORL General"
        for linea in texto.splitlines():
            if linea.upper().startswith("PRIORIDAD:"):
                val = linea.split(":", 1)[1].strip().capitalize()
                if val in {"Baja", "Media", "Alta"}:
                    prioridad = val
            elif linea.upper().startswith("AREA:"):
                area = linea.split(":", 1)[1].strip()
        return prioridad, area
    except Exception:
        return "Media", "ORL General"


def guardar_cita(datos: dict) -> None:
    inicializar_csvs()
    df = pd.read_csv(CITAS_CSV, dtype=str).fillna("")
    nueva_fila = pd.DataFrame([datos])
    df = pd.concat([df, nueva_fila], ignore_index=True)
    for col in COLUMNAS_CITAS:
        if col not in df.columns:
            df[col] = ""
    df[COLUMNAS_CITAS].to_csv(CITAS_CSV, index=False)


def buscar_recetas_por_fecha_y_dni(fecha_str: str, dni_str: str) -> str:
    inicializar_csvs()
    df = pd.read_csv(HISTORIAL_CSV, dtype=str).fillna("")
    if df.empty:
        return "No hay historial clínico registrado todavía."

    filtro = df[
        (df["fecha"].str.strip() == fecha_str.strip())
        & (df["dni"].str.strip() == dni_str.strip())
    ]

    if filtro.empty:
        return (
            f"No encontré registros médicos para el DNI *{dni_str}* "
            f"en la fecha *{fecha_str}*."
        )

    bloques = [f"*Receta / Indicación médica*\nFecha: {fecha_str} | DNI: {dni_str}"]
    for _, row in filtro.iterrows():
        paciente = row.get("paciente", "Paciente")
        diagnostico = row.get("diagnostico", "No especificado")
        receta = row.get("tratamiento_receta", "Sin receta registrada")
        examenes = row.get("examenes", "")
        texto = (
            f"Paciente: *{paciente}*\n"
            f"Diagnóstico: {diagnostico}\n"
            f"Tratamiento / Receta: {receta}"
        )
        if examenes:
            texto += f"\nExámenes: {examenes}"
        bloques.append(texto)

    return "\n\n---\n\n".join(bloques)


def procesar_mensaje(remitente: str, texto_raw: str) -> str:
    inicializar_csvs()
    texto = (texto_raw or "").strip()

    if remitente not in sesiones:
        sesiones[remitente] = {"paso": "MENU", "datos": {}}

    if texto.lower() in {"menu", "menú", "inicio", "hola", "/start"}:
        sesiones[remitente] = {"paso": "MENU", "datos": {}}
        return menu_principal()

    estado = sesiones[remitente]
    paso = estado["paso"]
    datos = estado["datos"]

    # --- MENÚ PRINCIPAL ---
    if paso == "MENU":
        if texto == "1":
            estado["paso"] = "AGENDAR_DNI"
            estado["datos"] = {}
            return "Perfecto. Por favor ingresa el *DNI* del paciente (8 dígitos):"
        if texto == "2":
            estado["paso"] = "CONSULTAR_DNI"
            return "Ingresa el *DNI* (8 dígitos) para consultar tus citas:"
        if texto == "3":
            estado["paso"] = "RECETA_FECHA"
            estado["datos"] = {}
            return (
                "Para buscar tu receta, primero ingresa la *fecha de atención* "
                "en formato *AAAA-MM-DD* (ejemplo: 2026-12-02):"
            )
        if texto == "4":
            estado["paso"] = "CANCELAR_DNI"
            return "Ingresa el *DNI* (8 dígitos) de la cita que deseas cancelar:"
        return "Opción no válida.\n\n" + menu_principal()

    # --- 1. AGENDAR CITA ---
    if paso == "AGENDAR_DNI":
        dni = re.sub(r"\D", "", texto)
        if len(dni) != 8:
            return "El DNI debe tener exactamente *8 dígitos*. Inténtalo de nuevo:"
        datos["dni"] = dni
        estado["paso"] = "AGENDAR_NOMBRE"
        return "Gracias. Ahora ingresa el *nombre completo* del paciente:"

    if paso == "AGENDAR_NOMBRE":
        if len(texto) < 2:
            return "Por favor ingresa un *nombre completo* válido:"
        datos["paciente"] = texto
        estado["paso"] = "AGENDAR_FECHA"
        return "Ingresa la *fecha* deseada en formato *AAAA-MM-DD* (ej. 2026-12-05):"

    if paso == "AGENDAR_FECHA":
        try:
            datetime.strptime(texto, "%Y-%m-%d")
        except ValueError:
            return "Formato de fecha inválido. Usa *AAAA-MM-DD* (ejemplo: 2026-12-05):"
        datos["fecha"] = texto
        estado["paso"] = "AGENDAR_HORA"
        return "Indica la *hora* o turno preferido (ejemplo: 10:00 AM o 16:30):"

    if paso == "AGENDAR_HORA":
        datos["hora"] = texto
        estado["paso"] = "AGENDAR_SINTOMAS"
        return "Describe brevemente los *síntomas ORL* (oído, nariz o garganta):"

    if paso == "AGENDAR_SINTOMAS":
        prioridad, area = tipificar_sintomas_orl(texto)
        cita = {
            "dni": datos["dni"],
            "paciente": datos["paciente"],
            "fecha": datos["fecha"],
            "hora": datos["hora"],
            "sintomas": texto,
            "prioridad_ia": prioridad,
            "especialidad_triage": area,
            "estado": "Pendiente",
        }
        guardar_cita(cita)
        sesiones[remitente] = {"paso": "MENU", "datos": {}}
        return (
            "*Cita registrada correctamente*\n\n"
            f"Paciente: *{cita['paciente']}* (DNI: {cita['dni']})\n"
            f"Fecha y hora: *{cita['fecha']}* — {cita['hora']}\n"
            f"Triaje IA: Prioridad *{prioridad}* | Área: *{area}*\n"
            f"Estado: *{cita['estado']}*\n\n"
            + menu_principal()
        )

    # --- 2. CONSULTAR CITA ---
    if paso == "CONSULTAR_DNI":
        dni = re.sub(r"\D", "", texto)
        sesiones[remitente] = {"paso": "MENU", "datos": {}}
        df = pd.read_csv(CITAS_CSV, dtype=str).fillna("")
        halladas = df[df["dni"].str.strip() == dni]
        if halladas.empty:
            return f"No se encontraron citas para el DNI *{dni}*.\n\n" + menu_principal()
        lineas = [f"*Citas para DNI {dni}:*"]
        for _, r in halladas.iterrows():
            lineas.append(
                f"• *{r.get('fecha', '')}* ({r.get('hora', '')}) — "
                f"Estado: *{r.get('estado', '')}* | Triaje: {r.get('prioridad_ia', '')}"
            )
        return "\n".join(lineas) + "\n\n" + menu_principal()

    # --- 3. RECETAS (FECHA PRIMERO, LUEGO DNI) ---
    if paso == "RECETA_FECHA":
        try:
            datetime.strptime(texto, "%Y-%m-%d")
        except ValueError:
            return (
                "La fecha no tiene el formato *AAAA-MM-DD*.\n"
                "Por favor escríbela así (ejemplo: 2026-12-02):"
            )
        datos["fecha_receta"] = texto
        estado["paso"] = "RECETA_DNI"
        return (
            f"Fecha *{texto}* registrada.\n"
            "Ahora ingresa el *DNI* del paciente (8 dígitos):"
        )

    if paso == "RECETA_DNI":
        dni = re.sub(r"\D", "", texto)
        if len(dni) != 8:
            return "El DNI debe tener *8 dígitos*. Inténtalo de nuevo:"
        fecha_receta = datos.get("fecha_receta", "")
        respuesta = buscar_recetas_por_fecha_y_dni(fecha_receta, dni)
        sesiones[remitente] = {"paso": "MENU", "datos": {}}
        return respuesta + "\n\n" + menu_principal()

    # --- 4. CANCELAR CITA ---
    if paso == "CANCELAR_DNI":
        dni = re.sub(r"\D", "", texto)
        sesiones[remitente] = {"paso": "MENU", "datos": {}}
        df = pd.read_csv(CITAS_CSV, dtype=str).fillna("")
        mask = (df["dni"].str.strip() == dni) & (df["estado"].str.lower() != "cancelada")
        if not mask.any():
            return f"No encontré una cita activa para cancelar con DNI *{dni}*.\n\n" + menu_principal()
        df.loc[mask, "estado"] = "Cancelada"
        df.to_csv(CITAS_CSV, index=False)
        return f"La cita asociada al DNI *{dni}* fue marcada como *Cancelada*.\n\n" + menu_principal()

    sesiones[remitente] = {"paso": "MENU", "datos": {}}
    return menu_principal()