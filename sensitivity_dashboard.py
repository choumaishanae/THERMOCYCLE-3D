
import numpy as np
import pandas as pd

import streamlit as st

import plotly.graph_objects as go

from plotly.subplots import make_subplots

from sensitivity import (
    DEFAULT_PARAMETERS,
    PARAMETERS,
    OUTPUTS,
    parameter_label,
    run_sensitivity,
    run_two_factor,
    run_tornado,
    best_operating_point
)

from water_circuit import (
    ORIGINAL_MODE,
    CORRECTED_MODE
)


# ==========================================
# PLOTLY THEME
# ==========================================

def theme(fig, title, height=480):

    fig.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        plot_bgcolor="#111827",

        font=dict(
            family="Arial",
            color="#e2e8f0",
            size=13
        ),

        margin=dict(
            l=45,
            r=30,
            t=65,
            b=60
        ),

        legend=dict(
            orientation="h",
            y=-0.20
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
# ONE-FACTOR RESPONSE CHART
# ==========================================

def sensitivity_chart(
    df,
    parameter,
    output_key
):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["Parameter value"],
            y=df[output_key],

            mode="lines",

            name="Theoretical response",

            line=dict(
                color="#94a3b8",
                width=2,
                dash="dash"
            )
        )
    )

    feasible = df[
        df["Feasible"] == True
    ]

    infeasible = df[
        df["Status"] == "Infeasible"
    ]

    fig.add_trace(
        go.Scatter(
            x=feasible["Parameter value"],
            y=feasible[output_key],

            mode="markers",

            name="Feasible conditions",

            marker=dict(
                color="#22d3ee",
                size=9
            )
        )
    )

    fig.add_trace(
        go.Scatter(
            x=infeasible["Parameter value"],
            y=infeasible[output_key],

            mode="markers",

            name="Infeasible conditions",

            marker=dict(
                color="#ef4444",
                size=10,
                symbol="x"
            )
        )
    )

    fig.update_xaxes(
        title=parameter_label(parameter)
    )

    fig.update_yaxes(
        title=OUTPUTS[output_key]
    )

    return theme(
        fig,
        "Parametric Response"
    )


# ==========================================
# POWER AND EFFICIENCY CHART
# ==========================================

def power_efficiency_chart(df, parameter):

    fig = make_subplots(
        specs=[[{"secondary_y": True}]]
    )

    fig.add_trace(
        go.Scatter(
            x=df["Parameter value"],
            y=df["Net power (kW)"],

            name="Net power",

            mode="lines+markers",

            line=dict(
                color="#22d3ee",
                width=3
            )
        ),

        secondary_y=False
    )

    fig.add_trace(
        go.Scatter(
            x=df["Parameter value"],
            y=df["Thermal efficiency (%)"],

            name="Thermal efficiency",

            mode="lines+markers",

            line=dict(
                color="#f59e0b",
                width=3
            )
        ),

        secondary_y=True
    )

    fig.update_xaxes(
        title=parameter_label(parameter)
    )

    fig.update_yaxes(
        title_text="Net power (kW)",
        secondary_y=False
    )

    fig.update_yaxes(
        title_text="Thermal efficiency (%)",
        secondary_y=True
    )

    return theme(
        fig,
        "Power and Efficiency Evolution"
    )


# ==========================================
# THERMAL APPROACH CHART
# ==========================================

def approach_chart(df, parameter):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["Parameter value"],
            y=df["Minimum approach (°C)"],

            mode="lines+markers",

            name="Minimum approach",

            line=dict(
                color="#22d3ee",
                width=3
            )
        )
    )

    fig.add_hline(
        y=0,
        line_color="#ef4444",
        line_dash="dash",
        annotation_text="Thermal feasibility limit"
    )

    fig.add_hline(
        y=1,
        line_color="#f59e0b",
        line_dash="dot",
        annotation_text="1°C design target"
    )

    fig.update_xaxes(
        title=parameter_label(parameter)
    )

    fig.update_yaxes(
        title="Temperature approach (°C)"
    )

    return theme(
        fig,
        "Thermal Feasibility Analysis"
    )


# ==========================================
# MATRIX GENERATION
# ==========================================

def create_matrix(
    df,
    output_key,
    feasible_only=False
):

    data = df.copy()

    if feasible_only:

        data.loc[
            data["Feasible"] == False,
            output_key
        ] = np.nan

    matrix = data.pivot(
        index="Y",
        columns="X",
        values=output_key
    )

    matrix = matrix.sort_index()

    matrix = matrix.sort_index(axis=1)

    return matrix


# ==========================================
# HEATMAP
# ==========================================

def response_heatmap(
    df,
    parameter_x,
    parameter_y,
    output_key,
    feasible_only=False
):

    matrix = create_matrix(
        df,
        output_key,
        feasible_only
    )

    fig = go.Figure(
        go.Heatmap(
            x=matrix.columns.to_numpy(),
            y=matrix.index.to_numpy(),
            z=matrix.to_numpy(),

            colorscale="Turbo",

            colorbar=dict(
                title=OUTPUTS[output_key]
            ),

            hoverongaps=False
        )
    )

    fig.update_xaxes(
        title=parameter_label(parameter_x)
    )

    fig.update_yaxes(
        title=parameter_label(parameter_y)
    )

    return theme(
        fig,
        "Combined Parameter Heatmap",
        height=550
    )


# ==========================================
# INTERACTIVE 3D RESPONSE SURFACE
# ==========================================

def response_surface(
    df,
    parameter_x,
    parameter_y,
    output_key,
    feasible_only=False
):

    matrix = create_matrix(
        df,
        output_key,
        feasible_only
    )

    fig = go.Figure(
        go.Surface(
            x=matrix.columns.to_numpy(),
            y=matrix.index.to_numpy(),
            z=matrix.to_numpy(),

            colorscale="Turbo",

            connectgaps=False,

            colorbar=dict(
                title=OUTPUTS[output_key]
            ),

            contours=dict(
                z=dict(
                    show=True,
                    usecolormap=True,
                    project_z=True
                )
            )
        )
    )

    fig.update_layout(
        scene=dict(
            xaxis=dict(
                title=parameter_label(parameter_x),
                backgroundcolor="#111827"
            ),

            yaxis=dict(
                title=parameter_label(parameter_y),
                backgroundcolor="#111827"
            ),

            zaxis=dict(
                title=OUTPUTS[output_key],
                backgroundcolor="#111827"
            ),

            camera=dict(
                eye=dict(
                    x=1.5,
                    y=1.5,
                    z=1.2
                )
            ),

            aspectmode="auto"
        )
    )

    return theme(
        fig,
        "Interactive 3D Response Surface",
        height=650
    )


# ==========================================
# FEASIBILITY MAP
# ==========================================

def feasibility_map(
    df,
    parameter_x,
    parameter_y
):

    data = df.copy()

    status_codes = {
        "Failed": 0,
        "Infeasible": 1,
        "Feasible": 2
    }

    data["Feasibility code"] = (
        data["Status"].map(status_codes)
    )

    matrix = create_matrix(
        data,
        "Feasibility code"
    )

    fig = go.Figure(
        go.Heatmap(
            x=matrix.columns.to_numpy(),
            y=matrix.index.to_numpy(),
            z=matrix.to_numpy(),

            zmin=0,
            zmax=2,

            colorscale=[
                [0.0, "#64748b"],
                [0.2499, "#64748b"],
                [0.25, "#dc2626"],
                [0.7499, "#dc2626"],
                [0.75, "#16a34a"],
                [1.0, "#16a34a"]
            ],

            colorbar=dict(
                tickvals=[0, 1, 2],

                ticktext=[
                    "Failed",
                    "Infeasible",
                    "Feasible"
                ]
            )
        )
    )

    fig.update_xaxes(
        title=parameter_label(parameter_x)
    )

    fig.update_yaxes(
        title=parameter_label(parameter_y)
    )

    return theme(
        fig,
        "Operating Feasibility Map",
        height=520
    )


# ==========================================
# TORNADO CHART
# ==========================================

def tornado_chart(df, output_key):

    data = df.sort_values(
        "Influence",
        ascending=True
    )

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            y=data["Parameter"],
            x=data["Low change"],

            orientation="h",

            name="Lower parameter value",

            marker_color="#38bdf8"
        )
    )

    fig.add_trace(
        go.Bar(
            y=data["Parameter"],
            x=data["High change"],

            orientation="h",

            name="Higher parameter value",

            marker_color="#f59e0b"
        )
    )

    fig.add_vline(
        x=0,
        line_color="#e2e8f0",
        line_width=1
    )

    fig.update_layout(
        barmode="group"
    )

    fig.update_xaxes(
        title=f"Change in {OUTPUTS[output_key]}"
    )

    return theme(
        fig,
        "Tornado Sensitivity Analysis",
        height=580
    )


# ==========================================
# SIMULATION SUMMARY
# ==========================================

def render_summary(df, output_key):

    total = len(df)

    feasible = int(
        df["Feasible"].sum()
    )

    failed = int(
        (df["Status"] == "Failed").sum()
    )

    infeasible = total - feasible - failed

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Simulations",
        total
    )

    c2.metric(
        "Feasible cases",
        feasible
    )

    c3.metric(
        "Infeasible cases",
        infeasible
    )

    c4.metric(
        "Feasibility rate",
        f"{100 * feasible / max(total, 1):.1f}%"
    )

    if failed:

        st.warning(
            f"{failed} simulations failed. "
            "See the Error column in the results."
        )

    valid = df[output_key].replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    if not valid.empty:

        a, b, c = st.columns(3)

        a.metric(
            "Minimum theoretical response",
            f"{valid.min():.4f}"
        )

        b.metric(
            "Maximum theoretical response",
            f"{valid.max():.4f}"
        )

        c.metric(
            "Average theoretical response",
            f"{valid.mean():.4f}"
        )


# ==========================================
# BASE OPERATING CONDITIONS
# ==========================================

def base_conditions(
    T_hot,
    T_cold,
    mass_flow,
    eta_turbine,
    eta_pump
):

    base = DEFAULT_PARAMETERS.copy()

    base.update({
        "T_hot": T_hot,
        "T_cold": T_cold,
        "mass_flow": mass_flow,
        "eta_turbine": eta_turbine,
        "eta_pump": eta_pump
    })

    with st.expander(
        "Sensitivity Base Operating Conditions"
    ):

        st.caption(
            "Cycle conditions are inherited from "
            "the main control room. Water conditions "
            "are defined separately for this study."
        )

        st.dataframe(
            pd.DataFrame({
                "Parameter": [
                    "Evaporation temperature (°C)",
                    "Condensation temperature (°C)",
                    "Ammonia mass flow (kg/s)",
                    "Turbine efficiency (%)",
                    "Pump efficiency (%)"
                ],

                "Value": [
                    T_hot,
                    T_cold,
                    mass_flow,
                    eta_turbine * 100,
                    eta_pump * 100
                ]
            }),

            hide_index=True,

            use_container_width=True
        )

        a, b = st.columns(2)

        with a:

            base["T_surface"] = st.number_input(
                "Study surface temperature (°C)",
                value=25.0,
                min_value=1.0,
                max_value=50.0,
                key="sens_T_surface"
            )

            base["flow_surface"] = st.number_input(
                "Study surface flow (kg/s)",
                value=180.771459,
                min_value=0.1,
                format="%.6f",
                key="sens_flow_surface"
            )

            base["U_evaporator"] = st.number_input(
                "Study evaporator U (W/m².K)",
                value=1500.0,
                min_value=100.0,
                key="sens_U_evap"
            )

        with b:

            base["T_depth"] = st.number_input(
                "Study depth temperature (°C)",
                value=5.0,
                min_value=0.0,
                max_value=40.0,
                key="sens_T_depth"
            )

            base["flow_depth"] = st.number_input(
                "Study depth flow (kg/s)",
                value=80.0,
                min_value=0.1,
                key="sens_flow_depth"
            )

            base["U_condenser"] = st.number_input(
                "Study condenser U (W/m².K)",
                value=1500.0,
                min_value=100.0,
                key="sens_U_cond"
            )

    return base


# ==========================================
# ONE-FACTOR DASHBOARD
# ==========================================

def render_one_factor(base, mode):

    st.markdown(
        "### Individual Parameter Analysis"
    )

    parameter = st.selectbox(
        "Variable parameter",

        options=list(PARAMETERS),

        format_func=parameter_label,

        key="sens_single_parameter"
    )

    p = PARAMETERS[parameter]

    with st.form("single_sensitivity_form"):

        c1, c2, c3 = st.columns(3)

        with c1:

            minimum = st.number_input(
                "Minimum value",

                value=float(p["min"]),

                key=f"single_min_{parameter}"
            )

        with c2:

            maximum = st.number_input(
                "Maximum value",

                value=float(p["max"]),

                key=f"single_max_{parameter}"
            )

        with c3:

            points = st.number_input(
                "Number of simulations",

                min_value=5,

                max_value=100,

                value=25,

                step=5
            )

        run = st.form_submit_button(
            "RUN SENSITIVITY ANALYSIS",
            use_container_width=True
        )

    signature = (
        parameter,
        minimum,
        maximum,
        points,
        mode,
        tuple(base.items())
    )

    if run:

        progress = st.progress(0.0)

        try:

            df = run_sensitivity(
                parameter=parameter,
                minimum=minimum,
                maximum=maximum,
                points=int(points),
                base_parameters=base,
                mode=mode,
                progress_callback=progress.progress
            )

            st.session_state["single_study"] = {
                "signature": signature,
                "data": df
            }

        except Exception as error:

            st.error(str(error))

        finally:

            progress.empty()

    saved = st.session_state.get("single_study")

    if not saved:

        st.info(
            "Configure the parameter range "
            "and run the analysis."
        )

        return

    if saved["signature"] != signature:

        st.info(
            "Operating conditions changed. "
            "Run the analysis again."
        )

        return

    df = saved["data"]

    output_key = st.selectbox(
        "Response variable",

        options=list(OUTPUTS),

        format_func=lambda key: OUTPUTS[key],

        key="single_output"
    )

    render_summary(
        df,
        output_key
    )

    st.plotly_chart(
        sensitivity_chart(
            df,
            parameter,
            output_key
        ),

        use_container_width=True,

        key="single_response_chart"
    )

    a, b = st.columns(2)

    with a:

        st.plotly_chart(
            power_efficiency_chart(
                df,
                parameter
            ),

            use_container_width=True,

            key="single_power_efficiency"
        )

    with b:

        st.plotly_chart(
            approach_chart(
                df,
                parameter
            ),

            use_container_width=True,

            key="single_approach"
        )

    best = best_operating_point(
        df,
        "Net power (kW)"
    )

    if best is not None:

        st.success(
            "Best feasible sampled point: "
            f"{parameter_label(parameter)} = "
            f"{best['Parameter value']:.4f} | "
            f"Net power = "
            f"{best['Net power (kW)']:.4f} kW"
        )

    else:

        st.warning(
            "No feasible operating point was "
            "identified in the selected range."
        )

    with st.expander(
        "Detailed Simulation Results"
    ):

        st.dataframe(
            df.round(6),

            use_container_width=True,

            hide_index=True
        )

    st.download_button(
        "Download Individual Analysis CSV",

        data=df.to_csv(index=False),

        file_name="sensitivity_individual.csv",

        mime="text/csv",

        key="download_single_sensitivity"
    )


# ==========================================
# TWO-FACTOR DASHBOARD
# ==========================================

def render_two_factor(base, mode):

    st.markdown(
        "### Combined Parameter Analysis"
    )

    a, b = st.columns(2)

    with a:

        parameter_x = st.selectbox(
            "X-axis parameter",

            options=list(PARAMETERS),

            format_func=parameter_label,

            index=0,

            key="sens_x_parameter"
        )

    with b:

        parameter_y = st.selectbox(
            "Y-axis parameter",

            options=list(PARAMETERS),

            format_func=parameter_label,

            index=1,

            key="sens_y_parameter"
        )

    px = PARAMETERS[parameter_x]

    py = PARAMETERS[parameter_y]

    with st.form("two_factor_form"):

        a, b = st.columns(2)

        with a:

            x_min = st.number_input(
                "X minimum",

                value=float(px["min"]),

                key=f"x_min_{parameter_x}"
            )

            x_max = st.number_input(
                "X maximum",

                value=float(px["max"]),

                key=f"x_max_{parameter_x}"
            )

        with b:

            y_min = st.number_input(
                "Y minimum",

                value=float(py["min"]),

                key=f"y_min_{parameter_y}"
            )

            y_max = st.number_input(
                "Y maximum",

                value=float(py["max"]),

                key=f"y_max_{parameter_y}"
            )

        resolution = st.slider(
            "Grid resolution",

            min_value=5,

            max_value=25,

            value=10
        )

        st.caption(
            f"{resolution ** 2} simulations "
            "will be performed."
        )

        run = st.form_submit_button(
            "GENERATE RESPONSE SURFACE",

            use_container_width=True
        )

    signature = (
        parameter_x,
        parameter_y,
        x_min,
        x_max,
        y_min,
        y_max,
        resolution,
        mode,
        tuple(base.items())
    )

    if run:

        progress = st.progress(0.0)

        try:

            df = run_two_factor(
                parameter_x=parameter_x,
                parameter_y=parameter_y,
                x_min=x_min,
                x_max=x_max,
                y_min=y_min,
                y_max=y_max,
                resolution=resolution,
                base_parameters=base,
                mode=mode,
                progress_callback=progress.progress
            )

            st.session_state["combined_study"] = {
                "signature": signature,
                "data": df
            }

        except Exception as error:

            st.error(str(error))

        finally:

            progress.empty()

    saved = st.session_state.get(
        "combined_study"
    )

    if not saved:

        st.info(
            "Select two parameters and generate "
            "the response surface."
        )

        return

    if saved["signature"] != signature:

        st.info(
            "Study conditions changed. "
            "Generate a new response surface."
        )

        return

    df = saved["data"]

    a, b = st.columns(2)

    with a:

        output_key = st.selectbox(
            "Response variable",

            options=list(OUTPUTS),

            format_func=lambda key: OUTPUTS[key],

            key="combined_output"
        )

    with b:

        feasible_only = st.checkbox(
            "Show feasible conditions only",

            value=True,

            key="combined_feasible_only"
        )

    render_summary(
        df,
        output_key
    )

    st.plotly_chart(
        response_surface(
            df,
            parameter_x,
            parameter_y,
            output_key,
            feasible_only
        ),

        use_container_width=True,

        key="combined_3d_surface"
    )

    a, b = st.columns(2)

    with a:

        st.plotly_chart(
            response_heatmap(
                df,
                parameter_x,
                parameter_y,
                output_key,
                feasible_only
            ),

            use_container_width=True,

            key="combined_heatmap"
        )

    with b:

        st.plotly_chart(
            feasibility_map(
                df,
                parameter_x,
                parameter_y
            ),

            use_container_width=True,

            key="combined_feasibility"
        )

    best = best_operating_point(
        df,
        "Net power (kW)"
    )

    if best is not None:

        st.markdown(
            "### Best Feasible Sampled Point"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            parameter_label(parameter_x),
            f"{best['X']:.3f}"
        )

        c2.metric(
            parameter_label(parameter_y),
            f"{best['Y']:.3f}"
        )

        c3.metric(
            "Net power",
            f"{best['Net power (kW)']:.3f} kW"
        )

        c4.metric(
            "Efficiency",
            f"{best['Thermal efficiency (%)']:.3f}%"
        )

        st.caption(
            "This is the best point sampled "
            "on the selected grid, not a proven "
            "global optimum."
        )

    else:

        st.warning(
            "No feasible point was found "
            "in this parameter grid."
        )

    with st.expander(
        "Combined Simulation Results"
    ):

        st.dataframe(
            df.round(6),

            hide_index=True,

            use_container_width=True
        )

    st.download_button(
        "Download Combined Analysis CSV",

        data=df.to_csv(index=False),

        file_name="sensitivity_combined.csv",

        mime="text/csv",

        key="download_combined_sensitivity"
    )


# ==========================================
# TORNADO DASHBOARD
# ==========================================

def render_tornado(base, mode):

    st.markdown(
        "### Parameter Influence Ranking"
    )

    st.caption(
        "Each parameter is varied individually "
        "around the base operating conditions."
    )

    with st.form("tornado_form"):

        output_key = st.selectbox(
            "Performance indicator",

            options=list(OUTPUTS),

            format_func=lambda key: OUTPUTS[key],

            key="tornado_output"
        )

        variation = st.slider(
            "Relative parameter variation (%)",

            min_value=1,

            max_value=30,

            value=10
        )

        run = st.form_submit_button(
            "RUN TORNADO ANALYSIS",

            use_container_width=True
        )

    signature = (
        output_key,
        variation,
        mode,
        tuple(base.items())
    )

    if run:

        progress = st.progress(0.0)

        try:

            df = run_tornado(
                output_key=output_key,
                variation=variation,
                base_parameters=base,
                mode=mode,
                progress_callback=progress.progress
            )

            st.session_state["tornado_study"] = {
                "signature": signature,
                "data": df
            }

        except Exception as error:

            st.error(str(error))

        finally:

            progress.empty()

    saved = st.session_state.get(
        "tornado_study"
    )

    if not saved:

        st.info(
            "Run the analysis to rank "
            "the operating parameters."
        )

        return

    if saved["signature"] != signature:

        st.info(
            "Study settings changed. "
            "Run the tornado analysis again."
        )

        return

    df = saved["data"]

    st.plotly_chart(
        tornado_chart(
            df,
            output_key
        ),

        use_container_width=True,

        key="tornado_main_chart"
    )

    valid = df.dropna(
        subset=["Influence"]
    )

    if not valid.empty:

        first = valid.iloc[0]

        st.metric(
            "Most influential parameter",

            first["Parameter"]
        )

        st.caption(
            "Maximum absolute response variation: "
            f"{first['Influence']:.5f}"
        )

    st.dataframe(
        df.round(6),

        hide_index=True,

        use_container_width=True
    )

    invalid = df[
        (~df["Low feasible"])
        | (~df["High feasible"])
    ]

    if not invalid.empty:

        st.warning(
            "Some perturbations are infeasible "
            "or failed. The tornado chart "
            "describes theoretical sensitivity "
            "and must be interpreted together "
            "with the feasibility columns."
        )

    st.caption(
        "This ranking is local and depends on "
        "the selected variation range. "
        "Percentage variations of Celsius "
        "temperatures are a study convention."
    )

    st.download_button(
        "Download Tornado Analysis CSV",

        data=df.to_csv(index=False),

        file_name="sensitivity_tornado.csv",

        mime="text/csv",

        key="download_tornado_sensitivity"
    )


# ==========================================
# MAIN SENSITIVITY DASHBOARD
# ==========================================

def render_sensitivity_dashboard(
    T_hot=20.0,
    T_cold=10.0,
    mass_flow=1.0,
    eta_turbine=0.75,
    eta_pump=0.75
):

    st.subheader(
        "Advanced Sensitivity Analysis"
    )

    st.caption(
        "Parametric simulation | "
        "Response surfaces | "
        "Feasibility mapping | "
        "Process influence ranking"
    )

    mode = st.radio(
        "Water circuit model",

        options=[
            CORRECTED_MODE,
            ORIGINAL_MODE
        ],

        horizontal=True,

        key="sensitivity_water_mode"
    )

    base = base_conditions(
        T_hot,
        T_cold,
        mass_flow,
        eta_turbine,
        eta_pump
    )

    st.info(
        "The corrected water model uses "
        "80 kg/s of cooling water by default "
        "to provide a feasible starting scenario "
        "at the initial cycle conditions."
    )

    if mode == ORIGINAL_MODE:

        st.warning(
            "The ammonia-water mixture requires "
            "additional flash calculations. "
            "Large simulation grids may take longer."
        )

    st.divider()

    analysis = st.radio(
        "Analysis method",

        options=[
            "Individual Analysis",
            "Combined 3D Analysis",
            "Tornado Analysis"
        ],

        horizontal=True,

        key="sensitivity_method"
    )

    if analysis == "Individual Analysis":

        render_one_factor(
            base,
            mode
        )

    elif analysis == "Combined 3D Analysis":

        render_two_factor(
            base,
            mode
        )

    else:

        render_tornado(
            base,
            mode
        )

    st.divider()

    st.caption(
        "THERMOCYCLE 3D | "
        "Engineering Sensitivity Module"
    )
