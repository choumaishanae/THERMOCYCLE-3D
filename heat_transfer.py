
import math

import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from water_circuit import (
    simulate_water_circuit,
    DWSIM_WATER,
    ORIGINAL_MODE,
    CORRECTED_MODE
)


# ==========================================
# GRAPHIC THEME
# ==========================================

def apply_theme(fig, title):

    fig.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        plot_bgcolor="#111827",

        font=dict(
            family="Arial",
            size=13,
            color="#e2e8f0"
        ),

        margin=dict(
            l=45,
            r=30,
            t=65,
            b=45
        ),

        legend=dict(
            orientation="h",
            y=-0.20
        ),

        height=430
    )

    fig.update_xaxes(
        gridcolor="#263449"
    )

    fig.update_yaxes(
        gridcolor="#263449"
    )

    return fig


# ==========================================
# FORMAT NUMERIC VALUES
# ==========================================

def fmt(value, digits=3):

    if not math.isfinite(float(value)):

        return "N/A"

    return f"{value:,.{digits}f}"


# ==========================================
# EVAPORATOR TEMPERATURE PROFILE
# ==========================================

def evaporator_profile(data):

    surface = data["surface"]

    evap = data["evaporator"]

    temps = data["NH3 temperatures"]

    Q = evap["Q"]

    Q_preheat = evap["Q preheat"]

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=[0, Q_preheat, Q],

            y=[
                surface["T_out"],
                evap["Water bubble temperature"],
                surface["T_in"]
            ],

            mode="lines+markers",

            name="Surface water",

            line=dict(
                color="#ef4444",
                width=4
            ),

            marker=dict(size=9)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=[0, Q_preheat, Q],

            y=[
                temps["4"],
                temps["1"],
                temps["1"]
            ],

            mode="lines+markers",

            name="Ammonia NH3",

            line=dict(
                color="#22d3ee",
                width=4
            ),

            marker=dict(size=9)
        )
    )

    if Q_preheat > 0:

        fig.add_vrect(
            x0=0,
            x1=Q_preheat,

            fillcolor="#2563eb",

            opacity=0.12,

            line_width=0,

            annotation_text="Preheating"
        )

    fig.add_vrect(
        x0=Q_preheat,
        x1=Q,

        fillcolor="#f59e0b",

        opacity=0.08,

        line_width=0,

        annotation_text="Vaporization"
    )

    fig.add_trace(
        go.Scatter(
            x=[Q_preheat, Q_preheat],

            y=[
                temps["1"],
                evap["Water bubble temperature"]
            ],

            mode="lines+markers",

            name="Internal approach",

            line=dict(
                color="#facc15",
                width=3,
                dash="dash"
            )
        )
    )

    fig.update_xaxes(
        title="Cumulative heat transferred (kW)"
    )

    fig.update_yaxes(
        title="Temperature (°C)"
    )

    return apply_theme(
        fig,
        "HX-2 | Evaporator Temperature Profile"
    )


# ==========================================
# CONDENSER TEMPERATURE PROFILE
# ==========================================

def condenser_profile(data):

    depth = data["depth"]

    cond = data["condenser"]

    temps = data["NH3 temperatures"]

    Q = cond["Q"]

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=[0, Q],

            y=[
                temps["3"],
                temps["2"]
            ],

            mode="lines+markers",

            name="Ammonia NH3",

            line=dict(
                color="#f59e0b",
                width=4
            ),

            marker=dict(size=9)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=[0, Q],

            y=[
                depth["T_in"],
                depth["T_out"]
            ],

            mode="lines+markers",

            name="Depth water circuit",

            line=dict(
                color="#38bdf8",
                width=4
            ),

            marker=dict(size=9)
        )
    )

    fig.update_xaxes(
        title="Cumulative heat transferred (kW)"
    )

    fig.update_yaxes(
        title="Temperature (°C)"
    )

    return apply_theme(
        fig,
        "HX-3 | Condenser Temperature Profile"
    )


# ==========================================
# ENERGY FLOW SANKEY DIAGRAM
# ==========================================

def energy_sankey(data):

    Q_evap = data["evaporator"]["Q"]

    Q_cond = data["condenser"]["Q"]

    net_power = data["Net power"]

    if min(Q_evap, Q_cond, net_power) < 0:

        return None

    fig = go.Figure(
        go.Sankey(
            arrangement="snap",

            node=dict(
                pad=25,

                thickness=25,

                label=[
                    "Surface water",
                    "Rankine cycle",
                    "Depth water",
                    "Net mechanical power"
                ],

                color=[
                    "#ef4444",
                    "#f59e0b",
                    "#38bdf8",
                    "#22c55e"
                ],

                line=dict(
                    color="#94a3b8",
                    width=0.5
                )
            ),

            link=dict(
                source=[0, 1, 1],

                target=[1, 2, 3],

                value=[
                    Q_evap,
                    Q_cond,
                    net_power
                ],

                color=[
                    "rgba(239,68,68,0.40)",
                    "rgba(56,189,248,0.40)",
                    "rgba(34,197,94,0.65)"
                ]
            ),

            valueformat=".3f",

            valuesuffix=" kW"
        )
    )

    return apply_theme(
        fig,
        "Global Thermal Energy Distribution"
    )


# ==========================================
# WATER CIRCUIT COMPARISON TABLE
# ==========================================

def water_table(data):

    surface = data["surface"]

    depth = data["depth"]

    rows = [
        {
            "Circuit": "Surface Water IN",

            "Temperature (°C)": surface["T_in"],

            "Mass flow (kg/s)": surface["Mass flow"],

            "Vapor fraction": surface["VF_in"],

            "Composition": surface["Composition"]
        },

        {
            "Circuit": "Surface Water OUT",

            "Temperature (°C)": surface["T_out"],

            "Mass flow (kg/s)": surface["Mass flow"],

            "Vapor fraction": surface["VF_out"],

            "Composition": surface["Composition"]
        },

        {
            "Circuit": "Depth Water IN",

            "Temperature (°C)": depth["T_in"],

            "Mass flow (kg/s)": depth["Mass flow"],

            "Vapor fraction": depth["VF_in"],

            "Composition": depth["Composition"]
        },

        {
            "Circuit": "Depth Water OUT",

            "Temperature (°C)": depth["T_out"],

            "Mass flow (kg/s)": depth["Mass flow"],

            "Vapor fraction": depth["VF_out"],

            "Composition": depth["Composition"]
        }
    ]

    return pd.DataFrame(rows)


# ==========================================
# HEAT EXCHANGER TABLE
# ==========================================

def exchanger_table(data):

    rows = []

    for name, key in [
        ("HX-2 Evaporator", "evaporator"),
        ("HX-3 Condenser", "condenser")
    ]:

        hx = data[key]

        rows.append({
            "Equipment": name,

            "Heat duty (kW)": hx["Q"],

            "Delta T1 (°C)": hx["Delta T1"],

            "Delta T2 (°C)": hx["Delta T2"],

            "LMTD (°C)": hx["LMTD"],

            "Min approach (°C)": hx[
                "Minimum approach"
            ],

            "Design U (W/m².K)": hx[
                "U design"
            ],

            "Required area (m²)": hx[
                "Required area"
            ],

            "Required U at 1 m²": hx[
                "Required U"
            ],

            "UA (W/K)": hx["UA"],

            "Status": (
                "Feasible"
                if hx["Feasible"]
                else "Infeasible"
            )
        })

    return pd.DataFrame(rows)


# ==========================================
# DWSIM VALIDATION
# ==========================================

def compare_water_dwsim(data):

    surface = data["surface"]

    depth = data["depth"]

    evap = data["evaporator"]

    cond = data["condenser"]

    ref_e = DWSIM_WATER["evaporator"]

    ref_c = DWSIM_WATER["condenser"]

    parameters = [
        (
            "Surface water outlet (°C)",
            ref_e["T_out"],
            surface["T_out"]
        ),

        (
            "Depth water outlet (°C)",
            ref_c["T_out"],
            depth["T_out"]
        ),

        (
            "Depth water inlet vapor fraction",
            ref_c["VF_in"],
            depth["VF_in"]
        ),

        (
            "Depth water outlet vapor fraction",
            ref_c["VF_out"],
            depth["VF_out"]
        ),

        (
            "Evaporator duty (kW)",
            ref_e["Q"],
            evap["Q"]
        ),

        (
            "Condenser duty (kW)",
            ref_c["Q"],
            cond["Q"]
        ),

        (
            "Evaporator LMTD (°C)",
            ref_e["LMTD"],
            evap["LMTD"]
        ),

        (
            "Condenser LMTD (°C)",
            ref_c["LMTD"],
            cond["LMTD"]
        ),

        (
            "Evaporator U at 1 m²",
            ref_e["U"],
            evap["Required U"]
        ),

        (
            "Condenser U at 1 m²",
            ref_c["U"],
            cond["Required U"]
        )
    ]

    rows = []

    for name, reference, calculated in parameters:

        error = abs(
            calculated - reference
        )

        relative = (
            error / abs(reference) * 100
            if reference != 0
            else math.nan
        )

        rows.append({
            "Parameter": name,

            "DWSIM": reference,

            "Python": calculated,

            "Absolute error": error,

            "Relative error (%)": relative
        })

    return pd.DataFrame(rows)


# ==========================================
# AREA COMPARISON GRAPH
# ==========================================

def area_chart(data):

    names = [
        "HX-2 Evaporator",
        "HX-3 Condenser"
    ]

    areas = [
        data["evaporator"]["Required area"],
        data["condenser"]["Required area"]
    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=names,

            y=[1.0, 1.0],

            name="DWSIM specified area",

            marker_color="#64748b"
        )
    )

    fig.add_trace(
        go.Bar(
            x=names,

            y=areas,

            name="Estimated design area",

            marker_color="#22d3ee",

            text=[
                fmt(a, 2)
                for a in areas
            ],

            textposition="auto"
        )
    )

    fig.update_layout(
        barmode="group"
    )

    fig.update_yaxes(
        title="Heat transfer area (m²)"
    )

    return apply_theme(
        fig,
        "Reference vs Estimated Heat Transfer Area"
    )


# ==========================================
# VAPOR FRACTION GRAPH
# ==========================================

def vapor_fraction_chart(data):

    depth = data["depth"]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=["Depth water IN", "Depth water OUT"],

            y=[
                depth["VF_in"] * 100,
                depth["VF_out"] * 100
            ],

            marker_color=[
                "#38bdf8",
                "#f59e0b"
            ],

            text=[
                f"{depth['VF_in'] * 100:.3f}%",
                f"{depth['VF_out'] * 100:.3f}%"
            ],

            textposition="auto"
        )
    )

    fig.update_yaxes(
        title="Molar vapor fraction (%)",

        range=[0, 100]
    )

    return apply_theme(
        fig,
        "Depth Water Phase Evolution"
    )


# ==========================================
# MINIMUM PURE WATER FLOW
# ==========================================

def minimum_cooling_flow(
    Q,
    T_cond,
    T_water_in,
    minimum_approach=1.0
):

    delta_T = (
        T_cond
        - T_water_in
        - minimum_approach
    )

    if delta_T <= 0:

        return math.inf

    return Q / (4.18 * delta_T)


# ==========================================
# ENGINEERING DIAGNOSTICS
# ==========================================

def render_diagnostics(data):

    st.subheader("Engineering Diagnostics")

    for label, key in [
        ("HX-2 Evaporator", "evaporator"),
        ("HX-3 Condenser", "condenser")
    ]:

        hx = data[key]

        approach = hx["Minimum approach"]

        if not hx["Feasible"]:

            st.error(
                f"{label}: thermally infeasible. "
                f"Minimum estimated approach = "
                f"{approach:.3f} °C. "
                "Increase water flow or modify "
                "the operating temperatures."
            )

        elif approach < 1.0:

            st.warning(
                f"{label}: very low temperature "
                f"approach ({approach:.3f} °C). "
                "A large heat transfer area may "
                "be required."
            )

        else:

            st.success(
                f"{label}: positive estimated "
                f"temperature approach "
                f"({approach:.3f} °C)."
            )

    if data["mode"] == ORIGINAL_MODE:

        st.warning(
            "The original depth water stream "
            "contains 50 mol% ammonia. "
            "This is not a conventional "
            "ocean-water cooling circuit."
        )

        st.info(
            "Peng-Robinson mixture calculations "
            "use zero binary interaction parameters. "
            "Differences from DWSIM are possible."
        )

    else:

        cond = data["condenser"]

        depth = data["depth"]

        required_flow = minimum_cooling_flow(
            Q=cond["Q"],

            T_cond=data[
                "NH3 temperatures"
            ]["3"],

            T_water_in=depth["T_in"],

            minimum_approach=1.0
        )

        if math.isfinite(required_flow):

            st.metric(
                "Minimum cooling water flow "
                "for a 1°C approach",

                f"{required_flow:.2f} kg/s"
            )

            if depth["Mass flow"] < required_flow:

                st.warning(
                    "Increase cooling water flow "
                    f"to at least {required_flow:.2f} "
                    "kg/s to achieve the selected "
                    "temperature approach."
                )

        else:

            st.error(
                "The selected cooling water inlet "
                "temperature is incompatible with "
                "the requested 1°C approach."
            )

    error = data["Energy balance error"]

    if abs(error) < 0.01:

        st.success(
            "Global energy balance closed: "
            f"{error:.6f} kW."
        )

    else:

        st.error(
            "Energy balance discrepancy: "
            f"{error:.6f} kW."
        )

    st.caption(
        "A closed energy balance does not by itself "
        "guarantee thermal feasibility."
    )


# ==========================================
# MAIN STREAMLIT INTERFACE
# ==========================================

def render_heat_transfer(results, perf):

    st.subheader(
        "Heat Transfer & Water Circuit Analysis"
    )

    st.caption(
        "Thermal balances | Heat exchanger design | "
        "Phase equilibrium | OTEC feasibility"
    )

    # --------------------------------------
    # SIMULATION MODE
    # --------------------------------------

    mode = st.radio(
        "Simulation mode",

        [
            ORIGINAL_MODE,
            CORRECTED_MODE
        ],

        horizontal=True,

        key="water_simulation_mode"
    )

    if mode == ORIGINAL_MODE:

        st.info(
            "Original DWSIM composition: "
            "surface water is pure H2O, "
            "depth water is an equimolar "
            "NH3/H2O mixture."
        )

    else:

        st.info(
            "Corrected OTEC scenario: "
            "both external circuits use pure "
            "liquid water."
        )

    # --------------------------------------
    # OPERATING PARAMETERS
    # --------------------------------------

    with st.expander(
        "Water Circuit Operating Conditions",
        expanded=True
    ):

        with st.form("water_parameters"):

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "### Surface Water"
                )

                T_surface = st.number_input(
                    "Surface water inlet (°C)",

                    min_value=0.0,

                    max_value=60.0,

                    value=25.0,

                    step=0.5
                )

                flow_surface = st.number_input(
                    "Surface water flow (kg/s)",

                    min_value=0.1,

                    max_value=5000.0,

                    value=180.771459,

                    format="%.6f"
                )

                U_evap = st.number_input(
                    "Evaporator design U (W/m².K)",

                    min_value=100.0,

                    max_value=10000.0,

                    value=1500.0,

                    step=100.0
                )

            with col2:

                st.markdown(
                    "### Depth Water"
                )

                T_depth = st.number_input(
                    "Depth water inlet (°C)",

                    min_value=0.0,

                    max_value=40.0,

                    value=5.0,

                    step=0.5
                )

                flow_depth = st.number_input(
                    "Depth water flow (kg/s)",

                    min_value=0.1,

                    max_value=5000.0,

                    value=35.356379,

                    format="%.6f"
                )

                U_cond = st.number_input(
                    "Condenser design U (W/m².K)",

                    min_value=100.0,

                    max_value=10000.0,

                    value=1500.0,

                    step=100.0
                )

            st.form_submit_button(
                "RUN HEAT TRANSFER ANALYSIS",

                use_container_width=True
            )

    # --------------------------------------
    # RUN SIMULATION
    # --------------------------------------

    try:

        data = simulate_water_circuit(
            results=results,

            perf=perf,

            mode=mode,

            T_surface=T_surface,

            T_depth=T_depth,

            flow_surface=flow_surface,

            flow_depth=flow_depth,

            U_evaporator=U_evap,

            U_condenser=U_cond
        )

    except Exception as error:

        st.error(
            f"Water circuit simulation failed: {error}"
        )

        return

    surface = data["surface"]

    depth = data["depth"]

    evap = data["evaporator"]

    cond = data["condenser"]

    # --------------------------------------
    # KEY PERFORMANCE INDICATORS
    # --------------------------------------

    st.divider()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Surface water outlet",

        f"{surface['T_out']:.3f} °C"
    )

    c2.metric(
        "Depth water outlet",

        f"{depth['T_out']:.3f} °C"
    )

    c3.metric(
        "Evaporator LMTD",

        f"{fmt(evap['LMTD'])} °C"
    )

    c4.metric(
        "Condenser LMTD",

        f"{fmt(cond['LMTD'])} °C"
    )

    c5, c6, c7, c8 = st.columns(4)

    c5.metric(
        "Evaporator area",

        f"{fmt(evap['Required area'], 2)} m²"
    )

    c6.metric(
        "Condenser area",

        f"{fmt(cond['Required area'], 2)} m²"
    )

    c7.metric(
        "Depth outlet vapor fraction",

        f"{depth['VF_out'] * 100:.3f} %"
    )

    c8.metric(
        "Thermal feasibility",

        "FEASIBLE"
        if data["Feasible"]
        else "INFEASIBLE"
    )

    # --------------------------------------
    # ANALYSIS TABS
    # --------------------------------------

    t1, t2, t3, t4, t5 = st.tabs([
        "Water Streams",

        "Temperature Profiles",

        "Heat Exchanger Design",

        "Energy Balance",

        "DWSIM Comparison"
    ])

    # --------------------------------------
    # WATER STREAMS
    # --------------------------------------

    with t1:

        st.markdown(
            "### External Material Streams"
        )

        st.dataframe(
            water_table(data).round(6),

            use_container_width=True,

            hide_index=True
        )

        st.plotly_chart(
            vapor_fraction_chart(data),

            use_container_width=True,

            key="water_vapor_fraction_chart"
        )

    # --------------------------------------
    # TEMPERATURE PROFILES
    # --------------------------------------

    with t2:

        left, right = st.columns(2)

        with left:

            st.plotly_chart(
                evaporator_profile(data),

                use_container_width=True,

                key="evaporator_temperature_profile"
            )

        with right:

            st.plotly_chart(
                condenser_profile(data),

                use_container_width=True,

                key="condenser_temperature_profile"
            )

        st.caption(
            "Temperature profiles are simplified "
            "engineering representations, not "
            "spatial CFD calculations."
        )

        st.metric(
            "Estimated internal evaporator pinch",

            f"{evap['Internal pinch']:.3f} °C"
        )

        st.latex(
            r"\Delta T_{lm}="
            r"\frac{\Delta T_1-\Delta T_2}"
            r"{\ln(\Delta T_1/\Delta T_2)}"
        )

    # --------------------------------------
    # HEAT EXCHANGER DESIGN
    # --------------------------------------

    with t3:

        st.markdown(
            "### Preliminary Thermal Sizing"
        )

        st.dataframe(
            exchanger_table(data).round(4),

            use_container_width=True,

            hide_index=True
        )

        st.plotly_chart(
            area_chart(data),

            use_container_width=True,

            key="heat_exchanger_area_chart"
        )

        st.latex(
            r"A=\frac{Q}{U F \Delta T_{lm}}"
        )

        st.caption(
            "Design U values are user-selected "
            "engineering assumptions. "
            "Calculated areas are preliminary "
            "estimates using overall LMTD."
        )

        st.warning(
            "DWSIM specifies 1 m² for each "
            "heat exchanger, resulting in very "
            "high calculated U values. "
            "These are not validated industrial "
            "design coefficients."
        )

    # --------------------------------------
    # ENERGY BALANCE
    # --------------------------------------

    with t4:

        st.markdown(
            "### Thermal Energy Distribution"
        )

        sankey = energy_sankey(data)

        if sankey is not None:

            st.plotly_chart(
                sankey,

                use_container_width=True,

                key="water_energy_sankey"
            )

        st.latex(
            r"Q_{evap}=Q_{cond}+W_{net}"
        )

        e1, e2, e3 = st.columns(3)

        e1.metric(
            "Heat absorbed",

            f"{evap['Q']:.3f} kW"
        )

        e2.metric(
            "Heat rejected",

            f"{cond['Q']:.3f} kW"
        )

        e3.metric(
            "Net mechanical power",

            f"{data['Net power']:.3f} kW"
        )

        st.metric(
            "Energy balance error",

            f"{data['Energy balance error']:.6f} kW"
        )

        if not data["Feasible"]:

            st.warning(
                "These are imposed cycle heat duties. "
                "The selected water circuits cannot "
                "necessarily deliver them."
            )

    # --------------------------------------
    # DWSIM COMPARISON
    # --------------------------------------

    with t5:

        st.markdown(
            "### Reference Case Validation"
        )

        st.caption(
            "Validation uses the original "
            "reference conditions independently "
            "of the current operating parameters."
        )

        try:

            from cycle import simulate_cycle

            reference_results, reference_perf = (
                simulate_cycle(
                    T_hot=20.0,

                    T_cold=10.0,

                    mass_flow=1.0,

                    eta_turbine=0.75,

                    eta_pump=0.75
                )
            )

            reference_data = simulate_water_circuit(
                results=reference_results,

                perf=reference_perf,

                mode=ORIGINAL_MODE
            )

            comparison = compare_water_dwsim(
                reference_data
            )

            st.dataframe(
                comparison.round(6),

                use_container_width=True,

                hide_index=True
            )

            st.caption(
                "The surface-water effective Cp "
                "is calibrated from DWSIM. "
                "Its outlet temperature is not "
                "an independent model validation."
            )

            st.download_button(
                "Download Water Validation CSV",

                data=comparison.to_csv(
                    index=False
                ),

                file_name="water_validation.csv",

                mime="text/csv"
            )

        except Exception as error:

            st.warning(
                f"Reference validation unavailable: "
                f"{error}"
            )

    # --------------------------------------
    # DIAGNOSTICS
    # --------------------------------------

    st.divider()

    render_diagnostics(data)

    # --------------------------------------
    # EXPORT
    # --------------------------------------

    st.divider()

    st.download_button(
        "Download Water Circuit Results",

        data=water_table(data).to_csv(
            index=False
        ),

        file_name="water_circuit_results.csv",

        mime="text/csv"
    )

    st.download_button(
        "Download Heat Exchanger Results",

        data=exchanger_table(data).to_csv(
            index=False
        ),

        file_name="heat_exchanger_results.csv",

        mime="text/csv"
    )
