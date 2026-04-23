import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="Brewery Explorer", page_icon="🗺️", layout="wide")

st.title("🗺️ Brewery Explorer")
st.write("Discover craft breweries across the US. Use the filters below to explore!")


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
    """Fetch breweries from Open Brewery DB API with pagination."""
    all_breweries = []
    page = 1
    per_page = 50

    while True:
        params = {
            "by_state": state.lower().replace(" ", "_"),
            "by_type": brewery_type,
            "per_page": per_page,
            "page": page
        }
        try:
            response = requests.get(
                "https://api.openbrewerydb.org/v1/breweries",
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            if not data:
                break
            all_breweries.extend(data)
            if len(data) < per_page:
                break
            page += 1
        except requests.exceptions.RequestException:
            break

    return all_breweries


st.sidebar.header("🔍 Filter Breweries")

selected_state = st.sidebar.selectbox(
    "Select a State",
    options=US_STATES,
    index=US_STATES.index("Georgia")
)

selected_type = st.sidebar.selectbox(
    "Select Brewery Type",
    options=BREWERY_TYPES,
    index=0
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "Data sourced from [Open Brewery DB](https://www.openbrewerydb.org/) 🍺"
)


with st.spinner(f"Fetching {selected_type} breweries in {selected_state}..."):
    raw_data = fetch_breweries(selected_state, selected_type)

if not raw_data:
    st.warning(
        f"No **{selected_type}** breweries found in **{selected_state}**. "
        "Try a different state or type!"
    )
    st.stop()

# Build DataFrame and process columns
df = pd.DataFrame(raw_data)

# Fill missing values
df["city"] = df["city"].fillna("Unknown")
df["name"] = df["name"].fillna("Unnamed Brewery")
df["brewery_type"] = df["brewery_type"].fillna("unknown")
df["phone"] = df["phone"].fillna("N/A")
df["website_url"] = df["website_url"].fillna("N/A")

# Convert lat/lon to numeric — drop rows with missing coordinates for map
df["latitude"] = pd.to_numeric(df.get("latitude", pd.Series()), errors="coerce")
df["longitude"] = pd.to_numeric(df.get("longitude", pd.Series()), errors="coerce")
df_map = df.dropna(subset=["latitude", "longitude"]).copy()


st.markdown(f"### Results: **{selected_type.capitalize()}** breweries in **{selected_state}**")

col1, col2, col3 = st.columns(3)
col1.metric("🍺 Total Breweries Found", len(df))
col2.metric("📍 With Map Coordinates", len(df_map))

# Count cities
city_count = df["city"].nunique()
col3.metric("🏙️ Cities Represented", city_count)

st.markdown("---")


st.subheader("📊 Brewery Count by City")
st.write(f"Top cities with **{selected_type}** breweries in **{selected_state}**:")

city_counts = (
    df["city"]
    .value_counts()
    .head(20)
    .rename("Number of Breweries")
)

st.bar_chart(city_counts)

st.markdown("---")


st.subheader("🗺️ Brewery Locations Map")

if df_map.empty:
    st.info("No coordinate data available for map. Try a different state or type.")
else:
    st.write(
        f"Showing **{len(df_map)}** of {len(df)} breweries with available location data:"
    )
    st.map(df_map[["latitude", "longitude"]])

st.markdown("---")


st.subheader("📋 Brewery Directory")

display_cols = ["name", "city", "brewery_type", "phone", "website_url"]
display_cols = [c for c in display_cols if c in df.columns]

st.dataframe(
    df[display_cols].rename(columns={
        "name": "Name",
        "city": "City",
        "brewery_type": "Type",
        "phone": "Phone",
        "website_url": "Website"
    }),
    use_container_width=True,
    height=300
)
