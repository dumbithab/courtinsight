"""
app.py  -  CourtInsight main file
Run with:  streamlit run app.py

This file only sets up the page, the sidebar navigation and decides
which page (view) to show. The real work is done in the views/ folder.
"""

import sqlite3

import streamlit as st

import database
from components import sidebar_brand, sidebar_footer
from styles import load_css
from views import ai_modules, dashboard, home, manage_data

# 1. Page settings (must be the first Streamlit command)
st.set_page_config(page_title="CourtInsight", page_icon="⚖️",
                   layout="wide", initial_sidebar_state="expanded")
load_css()

# 2. Make sure the database and its table exist
try:
    database.init_db()
except sqlite3.Error as error:
    st.error(f"The database could not be opened: {error}")
    st.stop()

# 3. Sidebar navigation: page name -> function that draws the page
PAGES = {
    "🏠  Home": home.show,
    "📊  Dashboard": dashboard.show,
    "🗂️  Update Database": manage_data.show,
    "🤖  AI & HPC Modules": ai_modules.show,
}

with st.sidebar:
    sidebar_brand()
    choice = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")
    sidebar_footer()

# 4. Show the chosen page, with friendly error messages
try:
    PAGES[choice]()
except sqlite3.Error as error:
    st.error(f"A database error occurred: {error}")
except Exception as error:  # last safety net so the app never shows a raw traceback
    st.error(f"Something went wrong: {error}")
