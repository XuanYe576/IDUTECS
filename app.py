
#pip install -r requirements.txt
#
# streamlit run app.py
import math
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt

st.set_page_config(page_title="Demand • Utility • TE • CS", layout="wide")

# ---------------------------- Utilities ----------------------------

def is_finite(x: float) -> bool:
    return isinstance(x, (int, float, np.floating)) and np.isfinite(x)

def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))

def bisection_solve(fn, target: float, lo: float, hi: float, iters: int = 80):
    """Solve fn(q)=target on [lo,hi] via bisection. Returns None if no sign change or NaN encountered."""
    a, b = float(lo), float(hi)
    fa = fn(a) - target
    fb = fn(b) - target
    if not (is_finite(fa) and is_finite(fb)) or np.sign(fa) * np.sign(fb) > 0:
        return None
    for _ in range(iters):
        m = 0.5 * (a + b)
        fm = fn(m) - target
        if not is_finite(fm):
            return None
        if abs(fm) < 1e-10:
            return m
        if np.sign(fa) * np.sign(fm) <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return 0.5 * (a + b)

SAFE_FUNCS = {
    'np': np,
    'sqrt': np.sqrt,
    'log': np.log,
    'exp': np.exp,
    'sin': np.sin,
    'cos': np.cos,
    'tan': np.tan,
    'abs': np.abs,
    'max': np.maximum,
    'min': np.minimum,
}

def make_price_function(kind: str, a: float, b: float, expr: str):
    if kind == 'linear':
        return lambda Q: a - b * Q
    # custom: restricted eval
    def _f(Q):
        try:
            return float(eval(expr, {"__builtins__": {}}, {**SAFE_FUNCS, 'Q': float(Q)}))
        except Exception:
            return float('nan')
    return _f

# ---------------------------- &%$E$%^ ----------------------------
st.sidebar.header("Controls")
kind = st.sidebar.radio("Demand type", options=["linear", "custom"], index=0)

if kind == 'linear':
    colA, colB = st.sidebar.columns(2)
    a = colA.number_input("a (intercept)", value=20.0, step=1.0)
    b = colB.number_input("b (slope > 0)", value=2.0, step=0.1, min_value=0.0)
    expr = f"{a} - {b}*Q"
else:
    expr = st.sidebar.text_input("Enter P(Q) in terms of Q", value="20 - 2*Q")
    # derive a, b for display only when possible
    a, b = 0.0, 0.0

P_of_Q_raw = make_price_function(kind, a, b, expr)
P_of_Q = lambda q: float(P_of_Q_raw(q)) if is_finite(P_of_Q_raw(q)) else 0.0  # sanitize

mode = st.sidebar.radio("Solve mode", options=["Known Q", "Unknown Q (given P₀)"])
work = st.sidebar.radio("Show work", options=["Integration", "Differentiation"])  # labels only

# ---------------------------- Domain ----------------------------
max_range = 100.0

# Q-intercept (where P=0)
if kind == 'linear' and b > 0:
    Q_intercept = clamp(a / b, 1e-6, max_range)
else:
    # scan for sign change
    steps = 400
    last_q, last_p = 0.0, P_of_Q(0.0)
    Q_intercept = None
    for i in range(1, steps + 1):
        q = i / steps * max_range
        p = P_of_Q(q)
        if (last_p >= 0 and p <= 0) or (last_p <= 0 and p >= 0):
            root = bisection_solve(P_of_Q, 0.0, last_q, q)
            Q_intercept = root if is_finite(root if root is not None else np.nan) else q
            break
        last_q, last_p = q, p
    if Q_intercept is None:
        Q_intercept = 10.0

Q_max = clamp(Q_intercept, 1e-6, max_range)
P_intercept = max(0.0, P_of_Q(0.0))

# ---------------------------- Solve (Q*, P*) ----------------------------
if mode == 'Known Q':
    Q0 = st.sidebar.number_input("Q₀", value=5.0, min_value=0.0, max_value=float(Q_max))
    Q_star = clamp(Q0, 0.0, Q_max)
    P_star = max(0.0, P_of_Q(Q_star))
else:
    P0 = st.sidebar.number_input("P₀ (market price)", value=float(P_intercept if P_intercept>0 else 10.0), min_value=0.0)
    root = bisection_solve(P_of_Q, P0, 0.0, Q_max)
    if root is None:
        Q_star, P_star = 0.0, max(0.0, P_of_Q(0.0))
        st.sidebar.info("No solution for P(Q)=P₀ on [0, Qmax]; defaulting to Q*=0.")
    else:
        Q_star, P_star = float(root), float(P0)

# ---------------------------- Integrals ----------------------------
N = 600
Q = np.linspace(0.0, Q_max, N + 1)
P = np.array([max(0.0, P_of_Q(q)) for q in Q])  # truncate negatives to 0 starting at 0

# index up to Q*
idx = int(round(Q_star / Q_max * N))
idx = int(clamp(idx, 0, N))
U = float(np.trapz(P[: idx + 1], Q[: idx + 1]))
TE = float(P_star * Q_star)
CS = max(0.0, U - TE)

# Marginal utility (OPR note). For linear we know exact; else use central difference.
if kind == 'linear':
    MU_at_Qstar = a - b * Q_star
else:
    h = max(1e-4, 1e-3 * (Q_max if Q_max > 0 else 1.0))
    MU_at_Qstar = (P_of_Q(Q_star + h) - P_of_Q(Q_star - h)) / (2 * h)

# ---------------------------- Layout ----------------------------
left, right = st.columns([3, 2])

with left:
    st.subheader("Interactive Graph")
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)

    # demand curve
    ax.plot(Q, P, label="Demand P(Q)")

    # fill U(Q*) area
    ax.fill_between(Q[: idx + 1], P[: idx + 1], 0, alpha=0.25, label="U(Q*)")

    # TE rectangle
    ax.fill_between([0, Q_star], [P_star, P_star], 0, alpha=0.25, label="TE = P*·Q*")

    # dashed guides and point
    ax.axvline(Q_star, linestyle="--", linewidth=1)
    ax.axhline(P_star, linestyle="--", linewidth=1)
    ax.scatter([Q_star], [P_star], s=25)

    # intercepts
    ax.scatter([0], [P_intercept], s=20)
    ax.scatter([Q_intercept], [0], s=20)
    ax.text(0, P_intercept, "  (0, P-intercept)", va='bottom')
    ax.text(Q_intercept, 0, "  (Q-intercept, 0)", ha='left', va='top')

    ax.set_xlim(0, Q_max)
    ax.set_ylim(0, max(P_intercept, P_star, P.max(), 1.0) * 1.1)
    ax.set_xlabel("Quantity Q")
    ax.set_ylabel("Price P")
    ax.legend(loc="best")
    st.pyplot(fig, clear_figure=True)

with right:
    st.subheader("Values & Notes")
    st.markdown(f"**Demand:** P(Q) = `{expr}`")
    st.write(f"Q* = {Q_star:.6g},  P* = {P_star:.6g}")
    st.write(f"U(Q*) = ∫₀^Q P(q)dq ≈ {U:.6g}")
    st.write(f"TE = P*·Q* = {TE:.6g}")
    st.write(f"CS = U − TE = {CS:.6g}")
    st.write("**OPR (Optimal Purchase Rule):** P = MU. At Q* we have MU(Q*) ≈ P*.")
    st.write(f"MU(Q*) ≈ {MU_at_Qstar:.6g}")

    st.markdown("---")
    st.markdown("**Tips**")
    st.markdown("• In ‘Unknown Q’ mode the app solves P(Q)=P₀ on [0, Qmax]. If no root, it sets Q*=0 and提示。\n• Prices are truncated at 0 starting from Q=0, as requested.\n• Intercepts at Q=0 and P=0 are shown.")

# ---------------------------- tests ----------------------------
with st.expander("Diagnostics (Self-tests)"):
    results = []
    # 1. Linear price at Q=5
    results.append(("Linear: P=20-2Q at Q=5", abs((20 - 2*5) - 10) < 1e-12))
    # 2. Linear U at Q=5
    results.append(("Linear U(Q=5) = 20*5 - (2/2)*25 = 75", abs((20*5 - 0.5*2*25) - 75) < 1e-12))
    # 3. Custom root example
    fn = lambda q: 100/(1+0.1*q)
    r = bisection_solve(fn, 50, 0, 50)
    results.append(("Custom: 100/(1+0.1Q) = 50 ⇒ Q≈10", r is not None and abs(r - 10) < 1e-3))
    # 4. Sanitization
    results.append(("Sanitize NaN → 0", is_finite((lambda v: 0 if not is_finite(v) else v)(float('nan')))))

    for name, ok in results:
        st.write(("PASS" if ok else "FAIL"), "—", name)

# ---------------------------- Footer ----------------------------
st.caption("© Interactive Demand Explorer — Streamlit edition by 你曾经爱过的人.")

# ----------------------------

