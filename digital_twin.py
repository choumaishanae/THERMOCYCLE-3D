
import json
from pathlib import Path
import streamlit.components.v1 as components


def render_digital_twin(
    results,
    perf,
    eta_turbine=0.75,
    eta_pump=0.75,
    height=760
):

    streams = results.copy()

    streams["Stream"] = streams["Stream"].astype(str)

    payload = {
        "streams": json.loads(
            streams.set_index("Stream").to_json(
                orient="index"
            )
        ),

        "performance": {
            key: float(value)
            for key, value in perf.items()
        },

        "eta_turbine": float(eta_turbine) * 100,

        "eta_pump": float(eta_pump) * 100
    }

    path = Path(__file__).with_name("scene.html")

    html = path.read_text(encoding="utf-8")

    marker = "/*PYTHON_DATA_START*/null/*PYTHON_DATA_END*/"

    if marker not in html:
        raise ValueError(
            "Python data marker missing in scene.html"
        )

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
        height=height,
        scrolling=False
    )
