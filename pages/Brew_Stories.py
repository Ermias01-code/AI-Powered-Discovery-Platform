import streamlit as st
import requests
import google.generativeai as genai

st.set_page_config(page_title="Brew Stories", page_icon="🧪", layout="wide")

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

OUTPUT_STYLES = [
    "🗞️ Newspaper Article",
    "📜 Tavern Legend",
    "📊 Brewery Investor Report",
    "🎙️ Tour Guide Script",
    "🍺 Beer Enthusiast Blog Post",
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


def summarize_breweries(breweries: list) -> str:
    """Turn raw brewery list into a compact text summary for the LLM."""
    lines = []
    for b in breweries[:30]:
        name = b.get("name", "Unknown")
        city = b.get("city", "Unknown")
        btype = b.get("brewery_type", "unknown")
        website = b.get("website_url") or "no website"
        lines.append(f"- {name} ({btype}) in {city} — {website}")
    return "\n".join(lines)


with st.container():
    st.title("🧪 Brew Stories")
    st.markdown(
        "Choose a **state**, **brewery type**, and **output style** — "
        "then let Gemini craft something special from real brewery data!"
    )
    st.divider()

st.sidebar.header("⚙️ Analysis Settings")

selected_state = st.sidebar.selectbox(
    "Select a State",
    options=US_STATES,
    index=US_STATES.index("Georgia"),
)

selected_type = st.sidebar.selectbox(
    "Select Brewery Type",
    options=BREWERY_TYPES,
    index=0,
)

selected_style = st.sidebar.selectbox(
    "Select Output Style",
    options=OUTPUT_STYLES,
    index=0,
)

st.sidebar.markdown("---")
st.sidebar.markdown("Data from [Open Brewery DB](https://www.openbrewerydb.org/) 🍺")

with st.spinner(f"Fetching {selected_type} breweries in {selected_state}…"):
    breweries = fetch_breweries(selected_state, selected_type)

with st.container():
    c1, c2, c3 = st.columns(3)
    c1.metric("🍺 Breweries Found", len(breweries))
    cities = {b.get("city") for b in breweries if b.get("city")}
    c2.metric("🏙️ Cities", len(cities))
    c3.metric("📝 Output Style", selected_style.split(" ", 1)[1] if " " in selected_style else selected_style)
    st.divider()

tab1, tab2 = st.tabs(["✨ Generate Story", "📋 Brewery Data Preview"])

with tab1:
    with st.container():
        left, right = st.columns([2, 1])
        with left:
            st.markdown(
                f"**Ready to analyze {len(breweries)} {selected_type} breweries in {selected_state}** "
                f"and generate a _{selected_style}_?"
            )
        with right:
            generate_btn = st.button("✨ Generate with Gemini", use_container_width=True)

    if generate_btn:
        if not breweries:
            st.warning(
                f"No **{selected_type}** breweries found in **{selected_state}**. "
                "Try a different combination!"
            )
        elif not GEMINI_API_KEY:
            st.error("⚠️ No Gemini API key found. Add `GEMINI_API_KEY` to your Streamlit secrets.")
        else:
            brewery_summary = summarize_breweries(breweries)

            style_instructions = {
                "🗞️ Newspaper Article": (
                    "Write a compelling local newspaper article about the craft brewery scene "
                    "in this region. Use a journalistic tone with a catchy headline, a strong "
                    "lede, quotes (you may fabricate plausible ones), and 3–4 paragraphs."
                ),
                "📜 Tavern Legend": (
                    "Write a dramatic, mythological tavern legend set in this region. "
                    "Weave the brewery names and cities into a fantastical folk tale about "
                    "legendary brewers, magical ales, and epic quests. 3–4 vivid paragraphs."
                ),
                "📊 Brewery Investor Report": (
                    "Write a concise investment analyst report assessing the craft brewery "
                    "market in this region. Include an executive summary, key findings, "
                    "and a recommendation. Use professional business language."
                ),
                "🎙️ Tour Guide Script": (
                    "Write an enthusiastic and informative tour-guide script for a craft "
                    "brewery tour of this region. Include colorful commentary, fun facts, "
                    "and specific shout-outs to breweries and cities in the data."
                ),
                "🍺 Beer Enthusiast Blog Post": (
                    "Write a lively, opinionated blog post for a craft beer enthusiast "
                    "audience about exploring the brewery scene in this region. Include "
                    "personal-sounding anecdotes (fabricated), tasting notes, and tips."
                ),
            }

            instruction = style_instructions.get(selected_style, "Write a creative piece about these breweries.")

            prompt = f"""You are a creative writer and craft beer expert.

Here is data about {selected_type} breweries in {selected_state}:

{brewery_summary}

{instruction}

Make it engaging, specific to the data provided, and roughly 300–400 words."""

            with st.spinner("Gemini is crafting your content… 🍺"):
                try:
                    model = genai.GenerativeModel("gemini-2.5-flash")
                    response = model.generate_content(prompt)
                    generated_text = response.text

                    st.divider()
                    with st.container():
                        st.subheader(f"{selected_style} — {selected_state} ({selected_type.capitalize()})")
                        st.markdown(generated_text)

                except Exception as e:
                    st.error(
                        f"⚠️ Gemini ran into an issue: `{type(e).__name__}: {e}`. "
                        "Please try again or adjust your selections."
                    )

with tab2:
    if not breweries:
        st.info("No brewery data loaded yet. Adjust filters in the sidebar.")
    else:
        st.markdown(f"### 📋 {selected_type.capitalize()} Breweries in {selected_state}")
        st.markdown(f"Showing up to 30 of {len(breweries)} breweries used for generation:")
        brewery_summary = summarize_breweries(breweries)
        with st.container():
            for b in breweries[:30]:
                with st.expander(f"🍺 {b.get('name', 'Unnamed')} — {b.get('city', 'Unknown')}"):
                    col1, col2 = st.columns(2)
                    col1.markdown(f"**Type:** {b.get('brewery_type', 'N/A').capitalize()}")
                    col1.markdown(f"**City:** {b.get('city', 'N/A')}")
                    col2.markdown(f"**Phone:** {b.get('phone') or 'N/A'}")
                    col2.markdown(f"**Website:** {b.get('website_url') or 'N/A'}")
