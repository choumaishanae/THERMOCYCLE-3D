
import numpy as np
import plotly.graph_objects as go

from thermodynamics import ammonia_properties


# ==========================================
# GRAPHICAL THEME
# ==========================================

def apply_theme(fig, title, x_title, y_title):

    fig.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor="#080F1C",
        plot_bgcolor="#101B2C",
        font=dict(
            color="#E2E8F0",
            family="Arial"
        ),
        xaxis_title=x_title,
        yaxis_title=y_title,
        height=500,
        hovermode="closest",
        margin=dict(l=60, r=30, t=70, b=60),
        legend=dict(
            orientation="h",
            y=-0.2
        )
    )

    fig.update_xaxes(
        gridcolor="#263448",
        zeroline=False
    )

    fig.update_yaxes(
        gridcolor="#263448",
        zeroline=False
    )

    return fig


# ==========================================
# SATURATION CURVE - PENG ROBINSON
# ==========================================

def saturation_curve():

    temperatures = np.linspace(-30, 125, 100)

    liquid = []
    vapor = []

    for T in temperatures:

        try:

            L = ammonia_properties(float(T), 0)
            V = ammonia_properties(float(T), 1)

            liquid.append(L)
            vapor.append(V)

        except Exception:
            continue

    if len(liquid) < 2:
        raise RuntimeError(
            "Unable to calculate saturation curve."
        )

    return liquid, vapor


# ==========================================
# CYCLE POINTS
# ==========================================

def cycle_points(results):

    table = results.copy()

    table["Stream"] = table["Stream"].astype(str)

    table = table.set_index("Stream")

    return table.loc[
        ["1", "2", "3", "4", "1"]
    ]


# ==========================================
# TEMPERATURE - ENTROPY DIAGRAM
# ==========================================

def ts_diagram(results):

    liquid, vapor = saturation_curve()

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=[
            p["Entropy_kJ_kg_K"]
            for p in liquid
        ],
        y=[
            p["Temperature_C"]
            for p in liquid
        ],
        mode="lines",
        name="Saturated liquid",
        line=dict(color="#38BDF8", width=2)
    ))

    fig.add_trace(go.Scatter(
        x=[
            p["Entropy_kJ_kg_K"]
            for p in vapor
        ],
        y=[
            p["Temperature_C"]
            for p in vapor
        ],
        mode="lines",
        name="Saturated vapor",
        line=dict(color="#F59E0B", width=2)
    ))

    cycle = cycle_points(results)

    fig.add_trace(go.Scatter(
        x=cycle["Entropy (kJ/kg/K)"],
        y=cycle["Temperature (C)"],
        mode="lines+markers+text",
        text=["1", "2", "3", "4", ""],
        textposition="top right",
        name="Rankine cycle",
        line=dict(color="#22D3EE", width=3),
        marker=dict(size=10)
    ))

    return apply_theme(
        fig,
        "Temperature - Entropy Diagram",
        "Entropy (kJ/kg.K)",
        "Temperature (°C)"
    )


# ==========================================
# PRESSURE - ENTHALPY DIAGRAM
# ==========================================

def ph_diagram(results):

    liquid, vapor = saturation_curve()

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=[
            p["Enthalpy_kJ_kg"]
            for p in liquid
        ],
        y=[
            p["Pressure_atm"]
            for p in liquid
        ],
        mode="lines",
        name="Saturated liquid",
        line=dict(color="#38BDF8", width=2)
    ))

    fig.add_trace(go.Scatter(
        x=[
            p["Enthalpy_kJ_kg"]
            for p in vapor
        ],
        y=[
            p["Pressure_atm"]
            for p in vapor
        ],
        mode="lines",
        name="Saturated vapor",
        line=dict(color="#F59E0B", width=2)
    ))

    cycle = cycle_points(results)

    fig.add_trace(go.Scatter(
        x=cycle["Enthalpy (kJ/kg)"],
        y=cycle["Pressure (atm)"],
        mode="lines+markers+text",
        text=["1", "2", "3", "4", ""],
        textposition="top right",
        name="Rankine cycle",
        line=dict(color="#22D3EE", width=3),
        marker=dict(size=10)
    ))

    fig.update_yaxes(type="log")

    return apply_theme(
        fig,
        "Pressure - Enthalpy Diagram",
        "Enthalpy (kJ/kg)",
        "Pressure (atm)"
    )


# ==========================================
# ENERGY BALANCE CHART
# ==========================================

def energy_chart(perf):

    labels = [
        "Evaporator",
        "Condenser",
        "Turbine",
        "Pump",
        "Net power"
    ]

    values = [
        perf["Evaporator heat (kW)"],
        perf["Condenser heat (kW)"],
        perf["Turbine power (kW)"],
        perf["Pump power (kW)"],
        perf["Net power (kW)"]
    ]

    fig = go.Figure(go.Bar(
        x=labels,
        y=values,
        marker_color=[
            "#F59E0B",
            "#38BDF8",
            "#22C55E",
            "#A78BFA",
            "#22D3EE"
        ],
        text=[
            f"{v:.3f} kW"
            for v in values
        ],
        textposition="outside",
        cliponaxis=False
    ))

    return apply_theme(
        fig,
        "Energy Distribution",
        "Equipment",
        "Energy rate (kW)"
    )


# ==========================================
# EFFICIENCY GAUGE
# ==========================================

def efficiency_gauge(perf):

    efficiency = perf["Thermal efficiency (%)"]
    carnot = perf["Carnot efficiency (%)"]

    fig = go.Figure(go.Indicator(

        mode="gauge+number",

        value=efficiency,

        number=dict(
            suffix=" %",
            valueformat=".3f"
        ),

        title=dict(
            text="Thermal Efficiency"
        ),

        gauge=dict(

            axis=dict(
                range=[
                    0,
                    max(carnot * 1.25, 1)
                ]
            ),

            bar=dict(
                color="#22D3EE"
            ),

            bgcolor="#101B2C",

            threshold=dict(
                line=dict(
                    color="#F59E0B",
                    width=4
                ),
                thickness=0.8,
                value=carnot
            )
        )
    ))

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#080F1C",
        font=dict(color="#E2E8F0"),
        height=350,
        margin=dict(l=30, r=30, t=70, b=30)
    )

    return fig
