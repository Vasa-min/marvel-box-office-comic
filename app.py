import streamlit as st

from src.theme import CSS, turn_page

st.set_page_config(page_title="After Endgame: a box office story", page_icon=":material/auto_stories:", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

PAGES = [  # file, title, artwork
    ("overview", "Overview", "city"),
    ("money", "Money", "money"),
    ("heroes", "Heroes", "heroes"),
    ("reception", "Reception", "versus"),
    ("latest", "Latest film", "impact"),
    ("explorer", "Film explorer", "shelf"),
    ("method", "Data and method", "lab"),
]
pages = [st.Page(f"pages/{file}.py", title=title, default=not i) for i, (file, title, _) in enumerate(PAGES)]
here = st.navigation(pages, position="top")
number = [p.title for p in pages].index(here.title)

turn_page(here.title, PAGES[number][2])
here.run()

following = pages[(number + 1) % len(pages)]
with st.container(key="next"):
    st.page_link(following, label=f"Turn to page {number + 2}: {following.title}" if number + 1 < len(pages) else "Back to page 1")
