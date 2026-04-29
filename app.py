import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import math

# ─────────────────────────────────────────────
# Streamlit config
# ─────────────────────────────────────────────
st.set_page_config(page_title="Varmepumpe Beregner", layout="wide", initial_sidebar_state="expanded")

# ─────────────────────────────────────────────
# SIDEBAR – Inputs
# ─────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Generelle inputs")
    investment_value = st.number_input("Investering (€)", value=1_280_000, step=10_000)
    loan_years = st.slider("Låneperiode (år)", 1, 15, 8)
    loan_interest = st.number_input("Lånerente (decimal)", value=0.05, step=0.01, format="%.3f")
    inter_company_rate = st.number_input("Kalkulationsrente / NPV rente (decimal)", value=0.03, step=0.01, format="%.3f")
    inflation = st.number_input("Inflation (decimal)", value=0.02, step=0.01, format="%.3f")
    price_increase = st.number_input("Prisstigning indtægt (decimal)", value=0.01, step=0.01, format="%.3f")

    st.divider()
    st.header("💰 Energipriser")
    c_EURMWh_gas = st.number_input("Gaspris (€/MWh)", value=34.0, step=1.0)
    c_EURMWh_el = st.number_input("Elpris (€/MWh)", value=80.0, step=1.0)
    c_EURMWh_SP = st.number_input("Varmesalgspris (€/MWh)", value=60.0, step=1.0)
    c_EURMWh_gas_change = st.number_input("Årlig gasprisændring (decimal)", value=0.03, step=0.01, format="%.3f")
    c_EURMWh_el_change = st.number_input("Årlig elprisændring (decimal)", value=0.02, step=0.01, format="%.3f")

    st.divider()
    st.header("🌍 Miljø")
    EF_gas = st.number_input("EF gas (kgCO₂/kWh)", value=0.204, step=0.001, format="%.3f")
    EF_el = st.number_input("EF el start (kgCO₂/kWh)", value=0.143, step=0.001, format="%.3f")
    EF_el_future = st.number_input("Årlig EF-el ændring (decimal)", value=0.05, step=0.01, format="%.3f")

    st.divider()
    st.header("🔧 Tekniske data")
    eta_el_motor = st.number_input("Elmotor virkningsgrad", value=0.96, step=0.01, format="%.2f")
    eta_vsd = st.number_input("Frekvensomformer virkningsgrad", value=0.98, step=0.01, format="%.2f")
    eta_boiler = st.number_input("Boiler virkningsgrad", value=0.97, step=0.01, format="%.2f")

# ─────────────────────────────────────────────
# KONSTANTER
# ─────────────────────────────────────────────
cp_air = 1005
p_air = 101325
R_d = 287.05
R_v = 461.5
Sigma_t_hr_yr = 24 * 365
Sigma_t_sek_yr = Sigma_t_hr_yr * 3600

# Priser
c_EURkWh_gas = c_EURMWh_gas / 1000
c_EURkWh_el = c_EURMWh_el / 1000
c_EURkWh_SP = c_EURMWh_SP / 1000

# ─────────────────────────────────────────────
# SCENARIE INPUTS
# ─────────────────────────────────────────────
st.title("🔥 Varmepumpe Økonomi & Miljø Beregner")

with st.expander("📋 Klik her for at redigere de 3 driftsscenarier", expanded=False):
    cols = st.columns(3)
    scenarios = []
    for i, col in enumerate(cols, 1):
        with col:
            st.subheader(f"Scenarie {i}")
            load_pct = st.number_input(f"Last % S{i}", value=[100, 75, 100][i-1], key=f"load_{i}")
            t_pct = st.number_input(f"Timer/år % S{i}", value=[33, 33, 36][i-1], key=f"t_{i}")
            P_el_comp_kW = st.number_input(f"Kompressor el (kW) S{i}", value=[429, 394, 350][i-1], key=f"comp_{i}")

            st.markdown("**Kold side**")
            T_in_cold = st.number_input(f"T inlet kold (°C) S{i}", value=[4.0, 11.0, 18.0][i-1], key=f"tinc_{i}")
            T_out_cold = st.number_input(f"T outlet kold (°C) S{i}", value=[0.5, 7.5, 14.5][i-1], key=f"toutc_{i}")
            T_evap_pinch = st.number_input(f"Evap pinch (K) S{i}", value=2.5, key=f"pinch_c_{i}")
            P_evap_kW = st.number_input(f"Kølekapacitet (kW) S{i}", value=[1171, 1206, 1250][i-1], key=f"evap_{i}")
            V_water_cold = st.number_input(f"Vandflow kold (m³/h) S{i}", value=[287, 296, 307][i-1], key=f"flow_c_{i}")
            p_loss_cold_kPa = st.number_input(f"Tryktab kold (kPa) S{i}", value=[40, 40, 55][i-1], key=f"ploss_c_{i}")
            P_pump_cold_kW = st.number_input(f"Pumpe el kold (kW) S{i}", value=[4.6, 4.7, 4.9][i-1], key=f"pump_c_{i}")

            st.markdown("**Varm side**")
            T_in_hot = st.number_input(f"T inlet varm (°C) S{i}", value=[30.0, 32.5, 35.0][i-1], key=f"tinh_{i}")
            T_out_hot = st.number_input(f"T outlet varm (°C) S{i}", value=[60.0, 62.5, 65.0][i-1], key=f"touth_{i}")
            T_cond_pinch = st.number_input(f"Cond pinch (K) S{i}", value=3.0, key=f"pinch_h_{i}")
            P_cond_kW = st.number_input(f"Varmekapacitet (kW) S{i}", value=1600, key=f"cond_{i}")
            V_water_hot = st.number_input(f"Vandflow varm (m³/h) S{i}", value=47, key=f"flow_h_{i}")
            p_loss_hot_kPa = st.number_input(f"Tryktab varm (kPa) S{i}", value=55, key=f"ploss_h_{i}")
            P_pump_hot_kW = st.number_input(f"Pumpe el varm (kW) S{i}", value=1.0, key=f"pump_h_{i}")

            scenarios.append({
                "load": load_pct,
                "t_pct": t_pct,
                "t_dec": t_pct / 100,
                "P_el_comp_kW": P_el_comp_kW,
                "P_el_comp": P_el_comp_kW * 1000,
                "T_in_cold": T_in_cold,
                "T_out_cold": T_out_cold,
                "T_evap_pinch": T_evap_pinch,
                "P_evap_kW": P_evap_kW,
                "P_evap": P_evap_kW * 1000,
                "V_water_cold": V_water_cold,
                "p_loss_cold": p_loss_cold_kPa * 1000,
                "P_pump_cold": P_pump_cold_kW * 1000,
                "T_in_hot": T_in_hot,
                "T_out_hot": T_out_hot,
                "T_cond_pinch": T_cond_pinch,
                "P_cond_kW": P_cond_kW,
                "P_cond": P_cond_kW * 1000,
                "V_water_hot": V_water_hot,
                "p_loss_hot": p_loss_hot_kPa * 1000,
                "P_pump_hot": P_pump_hot_kW * 1000,
            })

# ─────────────────────────────────────────────
# BEREGNINGER PR. SCENARIE
# ─────────────────────────────────────────────
results = []
for s in scenarios:
    T_Evap_C = s["T_out_cold"] - s["T_evap_pinch"]
    T_Cond_C = s["T_out_hot"] - s["T_cond_pinch"]
    SigmaP_el_comp = s["P_el_comp"] / (eta_el_motor * eta_vsd)
    SigmaP_el_HP = SigmaP_el_comp + s["P_pump_cold"] + s["P_pump_hot"]
    COP_heat = s["P_cond"] / SigmaP_el_HP if SigmaP_el_HP != 0 else 0
    COP_cool = s["P_evap"] / SigmaP_el_HP if SigmaP_el_HP != 0 else 0

    t_hr_yr = s["t_dec"] * Sigma_t_hr_yr
    P_heat_kWhyr = t_hr_yr * s["P_cond_kW"]
    P_heat_MWhyr = P_heat_kWhyr / 1000
    P_el_HP_kWhyr = t_hr_yr * (SigmaP_el_HP / 1000)
    P_el_HP_MWhyr = P_el_HP_kWhyr / 1000

    c_gas_yr = P_heat_kWhyr * c_EURkWh_gas
    c_HP_yr = P_el_HP_kWhyr * c_EURkWh_el
    c_saving_yr = c_gas_yr - c_HP_yr
    c_revenue_yr = P_heat_kWhyr * c_EURkWh_SP

    results.append({
        **s,
        "T_Evap_C": T_Evap_C,
        "T_Cond_C": T_Cond_C,
        "SigmaP_el_comp_kW": SigmaP_el_comp / 1000,
        "SigmaP_el_HP_kW": SigmaP_el_HP / 1000,
        "COP_heat": COP_heat,
        "COP_cool": COP_cool,
        "t_hr_yr": t_hr_yr,
        "P_heat_kWhyr": P_heat_kWhyr,
        "P_heat_MWhyr": P_heat_MWhyr,
        "P_el_HP_kWhyr": P_el_HP_kWhyr,
        "P_el_HP_MWhyr": P_el_HP_MWhyr,
        "c_gas_yr": c_gas_yr,
        "c_HP_yr": c_HP_yr,
        "c_saving_yr": c_saving_yr,
        "c_revenue_yr": c_revenue_yr,
    })

# ─────────────────────────────────────────────
# SAMLEDE RESULTATER
# ─────────────────────────────────────────────
SigmaP_cond = sum(r["P_cond"] for r in results)
SigmaP_evap = sum(r["P_evap"] for r in results)
SigmaP_el_HP_total = sum(r["SigmaP_el_HP_kW"] * 1000 for r in results)

SCOP_heat = SigmaP_cond / SigmaP_el_HP_total if SigmaP_el_HP_total != 0 else 0
SCOP_cool = SigmaP_evap / SigmaP_el_HP_total if SigmaP_el_HP_total != 0 else 0
Sigma_t_pct = sum(r["t_pct"] for r in results)

SigmaP_heat_kWhyr = sum(r["P_heat_kWhyr"] for r in results)
SigmaP_heat_MWhyr = SigmaP_heat_kWhyr / 1000
SigmaP_el_HP_kWhyr = sum(r["P_el_HP_kWhyr"] for r in results)
SigmaP_el_HP_MWhyr = SigmaP_el_HP_kWhyr / 1000

P_cond_kW_avg = sum(r["P_cond_kW"] * r["t_dec"] for r in results)
P_evap_kW_avg = sum(r["P_evap_kW"] * r["t_dec"] for r in results)
SigmaP_el_HP_kW_avg = sum(r["SigmaP_el_HP_kW"] * r["t_dec"] for r in results)

Sigma_c_gas = sum(r["c_gas_yr"] for r in results)
Sigma_c_HP = sum(r["c_HP_yr"] for r in results)
Sigma_c_saving = Sigma_c_gas - Sigma_c_HP
Sigma_c_revenue = sum(r["c_revenue_yr"] for r in results)

# ─────────────────────────────────────────────
# SERVICE
# ─────────────────────────────────────────────
Service_A_cost, Service_B_cost, Service_C_cost = 20000, 25000, 30000
Service_A_hr = Service_B_hr = Service_C_hr = 6000
Annual_safety_check_cost = 500

Service_cycle_cost = Service_A_cost + Service_B_cost + Service_A_cost + Service_C_cost
Service_cycle_hr = Service_A_hr + Service_B_hr + Service_A_hr + Service_C_hr
HP_running_hr = Sigma_t_hr_yr * (Sigma_t_pct / 100)
Annual_service_cost = (HP_running_hr * (Service_cycle_cost / Service_cycle_hr)) + Annual_safety_check_cost
Annual_HP_cost = Annual_service_cost + Sigma_c_HP

Service_1_cost, Service_2_cost, Service_3_cost, Service_4_cost = 1500, 1500, 2500, 5000
Annual_safety_check_cost_boiler = 500
Service_1_hr = Service_2_hr = Service_3_hr = Service_4_hr = 10000

Service_cycle_cost_boiler = Service_1_cost + Service_2_cost + Service_3_cost + Service_4_cost
Service_cycle_hr_boiler = Service_1_hr + Service_2_hr + Service_3_hr + Service_4_hr
Boiler_running_hr = HP_running_hr
Annual_Boiler_service_cost = (Boiler_running_hr * (Service_cycle_cost_boiler / Service_cycle_hr_boiler)) + Annual_safety_check_cost_boiler
Annual_Boiler_cost = Annual_Boiler_service_cost + Sigma_c_gas

# ─────────────────────────────────────────────
# TOP METRICS
# ─────────────────────────────────────────────
st.divider()
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("SCOP Varme", f"{SCOP_heat:.2f}")
m2.metric("Årlig varme", f"{SigmaP_heat_MWhyr:,.0f} MWh".replace(",", "."))
m3.metric("Årlig el forbrug", f"{SigmaP_el_HP_MWhyr:,.0f} MWh".replace(",", "."))
m4.metric("Årlig besparelse", f"{Sigma_c_saving:,.0f} €".replace(",", "."))
m5.metric("Årlig revenue", f"{Sigma_c_revenue:,.0f} €".replace(",", "."))

# ─────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📊 Scenarier & Drift", "💶 Økonomi over tid", "📈 Cash flow & NPV", "🌱 CO₂-regnskab"])

# ═════════════════════════════════════════════
# TAB 1 – Scenarier
# ═════════════════════════════════════════════
with tab1:
    st.subheader("Resultater pr. scenarie")
    df_scen = pd.DataFrame([
        {
            "Scenarie": i+1,
            "Last %": r["load"],
            "Timer/år": f"{r['t_hr_yr']:.0f}",
            "COP heat": f"{r['COP_heat']:.2f}",
            "COP cool": f"{r['COP_cool']:.2f}",
            "El (kW)": f"{r['SigmaP_el_HP_kW']:.0f}",
            "Varme (kW)": f"{r['P_cond_kW']:.0f}",
            "Køling (kW)": f"{r['P_evap_kW']:.0f}",
            "Omk. gas (€)": f"{r['c_gas_yr']:,.0f}".replace(",", "."),
            "Omk. HP (€)": f"{r['c_HP_yr']:,.0f}".replace(",", "."),
            "Besparelse (€)": f"{r['c_saving_yr']:,.0f}".replace(",", "."),
        }
        for i, r in enumerate(results)
    ])
    st.dataframe(df_scen, use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Fordeling af driftstid")
        fig1, ax1 = plt.subplots(figsize=(4, 4))
        colors = ["orange", "blue", "green"]
        ax1.pie([r["t_pct"] for r in results], labels=[f"S{i+1}" for i in range(3)], colors=colors, autopct="%1.0f%%")
        ax1.set_title("Andel af året pr. scenarie")
        st.pyplot(fig1)

    with c2:
        st.subheader("COP sammenligning")
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        x_pos = np.arange(3)
        w = 0.35
        ax2.bar(x_pos - w/2, [r["COP_heat"] for r in results], w, label="COP varme", color="crimson")
        ax2.bar(x_pos + w/2, [r["COP_cool"] for r in results], w, label="COP køl", color="steelblue")
        ax2.set_xticks(x_pos)
        ax2.set_xticklabels([f"Scenarie {i+1}" for i in range(3)])
        ax2.legend()
        ax2.set_ylabel("COP")
        ax2.grid(axis="y", linestyle="--", alpha=0.4)
        st.pyplot(fig2)

# ═════════════════════════════════════════════
# TAB 2 – Økonomi over tid
# ═════════════════════════════════════════════
with tab2:
    years = np.arange(0, 16)
    gas_price_factor = (1 + c_EURMWh_gas_change) ** (years - 1)
    el_price_factor = (1 + c_EURMWh_el_change) ** (years - 1)

    hp_service_annual = -Annual_service_cost * np.ones(len(years))
    hp_running_annual = -Sigma_c_HP * el_price_factor
    boiler_service_annual = -Annual_Boiler_service_cost * np.ones(len(years))
    boiler_running_annual = -Sigma_c_gas * gas_price_factor

    hp_service_cum = np.cumsum(hp_service_annual)
    hp_running_cum = np.cumsum(hp_running_annual)
    hp_total_cum = hp_service_cum + hp_running_cum

    boiler_service_cum = np.cumsum(boiler_service_annual)
    boiler_running_cum = np.cumsum(boiler_running_annual)
    boiler_total_cum = boiler_service_cum + boiler_running_cum

    cum_savings = -(boiler_total_cum - hp_total_cum)

    fig3, ax3 = plt.subplots(figsize=(10, 5))
    x = np.arange(len(years))
    bar_width = 0.35

    ax3.bar(x - bar_width/2, hp_service_cum, color="darkred", width=bar_width, label="Service – Varmepumpe")
    ax3.bar(x - bar_width/2, hp_running_cum, color="red", width=bar_width, bottom=hp_service_cum, label="Drift – Varmepumpe")
    ax3.bar(x + bar_width/2, boiler_service_cum, color="black", width=bar_width, label="Service – Gasboiler")
    ax3.bar(x + bar_width/2, boiler_running_cum, color="grey", width=bar_width, bottom=boiler_service_cum, label="Drift – Gasboiler")
    ax3.plot(x, cum_savings, color="green", linewidth=2.5, label="Akkumuleret besparelse (HP vs. Gasboiler)")

    textstr = (
        f"El price annual change = {c_EURMWh_el_change*100:.1f} %\n"
        f"Gas price annual change = {c_EURMWh_gas_change*100:.1f} %\n"
        f"Saved after {years[-1]} years = {cum_savings[-1]:,.0f} ".replace(",", ".")
    )
    ax3.text(0.015, 0.97, textstr, transform=ax3.transAxes, fontsize=9, verticalalignment="top",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.55))

    ax3.axhline(0, color="black", linewidth=0.8)
    ax3.set_xticks(x)
    ax3.set_xticklabels(years)
    ax3.set_xlabel("År")
    ax3.set_ylabel("Akkumulerede beløb [€]")
    ax3.set_title("Akkumulerede omkostninger og besparelse over tid")
    ax3.legend(ncol=2)
    ax3.grid(axis="y", linestyle="--", alpha=0.6)
    ax3.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    st.pyplot(fig3)

    st.subheader("Omkostninger pr. år (tabel)")
    df_cost = pd.DataFrame({
        "År": years,
        "HP Service (akk.)": hp_service_cum.astype(int),
        "HP Drift (akk.)": hp_running_cum.astype(int),
        "HP Total (akk.)": hp_total_cum.astype(int),
        "Boiler Service (akk.)": boiler_service_cum.astype(int),
        "Boiler Drift (akk.)": boiler_running_cum.astype(int),
        "Boiler Total (akk.)": boiler_total_cum.astype(int),
        "Besparelse": cum_savings.astype(int),
    })
    st.dataframe(df_cost.style.format(lambda x: f"{x:,}".replace(",", "."), subset=df_cost.columns[1:]), use_container_width=True)

# ═════════════════════════════════════════════
# TAB 3 – Cash flow & NPV
# ═════════════════════════════════════════════
with tab3:
    st.subheader("Lånetabel")
    rate = loan_interest
    n = loan_years
    payment = investment_value * rate / (1 - (1 + rate) ** -n) if rate != 0 else investment_value / n

    loan_rows, balance = [], investment_value
    for y in range(1, loan_years + 1):
        interest = round(balance * rate)
        repayment = round(payment - interest)
        end = balance - repayment
        loan_rows.append([y, balance, max(end, 0), repayment, interest, round(payment)])
        balance = end

    loan_df = pd.DataFrame(loan_rows, columns=["År", "Lån start", "Lån slut", "Afdrag", "Rente", "Ydelse"])
    fmt = lambda x: f"{int(x):,}".replace(",", ".")
    st.dataframe(loan_df.style.format(fmt, subset=loan_df.columns[1:]), use_container_width=True)

    st.subheader("Cash flow & NPV (15 år)")
    rows, income, cost, cum_pv = [], Sigma_c_revenue, Annual_HP_cost, 0
    analysis_years = np.arange(1, 16)
    for y in analysis_years:
        loan_pay = payment if y <= loan_years else 0
        cash_flow = income - loan_pay - cost
        pv = round(cash_flow / (1 + inter_company_rate) ** y)
        cum_pv += pv
        rows.append([y, round(income), round(loan_pay), round(cost), round(cash_flow), pv, cum_pv - investment_value])
        income = round(income * (1 + price_increase))
        cost = round(cost * (1 + inflation))

    cash_df = pd.DataFrame(rows, columns=["År", "Indtægt", "Låneydelse", "Drift", "Cash flow", "Nutidsværdi", "NPV"])
    st.dataframe(cash_df.style.format(fmt, subset=cash_df.columns[1:]), use_container_width=True)

    # Grafer
    fig4, ax4 = plt.subplots(figsize=(12, 6))
    x = np.arange(len(cash_df))

    bar_width = 0.22
    ax4.bar(x - bar_width, cash_df["Indtægt"], width=bar_width, color="green", label="Indtægt", alpha=0.8)
    ax4.bar(x, -cash_df["Låneydelse"], width=bar_width, color="darkred", label="Låneydelse", alpha=0.8)
    ax4.bar(x + bar_width, -cash_df["Drift"], width=bar_width, color="orange", label="Driftomkostning", alpha=0.8)
    ax4.plot(x, cash_df["Cash flow"], marker="o", color="blue", linewidth=2.5, label="Cash flow")
    ax4.plot(x, cash_df["Nutidsværdi"], marker="s", linewidth=2.5, label="Nutidsværdi af cash flow")

    textstr = (
        f"Investering = {investment_value:,.0f} €\n"
        f"Låneperiode = {loan_years} år\n"
        f"Lånerente = {loan_interest*100:.1f} %\n"
        f"Inflation = {inflation*100:.1f} %\n"
        f"Kalkulationsrente = {inter_company_rate*100:.1f} %\n"
        f"Prisstigning = {price_increase*100:.1f} %".replace(",", ".")
    )
    ax4.text(0.015, 0.98, textstr, transform=ax4.transAxes, fontsize=10, verticalalignment="top",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.55))

    ax4.axhline(0, color="black", linewidth=1)
    ax4.set_xticks(x)
    ax4.set_xticklabels(cash_df["År"])
    ax4.set_xlabel("År")
    ax4.set_ylabel("Euro €")
    ax4.set_title("Indtægter, betalinger, omkostninger samt cash flow og nutidsværdi")
    ax4.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax4.legend(ncol=2)
    ax4.grid(axis="y", alpha=0.3)
    st.pyplot(fig4)

    # NPV graf
    st.subheader("Nettonutidsværdi (NPV)")
    fig5, ax5 = plt.subplots(figsize=(10, 6))
    npv = cash_df["NPV"].to_numpy()
    years_arr = cash_df["År"].to_numpy()

    ax5.plot(years_arr, npv, marker="o", linewidth=2.5, label="NPV")
    ax5.axhline(0, color="black", linewidth=1)

    cross = np.where((npv[:-1] < 0) & (npv[1:] >= 0))[0]
    if cross.size > 0:
        i = cross[0] + 1
        breakeven_year = years_arr[i-1] - npv[i-1] * (years_arr[i] - years_arr[i-1]) / (npv[i] - npv[i-1])
        breakeven_txt = f"{breakeven_year:.1f}".replace(".", ",") + " år"
    else:
        breakeven_txt = "Aldrig"

    npv_text = (
        f"NPV efter {years_arr[-1]:.0f} år = {npv[-1]:,.0f} €\n"
        f"Discount rate: {inter_company_rate*100:.1f} %\n"
        f"Break-even NPV: {breakeven_txt}".replace(",", ".")
    )
    ax5.text(0.018, 0.9, npv_text, transform=ax5.transAxes, fontsize=10, verticalalignment="top",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.55))

    ax5.set_xlabel("År")
    ax5.set_ylabel("Euro €")
    ax5.set_title("Nettonutidsværdi (NPV)")
    ax5.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax5.legend()
    ax5.grid(alpha=0.3)
    st.pyplot(fig5)

# ═════════════════════════════════════════════
# TAB 4 – CO2
# ═════════════════════════════════════════════
with tab4:
    years_co2 = np.arange(1, 16)

    E_gas_input_kWh = SigmaP_heat_kWhyr / eta_boiler
    CO2_boiler_tonyr = (E_gas_input_kWh * EF_gas) / 1000
    boiler_cumulative_CO2 = CO2_boiler_tonyr * years_co2

    E_el_HP_kWh = SigmaP_heat_kWhyr / SCOP_heat if SCOP_heat != 0 else 0
    EF_el_yr = EF_el * (1 - EF_el_future) ** (years_co2 - 1)
    CO2_HP_tonyr = (E_el_HP_kWh * EF_el_yr) / 1000
    hp_cumulative_CO2 = np.cumsum(CO2_HP_tonyr)

    saved_CO2 = boiler_cumulative_CO2 - hp_cumulative_CO2
    CO2_reduction_pct = saved_CO2 / boiler_cumulative_CO2 * 100

    df_co2 = pd.DataFrame({
        "År": years_co2,
        "Gas CO₂ (ton)": boiler_cumulative_CO2.astype(int),
        "HP CO₂ (ton)": hp_cumulative_CO2.astype(int),
        "CO₂-reduktion (ton)": saved_CO2.astype(int),
        "CO₂-reduktion %": CO2_reduction_pct.round(1),
    })
    st.dataframe(df_co2.style.format(lambda x: f"{x:,}".replace(",", ".") if isinstance(x, (int, float, np.integer)) else x,
                                     subset=["Gas CO₂ (ton)", "HP CO₂ (ton)", "CO₂-reduktion (ton)"]),
                 use_container_width=True)

    fig6, ax6 = plt.subplots(figsize=(11, 6))
    x = np.arange(len(years_co2))
    bar_width = 0.4

    ax6.bar(x - bar_width/2, boiler_cumulative_CO2, width=bar_width, label="Gas Boiler – Akkumuleret CO₂ (ton)", color="firebrick", alpha=0.85)
    ax6.bar(x + bar_width/2, hp_cumulative_CO2, width=bar_width, label="Varmepumpe – Akkumuleret CO₂ (ton)", color="steelblue", alpha=0.85)
    ax6.plot(x, saved_CO2, color="darkgreen", linewidth=3, label="CO₂ besparelse – Akkumuleret (ton)")

    textstr = (
        f"CO₂-emissionsfaktor = {EF_el:.3f} kgCO₂/kWh\n"
        f"Årlig ændring i el-EF = {-(EF_el_future*100):.1f} %\n"
        f"CO₂-reduktion efter 1 år = {CO2_reduction_pct[0]:.1f} %\n"
        f"CO₂-reduktion efter {years_co2[-1]} år = {CO2_reduction_pct[-1]:.1f} %\n"
        f"CO₂-besparelse efter {years_co2[-1]} år = {saved_CO2[-1]:,.0f} ton".replace(",", ".")
    )
    ax6.text(0.015, 0.80, textstr, transform=ax6.transAxes, fontsize=10, verticalalignment="top",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.55))

    ax6.set_xticks(x)
    ax6.set_xticklabels(years_co2)
    ax6.set_xlabel("År")
    ax6.set_ylabel("Akkumuleret CO₂ (ton)")
    ax6.set_title("Akkumuleret CO₂ over tid – Gas Boiler vs Varmepumpe")
    ax6.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax6.legend()
    ax6.grid(axis="y", linestyle="--", alpha=0.6)
    st.pyplot(fig6)