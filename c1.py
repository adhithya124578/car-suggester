from pathlib import Path
import re
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Car Search & Suggester", layout="wide")

CSV_PATH = "car1_updated-v10.csv"
FALLBACK_IMAGE = Path("images/placeholder.png")


def parse_lakhs(value) -> float | None:
    if pd.isna(value):
        return None
    match = re.search(r"([\d.]+)\s*L", str(value), flags=re.IGNORECASE)
    if match:
        return float(match.group(1))
    num = re.search(r"([\d.]+)", str(value).replace(",", ""))
    return float(num.group(1)) if num else None


def parse_mileage(value) -> tuple[float | None, bool]:
    if pd.isna(value):
        return None, False
    text = str(value)
    is_range = "range" in text.lower()
    match = re.search(r"([\d.]+)", text)
    return (float(match.group(1)) if match else None), is_range


def parse_rating(value) -> float | None:
    if pd.isna(value):
        return None
    match = re.search(r"([\d.]+)", str(value))
    return float(match.group(1)) if match else None


def resolve_image(img_value) -> str | None:
    if pd.notna(img_value) and str(img_value).strip():
        raw = str(img_value).strip()
        if raw.startswith(("http://", "https://")):
            return raw
        p = Path(raw)
        if p.exists():
            return str(p)
    return str(FALLBACK_IMAGE) if FALLBACK_IMAGE.exists() else None


def render_car_preview(row):
    """Display image alongside all key performance, driving, and ownership specs."""
    c1, c2 = st.columns([1, 2])
    with c1:
        img = resolve_image(row["Image"])
        if img:
            st.image(
                img,
                caption=f"{row['Car Name']} ({row['Variant']})",
                use_container_width=True,
            )
        else:
            st.info(f"Image not found at `{row['Image']}`")
        st.metric("Market Available Price", row["Market Available Price"])

    with c2:
        t1, t2, t3 = st.columns(3)
        with t1:
            st.markdown("**Performance**")
            st.write(f"Top Speed: **{row['Top Speed']}**")
            st.write(f"0–100 km/h: **{row['0-100 km/h']}**")
            st.write(f"Power: **{row['Power']}**")
            st.write(f"Torque: **{row['Torque']}**")
            st.write(f"Max RPM: **{row['Max RPM']}**")
            st.write(f"Low-End Torque: **{row['Low-End Torque']}**")

        with t2:
            st.markdown("**Driving & Efficiency**")
            st.write(f"Mileage: **{row['Mileage (ARAI / Real)']}**")
            st.write(f"Fuel / Body: **{row['Fuel Type']} · {row['Body Shape']}**")
            st.write(f"Braking: **{row['Braking Performance']}**")
            st.write(f"Steering Control: **{row['Steering Control (/10)']}**")
            st.write(f"Highway Stability: **{row['Highway Stability (/10)']}**")
            st.write(f"Smoothness: **{row['Smoothness']}**")

        with t3:
            st.markdown("**Ownership & Rankings**")
            st.write(f"Overall Perf.: **{row['Performance']}**")
            st.write(
                f"Engine Life: **{row['Minimum Engine Life (km)']} – {row['Max Engine Life']}**"
            )
            st.write(
                f"Repair Cost: **{row['Min Repair Cost (INR)']} – {row['Max Repair Cost (INR)']}**"
            )
            st.write(f"Service: **{row['Service Ranking']}**")
            st.write(f"Reliability: **{row['Reliability Ranking']}**")
            st.write(
                f"City Traffic: **{row['City Traffic Ranking']}** · Offroad: **{row['Offroad Ranking']}**"
            )

        st.caption(
            f"Spares: {row['Spare Availability']} | Availability: {row['Availability of Car']} | Check on: {row['Available Websites']}"
        )


@st.cache_data
def load_data(path: str = CSV_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["Market Price (L)"] = df["Market Available Price"].apply(parse_lakhs)

    parsed_mileage = df["Mileage (ARAI / Real)"].apply(parse_mileage)
    df["Mileage Value"] = [p[0] for p in parsed_mileage]
    df["Is EV Range"] = [p[1] for p in parsed_mileage]

    df["Reliability Score"] = df["Reliability Ranking"].apply(parse_rating)
    df["City Traffic Score"] = df["City Traffic Ranking"].apply(parse_rating)
    return df


df = load_data()

display_cols = [
    "Car Name",
    "Variant",
    "Market Available Price",
    "Fuel Type",
    "Body Shape",
    "Top Speed",
    "0-100 km/h",
    "Power",
    "Torque",
    "Max RPM",
    "Low-End Torque",
    "Mileage (ARAI / Real)",
    "Braking Performance",
    "Steering Control (/10)",
    "Highway Stability (/10)",
    "Smoothness",
    "Performance",
    "Minimum Engine Life (km)",
    "Max Engine Life",
    "Min Repair Cost (INR)",
    "Max Repair Cost (INR)",
    "Service Ranking",
    "Reliability Ranking",
    "City Traffic Ranking",
    "Offroad Ranking",
    "Spare Availability",
    "Availability of Car",
    "Available Websites",
]

st.title("Car Search & Suggester")
mode = st.sidebar.radio("Choose Mode", ["Search & Filter", "Suggest a Car"])

# ---------------------------------------------------------
# MODE 1: SEARCH & FILTER
# ---------------------------------------------------------
if mode == "Search & Filter":
    st.caption(
        "Filter cars using Market Available Price, full performance specs, mileage limits, and images."
    )

    query = st.text_input(
        "Search by Car Name or Variant", placeholder="e.g. Nexon, Baleno"
    )

    st.sidebar.header("Filters")
    selected_fuels = st.sidebar.multiselect(
        "Fuel Type", sorted(df["Fuel Type"].unique())
    )
    selected_bodies = st.sidebar.multiselect(
        "Body Shape", sorted(df["Body Shape"].unique())
    )
    selected_spares = st.sidebar.multiselect(
        "Spare Availability", sorted(df["Spare Availability"].unique())
    )
    selected_offroad = st.sidebar.multiselect(
        "Offroad Ranking", sorted(df["Offroad Ranking"].unique())
    )

    min_price = float(df["Market Price (L)"].min())
    max_price = float(df["Market Price (L)"].max())
    budget_limit = st.sidebar.slider(
        "Max Market Available Price (₹ Lakhs)",
        min_value=round(min_price, 1),
        max_value=round(max_price, 1),
        value=round(max_price, 1),
        step=0.5,
    )

    ice_mileage = df.loc[~df["Is EV Range"], "Mileage Value"].dropna()
    mileage_min, mileage_max = st.sidebar.slider(
        "Mileage Limits (km/l)",
        min_value=round(float(ice_mileage.min()), 1),
        max_value=round(float(ice_mileage.max()), 1),
        value=(round(float(ice_mileage.min()), 1), round(float(ice_mileage.max()), 1)),
        step=0.5,
    )
    include_evs = st.sidebar.checkbox("Include EVs (km range)", value=True)

    filtered = df.copy()
    if query.strip():
        q = query.strip().lower()
        filtered = filtered[
            filtered["Car Name"].str.lower().str.contains(q, na=False)
            | filtered["Variant"].str.lower().str.contains(q, na=False)
        ]
    if selected_fuels:
        filtered = filtered[filtered["Fuel Type"].isin(selected_fuels)]
    if selected_bodies:
        filtered = filtered[filtered["Body Shape"].isin(selected_bodies)]
    if selected_spares:
        filtered = filtered[filtered["Spare Availability"].isin(selected_spares)]
    if selected_offroad:
        filtered = filtered[filtered["Offroad Ranking"].isin(selected_offroad)]

    filtered = filtered[filtered["Market Price (L)"] <= budget_limit]

    mileage_match = (
        filtered["Mileage Value"].notna()
        & (filtered["Mileage Value"] >= mileage_min)
        & (filtered["Mileage Value"] <= mileage_max)
    )
    filtered = (
        filtered[mileage_match | filtered["Is EV Range"]]
        if include_evs
        else filtered[mileage_match & ~filtered["Is EV Range"]]
    )

    st.write(f"**Showing {len(filtered)} of {len(df)} cars**")
    st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)

    if not filtered.empty:
        st.divider()
        labels = filtered["Car Name"] + " — " + filtered["Variant"]
        chosen = st.selectbox("Preview full specs", options=labels.tolist())
        row = filtered.loc[labels[labels == chosen].index[0]]
        render_car_preview(row)

# ---------------------------------------------------------
# MODE 2: SUGGEST A CAR (MULTIPLE-CHOICE QUIZ)
# ---------------------------------------------------------
else:
    st.subheader("Answer a few questions to get car suggestions")

    with st.form("car_quiz"):
        col1, col2 = st.columns(2)
        with col1:
            budget_choice = st.radio(
                "1. Market Available Price budget?",
                [
                    "Under ₹5L",
                    "₹5L – ₹10L",
                    "₹10L – ₹20L",
                    "Above ₹20L",
                    "No strict limit",
                ],
            )
            body_choice = st.radio(
                "2. Body shape?", ["Any"] + sorted(df["Body Shape"].unique().tolist())
            )
            fuel_choice = st.radio(
                "3. Fuel type?", ["Any"] + sorted(df["Fuel Type"].unique().tolist())
            )
        with col2:
            offroad_choice = st.radio(
                "4. Offroad ranking?",
                ["Any"] + sorted(df["Offroad Ranking"].unique().tolist()),
            )
            spare_choice = st.radio(
                "5. Spare availability?", ["High / Very High only", "Any"]
            )
            priority_choice = st.radio(
                "6. Rank by?",
                [
                    "Best Mileage (km/l)",
                    "City Traffic Ranking",
                    "Highest Reliability",
                    "Lowest Market Price",
                ],
            )
        submitted = st.form_submit_button("Suggest Cars")

    if submitted:
        results = df.copy()
        if budget_choice == "Under ₹5L":
            results = results[results["Market Price (L)"] <= 5.0]
        elif budget_choice == "₹5L – ₹10L":
            results = results[
                (results["Market Price (L)"] >= 5.0)
                & (results["Market Price (L)"] <= 10.0)
            ]
        elif budget_choice == "₹10L – ₹20L":
            results = results[
                (results["Market Price (L)"] >= 10.0)
                & (results["Market Price (L)"] <= 20.0)
            ]
        elif budget_choice == "Above ₹20L":
            results = results[results["Market Price (L)"] > 20.0]

        if body_choice != "Any":
            results = results[results["Body Shape"] == body_choice]
        if fuel_choice != "Any":
            results = results[results["Fuel Type"] == fuel_choice]
        if offroad_choice != "Any":
            results = results[results["Offroad Ranking"] == offroad_choice]
        if spare_choice == "High / Very High only":
            results = results[
                results["Spare Availability"].isin(["High", "Very High"])
            ]

        if priority_choice == "Best Mileage (km/l)":
            results = results.sort_values(
                by=["Is EV Range", "Mileage Value"], ascending=[True, False]
            )
        elif priority_choice == "City Traffic Ranking":
            results = results.sort_values(by="City Traffic Score", ascending=False)
        elif priority_choice == "Highest Reliability":
            results = results.sort_values(by="Reliability Score", ascending=False)
        elif priority_choice == "Lowest Market Price":
            results = results.sort_values(by="Market Price (L)", ascending=True)

        if results.empty:
            st.warning("No cars matched all those choices.")
        else:
            st.success(f"Found {len(results)} matching car(s):")
            top_cards = results.head(3)
            card_cols = st.columns(len(top_cards))
            for col, (_, row) in zip(card_cols, top_cards.iterrows()):
                with col:
                    img = resolve_image(row["Image"])
                    if img:
                        st.image(img, use_container_width=True)
                    st.markdown(f"**{row['Car Name']}** ({row['Variant']})")
                    st.caption(
                        f"{row['Market Available Price']} · {row['Fuel Type']} · {row['Mileage (ARAI / Real)']}"
                    )
                    st.caption(
                        f"Top Speed: {row['Top Speed']} · 0–100: {row['0-100 km/h']} · Power: {row['Power']} · Torque: {row['Torque']}"
                    )

            st.dataframe(results[display_cols], use_container_width=True, hide_index=True)