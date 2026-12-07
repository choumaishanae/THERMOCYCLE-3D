from engineering_report import render_engineering_report
import streamlit as st
from pathlib import Path

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="THERMOCYCLE 3D",
    page_icon="⚙️",
    layout="wide"
)


# ==========================================
# MODULE IMPORTS
# ==========================================

from sensitivity_dashboard import render_sensitivity_dashboard

from heat_transfer import render_heat_transfer

from equipment_explorer import render_equipment_explorer

from reference import (
    REFERENCE_CONDITIONS,
    compare_with_dwsim,
    validation_chart,
    energy_comparison_chart
)

from charts import (
    ts_diagram,
    ph_diagram,
    energy_chart,
    efficiency_gauge
)

from cycle import simulate_cycle

from digital_twin import render_digital_twin


# ==========================================
# CUSTOM CSS
# ==========================================

css_path = Path(__file__).with_name("style.css")

if css_path.exists():

    st.markdown(
        f"<style>{css_path.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True
    )


# ==========================================
# HEADER
# ==========================================

st.title("THERMOCYCLE 3D")

st.caption(
    "INDUSTRIAL PROCESS SIMULATOR  |  "
    "NH3 RANKINE CYCLE  |  PENG-ROBINSON EOS"
)


# ==========================================
# CONTROL ROOM
# ==========================================

with st.sidebar:

    st.header("Control Room")

    st.caption("Operating Conditions")

    with st.form("simulation_parameters"):

        T_hot = st.slider(
            "Evaporation temperature (°C)",
            15.0, 40.0, 20.0, 0.5
        )

        T_cold = st.slider(
            "Condensation temperature (°C)",
            0.0, 20.0, 10.0, 0.5
        )

        mass_flow = st.number_input(
            "NH3 mass flow (kg/s)",
            min_value=0.1,
            max_value=10.0,
            value=1.0,
            step=0.1
        )

        eta_turbine = st.slider(
            "Turbine efficiency (%)",
            30, 100, 75
        )

        eta_pump = st.slider(
            "Pump efficiency (%)",
            30, 100, 75
        )

        st.form_submit_button(
            "RUN SIMULATION",
            use_container_width=True
        )

    st.divider()

    st.info(
        "Thermodynamic model: Peng-Robinson"
    )


# ==========================================
# INPUT VALIDATION
# ==========================================

if T_hot <= T_cold:

    st.error(
        "Evaporation temperature must be higher "
        "than condensation temperature."
    )

    st.stop()


# ==========================================
# SIMULATION ENGINE
# ==========================================

try:

    results, perf = simulate_cycle(
        T_hot=T_hot,
        T_cold=T_cold,
        mass_flow=mass_flow,
        eta_turbine=eta_turbine / 100,
        eta_pump=eta_pump / 100
    )

except Exception as error:

    st.error(f"Simulation error: {error}")

    st.stop()


# ==========================================
# PERFORMANCE INDICATORS
# ==========================================

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "NET POWER",
    f"{perf['Net power (kW)']:.3f} kW"
)

c2.metric(
    "THERMAL EFFICIENCY",
    f"{perf['Thermal efficiency (%)']:.3f} %"
)

c3.metric(
    "TURBINE POWER",
    f"{perf['Turbine power (kW)']:.3f} kW"
)

c4.metric(
    "NH3 MASS FLOW",
    f"{mass_flow:.2f} kg/s"
)


# ==========================================
# NAVIGATION
# ==========================================

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10 = st.tabs([

    "🌐 Digital Twin 3D",
    "🧪 Material Streams",
    "⚡ Energy Performance",
    "📊 Thermodynamic Analysis",
    "🎯 Model Validation",
    "⚙️ Equipment Explorer",
    "🌡️ Heat Transfer Analysis",
    "📈 Sensitivity Analysis",
    "🚀 Process Optimization",
    "📋 Engineering Report"

])


# ==========================================
# TAB 1 - DIGITAL TWIN
# ==========================================

with tab1:

    render_digital_twin(
        results,
        perf,
        eta_turbine=eta_turbine / 100,
        eta_pump=eta_pump / 100,
        height=760
    )


# ==========================================
# TAB 2 - MATERIAL STREAMS
# ==========================================

with tab2:

    st.subheader("Thermodynamic Properties")

    st.dataframe(
        results.round(6),
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# TAB 3 - ENERGY PERFORMANCE
# ==========================================

with tab3:

    st.subheader("Energy Performance")

    col1, col2 = st.columns([2, 1])

    with col1:

        st.plotly_chart(
            energy_chart(perf),
            use_container_width=True,
            key="main_energy_chart"
        )

    with col2:

        st.plotly_chart(
            efficiency_gauge(perf),
            use_container_width=True,
            key="main_efficiency_gauge"
        )

    st.subheader("Detailed Energy Balance")

    for parameter, value in perf.items():

        st.write(
            f"**{parameter}** : {value:.6f}"
        )

    if abs(perf["Energy balance error (kW)"]) < 0.001:

        st.success("Energy balance verified.")

    else:

        st.error("Energy balance inconsistency.")


# ==========================================
# TAB 4 - THERMODYNAMIC ANALYSIS
# ==========================================

with tab4:

    st.subheader("Thermodynamic Analysis")

    st.caption(
        "Ammonia | Peng-Robinson Equation of State"
    )

    st.plotly_chart(
        ts_diagram(results),
        use_container_width=True,
        key="main_ts_diagram"
    )

    st.plotly_chart(
        ph_diagram(results),
        use_container_width=True,
        key="main_ph_diagram"
    )

    st.info(
        "Saturation curves calculated using "
        "the Peng-Robinson equation of state."
    )


# ==========================================
# TAB 5 - MODEL VALIDATION
# ==========================================

with tab5:

    st.subheader("DWSIM vs Python Validation")

    st.caption(
        "Independent thermodynamic simulation "
        "using the Peng-Robinson equation of state"
    )

    st.info(
        "Validation conditions: "
        "Evaporation = 20 °C | "
        "Condensation = 10 °C | "
        "NH3 flow = 1 kg/s | "
        "Turbine efficiency = 75% | "
        "Pump efficiency = 75%"
    )

    # Independent reference simulation

    reference_results, reference_perf = simulate_cycle(
        **REFERENCE_CONDITIONS
    )

    comparison = compare_with_dwsim(
        reference_results,
        reference_perf
    )

    # Validation indicators

    mean_error = comparison[
        "Relative error (%)"
    ].mean()

    max_error = comparison[
        "Relative error (%)"
    ].max()

    validated = (
        comparison["Relative error (%)"] <= 5
    ).sum()

    total = len(comparison)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Mean relative error",
        f"{mean_error:.3f}%"
    )

    c2.metric(
        "Maximum error",
        f"{max_error:.3f}%"
    )

    c3.metric(
        "Within tolerance",
        f"{validated}/{total}"
    )

    st.divider()

    # Comparison table

    st.subheader("Numerical Comparison")

    def status_color(value):

        if value == "Excellent":
            return "color: #22C55E"

        if value == "Acceptable":
            return "color: #F59E0B"

        return "color: #EF4444"

    styled = comparison.style.format({

        "DWSIM": "{:.6f}",

        "Python": "{:.6f}",

        "Absolute error": "{:.6f}",

        "Relative error (%)": "{:.3f}"

    })

    if hasattr(styled, "map"):

        styled = styled.map(
            status_color,
            subset=["Status"]
        )

    else:

        styled = styled.applymap(
            status_color,
            subset=["Status"]
        )

    st.dataframe(
        styled,
        use_container_width=True,
        hide_index=True
    )

    # Graphical comparison

    st.plotly_chart(
        validation_chart(comparison),
        use_container_width=True,
        key="main_validation_chart"
    )

    st.plotly_chart(
        energy_comparison_chart(comparison),
        use_container_width=True,
        key="main_energy_comparison"
    )

    # Automatic diagnosis

    st.subheader("Validation Diagnostics")

    for _, row in comparison.iterrows():

        parameter = row["Parameter"]

        error = row["Relative error (%)"]

        if error > 5:

            st.warning(
                f"{parameter}: deviation of "
                f"{error:.3f}%. "
                "Further investigation required."
            )

    if max_error <= 5:

        st.success(
            "All parameters are within "
            "the selected tolerance."
        )

    st.caption(
        "Validation thresholds: "
        "Excellent <= 1%, "
        "Acceptable <= 5%, "
        "Investigate > 5%."
    )

    # Export comparison

    st.download_button(
        label="Download validation results",
        data=comparison.to_csv(index=False),
        file_name="THERMOCYCLE_validation.csv",
        mime="text/csv",
        use_container_width=True,
        key="main_validation_download"
    )


# ==========================================
# TAB 6 - EQUIPMENT EXPLORER
# ==========================================

with tab6:

    render_equipment_explorer(

        results,

        perf,

        eta_turbine=eta_turbine / 100,

        eta_pump=eta_pump / 100

    )


# ==========================================
# TAB 7 - HEAT TRANSFER ANALYSIS
# ==========================================

with tab7:

    render_heat_transfer(
        results,
        perf
    )


# ==========================================
# TAB 8 - SENSITIVITY ANALYSIS
# ==========================================

with tab8:

    render_sensitivity_dashboard(

        T_hot=T_hot,

        T_cold=T_cold,

        mass_flow=mass_flow,

        eta_turbine=eta_turbine / 100,

        eta_pump=eta_pump / 100

    )


# ==========================================
# TAB 9 - PROCESS OPTIMIZATION
# ==========================================

with tab9:

    try:

        from optimization_dashboard import (
            render_optimization_dashboard
        )

        render_optimization_dashboard(

            T_hot=T_hot,

            T_cold=T_cold,

            mass_flow=mass_flow,

            eta_turbine=eta_turbine / 100,

            eta_pump=eta_pump / 100

        )

    except Exception as error:

        st.error(
            f"Process Optimization error: {error}"
        )
# ==========================================
# TAB 10 - ENGINEERING REPORT
# ==========================================

with tab10:

    render_engineering_report(
        results,
        perf
    )

# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "THERMOCYCLE 3D | Process and Chemical Engineering"
)
