# ============================================================
#  COGNITRACK — STUDENT COGNITIVE PERFORMANCE WEB APP
#  Run: streamlit run app.py
# ============================================================

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
import joblib
import json
import os
import hashlib
from datetime import datetime

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="CogniTrack",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# STYLES
# ─────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
}

:root {
    --bg-primary:    #0d1117;
    --bg-secondary:  #161b22;
    --bg-card:       #1c2230;
    --accent-blue:   #4C9BE8;
    --accent-green:  #3fb950;
    --accent-red:    #f85149;
    --accent-orange: #d29922;
    --text-primary:  #e6edf3;
    --text-muted:    #8b949e;
    --border:        #30363d;
}

.stApp { background-color: var(--bg-primary); color: var(--text-primary); }

.metric-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px 24px;
    text-align: center;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.metric-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 24px rgba(76, 155, 232, 0.15);
}
.metric-card .label {
    font-size: 0.75rem;
    color: var(--text-muted);
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 6px;
}
.metric-card .value {
    font-size: 2rem;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
}
.metric-card .sub {
    font-size: 0.8rem;
    color: var(--text-muted);
    margin-top: 4px;
}

.risk-badge {
    display: inline-block;
    padding: 4px 14px;
    border-radius: 20px;
    font-size: 0.85rem;
    font-weight: 600;
    letter-spacing: 0.04em;
}
.risk-low    { background: rgba(63,185,80,0.15);  color: #3fb950; border: 1px solid rgba(63,185,80,0.3); }
.risk-medium { background: rgba(210,153,34,0.15); color: #d29922; border: 1px solid rgba(210,153,34,0.3); }
.risk-high   { background: rgba(248,81,73,0.15);  color: #f85149; border: 1px solid rgba(248,81,73,0.3); }

.section-header {
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--accent-blue);
    letter-spacing: 0.03em;
    padding-bottom: 6px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 16px;
}

.tip-box {
    background: rgba(76, 155, 232, 0.08);
    border-left: 3px solid var(--accent-blue);
    border-radius: 0 8px 8px 0;
    padding: 12px 16px;
    font-size: 0.9rem;
    color: var(--text-primary);
    margin: 8px 0;
}

.history-row {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 8px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
}

.stButton > button {
    background: var(--accent-blue) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-family: 'Space Grotesk', sans-serif !important;
    padding: 10px 24px !important;
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.85 !important; }

.stTextInput > div > input,
.stNumberInput > div > input,
.stSelectbox > div > div {
    background-color: var(--bg-card) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
}

div[data-testid="stSidebar"] {
    background-color: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}

.stSlider > div { color: var(--text-primary) !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# USER DATABASE (JSON file — replace with DB in prod)
# ─────────────────────────────────────────────

USER_DB_FILE    = "users.json"
HISTORY_DB_FILE = "history.json"


def load_json(path: str) -> dict:
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return {}


def save_json(path: str, data: dict):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def register_user(username: str, password: str, name: str) -> bool:
    users = load_json(USER_DB_FILE)
    if username in users:
        return False
    users[username] = {"name": name, "password": hash_password(password)}
    save_json(USER_DB_FILE, users)
    return True


def authenticate(username: str, password: str) -> str | None:
    users = load_json(USER_DB_FILE)
    user  = users.get(username)
    if user and user["password"] == hash_password(password):
        return user["name"]
    return None


def save_history(username: str, entry: dict):
    history = load_json(HISTORY_DB_FILE)
    if username not in history:
        history[username] = []
    history[username].append(entry)
    save_json(HISTORY_DB_FILE, history)


def get_history(username: str) -> list:
    history = load_json(HISTORY_DB_FILE)
    return history.get(username, [])


# ─────────────────────────────────────────────
# MODEL LOADER
# ─────────────────────────────────────────────

@st.cache_resource
def load_model_artifacts():
    try:
        model    = joblib.load("best_model.pkl")
        scaler   = joblib.load("scaler.pkl")
        features = joblib.load("feature_cols.pkl")
        return model, scaler, features, True
    except FileNotFoundError:
        return None, None, None, False


# ─────────────────────────────────────────────
# PREDICTION LOGIC
# ─────────────────────────────────────────────

def predict_cognitive_risk(input_data: dict, model, scaler, feature_cols: list) -> dict:
    df_input = pd.DataFrame([input_data])
    for col in feature_cols:
        if col not in df_input.columns:
            df_input[col] = 0.0
    df_input = df_input[feature_cols].astype(float)
    df_scaled = scaler.transform(df_input)
    risk_prob = float(model.predict_proba(df_scaled)[:, 1][0])
    stability = round(1.0 - risk_prob, 4)

    if risk_prob < 0.35:
        cat, color, emoji = "Low",    "risk-low",    "🟢"
    elif risk_prob < 0.65:
        cat, color, emoji = "Medium", "risk-medium", "🟡"
    else:
        cat, color, emoji = "High",   "risk-high",   "🔴"

    return {
        "stability_score":  round(stability, 4),
        "risk_probability": round(risk_prob, 4),
        "risk_category":    cat,
        "badge_class":      color,
        "emoji":            emoji,
    }


def demo_predict(stress, workload, accuracy, rt_ms, error_rate):
    """Rule-based fallback when model files aren't available."""
    fatigue  = (stress + workload) / 2
    perf     = (accuracy / 100) * 0.6 + (1 - min(rt_ms / 3000, 1)) * 0.4
    risk_raw = fatigue * 0.5 + (1 - perf) * 0.5 + error_rate * 0.3
    risk_prob = min(max(risk_raw / 1.5, 0.0), 1.0)
    stability = round(1 - risk_prob, 4)

    if risk_prob < 0.35:
        cat, color, emoji = "Low",    "risk-low",    "🟢"
    elif risk_prob < 0.65:
        cat, color, emoji = "Medium", "risk-medium", "🟡"
    else:
        cat, color, emoji = "High",   "risk-high",   "🔴"

    return {
        "stability_score":  round(stability, 4),
        "risk_probability": round(risk_prob, 4),
        "risk_category":    cat,
        "badge_class":      color,
        "emoji":            emoji,
    }


# ─────────────────────────────────────────────
# GAUGE CHART
# ─────────────────────────────────────────────

def draw_gauge(stability_score: float) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(5, 3), subplot_kw={"projection": "polar"})
    fig.patch.set_facecolor("#1c2230")
    ax.set_facecolor("#1c2230")

    theta_start, theta_end = np.pi, 0
    theta = np.linspace(theta_start, theta_end, 200)

    for r_inner, r_outer, c in [(0.7, 1.0, "#f85149"), (0.7, 1.0, "#d29922"), (0.7, 1.0, "#3fb950")]:
        pass

    zones = [
        (np.linspace(np.pi,        np.pi*2/3,  100), "#f85149"),
        (np.linspace(np.pi*2/3,    np.pi*1/3,  100), "#d29922"),
        (np.linspace(np.pi*1/3,    0,           100), "#3fb950"),
    ]
    for thetas, color in zones:
        ax.fill_between(thetas, 0.7, 1.0, color=color, alpha=0.8)

    needle_angle = np.pi * (1 - stability_score)
    ax.annotate("", xy=(needle_angle, 0.68),
                xytext=(0, 0),
                arrowprops=dict(arrowstyle="->", color="white", lw=2.5))
    ax.plot(0, 0, "o", color="white", markersize=6, zorder=5)

    ax.set_ylim(0, 1.1)
    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)
    ax.set_rlabel_position(0)
    ax.set_rticks([])
    ax.set_xticks([])
    ax.spines["polar"].set_visible(False)
    ax.grid(False)

    ax.text(0, -0.25, f"{stability_score * 100:.1f}%",
            ha="center", va="center", fontsize=20, fontweight="bold",
            color="white", transform=ax.transData)
    ax.text(0, -0.55, "Stability Score",
            ha="center", va="center", fontsize=9, color="#8b949e",
            transform=ax.transData)

    plt.tight_layout()
    return fig


# ─────────────────────────────────────────────
# HISTORY CHART
# ─────────────────────────────────────────────

def draw_history_chart(history: list) -> plt.Figure:
    df = pd.DataFrame(history)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    fig.patch.set_facecolor("#1c2230")
    for ax in [ax1, ax2]:
        ax.set_facecolor("#1c2230")
        ax.tick_params(colors="#8b949e")
        ax.spines[:].set_color("#30363d")

    x = range(len(df))

    ax1.plot(x, df["stability_score"], color="#3fb950", linewidth=2, marker="o", markersize=5)
    ax1.fill_between(x, df["stability_score"], alpha=0.15, color="#3fb950")
    ax1.axhline(0.5, color="#f85149", linestyle="--", alpha=0.6, linewidth=1)
    ax1.set_ylabel("Stability Score", color="#8b949e", fontsize=9)
    ax1.set_ylim(0, 1.05)
    ax1.set_title("Your Cognitive Performance History", color="#e6edf3",
                  fontsize=11, fontweight="bold", pad=10)

    ax2.plot(x, df["risk_probability"], color="#f85149", linewidth=2, marker="s", markersize=5)
    ax2.fill_between(x, df["risk_probability"], alpha=0.15, color="#f85149")
    ax2.axhline(0.65, color="#d29922", linestyle="--", alpha=0.6, linewidth=1)
    ax2.set_ylabel("Risk Probability", color="#8b949e", fontsize=9)
    ax2.set_ylim(0, 1.05)
    ax2.set_xlabel("Session Index", color="#8b949e", fontsize=9)

    plt.tight_layout()
    return fig


# ─────────────────────────────────────────────
# SESSION STATE INIT
# ─────────────────────────────────────────────

for key, default in [
    ("logged_in", False),
    ("username",  None),
    ("user_name", None),
    ("page",      "login"),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ─────────────────────────────────────────────
# AUTH PAGE
# ─────────────────────────────────────────────

def auth_page():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("""
        <div style='text-align:center; padding: 40px 0 20px;'>
            <div style='font-size: 3rem;'>🧠</div>
            <h1 style='font-size: 2rem; font-weight: 700; color: #e6edf3; margin: 8px 0;'>CogniTrack</h1>
            <p style='color: #8b949e; font-size: 0.95rem;'>Cognitive Performance Monitoring for Students</p>
        </div>
        """, unsafe_allow_html=True)

        tab_login, tab_signup = st.tabs(["Sign In", "Sign Up"])

        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="your.username")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Sign In", use_container_width=True)
                if submitted:
                    name = authenticate(username, password)
                    if name:
                        st.session_state.logged_in = True
                        st.session_state.username  = username
                        st.session_state.user_name = name
                        st.session_state.page      = "dashboard"
                        st.rerun()
                    else:
                        st.error("Invalid credentials. Please try again.")

        with tab_signup:
            with st.form("signup_form"):
                new_name  = st.text_input("Full Name", placeholder="Jane Doe")
                new_user  = st.text_input("Username",  placeholder="jane.doe")
                new_pass  = st.text_input("Password",  type="password", placeholder="min 6 characters")
                new_pass2 = st.text_input("Confirm Password", type="password")
                submitted = st.form_submit_button("Create Account", use_container_width=True)
                if submitted:
                    if not new_name or not new_user or not new_pass:
                        st.error("All fields are required.")
                    elif len(new_pass) < 6:
                        st.error("Password must be at least 6 characters.")
                    elif new_pass != new_pass2:
                        st.error("Passwords do not match.")
                    elif register_user(new_user, new_pass, new_name):
                        st.success("Account created! Please sign in.")
                    else:
                        st.error("Username already taken.")


# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.markdown(f"""
        <div style='padding: 16px 0 24px;'>
            <div style='font-size:1.6rem; font-weight:700; color:#e6edf3;'>🧠 CogniTrack</div>
            <div style='color:#8b949e; font-size:0.8rem; margin-top:4px;'>
                Welcome, <span style='color:#4C9BE8;'>{st.session_state.user_name}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        pages = {
            "📊 Dashboard":    "dashboard",
            "🔍 Assess Now":   "assess",
            "📈 My History":   "history",
            "ℹ️ About":        "about",
        }
        for label, page_id in pages.items():
            btn_style = "primary" if st.session_state.page == page_id else "secondary"
            if st.button(label, use_container_width=True, key=f"nav_{page_id}"):
                st.session_state.page = page_id
                st.rerun()

        st.markdown("---")
        if st.button("🚪 Sign Out", use_container_width=True):
            for k in ["logged_in", "username", "user_name"]:
                st.session_state[k] = False if k == "logged_in" else None
            st.session_state.page = "login"
            st.rerun()

        model, scaler, features, loaded = load_model_artifacts()
        status = "✅ Model loaded" if loaded else "⚠️ Demo mode (no model)"
        st.markdown(f"<div style='color:#8b949e; font-size:0.75rem; margin-top:12px;'>{status}</div>",
                    unsafe_allow_html=True)


# ─────────────────────────────────────────────
# DASHBOARD PAGE
# ─────────────────────────────────────────────

def dashboard_page():
    st.markdown("<h2 style='color:#e6edf3; font-weight:700;'>Dashboard</h2>", unsafe_allow_html=True)

    history = get_history(st.session_state.username)

    if not history:
        st.info("No assessments yet. Go to **🔍 Assess Now** to run your first cognitive check.")
        return

    df_h = pd.DataFrame(history)

    latest   = df_h.iloc[-1]
    avg_stab = df_h["stability_score"].mean()
    avg_risk = df_h["risk_probability"].mean()
    sessions = len(df_h)

    # ── Metric cards ──────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    metrics = [
        (c1, "Latest Stability",  f"{latest['stability_score']*100:.1f}%",  "#3fb950"),
        (c2, "Latest Risk Prob.", f"{latest['risk_probability']*100:.1f}%", "#f85149"),
        (c3, "Avg Stability",     f"{avg_stab*100:.1f}%",                   "#4C9BE8"),
        (c4, "Total Sessions",    str(sessions),                             "#d29922"),
    ]
    for col, label, val, color in metrics:
        with col:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='label'>{label}</div>
                <div class='value' style='color:{color};'>{val}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Gauge + trend ─────────────────────────────────────────────
    g_col, t_col = st.columns([1, 2])
    with g_col:
        st.markdown("<div class='section-header'>Latest Stability Gauge</div>", unsafe_allow_html=True)
        fig = draw_gauge(float(latest["stability_score"]))
        st.pyplot(fig, use_container_width=True)
        cat = latest["risk_category"]
        badge = "risk-low" if cat == "Low" else ("risk-medium" if cat == "Medium" else "risk-high")
        st.markdown(f"<div style='text-align:center; margin-top:-10px;'>"
                    f"<span class='risk-badge {badge}'>Risk: {cat}</span></div>",
                    unsafe_allow_html=True)

    with t_col:
        if sessions >= 2:
            st.markdown("<div class='section-header'>Performance Trend</div>", unsafe_allow_html=True)
            fig2 = draw_history_chart(history)
            st.pyplot(fig2, use_container_width=True)
        else:
            st.info("Complete at least 2 sessions to see your trend chart.")

    # ── Wellbeing tips ────────────────────────────────────────────
    st.markdown("<br><div class='section-header'>Personalised Recommendations</div>", unsafe_allow_html=True)
    risk = latest["risk_category"]
    tips = {
        "Low": [
            "✅ Your cognitive state is stable. Keep up your current routines.",
            "💡 Consider increasing challenge complexity to stay engaged.",
            "🌙 Maintain your sleep schedule to sustain performance.",
        ],
        "Medium": [
            "⚠️ Moderate risk detected. Take a 10-minute break before your next session.",
            "🧘 Try a short breathing exercise: 4s inhale → 4s hold → 4s exhale.",
            "💧 Hydrate and have a light snack before continuing.",
        ],
        "High": [
            "🚨 High risk detected. Stop current task and rest for at least 30 minutes.",
            "😴 Sleep deprivation is a key driver of cognitive overload — prioritise rest tonight.",
            "📋 Break complex tasks into smaller sub-goals and tackle one at a time.",
        ],
    }
    for tip in tips.get(risk, []):
        st.markdown(f"<div class='tip-box'>{tip}</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# ASSESS PAGE
# ─────────────────────────────────────────────

def assess_page():
    st.markdown("<h2 style='color:#e6edf3; font-weight:700;'>Cognitive Assessment</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color:#8b949e;'>Rate your current state honestly. Results are private to you.</p>",
                unsafe_allow_html=True)

    model, scaler, feature_cols, loaded = load_model_artifacts()

    with st.form("assess_form"):
        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown("<div class='section-header'>Mental State</div>", unsafe_allow_html=True)
            stress   = st.slider("Stress Level",          0.0, 10.0, 5.0, 0.1,
                                  help="0 = completely calm, 10 = extremely stressed")
            workload = st.slider("Perceived Workload",    0.0, 10.0, 5.0, 0.1,
                                  help="0 = very light, 10 = overwhelmingly heavy")
            fatigue  = st.slider("Fatigue Level",         0.0, 10.0, 5.0, 0.1,
                                  help="0 = fully energised, 10 = completely exhausted")
            motivation = st.slider("Motivation",          0.0, 10.0, 5.0, 0.1,
                                    help="0 = no motivation, 10 = highly motivated")

        with col_b:
            st.markdown("<div class='section-header'>Task Performance</div>", unsafe_allow_html=True)
            accuracy  = st.slider("Task Accuracy (%)",       0.0, 100.0, 75.0, 1.0,
                                   help="Estimated % of correct responses in recent tasks")
            rt_ms     = st.number_input("Avg Response Time (ms)", 100, 5000, 800, 50,
                                         help="How long it typically takes you to respond/decide")
            error_rate = st.slider("Error Rate (0–1)",        0.0, 1.0,  0.2,  0.01,
                                    help="Proportion of errors in recent tasks")
            sleep_hrs  = st.number_input("Sleep Last Night (hrs)", 0.0, 12.0, 7.0, 0.5)

        st.markdown("<br>", unsafe_allow_html=True)
        submitted = st.form_submit_button("🧠 Analyse My Cognitive State", use_container_width=True)

    if submitted:
        fatigue_score = (stress + workload + fatigue) / 3
        perf_raw = (accuracy / 100) * 0.6 + (1 - min(rt_ms / 3000, 1)) * 0.4
        performance_score = perf_raw

        if loaded:
            raw_input = {
                "fatigue_score":      fatigue_score,
                "performance_score":  performance_score,
                "rolling_fatigue_5":  fatigue_score,
                "rolling_performance_5": performance_score,
                "rolling_fatigue_10": fatigue_score,
                "performance_drift":  0.0,
            }
            result = predict_cognitive_risk(raw_input, model, scaler, feature_cols)
        else:
            result = demo_predict(stress / 10, workload / 10, accuracy, rt_ms, error_rate)

        # ── Save to history ────────────────────────────────────────
        entry = {
            "timestamp":       datetime.now().isoformat(),
            "stress":          stress,
            "workload":        workload,
            "fatigue":         fatigue,
            "motivation":      motivation,
            "accuracy":        accuracy,
            "rt_ms":           rt_ms,
            "error_rate":      error_rate,
            "sleep_hrs":       sleep_hrs,
            "stability_score": result["stability_score"],
            "risk_probability": result["risk_probability"],
            "risk_category":   result["risk_category"],
        }
        save_history(st.session_state.username, entry)

        # ── Results display ────────────────────────────────────────
        st.markdown("---")
        st.markdown("<h3 style='color:#e6edf3;'>Assessment Results</h3>", unsafe_allow_html=True)

        r1, r2, r3 = st.columns(3)
        with r1:
            fig = draw_gauge(result["stability_score"])
            st.pyplot(fig, use_container_width=True)
        with r2:
            pct = result["risk_probability"] * 100
            st.markdown(f"""
            <div class='metric-card' style='margin-top:16px;'>
                <div class='label'>Risk Probability</div>
                <div class='value' style='color:#f85149;'>{pct:.1f}%</div>
                <div class='sub'>Likelihood of degraded performance</div>
            </div>
            """, unsafe_allow_html=True)
            cat   = result["risk_category"]
            badge = result["badge_class"]
            st.markdown(f"<div style='text-align:center; margin-top:12px;'>"
                        f"<span class='risk-badge {badge}' style='font-size:1rem; padding:8px 24px;'>"
                        f"{result['emoji']} {cat} Risk</span></div>",
                        unsafe_allow_html=True)
        with r3:
            st.markdown(f"""
            <div class='metric-card' style='margin-top:16px;'>
                <div class='label'>Fatigue Score</div>
                <div class='value' style='color:#d29922;'>{fatigue_score:.2f}</div>
                <div class='sub'>Combined stress + workload</div>
            </div>
            """, unsafe_allow_html=True)
            st.markdown(f"""
            <div class='metric-card' style='margin-top:12px;'>
                <div class='label'>Performance Score</div>
                <div class='value' style='color:#4C9BE8;'>{performance_score:.3f}</div>
                <div class='sub'>Accuracy + response time</div>
            </div>
            """, unsafe_allow_html=True)

        st.balloons() if result["risk_category"] == "Low" else None

        # ── Interpretation ─────────────────────────────────────────
        st.markdown("<br><div class='section-header'>Interpretation & Next Steps</div>",
                    unsafe_allow_html=True)
        interpretations = {
            "Low":    "Your cognitive performance is **stable**. You're operating well within healthy boundaries. Continue your current session with confidence.",
            "Medium": "Your cognitive load is **moderately elevated**. Performance may soon degrade if the workload continues. A short break is recommended.",
            "High":   "**Significant degradation risk detected.** Your stress, fatigue, or error rate is critically high. Rest immediately and revisit complex tasks after recovery.",
        }
        st.markdown(f"<div class='tip-box'>{interpretations[result['risk_category']]}</div>",
                    unsafe_allow_html=True)


# ─────────────────────────────────────────────
# HISTORY PAGE
# ─────────────────────────────────────────────

def history_page():
    st.markdown("<h2 style='color:#e6edf3; font-weight:700;'>My Assessment History</h2>",
                unsafe_allow_html=True)

    history = get_history(st.session_state.username)
    if not history:
        st.info("No history yet. Complete an assessment to see your data here.")
        return

    st.markdown(f"<p style='color:#8b949e;'>{len(history)} sessions recorded.</p>",
                unsafe_allow_html=True)

    fig = draw_history_chart(history)
    st.pyplot(fig, use_container_width=True)

    st.markdown("<br><div class='section-header'>Session Log</div>", unsafe_allow_html=True)
    df_h = pd.DataFrame(history[::-1])
    df_h["timestamp"] = pd.to_datetime(df_h["timestamp"]).dt.strftime("%d %b %Y %H:%M")
    df_h["stability_score"] = (df_h["stability_score"] * 100).round(1).astype(str) + "%"
    df_h["risk_probability"] = (df_h["risk_probability"] * 100).round(1).astype(str) + "%"

    display_cols = ["timestamp", "risk_category", "stability_score", "risk_probability",
                    "stress", "workload", "accuracy", "sleep_hrs"]
    display_cols = [c for c in display_cols if c in df_h.columns]
    st.dataframe(df_h[display_cols], use_container_width=True, hide_index=True)

    if st.button("📥 Export as CSV"):
        csv = pd.DataFrame(history).to_csv(index=False)
        st.download_button("Download CSV", csv, "cognitrack_history.csv", "text/csv")


# ─────────────────────────────────────────────
# ABOUT PAGE
# ─────────────────────────────────────────────

def about_page():
    st.markdown("<h2 style='color:#e6edf3; font-weight:700;'>About CogniTrack</h2>",
                unsafe_allow_html=True)
    st.markdown("""
    <div class='tip-box'>
    <strong>CogniTrack</strong> is a machine learning–powered tool for monitoring cognitive performance
    degradation under load. It is designed for students and knowledge workers who want early warning of
    mental fatigue before it impairs their work.
    </div>
    <br>

    <div class='section-header'>How it works</div>
    <p style='color:#c9d1d9; line-height:1.8;'>
    The system uses a <strong>Random Forest classifier</strong> trained on the
    <em>Human Decision Drift Under Cognitive Load</em> dataset (Kaggle).
    Features like fatigue score (stress + workload), performance score (accuracy + response time),
    and rolling drift metrics are used to classify each session as
    <span style='color:#3fb950;'>Stable</span> or
    <span style='color:#f85149;'>Degraded</span>.
    </p>

    <div class='section-header'>Risk Categories</div>
    <p style='margin-bottom:6px;'><span class='risk-badge risk-low'>🟢 Low (&lt;35%)</span>
    &nbsp; You are performing well. No intervention needed.</p>
    <p style='margin-bottom:6px;'><span class='risk-badge risk-medium'>🟡 Medium (35–65%)</span>
    &nbsp; Elevated load detected. Consider a short break.</p>
    <p style='margin-bottom:6px;'><span class='risk-badge risk-high'>🔴 High (&gt;65%)</span>
    &nbsp; Significant degradation risk. Rest and reduce workload.</p>

    <br><div class='section-header'>Data Privacy</div>
    <p style='color:#8b949e; font-size:0.9rem;'>
    All data is stored locally in JSON files on the server. No data is shared with third parties.
    In production, replace JSON storage with a proper database (PostgreSQL, SQLite, etc.)
    and use HTTPS with a session secret key.
    </p>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# ROUTER
# ─────────────────────────────────────────────

def main():
    if not st.session_state.logged_in:
        auth_page()
        return

    render_sidebar()

    page = st.session_state.page
    if   page == "dashboard": dashboard_page()
    elif page == "assess":    assess_page()
    elif page == "history":   history_page()
    elif page == "about":     about_page()
    else:                     dashboard_page()


if __name__ == "__main__":
    main()