import streamlit as st
from lib.state import init_state
from lib.theme import apply_theme, topbar

st.set_page_config(
    page_title="Momentum",
    page_icon="💸",
    layout="wide"
)

init_state()
apply_theme()
topbar()

st.markdown("<br><br>", unsafe_allow_html=True)

st.markdown(
    """
    <div style="text-align: center; color: white; padding: 20px;">
        <h1 style="font-weight:500; font-size:48px;">
            Balance Your Money. Own Your Future.
        </h1>

        <div style="width:320px;height:3px;background:#ffffff55;margin:25px auto;"></div>

        <p style="max-width:850px;margin:0 auto;font-size:20px;line-height:1.6;">
            The economy changes every day. Interest rates move. Inflation shifts.
            Markets rise and fall.
        </p>

        <p style="max-width:850px;margin:20px auto 0 auto;font-size:20px;line-height:1.6;">
            Momentum connects real economic data directly to your personal finances,
            helping you understand how today's macro environment affects your net worth,
            debt burden, and long-term financial trajectory.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown("<br><br><br>", unsafe_allow_html=True)

# Centered Login Button
col1, col2, col3 = st.columns([1, 1, 1])

with col2:
    if st.button("Get Started", use_container_width=True, key="login_btn"):
        st.switch_page("pages/02_Login.py")

st.markdown("<br><br>", unsafe_allow_html=True)

# Optional subtle footer context
st.markdown(
    """
    <div style="text-align:center;color:#ffffff88;font-size:14px;">
        Powered by real-time Federal Reserve and macroeconomic data.
    </div>
    """,
    unsafe_allow_html=True
)