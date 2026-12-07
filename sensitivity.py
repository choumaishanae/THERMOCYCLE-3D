
import math
import numpy as np
import pandas as pd

from cycle import simulate_cycle

from water_circuit import (
    simulate_water_circuit,
    CORRECTED_MODE,
    ORIGINAL_MODE
)


# ==========================================
# REFERENCE OPERATING CONDITIONS
# ==========================================

DEFAULT_PARAMETERS = {
    "T_hot": 20.0,
    "T_cold": 10.0,
    "mass_flow": 1.0,
    "eta_turbine": 0.75,
    "eta_pump": 0.75,
    "T_surface": 25.0,
    "T_depth": 5.0,
    "flow_surface": 180.771459,
    "flow_depth": 80.0,
    "U_evaporator": 1500.0,
    "U_condenser": 1500.0
}


# ==========================================
# PARAMETER DEFINITIONS
# ==========================================

PARAMETERS = {
    "T_hot": {
        "label": "Evaporation temperature",
        "unit": "°C",
        "min": 15.0,
        "max": 24.0,
        "factor": 1.0
    },

    "T_cold": {
        "label": "Condensation temperature",
        "unit": "°C",
        "min": 6.0,
        "max": 15.0,
        "factor": 1.0
    },

    "mass_flow": {
        "label": "Ammonia mass flow",
        "unit": "kg/s",
        "min": 0.2,
        "max": 3.0,
        "factor": 1.0
    },

    "eta_turbine": {
        "label": "Turbine efficiency",
        "unit": "%",
        "min": 40.0,
        "max": 95.0,
        "factor": 100.0
    },

    "eta_pump": {
        "label": "Pump efficiency",
        "unit": "%",
        "min": 40.0,
        "max": 95.0,
        "factor": 100.0
    },

    "flow_surface": {
        "label": "Surface water flow",
        "unit": "kg/s",
        "min": 50.0,
        "max": 300.0,
        "factor": 1.0
    },

    "flow_depth": {
        "label": "Depth water flow",
        "unit": "kg/s",
        "min": 20.0,
        "max": 200.0,
        "factor": 1.0
    },

    "T_surface": {
        "label": "Surface water temperature",
        "unit": "°C",
        "min": 21.0,
        "max": 35.0,
        "factor": 1.0
    },

    "T_depth": {
        "label": "Depth water temperature",
        "unit": "°C",
        "min": 2.0,
        "max": 9.0,
        "factor": 1.0
    }
}


OUTPUTS = {
    "Net power (kW)": "Net mechanical power (kW)",
    "Thermal efficiency (%)": "Thermal efficiency (%)",
    "Turbine power (kW)": "Turbine power (kW)",
    "Pump power (kW)": "Pump consumption (kW)",
    "Evaporator heat (kW)": "Evaporator heat duty (kW)",
    "Condenser heat (kW)": "Condenser heat duty (kW)",
    "Evaporator area (m²)": "Evaporator area (m²)",
    "Condenser area (m²)": "Condenser area (m²)",
    "Minimum approach (°C)": "Minimum thermal approach (°C)",
    "Surface outlet (°C)": "Surface water outlet (°C)",
    "Depth outlet (°C)": "Depth water outlet (°C)"
}


# ==========================================
# DISPLAY UNIT CONVERSION
# ==========================================

def parameter_label(key):

    p = PARAMETERS[key]

    return f"{p['label']} ({p['unit']})"


def to_internal(key, value):

    return float(value) / PARAMETERS[key]["factor"]


def to_display(key, value):

    return float(value) * PARAMETERS[key]["factor"]


# ==========================================
# SINGLE SIMULATION
# ==========================================

def evaluate_case(parameters, mode=CORRECTED_MODE):

    p = DEFAULT_PARAMETERS.copy()

    p.update(parameters)

    output = {
        key: math.nan
        for key in OUTPUTS
    }

    output.update({
        "Feasible": False,
        "Status": "Failed",
        "Error": ""
    })

    try:

        if p["T_hot"] <= p["T_cold"]:

            raise ValueError(
                "Evaporation temperature must "
                "exceed condensation temperature."
            )

        if p["mass_flow"] <= 0:

            raise ValueError(
                "Ammonia mass flow must be positive."
            )

        if not 0 < p["eta_turbine"] <= 1:

            raise ValueError(
                "Invalid turbine efficiency."
            )

        if not 0 < p["eta_pump"] <= 1:

            raise ValueError(
                "Invalid pump efficiency."
            )

        results, perf = simulate_cycle(
            T_hot=p["T_hot"],
            T_cold=p["T_cold"],
            mass_flow=p["mass_flow"],
            eta_turbine=p["eta_turbine"],
            eta_pump=p["eta_pump"]
        )

        for key in OUTPUTS:

            if key in perf:

                output[key] = float(perf[key])

        water = simulate_water_circuit(
            results=results,
            perf=perf,
            mode=mode,
            T_surface=p["T_surface"],
            T_depth=p["T_depth"],
            flow_surface=p["flow_surface"],
            flow_depth=p["flow_depth"],
            U_evaporator=p["U_evaporator"],
            U_condenser=p["U_condenser"]
        )

        evap = water["evaporator"]

        cond = water["condenser"]

        output.update({
            "Evaporator area (m²)":
                evap["Required area"],

            "Condenser area (m²)":
                cond["Required area"],

            "Minimum approach (°C)":
                min(
                    evap["Minimum approach"],
                    cond["Minimum approach"]
                ),

            "Surface outlet (°C)":
                water["surface"]["T_out"],

            "Depth outlet (°C)":
                water["depth"]["T_out"],

            "Energy balance error (kW)":
                water["Energy balance error"]
        })

        feasible = (
            water["Feasible"]
            and output["Net power (kW)"] > 0
            and abs(
                water["Energy balance error"]
            ) < 0.01
        )

        output["Feasible"] = bool(feasible)

        output["Status"] = (
            "Feasible"
            if feasible
            else "Infeasible"
        )

    except Exception as error:

        output["Error"] = str(error)

    return output


# ==========================================
# ONE-FACTOR SENSITIVITY ANALYSIS
# ==========================================

def run_sensitivity(
    parameter,
    minimum,
    maximum,
    points=25,
    base_parameters=None,
    mode=CORRECTED_MODE,
    progress_callback=None
):

    if minimum >= maximum:

        raise ValueError(
            "Minimum must be lower than maximum."
        )

    if points < 2:

        raise ValueError(
            "At least two points are required."
        )

    base = DEFAULT_PARAMETERS.copy()

    if base_parameters:

        base.update(base_parameters)

    values = np.linspace(
        minimum,
        maximum,
        points
    )

    rows = []

    for i, value in enumerate(values):

        case = base.copy()

        case[parameter] = to_internal(
            parameter,
            value
        )

        result = evaluate_case(
            case,
            mode
        )

        row = {
            "Parameter value": float(value),
            "Parameter": parameter_label(parameter)
        }

        row.update(result)

        rows.append(row)

        if progress_callback:

            progress_callback(
                (i + 1) / len(values)
            )

    return pd.DataFrame(rows)


# ==========================================
# TWO-FACTOR SENSITIVITY ANALYSIS
# ==========================================

def run_two_factor(
    parameter_x,
    parameter_y,
    x_min,
    x_max,
    y_min,
    y_max,
    resolution=15,
    base_parameters=None,
    mode=CORRECTED_MODE,
    progress_callback=None
):

    if parameter_x == parameter_y:

        raise ValueError(
            "Select two different parameters."
        )

    if x_min >= x_max or y_min >= y_max:

        raise ValueError(
            "Invalid parameter ranges."
        )

    if resolution < 2:

        raise ValueError(
            "Resolution must be at least 2."
        )

    base = DEFAULT_PARAMETERS.copy()

    if base_parameters:

        base.update(base_parameters)

    x_values = np.linspace(
        x_min,
        x_max,
        resolution
    )

    y_values = np.linspace(
        y_min,
        y_max,
        resolution
    )

    rows = []

    total = len(x_values) * len(y_values)

    completed = 0

    for y in y_values:

        for x in x_values:

            case = base.copy()

            case[parameter_x] = to_internal(
                parameter_x,
                x
            )

            case[parameter_y] = to_internal(
                parameter_y,
                y
            )

            result = evaluate_case(
                case,
                mode
            )

            row = {
                "X": float(x),
                "Y": float(y)
            }

            row.update(result)

            rows.append(row)

            completed += 1

            if progress_callback:

                progress_callback(
                    completed / total
                )

    return pd.DataFrame(rows)


# ==========================================
# TORNADO SENSITIVITY ANALYSIS
# ==========================================

def run_tornado(
    output_key="Net power (kW)",
    variation=10.0,
    base_parameters=None,
    mode=CORRECTED_MODE,
    progress_callback=None
):

    base = DEFAULT_PARAMETERS.copy()

    if base_parameters:

        base.update(base_parameters)

    reference = evaluate_case(
        base,
        mode
    )

    reference_value = reference[output_key]

    if not math.isfinite(reference_value):

        raise ValueError(
            "Reference simulation failed."
        )

    rows = []

    for i, key in enumerate(PARAMETERS):

        current = base[key]

        factor = variation / 100.0

        # Temperature variations are applied
        # to the displayed Celsius value.
        # This is a scenario convention.

        low = current * (1 - factor)

        high = current * (1 + factor)

        if key in ["eta_turbine", "eta_pump"]:

            low = max(0.01, low)

            high = min(1.0, high)

        low_case = base.copy()

        high_case = base.copy()

        low_case[key] = low

        high_case[key] = high

        low_result = evaluate_case(
            low_case,
            mode
        )

        high_result = evaluate_case(
            high_case,
            mode
        )

        low_value = low_result[output_key]

        high_value = high_result[output_key]

        low_change = (
            low_value - reference_value
        )

        high_change = (
            high_value - reference_value
        )

        if (
            math.isfinite(low_change)
            and math.isfinite(high_change)
        ):

            influence = max(
                abs(low_change),
                abs(high_change)
            )

        else:

            influence = math.nan

        rows.append({
            "Parameter": parameter_label(key),

            "Reference input":
                to_display(key, current),

            "Low input":
                to_display(key, low),

            "High input":
                to_display(key, high),

            "Reference output":
                reference_value,

            "Low output":
                low_value,

            "High output":
                high_value,

            "Low change":
                low_change,

            "High change":
                high_change,

            "Influence":
                influence,

            "Low feasible":
                low_result["Feasible"],

            "High feasible":
                high_result["Feasible"],

            "Low status":
                low_result["Status"],

            "High status":
                high_result["Status"]
        })

        if progress_callback:

            progress_callback(
                (i + 1) / len(PARAMETERS)
            )

    df = pd.DataFrame(rows)

    return df.sort_values(
        "Influence",
        ascending=False,
        na_position="last"
    ).reset_index(drop=True)


# ==========================================
# BEST FEASIBLE OPERATING POINT
# ==========================================

def best_operating_point(
    df,
    output_key="Net power (kW)",
    maximize=True
):

    feasible = df[
        df["Feasible"] == True
    ].copy()

    feasible = feasible.replace(
        [np.inf, -np.inf],
        np.nan
    )

    feasible = feasible.dropna(
        subset=[output_key]
    )

    if feasible.empty:

        return None

    if maximize:

        index = feasible[output_key].idxmax()

    else:

        index = feasible[output_key].idxmin()

    return feasible.loc[index]
