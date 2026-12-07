
import math
import numpy as np
import pandas as pd

import streamlit as st

import plotly.graph_objects as go

from optimization import (
    VARIABLES,
    VARIABLE_LABELS,
    DEFAULT_BOUNDS,
    OBJECTIVES,
    optimize_process,
    comparison_table,
    operating_conditions_table
)

from sensitivity import DEFAULT_PARAMETERS

from water_circuit import (
    CORRECTED_MODE,
    ORIGINAL_MODE
)


# ==========================================
# CHART THEME
# ==========================================

def apply_theme(fig, title, height=480):

    fig.update_layout(

        title=title,

        template="plotly_dark",

        paper_bgcolor="#0e1117",

        plot_bgcolor="#111827",

        font=dict(
            color="#e2e8f0",
            family="Arial",
            size=13
        ),

        margin=dict(
            l=50,
            r=30,
            t=65,
            b=60
        ),

        legend=dict(
            orientation="h",
            y=-0.18
        ),

        height=height
    )

    fig.update_xaxes(
        gridcolor="#263449"
    )

    fig.update_yaxes(
        gridcolor="#263449"
    )

    return fig


# ==========================================
# CONVERGENCE CHART
# ==========================================

def convergence_chart(history):

    fig = go.Figure()

    fig.add_trace(

        go.Scatter(

            x=history["Iteration"],

            y=history["Objective score"],

            mode="lines+markers",

            name="Population best score",

            line=dict(
                color="#22d3ee",
                width=3
            )
        )
    )

    fig.add_trace(

        go.Scatter(

            x=history["Iteration"],

            y=history["Best feasible score"],

            mode="lines",

            name="Best feasible score",

            line=dict(
                color="#22c55e",
                width=3,
                dash="dash"
            )
        )
    )

    fig.update_xaxes(
        title="Iteration"
    )

    fig.update_yaxes(
        title="Objective score (minimized)"
    )

    return apply_theme(
        fig,
        "Differential Evolution Convergence"
    )


# ==========================================
# POWER COMPARISON
# ==========================================

def power_comparison_chart(output):

    before = output["before"]

    after = output["solution"]["result"]

    keys = [

        "Turbine power (kW)",

        "Pump power (kW)",

        "Net power (kW)",

        "Total water pumping (kW)",

        "Plant net power (kW)"
    ]

    labels = [

        "Turbine",

        "NH3 pump",

        "Cycle net",

        "Water pumps",

        "Plant net"
    ]

    fig = go.Figure()

    fig.add_trace(

        go.Bar(

            x=labels,

            y=[before[key] for key in keys],

            name="Before optimization",

            marker_color="#64748b"
        )
    )

    fig.add_trace(

        go.Bar(

            x=labels,

            y=[after[key] for key in keys],

            name="After optimization",

            marker_color="#22d3ee"
        )
    )

    fig.update_layout(
        barmode="group"
    )

    fig.update_yaxes(
        title="Power (kW)"
    )

    return apply_theme(
        fig,
        "Power Performance Comparison"
    )


# ==========================================
# AREA COMPARISON
# ==========================================

def area_comparison_chart(output):

    before = output["before"]

    after = output["solution"]["result"]

    keys = [

        "Evaporator area (m²)",

        "Condenser area (m²)",

        "Total heat transfer area (m²)"
    ]

    labels = [

        "Evaporator",

        "Condenser",

        "Total"
    ]

    fig = go.Figure()

    fig.add_trace(

        go.Bar(

            x=labels,

            y=[before[key] for key in keys],

            name="Before",

            marker_color="#64748b"
        )
    )

    fig.add_trace(

        go.Bar(

            x=labels,

            y=[after[key] for key in keys],

            name="Optimized",

            marker_color="#22c55e"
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
        "Heat Exchanger Area Comparison"
    )


# ==========================================
# EXPLORED SOLUTIONS
# ==========================================

def solution_space_chart(output):

    data = output["explored"].copy()

    data = data.replace(
        [np.inf, -np.inf],
        np.nan
    )

    data = data.dropna(
        subset=[
            "Plant net power (kW)",
            "Plant efficiency (%)"
        ]
    )

    feasible = data[
        data["Optimization feasible"] == True
    ]

    infeasible = data[
        data["Optimization feasible"] == False
    ]

    fig = go.Figure()

    fig.add_trace(

        go.Scatter(

            x=infeasible["Plant net power (kW)"],

            y=infeasible["Plant efficiency (%)"],

            mode="markers",

            name="Infeasible solutions",

            marker=dict(
                color="#ef4444",
                opacity=0.35,
                size=5
            )
        )
    )

    fig.add_trace(

        go.Scatter(

            x=feasible["Plant net power (kW)"],

            y=feasible["Plant efficiency (%)"],

            mode="markers",

            name="Feasible solutions",

            marker=dict(
                color="#22d3ee",
                opacity=0.7,
                size=7
            ),

            customdata=feasible[[
                "T_hot",
                "T_cold",
                "mass_flow"
            ]].to_numpy(),

            hovertemplate=(

                "Power: %{x:.3f} kW<br>"

                "Efficiency: %{y:.3f}%<br>"

                "Evaporation: %{customdata[0]:.2f} °C<br>"

                "Condensation: %{customdata[1]:.2f} °C<br>"

                "NH3 flow: %{customdata[2]:.3f} kg/s"

                "<extra></extra>"
            )
        )
    )

    if output["solution"] is not None:

        result = output["solution"]["result"]

        fig.add_trace(

            go.Scatter(

                x=[result["Plant net power (kW)"]],

                y=[result["Plant efficiency (%)"]],

                mode="markers",

                name="Recommended solution",

                marker=dict(
                    color="#fbbf24",
                    size=18,
                    symbol="star",
                    line=dict(
                        color="white",
                        width=1
                    )
                )
            )
        )

    fig.update_xaxes(
        title="Plant net power (kW)"
    )

    fig.update_yaxes(
        title="Plant efficiency (%)"
    )

    return apply_theme(
        fig,
        "Explored Operating Solutions",
        height=550
    )


# ==========================================
# 3D OPTIMIZATION SPACE
# ==========================================

def optimization_3d_chart(output):

    data = output["explored"].copy()

    data = data[
        data["Optimization feasible"] == True
    ]

    data = data.replace(
        [np.inf, -np.inf],
        np.nan
    )

    data = data.dropna(
        subset=[
            "Plant net power (kW)",
            "Plant efficiency (%)",
            "Total heat transfer area (m²)"
        ]
    )

    fig = go.Figure()

    fig.add_trace(

        go.Scatter3d(

            x=data["Plant net power (kW)"],

            y=data["Plant efficiency (%)"],

            z=data["Total heat transfer area (m²)"],

            mode="markers",

            name="Feasible designs",

            marker=dict(

                size=4,

                color=data["Plant net power (kW)"],

                colorscale="Turbo",

                opacity=0.75,

                colorbar=dict(
                    title="Power (kW)"
                )
            )
        )
    )

    if output["solution"] is not None:

        result = output["solution"]["result"]

        fig.add_trace(

            go.Scatter3d(

                x=[result["Plant net power (kW)"]],

                y=[result["Plant efficiency (%)"]],

                z=[result["Total heat transfer area (m²)"]],

                mode="markers",

                name="Recommended design",

                marker=dict(
                    size=10,
                    color="#fbbf24",
                    symbol="diamond"
                )
            )
        )

    fig.update_layout(

        scene=dict(

            xaxis_title="Plant net power (kW)",

            yaxis_title="Plant efficiency (%)",

            zaxis_title="Total area (m²)",

            camera=dict(

                eye=dict(
                    x=1.5,
                    y=1.5,
                    z=1.2
                )
            )
        )
    )

    return apply_theme(
        fig,
        "Three-Dimensional Design Space",
        height=650
    )


# ==========================================
# CONSTRAINT VERIFICATION TABLE
# ==========================================

def constraint_table(output):

    solution = output["solution"]

    result = solution["result"]

    parameters = solution["parameters"]

    values = {

        "Cycle temperature difference":
            parameters["T_hot"] - parameters["T_cold"],

        "Thermal feasibility":
            result["Feasible"],

        "Minimum thermal approach":
            result["Minimum approach (°C)"],

        "Minimum plant power":
            result["Plant net power (kW)"],

        "Maximum exchanger area":
            result["Total heat transfer area (m²)"],

        "Energy balance":
            abs(result["Energy balance error (kW)"])
    }

    limits = {

        "Cycle temperature difference":
            "≥ 1 °C",

        "Thermal feasibility":
            "True",

        "Minimum thermal approach":
            f"≥ {output['minimum_approach']} °C",

        "Minimum plant power":
            f"≥ {output['minimum_power']} kW",

        "Maximum exchanger area":
            f"≤ {output['maximum_area']} m²",

        "Energy balance":
            "≤ 0.01 kW"
    }

    rows = []

    for name, passed in solution["constraints"].items():

        value = values[name]

        if isinstance(value, (bool, np.bool_)):

            display_value = str(value)

        else:

            display_value = f"{value:.6f}"

        rows.append({

            "Constraint": name,

            "Calculated value": display_value,

            "Required limit": limits[name],

            "Status": "PASS" if passed else "FAIL"
        })

    return pd.DataFrame(rows)


# ==========================================
# RESULTS DASHBOARD
# ==========================================

def render_results(output):

    explored = output["explored"]

    feasible_count = int(
        explored["Optimization feasible"].sum()
    )

    st.markdown("### Optimization Summary")

    a, b, c, d = st.columns(4)

    a.metric(
        "Iterations",
        output["iterations"]
    )

    b.metric(
        "Evaluated designs",
        output["evaluations"]
    )

    c.metric(
        "Feasible designs",
        feasible_count
    )

    d.metric(

        "Feasibility rate",

        f"{100 * feasible_count / max(len(explored), 1):.1f}%"
    )

    if output["converged"]:

        st.success(
            "The optimizer reached its convergence criterion."
        )

    else:

        st.info(
            "Optimizer termination: "
            + output["message"]
        )

    if output["solution"] is None:

        st.error(

            "No solution satisfying all engineering "
            "constraints was found. Review the bounds, "
            "minimum power and thermal approach."
        )

        st.plotly_chart(

            solution_space_chart(output),

            use_container_width=True,

            key="opt_failed_space"
        )

        st.dataframe(
            explored,
            use_container_width=True
        )

        return

    solution = output["solution"]

    before = output["before"]

    after = solution["result"]

    st.success(

        "A feasible operating point was found "
        "and all configured constraints are satisfied."
    )

    st.caption(

        "Best feasible solution found during the search. "
        "A global optimum is not mathematically guaranteed."
    )

    st.markdown("### Optimized Performance")

    a, b, c, d = st.columns(4)

    a.metric(

        "Plant net power",

        f"{after['Plant net power (kW)']:.3f} kW",

        delta=(

            f"{after['Plant net power (kW)'] - before['Plant net power (kW)']:+.3f} kW"
        )
    )

    b.metric(

        "Plant efficiency",

        f"{after['Plant efficiency (%)']:.3f}%",

        delta=(

            f"{after['Plant efficiency (%)'] - before['Plant efficiency (%)']:+.3f} pp"
        )
    )

    c.metric(

        "Total exchanger area",

        f"{after['Total heat transfer area (m²)']:.2f} m²"
    )

    d.metric(

        "Minimum approach",

        f"{after['Minimum approach (°C)']:.3f} °C"
    )

    if not all(
        output["before_constraints"].values()
    ):

        st.warning(

            "The initial operating point does not satisfy "
            "all optimization constraints. Before/after "
            "changes should be interpreted accordingly."
        )

    tabs = st.tabs([

        "Recommended Conditions",

        "Performance Comparison",

        "Convergence",

        "3D Design Space",

        "Constraint Verification"
    ])

    # --------------------------------------
    # RECOMMENDED CONDITIONS
    # --------------------------------------

    with tabs[0]:

        st.subheader(
            "Recommended Operating Conditions"
        )

        conditions = operating_conditions_table(
            output
        )

        st.dataframe(

            conditions.round(5),

            hide_index=True,

            use_container_width=True
        )

        parameters = solution["parameters"]

        a, b = st.columns(2)

        with a:

            st.metric(

                "Evaporation temperature",

                f"{parameters['T_hot']:.3f} °C"
            )

            st.metric(

                "Condensation temperature",

                f"{parameters['T_cold']:.3f} °C"
            )

            st.metric(

                "Ammonia mass flow",

                f"{parameters['mass_flow']:.3f} kg/s"
            )

        with b:

            st.metric(

                "Surface water flow",

                f"{parameters['flow_surface']:.3f} kg/s"
            )

            st.metric(

                "Depth water flow",

                f"{parameters['flow_depth']:.3f} kg/s"
            )

        st.download_button(

            "Download Optimized Conditions",

            data=conditions.to_csv(index=False),

            file_name="optimized_conditions.csv",

            mime="text/csv",

            key="opt_download_conditions"
        )

    # --------------------------------------
    # PERFORMANCE COMPARISON
    # --------------------------------------

    with tabs[1]:

        comparison = comparison_table(output)

        st.dataframe(

            comparison.round(5),

            hide_index=True,

            use_container_width=True
        )

        st.plotly_chart(

            power_comparison_chart(output),

            use_container_width=True,

            key="opt_power_comparison"
        )

        st.plotly_chart(

            area_comparison_chart(output),

            use_container_width=True,

            key="opt_area_comparison"
        )

        st.caption(

            "A positive percentage change does not "
            "necessarily represent an improvement. "
            "For pump consumption and area, lower "
            "values may be preferable."
        )

        st.download_button(

            "Download Performance Comparison",

            data=comparison.to_csv(index=False),

            file_name="optimization_comparison.csv",

            mime="text/csv",

            key="opt_download_comparison"
        )

    # --------------------------------------
    # CONVERGENCE
    # --------------------------------------

    with tabs[2]:

        if not output["history"].empty:

            st.plotly_chart(

                convergence_chart(
                    output["history"]
                ),

                use_container_width=True,

                key="opt_convergence"
            )

            st.dataframe(

                output["history"].round(6),

                hide_index=True,

                use_container_width=True
            )

        st.plotly_chart(

            solution_space_chart(output),

            use_container_width=True,

            key="opt_solution_space"
        )

    # --------------------------------------
    # DESIGN SPACE
    # --------------------------------------

    with tabs[3]:

        st.plotly_chart(

            optimization_3d_chart(output),

            use_container_width=True,

            key="opt_3d_design"
        )

        st.caption(

            "Each point represents an evaluated feasible "
            "design. This is a sampled design space, "
            "not a calculated Pareto frontier."
        )

    # --------------------------------------
    # CONSTRAINTS
    # --------------------------------------

    with tabs[4]:

        table = constraint_table(output)

        st.dataframe(

            table,

            hide_index=True,

            use_container_width=True
        )

        st.success(
            "All configured constraints passed."
        )

        st.markdown("### Hydraulic Assumptions")

        st.write(

            f"Surface water pump head: "
            f"{output['surface_head']:.2f} m"
        )

        st.write(

            f"Depth water pump head: "
            f"{output['depth_head']:.2f} m"
        )

        st.write(

            f"Water pump efficiency: "
            f"{output['water_pump_efficiency'] * 100:.1f}%"
        )

    with st.expander(
        "All Evaluated Operating Points"
    ):

        st.dataframe(

            explored.round(6),

            hide_index=True,

            use_container_width=True
        )

    st.download_button(

        "Download Complete Optimization Dataset",

        data=explored.to_csv(index=False),

        file_name="optimization_dataset.csv",

        mime="text/csv",

        key="opt_download_dataset"
    )


# ==========================================
# MAIN OPTIMIZATION DASHBOARD
# ==========================================

def render_optimization_dashboard(

    T_hot=20.0,

    T_cold=10.0,

    mass_flow=1.0,

    eta_turbine=0.75,

    eta_pump=0.75

):

    st.subheader(
        "Intelligent Process Optimization"
    )

    st.caption(

        "Differential Evolution | "
        "Constrained Engineering Optimization | "
        "Energy and Heat Transfer Analysis"
    )

    base = DEFAULT_PARAMETERS.copy()

    base.update({

        "T_hot": T_hot,

        "T_cold": T_cold,

        "mass_flow": mass_flow,

        "eta_turbine": eta_turbine,

        "eta_pump": eta_pump
    })

    mode = st.radio(

        "Optimization water model",

        options=[
            CORRECTED_MODE,
            ORIGINAL_MODE
        ],

        horizontal=True,

        key="opt_water_model"
    )

    objective = st.selectbox(

        "Optimization objective",

        OBJECTIVES,

        key="opt_objective"
    )

    st.info(

        "Power objectives use estimated plant net "
        "mechanical power after subtracting water "
        "circulation pump consumption."
    )

    if mode == ORIGINAL_MODE:

        st.warning(

            "The original DWSIM depth stream contains "
            "an ammonia-water mixture. This mode is "
            "for model reproduction, not a realistic "
            "ocean water circuit."
        )

    # --------------------------------------
    # OPTIMIZATION SETTINGS
    # --------------------------------------

    with st.form("process_optimization_form"):

        st.markdown(
            "### Engineering Constraints"
        )

        a, b, c = st.columns(3)

        with a:

            minimum_approach = st.number_input(

                "Minimum approach (°C)",

                min_value=0.1,

                max_value=10.0,

                value=1.0,

                step=0.1
            )

        with b:

            minimum_power = st.number_input(

                "Minimum plant power (kW)",

                min_value=0.1,

                value=5.0,

                step=1.0
            )

        with c:

            maximum_area = st.number_input(

                "Maximum total area (m²)",

                min_value=1.0,

                value=1000.0,

                step=50.0
            )

        # ----------------------------------
        # WATER PARAMETERS
        # ----------------------------------

        with st.expander(
            "Water Circuit and Hydraulic Parameters"
        ):

            a, b = st.columns(2)

            with a:

                base["T_surface"] = st.number_input(

                    "Surface water temperature (°C)",

                    value=25.0,

                    min_value=1.0,

                    max_value=50.0,

                    key="opt_surface_temp"
                )

                base["flow_surface"] = st.number_input(

                    "Initial surface water flow (kg/s)",

                    value=180.771459,

                    min_value=0.1,

                    key="opt_surface_flow"
                )

                base["U_evaporator"] = st.number_input(

                    "Evaporator U (W/m².K)",

                    value=1500.0,

                    min_value=100.0,

                    key="opt_U_evap"
                )

                surface_head = st.number_input(

                    "Surface circuit head (m)",

                    value=2.0,

                    min_value=0.0,

                    key="opt_surface_head"
                )

            with b:

                base["T_depth"] = st.number_input(

                    "Depth water temperature (°C)",

                    value=5.0,

                    min_value=0.0,

                    max_value=40.0,

                    key="opt_depth_temp"
                )

                base["flow_depth"] = st.number_input(

                    "Initial depth water flow (kg/s)",

                    value=80.0,

                    min_value=0.1,

                    key="opt_depth_flow"
                )

                base["U_condenser"] = st.number_input(

                    "Condenser U (W/m².K)",

                    value=1500.0,

                    min_value=100.0,

                    key="opt_U_cond"
                )

                depth_head = st.number_input(

                    "Depth circuit head (m)",

                    value=2.0,

                    min_value=0.0,

                    key="opt_depth_head"
                )

            water_pump_efficiency = st.slider(

                "Water pump efficiency (%)",

                min_value=30,

                max_value=100,

                value=80,

                key="opt_water_pump_eta"
            ) / 100

            st.caption(

                "Pump heads and heat transfer coefficients "
                "are assumed design parameters, not "
                "validated DWSIM hydraulic data."
            )

        # ----------------------------------
        # SEARCH BOUNDS
        # ----------------------------------

        with st.expander(
            "Decision Variable Bounds",
            expanded=True
        ):

            bounds = {}

            for variable in VARIABLES:

                st.write(
                    VARIABLE_LABELS[variable]
                )

                lower, upper = DEFAULT_BOUNDS[
                    variable
                ]

                a, b = st.columns(2)

                with a:

                    minimum = st.number_input(

                        "Lower bound",

                        value=float(lower),

                        key=f"opt_lower_{variable}"
                    )

                with b:

                    maximum = st.number_input(

                        "Upper bound",

                        value=float(upper),

                        key=f"opt_upper_{variable}"
                    )

                bounds[variable] = (
                    minimum,
                    maximum
                )

        # ----------------------------------
        # ALGORITHM SETTINGS
        # ----------------------------------

        with st.expander(
            "Optimization Algorithm Settings"
        ):

            max_iterations = st.slider(

                "Maximum iterations",

                min_value=5,

                max_value=100,

                value=20,

                step=5
            )

            population_size = st.slider(

                "Population multiplier",

                min_value=5,

                max_value=15,

                value=6
            )

            st.caption(

                f"Approximate maximum population evaluations: "

                f"{(max_iterations + 1) * population_size * len(VARIABLES)}"
            )

        weights = (
            0.50,
            0.30,
            0.20
        )

        if objective == "Balanced Optimization":

            st.markdown(
                "### Objective Weights"
            )

            a, b, c = st.columns(3)

            with a:

                w_power = st.number_input(

                    "Power weight",

                    min_value=0.0,

                    max_value=1.0,

                    value=0.50
                )

            with b:

                w_eff = st.number_input(

                    "Efficiency weight",

                    min_value=0.0,

                    max_value=1.0,

                    value=0.30
                )

            with c:

                w_area = st.number_input(

                    "Area weight",

                    min_value=0.0,

                    max_value=1.0,

                    value=0.20
                )

            weights = (
                w_power,
                w_eff,
                w_area
            )

        run = st.form_submit_button(

            "🚀 RUN PROCESS OPTIMIZATION",

            use_container_width=True
        )

    # --------------------------------------
    # RUN AND SAVE RESULTS
    # --------------------------------------

    signature = (

        tuple(base.items()),

        tuple(bounds.items()),

        objective,

        mode,

        minimum_approach,

        minimum_power,

        maximum_area,

        surface_head,

        depth_head,

        water_pump_efficiency,

        max_iterations,

        population_size,

        weights
    )

    if run:

        st.session_state.pop(
            "optimization_output",
            None
        )

        progress = st.progress(0.0)

        try:

            with st.spinner(

                "Searching for feasible "
                "operating conditions..."
            ):

                output = optimize_process(

                    base_parameters=base,

                    bounds=bounds,

                    objective=objective,

                    mode=mode,

                    minimum_approach=minimum_approach,

                    minimum_power=minimum_power,

                    maximum_area=maximum_area,

                    surface_head=surface_head,

                    depth_head=depth_head,

                    water_pump_efficiency=water_pump_efficiency,

                    max_iterations=max_iterations,

                    population_size=population_size,

                    weights=weights,

                    progress_callback=progress.progress
                )

            st.session_state[
                "optimization_output"
            ] = {

                "signature": signature,

                "output": output
            }

        except Exception as error:

            st.error(
                f"Optimization error: {error}"
            )

        finally:

            progress.empty()

    saved = st.session_state.get(
        "optimization_output"
    )

    if saved is None:

        st.info(

            "Configure the optimization settings "
            "and launch the search."
        )

        return

    if saved["signature"] != signature:

        st.info(

            "Optimization settings changed. "
            "Run a new optimization."
        )

        return

    render_results(
        saved["output"]
    )

    st.divider()

    st.caption(

        "THERMOCYCLE 3D | "
        "Intelligent Process Optimization Engine"
    )
