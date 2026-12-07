import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API = os.getenv("IGS_API_URL", "http://127.0.0.1:8000").rstrip("/")
LOW = {"06037102107", "06065045117", "06059099251", "06001400300", "06073008339"}
HIGH = {"06085511712", "06075010200", "06041110100", "06013355102", "06059062610"}
st.set_page_config(page_title="California tract scores", layout="wide")
st.title("California tract scores")
st.caption("Inclusive Growth Score mini-lab · Instructor-provided sample")
if "token" not in st.session_state:
    with st.sidebar.form("signin"):
        st.subheader("Sign in")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Log in")
    if submit:
        try:
            response = requests.post(f"{API}/token", data={"username": username, "password": password}, timeout=8)
            response.raise_for_status()
            st.session_state.token = response.json()["access_token"]
            st.rerun()
        except requests.RequestException:
            st.error("Login failed. Check your credentials and API connection.")
    st.info("Sign in to explore the 10 California census tracts.")
    st.stop()

if st.sidebar.button("Log out"):
    del st.session_state.token
    st.rerun()
try:
    response = requests.get(f"{API}/tracts/", headers={"Authorization": "Bearer " + st.session_state.token}, timeout=8)
    if response.status_code == 401:
        del st.session_state.token
        st.rerun()
    response.raise_for_status()
except requests.RequestException:
    st.error("The API is unavailable.")
    st.stop()
rows = response.json()
st.sidebar.subheader("Filters")
tract = st.sidebar.selectbox("Census tract", ["All"] + [r["census_tract"] for r in rows])
minimum = st.sidebar.slider("Minimum Inclusion score", 0, 100, 0)
filtered = [r for r in rows if r["inclusion_score"] >= minimum and tract in ("All", r["census_tract"])]
st.caption("These sample scores describe areas. They cannot identify residents or show individual income.")
if not filtered:
    st.info("No tracts match these filters.")
    st.stop()
df = pd.DataFrame(filtered)
st.subheader("Tract data")
st.dataframe(df, hide_index=True)
st.subheader("Inclusion vs. Growth")
st.plotly_chart(px.scatter(df, x="inclusion_score", y="growth_score", hover_name="census_tract",
                           labels={"inclusion_score": "Inclusion", "growth_score": "Growth"}))
st.subheader("Average Inclusion by income group")
groups = []
for label, ids in [("Lower income", LOW), ("Higher income", HIGH)]:
    scores = [r["inclusion_score"] for r in filtered if r["census_tract"] in ids]
    if scores:
        groups.append({"Income group": label, "Average Inclusion": sum(scores) / len(scores), "Tracts": len(scores)})
if groups:
    st.plotly_chart(px.bar(pd.DataFrame(groups), x="Income group", y="Average Inclusion", hover_data=["Tracts"], range_y=[0, 100]))
