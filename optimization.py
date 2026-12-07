
import math
import numpy as np
import pandas as pd

from scipy.optimize import differential_evolution

from sensitivity import (
    DEFAULT_PARAMETERS,
    evaluate_case
)

from water_circuit import CORRECTED_MODE


# ==========================================
# OPTIMIZATION VARIABLES
# ==========================================

VARIABLES = [
    "T_hot",
    "T_cold",
    "mass_flow",
    "flow_surface",
    "flow_depth"
]


VARIABLE_LABELS = {
    "T_hot": "Evaporation temperature (°C)",
    "T_cold": "Condensation temperature (°C)",
    "mass_flow": "Ammonia mass flow (kg/s)",
    "flow_surface": "Surface water flow (kg/s)",
    "flow_depth": "Depth water flow (kg/s)"
}


DEFAULT_BOUNDS = {
    "T_hot": (15.0, 24.0),
    "T_cold": (6.0, 15.0),
    "mass_flow": (0.5, 3.0),
    "flow_surface": (50.0, 300.0),
    "flow_depth": (30.0, 250.0)
}


OBJECTIVES = [
    "Maximum Power",
    "Maximum Efficiency",
    "Minimum Heat Transfer Area",
    "Balanced Optimization"
]


# ==========================================
# WATER PUMP POWER
# ==========================================

def water_pump_power(
    mass_flow,
    head,
    efficiency
):

    gravity = 9.81

    return (
        mass_flow
        * gravity
        * head
        / efficiency
        / 1000
    )


# ==========================================
# COMPLETE OPERATING POINT EVALUATION
# ==========================================

def evaluate_design(
    parameters,
    mode=CORRECTED_MODE,
    surface_head=2.0,
    depth_head=2.0,
    water_pump_efficiency=0.80
):

    result = evaluate_case(
        parameters,
        mode
    )

    surface_power = water_pump_power(
        parameters["flow_surface"],
        surface_head,
        water_pump_efficiency
    )

    depth_power = water_pump_power(
        parameters["flow_depth"],
        depth_head,
        water_pump_efficiency
    )

    total_water_power = (
        surface_power + depth_power
    )

    cycle_power = result.get(
        "Net power (kW)",
        math.nan
    )

    plant_power = (
        cycle_power - total_water_power
    )

    evaporator_heat = result.get(
        "Evaporator heat (kW)",
        math.nan
    )

    evaporator_area = result.get(
        "Evaporator area (m²)",
        math.nan
    )

    condenser_area = result.get(
        "Condenser area (m²)",
        math.nan
    )

    total_area = (
        evaporator_area + condenser_area
    )

    if evaporator_heat > 0:

        plant_efficiency = (
            plant_power
            / evaporator_heat
            * 100
        )

    else:

        plant_efficiency = math.nan

    result.update({

        "Surface water pump (kW)":
            surface_power,

        "Depth water pump (kW)":
            depth_power,

        "Total water pumping (kW)":
            total_water_power,

        "Plant net power (kW)":
            plant_power,

        "Plant efficiency (%)":
            plant_efficiency,

        "Total heat transfer area (m²)":
            total_area
    })

    return result


# ==========================================
# ENGINEERING CONSTRAINTS
# ==========================================

def check_constraints(
    parameters,
    result,
    minimum_approach=1.0,
    minimum_power=5.0,
    maximum_area=1000.0
):

    temperature_difference = (
        parameters["T_hot"]
        - parameters["T_cold"]
    )

    approach = result.get(
        "Minimum approach (°C)",
        math.nan
    )

    plant_power = result.get(
        "Plant net power (kW)",
        math.nan
    )

    area = result.get(
        "Total heat transfer area (m²)",
        math.nan
    )

    balance = abs(
        result.get(
            "Energy balance error (kW)",
            math.nan
        )
    )

    constraints = {

        "Cycle temperature difference":
            temperature_difference >= 1.0,

        "Thermal feasibility":
            bool(result.get("Feasible", False)),

        "Minimum thermal approach":
            math.isfinite(approach)
            and approach >= minimum_approach,

        "Minimum plant power":
            math.isfinite(plant_power)
            and plant_power >= minimum_power,

        "Maximum exchanger area":
            math.isfinite(area)
            and area <= maximum_area,

        "Energy balance":
            math.isfinite(balance)
            and balance <= 0.01
    }

    return constraints


# ==========================================
# CONSTRAINT PENALTY
# ==========================================

def constraint_penalty(
    parameters,
    result,
    minimum_approach,
    minimum_power,
    maximum_area
):

    if result.get("Status") == "Failed":

        return 1000000.0

    approach = result.get(
        "Minimum approach (°C)",
        math.nan
    )

    power = result.get(
        "Plant net power (kW)",
        math.nan
    )

    area = result.get(
        "Total heat transfer area (m²)",
        math.nan
    )

    balance = result.get(
        "Energy balance error (kW)",
        math.nan
    )

    penalty = 0.0

    temperature_gap = (
        parameters["T_hot"]
        - parameters["T_cold"]
    )

    penalty += max(
        0.0,
        1.0 - temperature_gap
    ) ** 2

    if math.isfinite(approach):

        penalty += max(
            0.0,
            minimum_approach - approach
        ) ** 2

    else:

        penalty += 100.0

    if math.isfinite(power):

        penalty += (
            max(
                0.0,
                minimum_power - power
            )
            / max(minimum_power, 1.0)
        ) ** 2

    else:

        penalty += 100.0

    if math.isfinite(area):

        penalty += (
            max(
                0.0,
                area - maximum_area
            )
            / maximum_area
        ) ** 2

    else:

        penalty += 100.0

    if math.isfinite(balance):

        penalty += max(
            0.0,
            abs(balance) - 0.01
        ) ** 2

    else:

        penalty += 100.0

    if not result.get("Feasible", False):

        penalty += 1.0

    return 10000.0 * penalty


# ==========================================
# OPTIMIZATION ENGINE
# ==========================================

def optimize_process(

    base_parameters=None,

    bounds=None,

    objective="Maximum Power",

    mode=CORRECTED_MODE,

    minimum_approach=1.0,

    minimum_power=5.0,

    maximum_area=1000.0,

    surface_head=2.0,

    depth_head=2.0,

    water_pump_efficiency=0.80,

    max_iterations=30,

    population_size=8,

    weights=(0.50, 0.30, 0.20),

    progress_callback=None

):

    base = DEFAULT_PARAMETERS.copy()

    if base_parameters:

        base.update(base_parameters)

    selected_bounds = DEFAULT_BOUNDS.copy()

    if bounds:

        selected_bounds.update(bounds)

    if objective not in OBJECTIVES:

        raise ValueError("Unknown objective.")

    if not 0 < water_pump_efficiency <= 1:

        raise ValueError(
            "Invalid water pump efficiency."
        )

    if maximum_area <= 0:

        raise ValueError(
            "Maximum area must be positive."
        )

    if surface_head < 0 or depth_head < 0:

        raise ValueError(
            "Pump heads cannot be negative."
        )

    for variable in VARIABLES:

        lower, upper = selected_bounds[variable]

        if lower >= upper:

            raise ValueError(
                f"Invalid bounds for {variable}"
            )

        if variable in [
            "mass_flow",
            "flow_surface",
            "flow_depth"
        ] and lower <= 0:

            raise ValueError(
                f"{variable} must be positive."
            )

    scipy_bounds = [
        selected_bounds[key]
        for key in VARIABLES
    ]

    history = []

    explored = []

    cache = {}

    best_feasible = None

    best_feasible_score = math.inf

    iteration = 0

    # Reference evaluation

    before = evaluate_design(
        base,
        mode,
        surface_head,
        depth_head,
        water_pump_efficiency
    )

    # Normalization scales

    def safe_scale(value, fallback):

        if math.isfinite(value):

            return max(abs(value), 0.01)

        return fallback

    power_scale = safe_scale(
        before["Plant net power (kW)"],
        30.0
    )

    efficiency_scale = safe_scale(
        before["Plant efficiency (%)"],
        2.0
    )

    area_scale = safe_scale(
        before["Total heat transfer area (m²)"],
        300.0
    )

    w_power, w_eff, w_area = weights

    if min(weights) < 0 or sum(weights) <= 0:

        raise ValueError("Invalid objective weights.")

    total_weight = sum(weights)

    w_power /= total_weight
    w_eff /= total_weight
    w_area /= total_weight

    # --------------------------------------
    # OBJECTIVE FUNCTION
    # --------------------------------------

    def objective_value(result):

        power = result.get(
            "Plant net power (kW)",
            math.nan
        )

        efficiency = result.get(
            "Plant efficiency (%)",
            math.nan
        )

        area = result.get(
            "Total heat transfer area (m²)",
            math.nan
        )

        if not all(
            math.isfinite(v)
            for v in [power, efficiency, area]
        ):

            return 1000000.0

        if objective == "Maximum Power":

            return -power / power_scale

        if objective == "Maximum Efficiency":

            return -efficiency / efficiency_scale

        if objective == "Minimum Heat Transfer Area":

            return area / area_scale

        return (

            -w_power * power / power_scale

            -w_eff * efficiency / efficiency_scale

            +w_area * area / area_scale

        )

    # --------------------------------------
    # EVALUATE CANDIDATE
    # --------------------------------------

    def evaluate_vector(x):

        nonlocal best_feasible
        nonlocal best_feasible_score

        key = tuple(
            float(value)
            for value in x
        )

        if key in cache:

            return cache[key]

        parameters = base.copy()

        parameters.update(
            dict(zip(VARIABLES, key))
        )

        result = evaluate_design(
            parameters,
            mode,
            surface_head,
            depth_head,
            water_pump_efficiency
        )

        constraints = check_constraints(
            parameters,
            result,
            minimum_approach,
            minimum_power,
            maximum_area
        )

        feasible = all(
            constraints.values()
        )

        raw_score = objective_value(result)

        penalty = constraint_penalty(
            parameters,
            result,
            minimum_approach,
            minimum_power,
            maximum_area
        )

        score = raw_score + penalty

        row = {

            **parameters,

            **result,

            "Optimization feasible": feasible,

            "Objective score": raw_score,

            "Penalized score": score,

            "Penalty": penalty
        }

        explored.append(row)

        candidate = {

            "parameters": parameters,

            "result": result,

            "constraints": constraints,

            "feasible": feasible,

            "score": score,

            "raw_score": raw_score
        }

        cache[key] = candidate

        if feasible and raw_score < best_feasible_score:

            best_feasible_score = raw_score

            best_feasible = candidate

        return candidate

    def loss(x):

        return evaluate_vector(x)["score"]

    # --------------------------------------
    # CONVERGENCE CALLBACK
    # --------------------------------------

    def callback(xk, convergence):

        nonlocal iteration

        iteration += 1

        candidate = evaluate_vector(xk)

        history.append({

            "Iteration": iteration,

            "Objective score":
                candidate["score"],

            "Plant net power (kW)":
                candidate["result"][
                    "Plant net power (kW)"
                ],

            "Plant efficiency (%)":
                candidate["result"][
                    "Plant efficiency (%)"
                ],

            "Best feasible score":
                best_feasible_score
                if best_feasible is not None
                else math.nan,

            "Feasible solution found":
                best_feasible is not None,

            "Evaluations": len(explored)
        })

        if progress_callback:

            progress_callback(
                min(
                    iteration / max_iterations,
                    1.0
                )
            )

        return False

    # --------------------------------------
    # INITIAL POINT
    # --------------------------------------

    x0 = np.array([

        np.clip(
            base[key],
            selected_bounds[key][0],
            selected_bounds[key][1]
        )

        for key in VARIABLES

    ])

    evaluate_vector(x0)

    # --------------------------------------
    # DIFFERENTIAL EVOLUTION
    # --------------------------------------

    optimizer = differential_evolution(

        loss,

        bounds=scipy_bounds,

        strategy="best1bin",

        maxiter=int(max_iterations),

        popsize=int(population_size),

        mutation=(0.5, 1.0),

        recombination=0.7,

        tol=0.001,

        seed=42,

        polish=False,

        workers=1,

        updating="immediate",

        x0=x0,

        callback=callback

    )

    final_candidate = evaluate_vector(
        optimizer.x
    )

    # Only recommend a verified feasible point

    solution = best_feasible

    if progress_callback:

        progress_callback(1.0)

    return {

        "objective": objective,

        "base_parameters": base,

        "before": before,

        "before_constraints": check_constraints(
            base,
            before,
            minimum_approach,
            minimum_power,
            maximum_area
        ),

        "solution": solution,

        "best_penalized_candidate":
            final_candidate,

        "history": pd.DataFrame(history),

        "explored": pd.DataFrame(explored),

        "iterations": int(optimizer.nit),

        "evaluations": len(explored),

        "converged": bool(optimizer.success),

        "message": str(optimizer.message),

        "minimum_approach": minimum_approach,

        "minimum_power": minimum_power,

        "maximum_area": maximum_area,

        "surface_head": surface_head,

        "depth_head": depth_head,

        "water_pump_efficiency":
            water_pump_efficiency
    }


# ==========================================
# BEFORE / AFTER COMPARISON
# ==========================================

def comparison_table(output):

    if output["solution"] is None:

        return pd.DataFrame()

    before = output["before"]

    after = output["solution"]["result"]

    indicators = [

        "Turbine power (kW)",

        "Pump power (kW)",

        "Net power (kW)",

        "Total water pumping (kW)",

        "Plant net power (kW)",

        "Thermal efficiency (%)",

        "Plant efficiency (%)",

        "Evaporator heat (kW)",

        "Condenser heat (kW)",

        "Evaporator area (m²)",

        "Condenser area (m²)",

        "Total heat transfer area (m²)",

        "Minimum approach (°C)"
    ]

    rows = []

    for indicator in indicators:

        old = before.get(
            indicator,
            math.nan
        )

        new = after.get(
            indicator,
            math.nan
        )

        difference = new - old

        if math.isfinite(old) and abs(old) > 1e-10:

            change = (
                difference / abs(old) * 100
            )

        else:

            change = math.nan

        rows.append({

            "Indicator": indicator,

            "Before": old,

            "After": new,

            "Absolute change": difference,

            "Change (%)": change
        })

    return pd.DataFrame(rows)


# ==========================================
# OPERATING CONDITIONS COMPARISON
# ==========================================

def operating_conditions_table(output):

    if output["solution"] is None:

        return pd.DataFrame()

    before = output["base_parameters"]

    after = output["solution"]["parameters"]

    return pd.DataFrame([

        {

            "Parameter": VARIABLE_LABELS[key],

            "Before": before[key],

            "Optimized": after[key],

            "Difference": after[key] - before[key]
        }

        for key in VARIABLES

    ])
