"""Illustrative peak-load calibration for the paper.

All parameters are ASSUMED for illustration. They are not estimates.
Produces figures/fig1.pdf … figures/fig5.pdf and generated/calibration_macros.tex.

Base case targets from the draft (β=5, s_B=0.4, b=1): K≈9.4 with batch,
K≈7.25 without, p_B≈3.62, time-avg price 6.00, qty-weighted ≈7.32.
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import minimize

plt.rcParams.update({
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.family": "serif",
})

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
GEN = ROOT / "generated"
DATA = ROOT / "data" / "pricing_data.csv"

B = 1.0
BETA = 5.0
SB = 0.4
T = 24
W = np.full(T, 1.0 / T)
HOURS = np.arange(T)


def a_t() -> np.ndarray:
    return np.array([12.0 * (1.0 + 0.75 * np.cos(2 * np.pi * (t - 14) / 24)) for t in HOURS])


def solve_planner(beta: float = BETA, s_b: float = SB, b: float = B):
    """Maximize welfare (1) with linear demands via SLSQP."""
    a = a_t()

    # Variables: x[0:T], y[0:T], Q, K
    def unpack(z):
        x = z[:T]
        y = z[T : 2 * T]
        Q = z[2 * T]
        K = z[2 * T + 1]
        return x, y, Q, K

    def welfare(z):
        x, y, Q, K = unpack(z)
        # U_t(x)= a x - x^2/2 ; V(Q)= 12 Q - Q^2/(2 s_b)
        return -(
            np.sum(W * (a * x - 0.5 * x**2 - b * x))
            + (12 * Q - Q**2 / (2 * s_b) - b * Q)
            - beta * K
        )

    cons = []
    for t in range(T):
        cons.append({"type": "ineq", "fun": lambda z, t=t: unpack(z)[3] - unpack(z)[0][t] - unpack(z)[1][t]})
    cons.append({"type": "eq", "fun": lambda z: np.sum(W * unpack(z)[1]) * T - unpack(z)[2]})
    # Q = sum w_t y_t with w_t=1/T => Q = mean(y)*? Wait: Q = sum_t w_t y_t
    # Actually in paper Q = sum_t w_t y_t. With w_t=1/T, Q = (1/T) sum y_t.
    # But y_t is a rate, Q is volume per cycle. Fix:
    cons[-1] = {"type": "eq", "fun": lambda z: unpack(z)[2] - np.sum(W * unpack(z)[1])}

    bounds = [(0, None)] * T + [(0, None)] * T + [(0, None), (0, None)]
    x0 = np.concatenate([np.maximum(a - b - beta, 0.0), np.zeros(T), [0.0], [float(np.max(a - b))]])
    res = minimize(welfare, x0, method="SLSQP", bounds=bounds, constraints=cons, options={"maxiter": 500, "ftol": 1e-10})
    x, y, Q, K = unpack(res.x)
    # Shadow prices from capacity constraints via finite difference / KKT approx
    # At optimum: P_t = a - x = b + mu_t  => mu_t = a - x - b
    mu = np.maximum(a - x - b, 0.0)
    # Batch: V'(Q)=12-Q/s_b = b+lam
    lam = max(0.0, 12.0 - Q / s_b - b)
    p_t = b + mu
    p_B = b + lam
    p_bar = b + beta
    p_qty = float(np.sum(W * p_t * x) / max(np.sum(W * x), 1e-12))
    return {
        "a": a,
        "x": x,
        "y": y,
        "mu": mu,
        "lam": lam,
        "Q": float(Q),
        "K": float(K),
        "p_t": p_t,
        "p_B": float(p_B),
        "p_bar": float(p_bar),
        "p_qty": float(p_qty),
        "success": bool(res.success),
        "message": res.message,
    }


def solve_no_batch(beta: float = BETA, b: float = B):
    a = a_t()

    def unpack(z):
        return z[:T], z[T]

    def welfare(z):
        x, K = unpack(z)
        return -(np.sum(W * (a * x - 0.5 * x**2 - b * x)) - beta * K)

    cons = [{"type": "ineq", "fun": lambda z, t=t: unpack(z)[1] - unpack(z)[0][t]} for t in range(T)]
    bounds = [(0, None)] * T + [(0, None)]
    x0 = np.concatenate([np.maximum(a - b - beta, 0.0), [float(np.max(a - b))]])
    res = minimize(welfare, x0, method="SLSQP", bounds=bounds, constraints=cons, options={"maxiter": 400, "ftol": 1e-10})
    x, K = unpack(res.x)
    return float(K), x


def fig1(base, K0, x0):
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.8))
    ax = axes[0]
    ax.plot(HOURS, x0, "--", color="0.45", label="interactive load, no batch tier")
    ax.axhline(K0, color="0.45", ls=":", label=f"K (no batch) = {K0:.2f}")
    ax.plot(HOURS, base["x"], color="C0", label="interactive load")
    ax.plot(HOURS, base["y"], color="C1", label="batch load")
    ax.axhline(base["K"], color="C3", ls="--", label=f"K (with batch) = {base['K']:.2f}")
    ax.set_xlabel("hour of day")
    ax.set_ylabel("throughput (normalized)")
    ax.set_title("Efficient dispatch: batch fills the valley")
    ax.legend(fontsize=7, loc="upper right")

    ax = axes[1]
    ax.plot(HOURS, base["p_t"], color="C0", label=r"interactive spot price $b+\mu_t$")
    ax.axhline(base["p_B"], color="C1", ls="--", label=r"batch price $b+\lambda$")
    ax.axhline(base["p_bar"], color="C2", ls=":", label=r"time-avg price $b+\beta$")
    ax.axhline(B, color="0.3", ls="-.", label=r"operating cost $b$")
    ax.set_xlabel("hour of day")
    ax.set_ylabel("price (normalized, $b=1$)")
    ax.set_title("Shadow prices (illustrative parameters)")
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    fig.savefig(FIG / "fig1.pdf")
    fig.savefig(FIG / "fig1.png", dpi=150)
    plt.close(fig)


def fig2():
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    s_grid = np.linspace(0.05, 4.0, 25)
    for beta, color in [(2, "C0"), (5, "C1"), (10, "C2")]:
        d_qty, d_bar = [], []
        for s_b in s_grid:
            sol = solve_planner(beta=beta, s_b=s_b)
            d_qty.append(max(0.0, min(1.0, 1 - sol["p_B"] / max(sol["p_qty"], 1e-9))))
            d_bar.append(max(0.0, min(1.0, 1 - sol["p_B"] / sol["p_bar"])))
        ax.plot(s_grid, d_qty, color=color, label=rf"$\beta/b={beta}$ (vs. qty-wtd interactive price)")
        ax.plot(s_grid, d_bar, color=color, ls="--", alpha=0.7)
    ax.axhline(0.5, color="0.2", ls=":", label="observed 50% batch discount")
    ax.set_xlabel(r"batch demand scale $s_B$ (assumed)")
    ax.set_ylabel(r"efficient batch discount $d^*$")
    ax.set_title("Efficient batch discount shrinks as batch fills valleys\n(dashed: vs. time-averaged price $b+\\beta$)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "fig2.pdf")
    fig.savefig(FIG / "fig2.png", dpi=150)
    plt.close(fig)


def delay_prices(mu_hourly, windows=(2, 8, 24), stochastic=False, rng=None):
    mu = np.asarray(mu_hourly, dtype=float)
    if stochastic:
        rng = rng or np.random.default_rng(0)
        n = 24 * 12
        eps = rng.normal(0, 1, size=n)
        shock = np.zeros(n)
        for i in range(1, n):
            shock[i] = 0.8 * shock[i - 1] + eps[i]
        mu_f = np.maximum(np.repeat(mu, 12) + shock, 0.0)
        step = 5 / 60
    else:
        mu_f = mu
        step = 1.0

    p0 = B + float(mu_f.mean())
    ratios = []
    n = len(mu_f)
    for tau in windows:
        steps = max(1, int(round(float(tau) / step)))
        mins = []
        for i in range(n):
            if i + steps <= n:
                mins.append(mu_f[i : i + steps].min())
            else:
                mins.append(np.min(np.concatenate([mu_f[i:], mu_f[: steps - (n - i)]])))
        p_tau = B + float(np.mean(mins))
        ratios.append(p_tau / max(p0, 1e-9))
    return ratios


def fig3(base):
    tau_grid = np.linspace(0.5, 24, 40)
    r_d_g = delay_prices(base["mu"], windows=tau_grid, stochastic=False)
    r_s_g = delay_prices(base["mu"], windows=tau_grid, stochastic=True, rng=np.random.default_rng(1))
    r_d = delay_prices(base["mu"], windows=(2, 8, 24), stochastic=False)
    r_s = delay_prices(base["mu"], windows=(2, 8, 24), stochastic=True, rng=np.random.default_rng(1))
    openai = {2: 0.70, 8: 0.60, 24: 0.50}

    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.plot(tau_grid, r_d_g, color="C0", label=r"efficient $p(\tau)/p(0)$, illustrative calibration")
    ax.plot(tau_grid, r_s_g, color="C1", label="adding 5-min stochastic congestion (assumed)")
    ax.scatter(list(openai.keys()), list(openai.values()), color="C3", zorder=5, label="OpenAI menu (pricing page, 2026-12-06)")
    ax.set_xlabel(r"completion window $\tau$ (hours)")
    ax.set_ylabel("price relative to immediate service")
    ax.set_title("Price of delay: theory shape vs. an observed menu")
    ax.set_ylim(0.15, 1.05)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "fig3.pdf")
    fig.savefig(FIG / "fig3.png", dpi=150)
    plt.close(fig)
    return r_d, r_s


def fig4():
    points = [
        ("Anthropic 5 min", 5 / 60, 1.25),
        ("Anthropic 1 h", 1.0, 2.0),
        ("OpenAI 30 min", 0.5, 1.25),
        ("OpenAI 12 h", 12.0, 2.5),
    ]
    hours = np.logspace(-1, 1.2, 50)
    gemini = 1 + 0.67 * hours

    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    for name, ttl, mw in points:
        ax.scatter([ttl], [mw], s=50, label=name)
        ax.annotate(name, (ttl, mw), textcoords="offset points", xytext=(6, 4), fontsize=7)
    ax.plot(hours, gemini, color="C4", ls="--", label=r"Gemini 3.8 Flash: $1+$ storage/input $\times$ hours")
    ax.set_xscale("log")
    ax.set_xlabel("cache lifetime purchased (hours, log scale)")
    ax.set_ylabel("write price / base input price")
    ax.set_title("Posted prices for KV-cache storage are concave in TTL")
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "fig4.pdf")
    fig.savefig(FIG / "fig4.png", dpi=150)
    plt.close(fig)


def fig5():
    w_p = 0.208
    betas = np.linspace(0.05, 10, 200)
    ratio = 1 + betas / w_p
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.plot(betas, ratio, color="C0", label=r"firm peak: $1+\beta/(w_P b)$")
    ax.axhline(2.0, color="C3", ls="--", label="DeepSeek posted ratio = 2")
    ax.set_yscale("log")
    ax.set_xlabel(r"capacity-to-operating cost ratio $\beta/b$ (assumed)")
    ax.set_ylabel("efficient peak / off-peak price")
    ax.set_title(r"Firm-peak Steiner ratio with $w_P{=}0.208$ vs. posted 2:1")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "fig5.pdf")
    fig.savefig(FIG / "fig5.png", dpi=150)
    plt.close(fig)


def macros(base, K0, r_d, r_s):
    d_bar = 1 - base["p_B"] / base["p_bar"]
    d_qty = 1 - base["p_B"] / max(base["p_qty"], 1e-9)
    lines = [
        f"\\newcommand{{\\CalKNoBatch}}{{{K0:.2f}}}",
        f"\\newcommand{{\\CalKBatch}}{{{base['K']:.2f}}}",
        f"\\newcommand{{\\CalBatchPrice}}{{{base['p_B']:.2f}}}",
        f"\\newcommand{{\\CalAvgPrice}}{{{base['p_bar']:.2f}}}",
        f"\\newcommand{{\\CalQtyPrice}}{{{base['p_qty']:.2f}}}",
        f"\\newcommand{{\\CalDiscAvg}}{{{100 * d_bar:.0f}}}",
        f"\\newcommand{{\\CalDiscQty}}{{{100 * d_qty:.0f}}}",
        f"\\newcommand{{\\CalDelayDiurnal}}{{{r_d[0]:.2f}, {r_d[1]:.2f}, {r_d[2]:.2f}}}",
        f"\\newcommand{{\\CalDelayStoch}}{{{r_s[0]:.2f}, {r_s[1]:.2f}, {r_s[2]:.2f}}}",
    ]
    (GEN / "calibration_macros.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    FIG.mkdir(exist_ok=True)
    GEN.mkdir(exist_ok=True)
    print("Solving base case (assumed parameters)...")
    base = solve_planner()
    K0, x0 = solve_no_batch()
    print(f"  success={base['success']}  {base['message']}")
    print(f"  K0={K0:.2f}  K={base['K']:.2f}  pB={base['p_B']:.2f}  pbar={base['p_bar']:.2f}  pqty={base['p_qty']:.2f}")
    fig1(base, K0, x0)
    print("  wrote fig1")
    fig2()
    print("  wrote fig2")
    r_d, r_s = fig3(base)
    print("  wrote fig3", r_d, r_s)
    fig4()
    print("  wrote fig4")
    fig5()
    print("  wrote fig5")
    macros(base, K0, r_d, r_s)
    print("  wrote generated/calibration_macros.tex")
    with DATA.open(encoding="utf-8") as f:
        n = sum(1 for _ in csv.DictReader(f))
    print(f"pricing_data.csv rows: {n}")


if __name__ == "__main__":
    main()
