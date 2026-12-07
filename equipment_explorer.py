
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


def render_equipment_explorer(
    results,
    perf,
    eta_turbine=0.75,
    eta_pump=0.75
):

    st.subheader("Equipment Explorer 3D")

    st.caption(
        "Interactive internal equipment visualization"
    )

    equipment = st.selectbox(
        "Select industrial equipment",
        [
            "X-1 TURBINE",
            "PUMP-1",
            "HX-2 EVAPORATOR",
            "HX-3 CONDENSER"
        ]
    )

    streams = results.copy()

    streams["Stream"] = streams["Stream"].astype(str)

    streams = streams.set_index("Stream")

    s1 = streams.loc["1"]
    s2 = streams.loc["2"]
    s3 = streams.loc["3"]
    s4 = streams.loc["4"]

    equipment_data = {

        "X-1 TURBINE": {

            "type": "turbine",

            "description":
                "Expansion of ammonia vapor and "
                "conversion of thermal energy into "
                "mechanical power.",

            "metrics": {

                "Generated power":
                    f"{perf['Turbine power (kW)']:.3f} kW",

                "Efficiency":
                    f"{eta_turbine * 100:.1f} %",

                "Inlet pressure":
                    f"{s1['Pressure (atm)']:.3f} atm",

                "Outlet pressure":
                    f"{s2['Pressure (atm)']:.3f} atm",

                "Inlet temperature":
                    f"{s1['Temperature (C)']:.2f} °C",

                "Outlet temperature":
                    f"{s2['Temperature (C)']:.2f} °C"
            }
        },

        "PUMP-1": {

            "type": "pump",

            "description":
                "Pressurization of liquid ammonia "
                "before entering the evaporator.",

            "metrics": {

                "Consumed power":
                    f"{perf['Pump power (kW)']:.3f} kW",

                "Efficiency":
                    f"{eta_pump * 100:.1f} %",

                "Inlet pressure":
                    f"{s3['Pressure (atm)']:.3f} atm",

                "Outlet pressure":
                    f"{s4['Pressure (atm)']:.3f} atm",

                "Inlet temperature":
                    f"{s3['Temperature (C)']:.2f} °C",

                "Outlet temperature":
                    f"{s4['Temperature (C)']:.2f} °C"
            }
        },

        "HX-2 EVAPORATOR": {

            "type": "evaporator",

            "description":
                "Heat transfer from warm surface water "
                "to ammonia, causing vaporization.",

            "metrics": {

                "Heat duty":
                    f"{perf['Evaporator heat (kW)']:.3f} kW",

                "Inlet temperature":
                    f"{s4['Temperature (C)']:.2f} °C",

                "Outlet temperature":
                    f"{s1['Temperature (C)']:.2f} °C",

                "Pressure":
                    f"{s1['Pressure (atm)']:.3f} atm",

                "Outlet vapor fraction":
                    f"{s1['Vapor fraction']:.4f}",

                "NH3 mass flow":
                    f"{s1['Mass flow (kg/s)']:.2f} kg/s"
            }
        },

        "HX-3 CONDENSER": {

            "type": "condenser",

            "description":
                "Heat rejection from ammonia to "
                "cold deep water, causing condensation.",

            "metrics": {

                "Heat duty":
                    f"{perf['Condenser heat (kW)']:.3f} kW",

                "Inlet temperature":
                    f"{s2['Temperature (C)']:.2f} °C",

                "Outlet temperature":
                    f"{s3['Temperature (C)']:.2f} °C",

                "Pressure":
                    f"{s3['Pressure (atm)']:.3f} atm",

                "Outlet vapor fraction":
                    f"{s3['Vapor fraction']:.4f}",

                "NH3 mass flow":
                    f"{s3['Mass flow (kg/s)']:.2f} kg/s"
            }
        }
    }

    selected = equipment_data[equipment]

    st.info(selected["description"])

    metrics = list(selected["metrics"].items())

    cols = st.columns(3)

    for i, (name, value) in enumerate(metrics):

        with cols[i % 3]:

            st.metric(name, value)

    payload = {

        "name": equipment,

        "type": selected["type"],

        "description": selected["description"],

        "metrics": selected["metrics"]
    }

    path = Path(__file__).with_name(
        "equipment_scene.html"
    )

    html = path.read_text(encoding="utf-8")

    marker = "/*EQUIPMENT_DATA*/null"

    if marker not in html:

        st.error(
            "Equipment data marker not found."
        )

        return

    html = html.replace(
        marker,
        json.dumps(
            payload,
            allow_nan=False
        ).replace("<", "\\u003c"),
        1
    )

    components.html(
        html,
        height=700,
        scrolling=False
    )

    st.caption(
        "Interactive educational 3D model | "
        "Geometry and animation are illustrative."
    )
