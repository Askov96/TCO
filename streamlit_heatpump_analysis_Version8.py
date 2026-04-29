import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import warnings
warnings.filterwarnings('ignore')

st.set_page_config(page_title="Heat Pump & Boiler Analysis", layout="wide", initial_sidebar_state="expanded")
st.title("🔥 Heat Pump & Gas Boiler Analysis Tool")
st.markdown("**Thermodynamic & Economic Comparison Model**")

cp_air = 1005.0
p_air = 101325.0
R_d = 287.05
Σt_hr_yr = 24.0 * 365.0
Σt_sek_yr = Σt_hr_yr * 60.0 * 60.0

st.sidebar.header("⚙️ System Parameters")

with st.sidebar.expander("🔧 Technical Data", expanded=True):
    col1, col2 = st.columns(2)
    with col1:
        η_el_motor_1 = st.slider("Motor Efficiency Scen. 1", 0.90, 0.99, 0.96, 0.01)
        η_el_motor_2 = st.slider("Motor Efficiency Scen. 2", 0.90, 0.99, 0.96, 0.01)
        η_el_motor_3 = st.slider("Motor Efficiency Scen. 3", 0.90, 0.99, 0.96, 0.01)
    with col2:
        η_vsd_1 = st.slider("VSD Efficiency Scen. 1", 0.95, 0.99, 0.98, 0.01)
        η_vsd_2 = st.slider("VSD Efficiency Scen. 2", 0.95, 0.99, 0.98, 0.01)
        η_vsd_3 = st.slider("VSD Efficiency Scen. 3", 0.95, 0.99, 0.98, 0.01)
    η_boiler = st.slider("Boiler Efficiency", 0.90, 0.99, 0.97, 0.01)

with st.sidebar.expander("🌍 Emissions & Prices"):
    col1, col2 = st.columns(2)
    with col1:
        EF_gas = st.number_input("CO₂ Factor Gas (kgCO₂/kWh)", 0.15, 0.30, 0.204, 0.01)
        EF_el = st.number_input("CO₂ Factor Electricity (kgCO₂/kWh)", 0.05, 0.50, 0.143, 0.01)
        EF_el_future = st.slider("Future CO₂ Reduction (%/year)", 0.0, 5.0, 5.0, 0.1) / 100.0
    with col2:
        c_EURMWh_gas = st.number_input("Gas Price (€/MWh)", 10.0, 200.0, 34.0)
        c_EURMWh_el = st.number_input("Electricity Price (€/MWh)", 30.0, 300.0, 80.0)
        c_EURMWh_SP = st.number_input("Selling Price Heat (€/MWh)", 30.0, 200.0, 60.0)
        c_EURMWh_gas_change = st.slider("Gas Price Change (%/year)", -5.0, 10.0, 3.0) / 100.0
        c_EURMWh_el_change = st.slider("El. Price Change (%/year)", -5.0, 10.0, 2.0) / 100.0

with st.sidebar.expander("💰 Investment & Loan"):
    investment_value = st.number_input("Investment Cost (€)", 100000.0, 5000000.0, 1280000.0, 50000.0)
    years = st.slider("Loan Period (years)", 1, 20, 8, 1)
    loan_interest = st.slider("Loan Interest (%)", 0.0, 10.0, 5.0, 0.5) / 100.0
    inter_company_rate = st.slider("Internal Rate (%)", 0.0, 20.0, 3.0, 0.5) / 100.0
    inflation = st.slider("Inflation (%)", 0.0, 10.0, 2.0, 0.5) / 100.0
    price_increase = st.slider("Price Increase (%)", 0.0, 10.0, 1.0, 0.5) / 100.0

st.sidebar.header("📊 Scenarios")
scenarios_data = {}

for scenario in [1, 2, 3]:
    with st.sidebar.expander(f"Scenario {scenario}", expanded=(scenario == 1)):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**Scenario {scenario}**")
            load = st.slider(f"Load ({scenario})", 50, 100, 100 if scenario == 1 else (75 if scenario == 2 else 100), key=f"load_{scenario}")
            t_pct = st.slider(f"Time (%)", 10, 50, 33 if scenario != 3 else 34, key=f"t_pct_{scenario}")
            P_el_comp_kW = st.number_input(f"Compressor Power (kW) ({scenario})", 200.0, 600.0, 429.0 if scenario == 1 else (394.0 if scenario == 2 else 350.0), key=f"comp_{scenario}")
        with col2:
            st.write("**Cold Side**")
            T_inlet_cold_C = st.number_input(f"Inlet Temp (°C)", -20.0, 30.0, 4.0 if scenario == 1 else (11.0 if scenario == 2 else 18.0), key=f"cold_in_{scenario}")
            T_outlet_cold_C = st.number_input(f"Outlet Temp (°C)", -20.0, 30.0, 0.5 if scenario == 1 else (7.5 if scenario == 2 else 14.5), key=f"cold_out_{scenario}")
            T_evap_pinch = st.number_input(f"Evap Pinch (K)", 1.0, 5.0, 2.5, key=f"pinch_cold_{scenario}")
            P_evap_kW = st.number_input(f"Cooling Capacity (kW)", 500.0, 2000.0, 1171.0 if scenario == 1 else (1206.0 if scenario == 2 else 1250.0), key=f"evap_{scenario}")
            V_water_cold_m3h = st.number_input(f"Water Flow (m³/h)", 100.0, 500.0, 287.0 if scenario == 1 else (296.0 if scenario == 2 else 307.0), key=f"flow_cold_{scenario}")
            p_loss_cold_kPa = st.number_input(f"Pressure Loss (kPa)", 10.0, 100.0, 40.0 if scenario == 1 else (40.0 if scenario == 2 else 55.0), key=f"ploss_cold_{scenario}")
            P_pumps_cold_kW = st.number_input(f"Pump Power (kW)", 1.0, 10.0, 4.6 if scenario == 1 else (4.7 if scenario == 2 else 4.9), key=f"pump_cold_{scenario}")
        with col3:
            st.write("**Hot Side**")
            T_inlet_hot_C = st.number_input(f"Return Temp (°C)", 20.0, 60.0, 30.0 if scenario == 1 else (32.5 if scenario == 2 else 35.0), key=f"hot_in_{scenario}")
            T_outlet_hot_C = st.number_input(f"Supply Temp (°C)", 30.0, 70.0, 60.0 if scenario == 1 else (62.5 if scenario == 2 else 65.0), key=f"hot_out_{scenario}")
            T_cond_pinch = st.number_input(f"Cond Pinch (K)", 1.0, 5.0, 3.0, key=f"pinch_hot_{scenario}")
            P_cond_kW = st.number_input(f"Heating Capacity (kW)", 500.0, 2000.0, 1600.0, key=f"cond_{scenario}")
            V_water_hot_m3h = st.number_input(f"Water Flow (m³/h)", 10.0, 100.0, 47.0, key=f"flow_hot_{scenario}")
            p_loss_hot_kPa = st.number_input(f"Pressure Loss (kPa)", 10.0, 100.0, 55.0, key=f"ploss_hot_{scenario}")
            P_pumps_hot_kW = st.number_input(f"Pump Power (kW)", 0.5, 5.0, 1.0, key=f"pump_hot_{scenario}")
        scenarios_data[scenario] = {'load': load, 't_pct': t_pct, 'P_el_comp_kW': P_el_comp_kW, 'T_inlet_cold_C': T_inlet_cold_C, 'T_outlet_cold_C': T_outlet_cold_C, 'T_evap_pinch': T_evap_pinch, 'P_evap_kW': P_evap_kW, 'V_water_cold_m3h': V_water_cold_m3h, 'p_loss_cold_kPa': p_loss_cold_kPa, 'P_pumps_cold_kW': P_pumps_cold_kW, 'T_inlet_hot_C': T_inlet_hot_C, 'T_outlet_hot_C': T_outlet_hot_C, 'T_cond_pinch': T_cond_pinch, 'P_cond_kW': P_cond_kW, 'V_water_hot_m3h': V_water_hot_m3h, 'p_loss_hot_kPa': p_loss_hot_kPa, 'P_pumps_hot_kW': P_pumps_hot_kW}

def calculate_scenario(scenario_num, η_motor, η_vsd):
    data = scenarios_data[scenario_num]
    P_el_comp = data['P_el_comp_kW'] * 1000.0
    P_evap = data['P_evap_kW'] * 1000.0
    P_cond = data['P_cond_kW'] * 1000.0
    P_pumps_cold = data['P_pumps_cold_kW'] * 1000.0
    P_pumps_hot = data['P_pumps_hot_kW'] * 1000.0
    ΣP_el_HP = P_el_comp / (η_motor * η_vsd) + P_pumps_cold + P_pumps_hot
    ΣP_el_HP_kW = ΣP_el_HP / 1000.0
    COP_heat = P_cond / ΣP_el_HP
    COP_cool = P_evap / ΣP_el_HP
    t_hr_yr = (data['t_pct'] / 100.0) * Σt_hr_yr
    P_heat_kWhyr = t_hr_yr * data['P_cond_kW']
    P_el_HP_kWhyr = t_hr_yr * ΣP_el_HP_kW
    c_EURkWh_gas = c_EURMWh_gas / 1000.0
    c_EURkWh_el = c_EURMWh_el / 1000.0
    c_EURkWh_SP = c_EURMWh_SP / 1000.0
    c_gas_EUR_yr = P_heat_kWhyr * c_EURkWh_gas
    c_HP_EUR_yr = P_el_HP_kWhyr * c_EURkWh_el
    c_saving_EUR_yr = c_gas_EUR_yr - c_HP_EUR_yr
    c_revenue_EURyr = P_heat_kWhyr * c_EURkWh_SP
    return {'ΣP_el_HP_kW': ΣP_el_HP_kW, 'COP_heat': COP_heat, 'COP_cool': COP_cool, 't_hr_yr': t_hr_yr, 'P_heat_kWhyr': P_heat_kWhyr, 'P_el_HP_kWhyr': P_el_HP_kWhyr, 'c_gas_EUR_yr': c_gas_EUR_yr, 'c_HP_EUR_yr': c_HP_EUR_yr, 'c_saving_EUR_yr': c_saving_EUR_yr, 'c_revenue_EURyr': c_revenue_EURyr, 'P_evap': P_evap, 'P_cond': P_cond}

results = {}
for i in [1, 2, 3]:
    η_motor = [η_el_motor_1, η_el_motor_2, η_el_motor_3][i-1]
    η_vsd = [η_vsd_1, η_vsd_2, η_vsd_3][i-1]
    results[i] = calculate_scenario(i, η_motor, η_vsd)

total_heat_kwh = sum(results[i]['P_heat_kWhyr'] for i in [1, 2, 3])
total_el_kwh = sum(results[i]['P_el_HP_kWhyr'] for i in [1, 2, 3])
total_gas_cost = sum(results[i]['c_gas_EUR_yr'] for i in [1, 2, 3])
total_hp_cost = sum(results[i]['c_HP_EUR_yr'] for i in [1, 2, 3])
total_saving = total_gas_cost - total_hp_cost
total_revenue = sum(results[i]['c_revenue_EURyr'] for i in [1, 2, 3])
total_el_hp = sum(results[i]['ΣP_el_HP_kW'] * 1000.0 for i in [1, 2, 3])
total_p_cond = sum(results[i]['P_cond'] for i in [1, 2, 3])
total_p_evap = sum(results[i]['P_evap'] for i in [1, 2, 3])
SCOP_heat = total_p_cond / total_el_hp if total_el_hp > 0 else 0.0
SCOP_cool = total_p_evap / total_el_hp if total_el_hp > 0 else 0.0

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📈 Overview", "🔬 Thermodynamics", "💶 Economics", "📊 LCC Analysis", "💵 Financial", "🌍 CO₂"])

with tab1:
    st.header("System Overview")
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("SCOP Heat", f"{SCOP_heat:.2f}")
    with col2:
        st.metric("SCOP Cool", f"{SCOP_cool:.2f}")
    with col3:
        st.metric("Total Heat", f"{total_heat_kwh/1000.0:.0f} MWh/yr")
    with col4:
        st.metric("Total El.", f"{total_el_kwh/1000.0:.0f} MWh/yr")
    with col5:
        st.metric("Annual Saving", f"€ {total_saving:,.0f}")
    st.subheader("Scenario Comparison")
    scenario_df = pd.DataFrame({'Scenario': [1, 2, 3], 'Load (%)': [scenarios_data[i]['load'] for i in [1, 2, 3]], 'COP Heat': [results[i]['COP_heat'] for i in [1, 2, 3]], 'COP Cool': [results[i]['COP_cool'] for i in [1, 2, 3]], 'El. Power (kW)': [results[i]['ΣP_el_HP_kW'] for i in [1, 2, 3]], 'Heat Output (kW)': [scenarios_data[i]['P_cond_kW'] for i in [1, 2, 3]], 'Annual Heat (MWh)': [results[i]['P_heat_kWhyr']/1000.0 for i in [1, 2, 3]], 'Annual El. (MWh)': [results[i]['P_el_HP_kWhyr']/1000.0 for i in [1, 2, 3]]})
    st.dataframe(scenario_df, use_container_width=True)

with tab2:
    st.header("Thermodynamic Analysis")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("Scenario 1")
        st.metric("COP Heat", f"{results[1]['COP_heat']:.2f}")
        st.metric("COP Cool", f"{results[1]['COP_cool']:.2f}")
        st.metric("El. Power", f"{results[1]['ΣP_el_HP_kW']:.0f} kW")
        st.metric("Heat (MWh/yr)", f"{results[1]['P_heat_kWhyr']/1000.0:.0f}")
    with col2:
        st.subheader("Scenario 2")
        st.metric("COP Heat", f"{results[2]['COP_heat']:.2f}")
        st.metric("COP Cool", f"{results[2]['COP_cool']:.2f}")
        st.metric("El. Power", f"{results[2]['ΣP_el_HP_kW']:.0f} kW")
        st.metric("Heat (MWh/yr)", f"{results[2]['P_heat_kWhyr']/1000.0:.0f}")
    with col3:
        st.subheader("Scenario 3")
        st.metric("COP Heat", f"{results[3]['COP_heat']:.2f}")
        st.metric("COP Cool", f"{results[3]['COP_cool']:.2f}")
        st.metric("El. Power", f"{results[3]['ΣP_el_HP_kW']:.0f} kW")
        st.metric("Heat (MWh/yr)", f"{results[3]['P_heat_kWhyr']/1000.0:.0f}")

with tab3:
    st.header("Annual Costs & Savings")
    cost_df = pd.DataFrame({'Scenario': [1, 2, 3], 'Gas Cost (€)': [results[i]['c_gas_EUR_yr'] for i in [1, 2, 3]], 'HP Cost (€)': [results[i]['c_HP_EUR_yr'] for i in [1, 2, 3]], 'Saving (€)': [results[i]['c_saving_EUR_yr'] for i in [1, 2, 3]], 'Revenue (€)': [results[i]['c_revenue_EURyr'] for i in [1, 2, 3]]})
    st.dataframe(cost_df, use_container_width=True)
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Annual Savings", f"€ {total_saving:,.0f}")
    with col2:
        st.metric("Total Annual Revenue", f"€ {total_revenue:,.0f}")
    st.subheader("Accumulated Operating Costs Over Time")
    years_arr = np.arange(0, 16)
    gas_price_factor = (1.0 + c_EURMWh_gas_change) ** (years_arr - 1.0)
    el_price_factor = (1.0 + c_EURMWh_el_change) ** (years_arr - 1.0)
    hp_service_cum = np.cumsum(np.ones(len(years_arr)) * 5000.0)
    hp_running_cum = np.cumsum(-total_hp_cost * el_price_factor)
    hp_total_cum = hp_service_cum + hp_running_cum
    boiler_service_cum = np.cumsum(np.ones(len(years_arr)) * 2000.0)
    boiler_running_cum = np.cumsum(-total_gas_cost * gas_price_factor)
    boiler_total_cum = boiler_service_cum + boiler_running_cum
    cum_savings = -(boiler_total_cum - hp_total_cum)
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(years_arr))
    bar_width = 0.35
    ax.bar(x - bar_width/2.0, hp_service_cum, color='darkred', width=bar_width, label='Service – Heat Pump', alpha=0.7)
    ax.bar(x - bar_width/2.0, hp_running_cum, color='red', width=bar_width, bottom=hp_service_cum, label='Running – Heat Pump', alpha=0.7)
    ax.bar(x + bar_width/2.0, boiler_service_cum, color='black', width=bar_width, label='Service – Boiler', alpha=0.7)
    ax.bar(x + bar_width/2.0, boiler_running_cum, color='grey', width=bar_width, bottom=boiler_service_cum, label='Running – Boiler', alpha=0.7)
    ax.plot(x, cum_savings, color='green', linewidth=2.5, marker='o', label='Cumulative Savings', markersize=5)
    ax.set_xlabel('Year')
    ax.set_ylabel('Accumulated Cost (€)')
    ax.set_title('Accumulated Costs & Savings Over Time')
    ax.legend(ncol=2)
    ax.grid(axis='y', alpha=0.3)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'€{x:,.0f}'))
    plt.tight_layout()
    st.pyplot(fig)

with tab4:
    st.header("Life Cycle Cost Analysis")
    n = 16
    years_arr = np.arange(0, n)
    hp_annual = np.zeros(n)
    boiler_annual = np.zeros(n)
    for i in range(1, n):
        hp_annual[i] = -(total_hp_cost * ((1.0 + inflation) ** (i - 1.0)) + 5000.0)
        boiler_annual[i] = -(total_gas_cost * ((1.0 + inflation) ** (i - 1.0)) + 2000.0)
    hp_lcc = np.cumsum(hp_annual) - investment_value
    hp_lcc[0] = -investment_value
    boiler_lcc = np.cumsum(boiler_annual)
    diff = hp_lcc - boiler_lcc
    break_even_year = None
    for i in range(1, len(years_arr)):
        if diff[i-1] < 0 and diff[i] >= 0:
            frac = -diff[i-1] / (diff[i] - diff[i-1]) if (diff[i] - diff[i-1]) != 0 else 0
            break_even_year = years_arr[i-1] + frac
            break
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(years_arr, hp_lcc, linewidth=2.5, color='red', marker='o', label='Heat Pump', markersize=5)
    ax.plot(years_arr, boiler_lcc, linewidth=2.5, color='black', marker='s', label='Gas Boiler', markersize=5)
    if break_even_year is not None:
        be_cost = np.interp(break_even_year, years_arr, hp_lcc)
        ax.scatter(break_even_year, be_cost, color='green', zorder=5, s=100)
        ax.axvline(break_even_year, color='green', linestyle='--', alpha=0.6)
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_xlabel('Year')
    ax.set_ylabel('Accumulated Cost (€)')
    ax.set_title('Life Cycle Cost Analysis')
    ax.legend()
    ax.grid(alpha=0.3)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'€{x:,.0f}'))
    plt.tight_layout()
    st.pyplot(fig)
    if break_even_year is not None:
        st.info(f"✅ Break-Even Point: {break_even_year:.1f} years")
    else:
        st.warning("No break-even point found within the analysis period")

with tab5:
    st.header("Financial Analysis - NPV & Cash Flow")
    rate = loan_interest if loan_interest > 0 else 0.0
    n = years
    payment = investment_value * rate / (1.0 - (1.0 + rate) ** -n) if rate > 0 else investment_value / years
    analysis_years = np.arange(1, 16)
    income = total_revenue
    cost = total_hp_cost
    rows = []
    cum_pv = 0.0
    for y in analysis_years:
        loan_pay = float(payment) if y <= years else 0.0
        cash_flow = income - loan_pay - cost
        pv = cash_flow / ((1.0 + inter_company_rate) ** y)
        cum_pv += pv
        rows.append([int(y), income, loan_pay, cost, cash_flow, pv, cum_pv - investment_value])
        income = income * (1.0 + price_increase)
        cost = cost * (1.0 + inflation)
    cash_df = pd.DataFrame(rows, columns=["Year", "Income", "Payments", "Running cost", "Cash flow", "PV of CF", "NPV"])
    st.subheader("Cash Flow Components")
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(cash_df["Year"]))
    bar_width = 0.22
    ax.bar(x - bar_width, cash_df["Income"], width=bar_width, color='green', label='Income', alpha=0.8)
    ax.bar(x, -cash_df["Payments"], width=bar_width, color='darkred', label='HP Payments', alpha=0.8)
    ax.bar(x + bar_width, -cash_df["Running cost"], width=bar_width, color='orange', label='Running Cost', alpha=0.8)
    ax.plot(x, cash_df["Cash flow"], marker='o', color='blue', linewidth=2.5, label='Cash Flow', markersize=6)
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_xlabel('Year')
    ax.set_ylabel('Amount (€)')
    ax.set_title('Income, Payments, Running Costs & Cash Flow')
    ax.legend(ncol=2)
    ax.grid(alpha=0.3, axis='y')
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'€{x:,.0f}'))
    plt.tight_layout()
    st.pyplot(fig)
    st.subheader("Net Present Value (NPV)")
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(cash_df["Year"], cash_df["NPV"], marker='o', linewidth=2.5, color='darkblue', markersize=6, label='NPV')
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_xlabel('Year')
    ax.set_ylabel('NPV (€)')
    ax.set_title('Net Present Value Over Time')
    ax.legend()
    ax.grid(alpha=0.3)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'€{x:,.0f}'))
    plt.tight_layout()
    st.pyplot(fig)
    st.dataframe(cash_df, use_container_width=True)

with tab6:
    st.header("CO2 Emissions Analysis")
    E_gas_input_kWh = total_heat_kwh / η_boiler
    CO2_boiler_tonyr = (E_gas_input_kWh * EF_gas) / 1000.0
    years_arr = np.arange(1, 16)
    boiler_cumulative_CO2 = CO2_boiler_tonyr * years_arr
    E_el_HP_kWh = total_heat_kwh / SCOP_heat if SCOP_heat > 0 else 0.0
    EF_el_yr = EF_el * (1.0 - EF_el_future) ** (years_arr - 1.0)
    CO2_HP_tonyr = (E_el_HP_kWh * EF_el_yr) / 1000.0
    hp_cumulative_CO2 = np.cumsum(CO2_HP_tonyr)
    saved_CO2 = boiler_cumulative_CO2 - hp_cumulative_CO2
    CO2_reduction_pct = (saved_CO2 / boiler_cumulative_CO2 * 100.0) if np.all(boiler_cumulative_CO2 > 0) else np.zeros_like(saved_CO2)
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(years_arr))
    width = 0.35
    ax.bar(x - width/2.0, boiler_cumulative_CO2, width, label="Gas Boiler", color="firebrick", alpha=0.8)
    ax.bar(x + width/2.0, hp_cumulative_CO2, width, label="Heat Pump", color="steelblue", alpha=0.8)
    ax.plot(x, saved_CO2, color="darkgreen", linewidth=3, marker="o", label="CO2 Saved", markersize=6)
    ax.set_xlabel("Years")
    ax.set_ylabel("CO2 (tonnes)")
    ax.set_title("Cumulative CO2 Emissions Over Time")
    ax.set_xticks(x)
    ax.set_xticklabels(years_arr)
    ax.legend()
    ax.grid(alpha=0.3, axis="y")
    plt.tight_layout()
    st.pyplot(fig)
    co2_df = pd.DataFrame({'Year': years_arr, 'Boiler CO2 (tonnes)': boiler_cumulative_CO2.astype(int), 'HP CO2 (tonnes)': hp_cumulative_CO2.astype(int), 'CO2 Saved (tonnes)': saved_CO2.astype(int), 'Reduction (%)': CO2_reduction_pct.round(1)})
    st.dataframe(co2_df, use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.markdown("**Version:** 2.0 | **All Graphs Included** ✅")