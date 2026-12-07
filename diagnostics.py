
import pandas as pd


def analyze_process(results, perf):

    streams = results.copy()
    streams["Stream"] = streams["Stream"].astype(str)
    streams = streams.set_index("Stream")

    diagnostics = []

    def add(equipment, status, message, action):

        diagnostics.append({
            "Equipment": equipment,
            "Status": status,
            "Diagnosis": message,
            "Recommendation": action
        })

    # Turbine

    vf = streams.loc["2", "Vapor fraction"]

    if vf < 0.90:

        add(
            "Turbine",
            "CRITICAL",
            "Excessive moisture at turbine outlet.",
            "Review expansion conditions and turbine design."
        )

    elif vf < 0.95:

        add(
            "Turbine",
            "WARNING",
            "Elevated liquid fraction.",
            "Investigate turbine outlet quality."
        )

    else:

        add(
            "Turbine",
            "NORMAL",
            "Acceptable vapor fraction for screening.",
            "Maintain monitoring."
        )

    # Energy balance

    error = abs(perf["Energy balance error (kW)"])

    add(
        "Energy Balance",
        "NORMAL" if error < 0.001 else "CRITICAL",
        f"Energy balance residual: {error:.6f} kW",
        "Verify enthalpies and mass flows if necessary."
    )

    # Net power

    power = perf["Net power (kW)"]

    add(
        "Rankine Cycle",
        "NORMAL" if power > 0 else "CRITICAL",
        f"Net cycle power: {power:.3f} kW",
        "Review operating conditions and pump consumption."
    )

    # Thermal efficiency

    efficiency = perf["Thermal efficiency (%)"]
    carnot = perf["Carnot efficiency (%)"]

    if efficiency > carnot or efficiency <= 0:

        status = "CRITICAL"
        message = "Thermodynamic efficiency inconsistency."

    elif efficiency < 0.5 * carnot:

        status = "WARNING"
        message = "Low efficiency relative to Carnot limit."

    else:

        status = "NORMAL"
        message = "Efficiency consistent with screening criteria."

    add(
        "Thermal Efficiency",
        status,
        message,
        "Review temperature difference and equipment efficiencies."
    )

    # Ammonia pump

    pump = perf["Pump power (kW)"]
    turbine = perf["Turbine power (kW)"]

    ratio = 100 * pump / turbine if turbine > 0 else float("inf")

    add(
        "Ammonia Pump",
        "NORMAL" if ratio < 10 else "WARNING",
        f"Pump consumption: {ratio:.2f}% of turbine power.",
        "Investigate pressure rise and pump efficiency."
    )

    return pd.DataFrame(diagnostics)
