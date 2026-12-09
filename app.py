import streamlit as st

from src.database import init_db

st.set_page_config(page_title="AttendX AI", page_icon="🎓", layout="wide")
init_db()

pages = [
    st.Page("dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
    st.Page("live_view.py", title="Live attendance", icon=":material/videocam:"),
    st.Page("camera_view.py", title="Photo attendance", icon=":material/photo_camera:"),
    st.Page("history_view.py", title="History", icon=":material/history:"),
]

navigation = st.navigation(pages)
navigation.run()