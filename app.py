from datetime import date
import pandas as pd
import streamlit as st
from bot_logic import (
    CITAS_CSV,
    HISTORIAL_CSV,
    COLUMNAS_HISTORIAL,
    guardar_cita,
    inicializar_csvs,
    procesar_mensaje,
    tipificar_sintomas_orl,
)

st.set_page_config(page_title="Consultorio ORL - Gestión Clínica", layout="wide")
inicializar_csvs()

st.title("Consultorio de Otorrinolaringología (ORL)")

tab1, tab2, tab3 = st.tabs(
    [
        "1. Citas Registradas y Triaje",
        "2. Atención Médica y Recetas",
        "3. Probar Bot en Vivo",
    ]
)

# --- PESTAÑA 1: CITAS Y TRIAJE ---
with tab1:
    st.subheader("Citas agendadas (WhatsApp / Recepción)")
    df_citas = pd.read_csv(CITAS_CSV, dtype=str).fillna("")
    st.dataframe(df_citas, use_container_width=True)

    st.divider()
    st.subheader("Registrar cita manual")
    with st.form("form_cita_manual", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        dni = c1.text_input("DNI (8 dígitos)", max_chars=8)
        paciente = c2.text_input("Nombre completo")
        fecha = c3.date_input("Fecha", value=date.today())
        hora = c1.text_input("Hora", value="10:00 AM")
        sintomas = st.text_area("Síntomas ORL")
        submitted = st.form_submit_button("Guardar y tipificar con IA")

        if submitted:
            if len(dni.strip()) != 8 or not paciente.strip() or not sintomas.strip():
                st.error("Completa DNI (8 dígitos), nombre y síntomas.")
            else:
                prioridad, area = tipificar_sintomas_orl(sintomas)
                guardar_cita(
                    {
                        "dni": dni.strip(),
                        "paciente": paciente.strip(),
                        "fecha": fecha.strftime("%Y-%m-%d"),
                        "hora": hora.strip(),
                        "sintomas": sintomas.strip(),
                        "prioridad_ia": prioridad,
                        "especialidad_triage": area,
                        "estado": "Pendiente",
                    }
                )
                st.success(f"Cita registrada | Prioridad: {prioridad} | Área: {area}")
                st.rerun()

# --- PESTAÑA 2: ATENCIÓN MÉDICA Y RECETAS ---
with tab2:
    st.subheader("Atención de pacientes pendientes")
    df_citas = pd.read_csv(CITAS_CSV, dtype=str).fillna("")
    pendientes = df_citas[df_citas["estado"].str.lower() == "pendiente"]

    if pendientes.empty:
        st.info("No hay citas pendientes por atender.")
    else:
        opciones = [
            f"{idx} | {row['fecha']} {row['hora']} - {row['paciente']} (DNI: {row['dni']})"
            for idx, row in pendientes.iterrows()
        ]
        seleccion = st.selectbox("Selecciona una cita pendiente:", opciones)
        idx_sel = int(seleccion.split("|")[0].strip())
        cita_actual = df_citas.loc[idx_sel]

        st.write(f"**Síntomas reportados:** {cita_actual['sintomas']}")
        st.write(
            f"**Triaje IA:** Prioridad `{cita_actual['prioridad_ia']}` — Área `{cita_actual['especialidad_triage']}`"
        )

        with st.form("form_atencion_medica", clear_on_submit=True):
            diagnostico = st.text_input("Diagnóstico ORL")
            examenes = st.text_input("Exámenes solicitados (opcional)")
            receta = st.text_area("Tratamiento / Receta médica")
            derivacion = st.text_input("Derivación / Próximo control (opcional)")
            guardar_atencion = st.form_submit_button("Finalizar atención y emitir receta")

            if guardar_atencion:
                if not diagnostico.strip() or not receta.strip():
                    st.error("Ingresa al menos el diagnóstico y la receta.")
                else:
                    df_hist = pd.read_csv(HISTORIAL_CSV, dtype=str).fillna("")
                    nuevo_reg = pd.DataFrame(
                        [
                            {
                                "dni": cita_actual["dni"],
                                "paciente": cita_actual["paciente"],
                                "fecha": cita_actual["fecha"],
                                "diagnostico": diagnostico.strip(),
                                "examenes": examenes.strip(),
                                "tratamiento_receta": receta.strip(),
                                "derivacion": derivacion.strip(),
                                "estado_atencion": "Atendida",
                            }
                        ]
                    )
                    df_hist = pd.concat([df_hist, nuevo_reg], ignore_index=True)
                    df_hist[COLUMNAS_HISTORIAL].to_csv(HISTORIAL_CSV, index=False)

                    df_citas.loc[idx_sel, "estado"] = "Atendida"
                    df_citas.to_csv(CITAS_CSV, index=False)

                    st.success("Atención guardada en historial_clinico_orl.csv y cita marcada como Atendida.")
                    st.rerun()

    st.divider()
    st.subheader("Historial Clínico y Recetas Emitidas")
    df_hist_view = pd.read_csv(HISTORIAL_CSV, dtype=str).fillna("")
    st.dataframe(df_hist_view, use_container_width=True)

# --- PESTAÑA 3: SIMULADOR DEL BOT ---
with tab3:
    st.subheader("Simulador del Chat del Bot (Menú 1-4)")
    if "chat_historial" not in st.session_state:
        st.session_state.chat_historial = [
            ("Bot", procesar_mensaje("web_demo", "hola"))
        ]

    for autor, msg in st.session_state.chat_historial:
        with st.chat_message("assistant" if autor == "Bot" else "user"):
            st.markdown(msg)

    prompt_usuario = st.chat_input("Escribe aquí (ej. 1, 2, 3, 4 o menu)...")
    if prompt_usuario:
        st.session_state.chat_historial.append(("Paciente", prompt_usuario))
        resp_bot = procesar_mensaje("web_demo", prompt_usuario)
        st.session_state.chat_historial.append(("Bot", resp_bot))
        st.rerun()