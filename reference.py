
import pandas as pd
import plotly.graph_objects as go


# ==========================================
# DWSIM REFERENCE OPERATING CONDITIONS
# ==========================================

REFERENCE_CONDITIONS = {
    "T_hot": 20.0,
    "T_cold": 10.0,
    "mass_flow": 1.0,
    "eta_turbine": 0.75,
    "eta_pump": 0.75
}


# ==========================================
# DWSIM REFERENCE VALUES
# ==========================================

DWSIM_REFERENCE = {
    "High pressure (atm)": 8.43441,
    "Low pressure (atm)": 6.05127,
    "Turbine power (kW)": 32.210,
    "Pump power (kW)": 0.517,
    "Condenser heat (kW)": 1243.833,
    "Evaporator heat (kW)": 1275.526,
    "Outlet vapor fraction": 0.9847,
    "Pump outlet temperature (C)": 10.077
}


# Derived DWSIM performance

DWSIM_REFERENCE["Net power (kW)"] = (
    DWSIM_REFERENCE["Turbine power (kW)"]
    - DWSIM_REFERENCE["Pump power (kW)"]
)

DWSIM_REFERENCE["Thermal efficiency (%)"] = (
    DWSIM_REFERENCE["Net power (kW)"]
    / DWSIM_REFERENCE["Evaporator heat (kW)"]
    * 100
)


# ==========================================
# AUTOMATIC COMPARISON
# ==========================================

def compare_with_dwsim(results, perf):

    streams = results.copy()

    streams["Stream"] = streams["Stream"].astype(str)

    streams = streams.set_index("Stream")

    python_values = {

        "High pressure (atm)":
            streams.loc["1", "Pressure (atm)"],

        "Low pressure (atm)":
            streams.loc["2", "Pressure (atm)"],

        "Turbine power (kW)":
            perf["Turbine power (kW)"],

        "Pump power (kW)":
            perf["Pump power (kW)"],

        "Condenser heat (kW)":
            perf["Condenser heat (kW)"],

        "Evaporator heat (kW)":
            perf["Evaporator heat (kW)"],

        "Outlet vapor fraction":
            streams.loc["2", "Vapor fraction"],

        "Pump outlet temperature (C)":
            streams.loc["4", "Temperature (C)"],

        "Net power (kW)":
            perf["Net power (kW)"],

        "Thermal efficiency (%)":
            perf["Thermal efficiency (%)"]
    }

    comparison = []

    for parameter, dwsim_value in DWSIM_REFERENCE.items():

        python_value = python_values[parameter]

        absolute_error = abs(
            python_value - dwsim_value
        )

        relative_error = (
            absolute_error / abs(dwsim_value) * 100
            if dwsim_value != 0
            else float("nan")
        )

        if relative_error <= 1:
            status = "Excellent"

        elif relative_error <= 5:
            status = "Acceptable"

        else:
            status = "Investigate"

        comparison.append({
            "Parameter": parameter,
            "DWSIM": dwsim_value,
            "Python": python_value,
            "Absolute error": absolute_error,
            "Relative error (%)": relative_error,
            "Status": status
        })

    return pd.DataFrame(comparison)


# ==========================================
# RELATIVE ERROR CHART
# ==========================================

def validation_chart(comparison):

    errors = comparison["Relative error (%)"]

    colors = [
        "#22C55E" if error <= 1
        else "#F59E0B" if error <= 5
        else "#EF4444"
        for error in errors
    ]

    fig = go.Figure(go.Bar(

        x=errors,

        y=comparison["Parameter"],

        orientation="h",

        marker_color=colors,

        text=[
            f"{error:.3f}%"
            for error in errors
        ],

        textposition="outside",

        cliponaxis=False
    ))

    fig.add_vline(
        x=1,
        line_dash="dash",
        line_color="#22C55E"
    )

    fig.add_vline(
        x=5,
        line_dash="dash",
        line_color="#F59E0B"
    )

    fig.update_layout(
        title="Relative Error Analysis",
        template="plotly_dark",
        paper_bgcolor="#080F1C",
        plot_bgcolor="#101B2C",
        font=dict(color="#E2E8F0"),
        xaxis_title="Relative error (%)",
        height=550,
        margin=dict(l=30, r=80, t=70, b=40)
    )

    fig.update_yaxes(autorange="reversed")

    return fig


# ==========================================
# ENERGY COMPARISON CHART
# ==========================================

def energy_comparison_chart(comparison):

    energy = comparison[
        comparison["Parameter"].str.contains(
            r"\(kW\)", regex=True
        )
    ]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        name="DWSIM",
        x=energy["Parameter"],
        y=energy["DWSIM"],
        marker_color="#64748B"
    ))

    fig.add_trace(go.Bar(
        name="Python",
        x=energy["Parameter"],
        y=energy["Python"],
        marker_color="#22D3EE"
    ))

    fig.update_layout(
        title="DWSIM vs Python - Energy Performance",
        barmode="group",
        template="plotly_dark",
        paper_bgcolor="#080F1C",
        plot_bgcolor="#101B2C",
        font=dict(color="#E2E8F0"),
        yaxis_title="Power (kW)",
        height=450,
        legend=dict(orientation="h")
    )

    return fig
