import streamlit as st
import requests
import google.generativeai as genai

st.set_page_config(page_title="Brew ZBot", page_icon="🤖", layout="wide")

GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

BREWERY_TYPES = [
    "micro", "nano", "regional", "brewpub",
    "large", "planning", "bar", "contract", "proprietor", "closed"
]

US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "Florida", "Georgia", "Hawaii", "Idaho",
    "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana",
    "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada",
    "New Hampshire", "New Jersey", "New Mexico", "New York",
    "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
    "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "West Virginia", "Wisconsin", "Wyoming"
]

@st.cache_data(show_spinner=False)
def fetch_breweries(state: str, brewery_type: str) -> list:
    all_breweries = []
    page = 1
    per_page = 50
    while True:
        params = {
            "by_state": state.lower().replace(" ", "_"),
            "by_type": brewery_type,
            "per_page": per_page,
            "page": page,
        }
        try:
            r = requests.get(
                "https://api.openbrewerydb.org/v1/breweries",
                params=params,
                timeout=10,
            )
            r.raise_for_status()
            data = r.json()
            if not data:
                break
            all_breweries.extend(data)
            if len(data) < per_page:
                break
            page += 1
        except requests.exceptions.RequestException:
            break
    return all_breweries


def build_brewery_context(breweries: list, state: str, btype: str) -> str:
    """Compact text summary of brewery data to inject into the system prompt."""
    if not breweries:
        return f"No {btype} breweries were found in {state}."

    lines = [f"There are {len(breweries)} {btype} breweries in {state}. Here is a sample:\n"]
    cities: dict[str, list[str]] = {}
    for b in breweries:
        city = b.get("city") or "Unknown"
        name = b.get("name") or "Unnamed"
        cities.setdefault(city, []).append(name)

    for city, names in list(cities.items())[:15]:
        lines.append(f"  {city}: {', '.join(names[:5])}")

    return "\n".join(lines)


if "brewbot_messages" not in st.session_state:
    st.session_state.brewbot_messages = []
if "brewbot_context_key" not in st.session_state:
    st.session_state.brewbot_context_key = ""


with st.container():
    st.title("🤖 Brew ZBot")
    st.markdown(
        "Chat with an AI brewery expert that **knows the real craft beer scene** "
        "in your chosen state. Ask about breweries, beer styles, what to visit, and more!"
    )
    st.divider()

with st.sidebar:
    st.header("🔍 Load Brewery Context")

    selected_state = st.selectbox(
        "Select a State",
        options=US_STATES,
        index=US_STATES.index("Georgia"),
        key="brewbot_state",
    )

    selected_type = st.selectbox(
        "Select Brewery Type",
        options=BREWERY_TYPES,
        index=0,
        key="brewbot_type",
    )

    load_btn = st.button("🔄 Load Data", use_container_width=True)

    st.markdown("---")
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.brewbot_messages = []
        st.rerun()

    st.markdown("---")
    st.markdown("Data from [Open Brewery DB](https://www.openbrewerydb.org/) 🍺")

context_key = f"{selected_state}|{selected_type}"
if load_btn or st.session_state.brewbot_context_key != context_key:
    with st.spinner(f"Loading {selected_type} breweries in {selected_state}…"):
        breweries = fetch_breweries(selected_state, selected_type)
    st.session_state.brewbot_brewery_data = breweries
    st.session_state.brewbot_context_key = context_key
    if load_btn:
        st.session_state.brewbot_messages = []

breweries = st.session_state.get("brewbot_brewery_data", [])
brewery_context = build_brewery_context(breweries, selected_state, selected_type)

with st.container():
    col_a, col_b, col_c = st.columns(3)
    col_a.metric("📍 State", selected_state)
    col_b.metric("🍺 Type", selected_type.capitalize())
    col_c.metric("📊 Breweries Loaded", len(breweries))
    st.divider()

SYSTEM_PROMPT = f"""You are Brew ZBot, a knowledgeable and friendly craft beer and brewery expert.
You have been given REAL data about {selected_type} breweries in {selected_state}.
Use this data to answer questions accurately and helpfully.

BREWERY DATA:
{brewery_context}

Guidelines:
- Always reference specific brewery names and cities from the data when relevant.
- If the user asks about something not in the data, answer from your general craft beer knowledge.
- Keep responses concise, friendly, and enthusiastic about craft beer.
- Never make up brewery names that are not in the data.
"""

tab1, tab2 = st.tabs(["💬 Chat with Brew ZBot", "🗺️ Brewery Overview"])

with tab1:
    chat_container = st.container()
    with chat_container:
        if not st.session_state.brewbot_messages:
            st.info(
                f"👋 Hi! I'm Brew ZBot, your guide to **{selected_type} breweries in {selected_state}**. "
                "Ask me anything — what's nearby, what to try, beer styles, and more!"
            )
        else:
            for msg in st.session_state.brewbot_messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

    user_input = st.chat_input("Ask Brew ZBot anything about breweries…")

    if user_input:
        if not GEMINI_API_KEY:
            st.error("⚠️ No Gemini API key found. Add `GEMINI_API_KEY` to your Streamlit secrets.")
        else:
            st.session_state.brewbot_messages.append({"role": "user", "content": user_input})

            with st.chat_message("user"):
                st.markdown(user_input)

            history = []
            for msg in st.session_state.brewbot_messages[:-1]:
                role = "user" if msg["role"] == "user" else "model"
                history.append({"role": role, "parts": [msg["content"]]})

            with st.chat_message("assistant"):
                with st.spinner("Brew ZBot is thinking… 🍺"):
                    try:
                        model = genai.GenerativeModel(
                            "gemini-2.5-flash",
                            system_instruction=SYSTEM_PROMPT,
                        )
                        chat = model.start_chat(history=history)
                        response = chat.send_message(user_input)
                        reply = response.text

                        st.markdown(reply)
                        st.session_state.brewbot_messages.append(
                            {"role": "assistant", "content": reply}
                        )

                    except Exception as e:
                        error_msg = (
                            f"⚠️ Brew ZBot hit a snag: `{type(e).__name__}`. "
                            "Please try rephrasing your question or wait a moment and try again."
                        )
                        st.error(error_msg)
                        st.session_state.brewbot_messages.append(
                            {"role": "assistant", "content": error_msg}
                        )

with tab2:
    if not breweries:
        st.info("No brewery data loaded. Use the sidebar to select a state and type, then click Load Data.")
    else:
        st.markdown(f"### 🍺 {selected_type.capitalize()} Breweries in {selected_state}")
        st.markdown(f"**{len(breweries)} breweries** found across **{len({b.get('city') for b in breweries if b.get('city')})} cities**.")
        st.divider()

        cities: dict[str, list] = {}
        for b in breweries:
            city = b.get("city") or "Unknown"
            cities.setdefault(city, []).append(b)

        for city, city_breweries in sorted(cities.items()):
            with st.expander(f"🏙️ {city} ({len(city_breweries)} {'brewery' if len(city_breweries) == 1 else 'breweries'})"):
                for b in city_breweries:
                    col1, col2 = st.columns(2)
                    col1.markdown(f"**{b.get('name', 'Unnamed')}**")
                    col2.markdown(f"{b.get('website_url') or 'No website'}")
