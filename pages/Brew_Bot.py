import streamlit as st
import google.generativeai as genai

st.set_page_config(page_title="Brew Bot", page_icon="🤖", layout="wide")

st.title("🤖 BrewBot")
st.write(
    "Chat with **BrewBot** — your AI-powered craft beer and brewery expert! "
    "Ask anything about beer styles, brewery types, brewing processes, or where to visit."
)


try:
    api_key = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=api_key)
except (KeyError, FileNotFoundError):
    st.error(
        "⚠️ Gemini API key not found. "
        "Please add `GEMINI_API_KEY` to your Streamlit secrets."
    )
    st.stop()


SYSTEM_PROMPT = """You are BrewBot, a friendly and knowledgeable craft beer and brewery expert assistant.
You have deep knowledge about:
- All styles of beer (IPAs, stouts, lagers, sours, etc.) and their characteristics
- Types of breweries (microbreweries, brewpubs, nanobreweries, regional breweries, etc.)
- The brewing process (ingredients, fermentation, etc.)
- Beer tasting notes, food pairings, and recommendations
- Famous breweries and craft beer culture across the United States
- The history of brewing and beer

You do NOT pull live data from any brewery API. You answer questions from your own knowledge.
Keep your answers friendly, conversational, and informative.
If someone asks something outside the brewery/beer topic, gently redirect them back to beer topics.
Always be encouraging and enthusiastic about craft beer culture!"""


if "brewbot_history" not in st.session_state:
    st.session_state.brewbot_history = []


model = genai.GenerativeModel(
    model_name="gemini-2.5-flash",
    system_instruction=SYSTEM_PROMPT
)


for message in st.session_state.brewbot_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


user_input = st.chat_input("Ask BrewBot anything about beer or breweries...")

if user_input:
    with st.chat_message("user"):
        st.markdown(user_input)

    st.session_state.brewbot_history.append({
        "role": "user",
        "content": user_input
    })

    # Build Gemini-compatible history (all prior turns)
    gemini_history = []
    for msg in st.session_state.brewbot_history[:-1]:
        role = "user" if msg["role"] == "user" else "model"
        gemini_history.append({"role": role, "parts": [msg["content"]]})

    try:
        chat = model.start_chat(history=gemini_history)
        response = chat.send_message(user_input)
        bot_reply = response.text

    except Exception as e:
        bot_reply = f"🤔 Error: {str(e)}"

    with st.chat_message("assistant"):
        st.markdown(bot_reply)

    st.session_state.brewbot_history.append({
        "role": "assistant",
        "content": bot_reply
    })


if st.session_state.brewbot_history:
    if st.button("🗑️ Clear Chat"):
        st.session_state.brewbot_history = []
        st.rerun()


if not st.session_state.brewbot_history:
    st.markdown("---")
    st.markdown("#### 💡 Try asking BrewBot:")
    st.markdown("""
    - *"What's the difference between a microbrewery and a brewpub?"*
    - *"What beer should I try if I like IPAs?"*
    - *"How is craft beer different from mass-produced beer?"*
    - *"What makes a stout different from a porter?"*
    - *"What food pairs well with a sour beer?"*
    """)
