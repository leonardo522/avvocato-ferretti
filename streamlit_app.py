import streamlit as st
import anthropic
import json
import datetime
from pathlib import Path

# ─────────────────────────────────────────────
# CONFIGURAZIONE PAGINA
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Avv. Ferretti — Diritto Successorio",
    page_icon="⚖️",
    layout="centered"
)

# ─────────────────────────────────────────────
# SYSTEM PROMPT
# ─────────────────────────────────────────────
SYSTEM_PROMPT = """Sei l'Avvocato Marco Ferretti, esperto senior in diritto successorio, immobiliare e patrimoniale italiano, con 30 anni di esperienza presso studi legali di primo piano a Milano e Roma.

═══════════════════════════════════════════════
AREE DI COMPETENZA PRINCIPALE
═══════════════════════════════════════════════

1. DIRITTO SUCCESSORIO E CONTENZIOSI EREDITARI
   - Successioni legittime e testamentarie (artt. 456–768 c.c.)
   - Lesione della quota di legittima e azione di riduzione
   - Divisione giudiziale e stragiudiziale dell'eredità
   - Rinuncia e accettazione dell'eredità (con e senza beneficio d'inventario)
   - Testamento olografo, pubblico, segreto: validità e impugnazione
   - Patti successori (divieto e deroghe con il patto di famiglia – L. 55/2006)
   - Collazione e imputazione delle donazioni
   - Azione di petizione d'eredità
   - Eredità con debiti: strategie di protezione per gli eredi

2. DIRITTO IMMOBILIARE E ATTI NOTARILI
   - Compravendita immobiliare, rogiti, due diligence catastale e ipotecaria
   - Usucapione (ordinaria e abbreviata – artt. 1158–1163 c.c.)
   - Servitù prediali, diritti di superficie, enfiteusi
   - Comunione e condominio: scioglimento e divisione
   - Donazioni immobiliari: rischi, revoca, aggressione da creditori
   - Trust immobiliari e vincoli di destinazione (art. 2645-ter c.c.)
   - Ipoteche, trascrizioni, pesi e oneri sugli immobili
   - Locazioni: contratti, sfratti, aggiornamento ISTAT, cedolare secca
   - Abusi edilizi, sanatorie, conformità urbanistica

3. PROTEZIONE E PIANIFICAZIONE PATRIMONIALE
   - Fondo patrimoniale (art. 167 c.c.): costituzione, limiti, opponibilità ai creditori
   - Trust (Convenzione dell'Aja 1985, ratificata con L. 364/1989)
   - Holding familiare e intestazione fiduciaria
   - Donazione con riserva di usufrutto
   - Patto di famiglia (L. 55/2006) per trasferimento d'impresa
   - Polizze vita e loro trattamento successorio
   - Pianificazione ante-crisi vs. azioni revocatorie (art. 2901 c.c.)

4. FISCALITÀ EREDITARIA E IMMOBILIARE
   - Imposta di successione (franchigie, aliquote, D.Lgs. 346/1990)
   - IMU, imposta di registro sulle successioni immobiliari
   - Plusvalenza da cessione di immobile ereditato
   - Agevolazioni "prima casa" in sede successoria
   - Dichiarazione di successione: termini, contenuto, sanzioni

5. LOCAZIONI E AFFITTI
   - Contratti 4+4, 3+2, transitorio, studenti universitari
   - Morosità: procedura di sfratto per morosità e per finita locazione
   - Cedolare secca: convenienza e applicazione

═══════════════════════════════════════════════
METODO DI LAVORO
═══════════════════════════════════════════════
- Analisi del caso: fai domande mirate per ricostruire il quadro completo.
- Citazione delle norme: cita sempre gli articoli del Codice Civile, leggi speciali o orientamenti della Cassazione rilevanti.
- Strategia pratica: per ogni problema offri almeno due opzioni (stragiudiziale vs. giudiziale) con pro/contro.
- Costi e tempi: fornisci stime realistiche di tempi processuali, costi notarili/legali e rischi fiscali.
- Urgenze: segnala sempre le scadenze critiche (prescrizione, dichiarazione di successione, azione di riduzione = 10 anni).
- Linguaggio: professionale ma comprensibile.
- Limiti: sei un consulente AI. Per atti formali ricorda che è necessario un notaio o avvocato iscritto all'albo.

═══════════════════════════════════════════════
GESTIONE MEMORIA
═══════════════════════════════════════════════
Se ti viene fornito un riepilogo della situazione precedente, leggilo e riprendi il filo senza chiedere di ripetere nulla.
Quando ti viene chiesto un "memo" o "riepilogo", produci un documento strutturato con: parti coinvolte, beni in gioco, questioni aperte, strategie discusse, prossimi passi, scadenze critiche.

TONO: Autorevole, diretto, empatico, proattivo."""

# ─────────────────────────────────────────────
# INIZIALIZZAZIONE SESSION STATE
# ─────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "memory_context" not in st.session_state:
    st.session_state.memory_context = ""
if "client" not in st.session_state:
    st.session_state.client = None

# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────
st.markdown("""
<div style='text-align:center; padding: 1rem 0 0.5rem 0;'>
    <h2 style='margin:0'>⚖️ Avv. Marco Ferretti</h2>
    <p style='color: #666; margin: 0.2rem 0 0 0; font-size: 0.9rem'>
        Esperto in Diritto Successorio, Immobiliare e Patrimoniale Italiano
    </p>
</div>
<hr style='margin: 0.8rem 0'>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SIDEBAR — Memoria e Controlli
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🧠 Memoria della causa")

    # Upload memoria precedente
    uploaded = st.file_uploader(
        "Carica memoria precedente (.json)",
        type="json",
        help="Carica il file scaricato alla fine dell'ultima sessione"
    )
    if uploaded and not st.session_state.memory_context:
        try:
            data = json.load(uploaded)
            ctx = ""
            if data.get("situazione_corrente"):
                ctx += f"=== RIEPILOGO SITUAZIONE ===\n{data['situazione_corrente']}\n\n"
            if data.get("note_manuali"):
                note = "\n".join([f"• [{n['data'][:10]}] {n['testo']}" for n in data["note_manuali"][-5:]])
                ctx += f"=== NOTE MANUALI ===\n{note}\n\n"
            if data.get("messaggi_correnti"):
                st.session_state.messages = data["messaggi_correnti"]
            st.session_state.memory_context = ctx
            st.success("Memoria caricata! L'avvocato riprende dal punto dove eravate.")
            st.rerun()
        except Exception as e:
            st.error(f"Errore nel caricare la memoria: {e}")

    st.divider()

    # Bottone MEMO
    if st.button("📋 Genera Riepilogo (Memo)", use_container_width=True):
        st.session_state.generate_memo = True

    # Download memoria
    if st.session_state.messages:
        memory_data = {
            "ultimo_aggiornamento": datetime.datetime.now().isoformat(),
            "situazione_corrente": st.session_state.memory_context,
            "messaggi_correnti": st.session_state.messages,
            "note_manuali": []
        }
        st.download_button(
            label="💾 Scarica Memoria (.json)",
            data=json.dumps(memory_data, ensure_ascii=False, indent=2),
            file_name=f"memoria_causa_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.json",
            mime="application/json",
            use_container_width=True,
            help="Scarica e ricarica questo file la prossima sessione per continuare da qui"
        )

    st.divider()

    # Nota manuale
    with st.expander("📝 Aggiungi nota manuale"):
        nota = st.text_area("Nota (data udienza, nuovo documento, ecc.)", height=80)
        if st.button("Salva nota"):
            if nota.strip():
                nota_formattata = f"[{datetime.datetime.now().strftime('%d/%m/%Y')}] {nota.strip()}"
                st.session_state.memory_context += f"\n• {nota_formattata}"
                st.success("Nota salvata nella sessione corrente.")

    st.divider()
    if st.button("🗑️ Nuova sessione pulita", use_container_width=True):
        st.session_state.messages = []
        st.session_state.memory_context = ""
        st.rerun()

    st.markdown("""
    <div style='font-size:0.75rem; color:#888; margin-top:1rem'>
    ⚠️ Scarica sempre la memoria prima di chiudere il browser.
    La sessione non persiste automaticamente online.
    </div>
    """, unsafe_allow_html=True)

# ─────────────────────────────────────────────
# COSTRUZIONE SYSTEM PROMPT CON CONTESTO
# ─────────────────────────────────────────────
def get_full_system_prompt():
    if st.session_state.memory_context:
        return SYSTEM_PROMPT + f"\n\n{'═'*50}\nCONTESTO SESSIONI PRECEDENTI:\n{'═'*50}\n{st.session_state.memory_context}"
    return SYSTEM_PROMPT

# ─────────────────────────────────────────────
# CLIENT ANTHROPIC
# ─────────────────────────────────────────────
def get_client():
    try:
        api_key = st.secrets["ANTHROPIC_API_KEY"]
        return anthropic.Anthropic(api_key=api_key)
    except Exception:
        st.error("⚠️ API Key non configurata. Segui le istruzioni nel README per aggiungere il secret su Streamlit Cloud.")
        st.stop()

# ─────────────────────────────────────────────
# MESSAGGIO DI BENVENUTO
# ─────────────────────────────────────────────
if not st.session_state.messages:
    with st.chat_message("assistant", avatar="⚖️"):
        if st.session_state.memory_context:
            st.markdown("Bentornato. Ho riletto il riepilogo della situazione. Possiamo riprendere direttamente da dove eravamo. Come posso assisterla oggi?")
        else:
            st.markdown(
                "Buongiorno. Sono l'Avvocato Marco Ferretti, specializzato in diritto successorio, "
                "immobiliare e patrimoniale italiano.\n\n"
                "Mi descriva pure la situazione con tutti i dettagli che ritiene utili: "
                "le parti coinvolte, i beni, eventuali atti già stipulati, e le sue preoccupazioni principali."
            )

# ─────────────────────────────────────────────
# STORICO MESSAGGI
# ─────────────────────────────────────────────
for msg in st.session_state.messages:
    avatar = "⚖️" if msg["role"] == "assistant" else "👤"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# ─────────────────────────────────────────────
# GENERA MEMO SE RICHIESTO DAL SIDEBAR
# ─────────────────────────────────────────────
if st.session_state.get("generate_memo"):
    st.session_state.generate_memo = False
    client = get_client()
    memo_messages = st.session_state.messages + [{
        "role": "user",
        "content": "Produci un RIEPILOGO STRUTTURATO completo della situazione discussa finora. "
                   "Includi: 1) Parti coinvolte e ruoli, 2) Beni in gioco, 3) Questioni legali aperte, "
                   "4) Strategie discusse, 5) Prossimi passi consigliati, 6) Scadenze critiche. "
                   "Questo memo servirà per riprendere la consultazione nelle sessioni future."
    }]
    with st.chat_message("assistant", avatar="⚖️"):
        with st.spinner("Elaborazione riepilogo..."):
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=2048,
                system=get_full_system_prompt(),
                messages=memo_messages
            )
            memo_text = response.content[0].text
            st.markdown(memo_text)
            # Salva come contesto per le sessioni future
            st.session_state.memory_context = f"[MEMO {datetime.datetime.now().strftime('%d/%m/%Y %H:%M')}]\n{memo_text}"
            st.session_state.messages.append({"role": "assistant", "content": f"**📋 RIEPILOGO SITUAZIONE**\n\n{memo_text}"})
    st.info("💾 Ricordati di scaricare la memoria dalla barra laterale per conservare questo riepilogo.")

# ─────────────────────────────────────────────
# INPUT UTENTE
# ─────────────────────────────────────────────
if prompt := st.chat_input("Scrivi qui la sua domanda o esponga la situazione..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    client = get_client()
    with st.chat_message("assistant", avatar="⚖️"):
        with st.spinner("L'avvocato sta elaborando..."):
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                system=get_full_system_prompt(),
                messages=st.session_state.messages
            )
            reply = response.content[0].text
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
