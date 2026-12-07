
import math
from functools import lru_cache

from thermo import (
    ChemicalConstantsPackage,
    CEOSGas,
    CEOSLiquid,
    PRMIX,
    FlashVL
)


# ==========================================
# DWSIM REFERENCE DATA
# ==========================================

DWSIM_WATER = {
    "evaporator": {
        "T_in": 25.0,
        "T_out": 23.434163,
        "mass_flow": 180.771459,
        "pressure": 101325.0,
        "Q": 1275.525957,
        "U": 149972.536518,
        "area": 1.0,
        "LMTD": 8.505064
    },

    "condenser": {
        "T_in": 5.0,
        "T_out": 7.043282,
        "mass_flow": 35.356379,
        "pressure": 101325.0,
        "Q": 1243.832781,
        "U": 319811.204458,
        "area": 1.0,
        "LMTD": 3.889272,
        "VF_in": 0.172357,
        "VF_out": 0.1901
    }
}


# ==========================================
# CONSTANTS
# ==========================================

CP_WATER = 4.18

ATM = 101325.0

ORIGINAL_MODE = "DWSIM Original Mode"

CORRECTED_MODE = "Corrected OTEC Mode"


# ==========================================
# PENG-ROBINSON MIXTURE MODEL
# ==========================================

@lru_cache(maxsize=1)
def create_mixture_flasher():

    constants, correlations = (
        ChemicalConstantsPackage.from_IDs(
            ["ammonia", "water"]
        )
    )

    eos_kwargs = {
        "Tcs": constants.Tcs,
        "Pcs": constants.Pcs,
        "omegas": constants.omegas,

        # Default assumption:
        # no binary interaction correction
        "kijs": [
            [0.0, 0.0],
            [0.0, 0.0]
        ]
    }

    gas = CEOSGas(
        PRMIX,
        eos_kwargs=eos_kwargs,
        HeatCapacityGases=correlations.HeatCapacityGases
    )

    liquid = CEOSLiquid(
        PRMIX,
        eos_kwargs=eos_kwargs,
        HeatCapacityGases=correlations.HeatCapacityGases
    )

    flasher = FlashVL(
        constants,
        correlations,
        liquid=liquid,
        gas=gas
    )

    return flasher


# ==========================================
# AMMONIA-WATER MIXTURE PROPERTIES
# ==========================================

def mixture_properties(T_C, pressure=ATM):

    flasher = create_mixture_flasher()

    state = flasher.flash(
        T=T_C + 273.15,
        P=pressure,
        zs=[0.5, 0.5]
    )

    return {
        "Temperature (C)": float(state.T - 273.15),

        "Pressure (Pa)": float(state.P),

        # H_mass returns J/kg
        "Enthalpy (kJ/kg)": float(
            state.H_mass() / 1000.0
        ),

        "Vapor fraction": float(state.VF)
    }


# ==========================================
# PURE WATER ENERGY BALANCE
# ==========================================

def pure_water_outlet(
    T_in,
    mass_flow,
    heat_duty,
    heating=True,
    cp=CP_WATER
):

    if mass_flow <= 0 or cp <= 0:

        raise ValueError(
            "Mass flow and Cp must be positive."
        )

    delta_T = heat_duty / (mass_flow * cp)

    if heating:

        T_out = T_in + delta_T

    else:

        T_out = T_in - delta_T

    return T_out


# ==========================================
# MIXTURE ENERGY BALANCE
# ==========================================

def mixture_outlet(
    T_in,
    mass_flow,
    heat_duty,
    pressure=ATM
):

    if mass_flow <= 0:

        raise ValueError(
            "Mass flow must be positive."
        )

    flasher = create_mixture_flasher()

    inlet = flasher.flash(
        T=T_in + 273.15,
        P=pressure,
        zs=[0.5, 0.5]
    )

    # Heat duty / mass flow gives kJ/kg.
    # Convert to J/kg for thermo.

    h_out_mass = (
        inlet.H_mass()
        + heat_duty / mass_flow * 1000.0
    )

    # Convert mass enthalpy into molar enthalpy.
    # Molecular weight is returned in g/mol.

    MW = inlet.MW() / 1000.0

    h_out_molar = h_out_mass * MW

    outlet = flasher.flash(
        P=pressure,
        H=h_out_molar,
        zs=[0.5, 0.5]
    )

    return {
        "T_in": T_in,

        "T_out": float(outlet.T - 273.15),

        "h_in": float(
            inlet.H_mass() / 1000.0
        ),

        "h_out": float(
            outlet.H_mass() / 1000.0
        ),

        "VF_in": float(inlet.VF),

        "VF_out": float(outlet.VF),

        "Q_balance": float(
            mass_flow
            * (
                outlet.H_mass()
                - inlet.H_mass()
            ) / 1000.0
        )
    }


# ==========================================
# LOG MEAN TEMPERATURE DIFFERENCE
# ==========================================

def calculate_lmtd(delta_T1, delta_T2):

    if delta_T1 <= 0 or delta_T2 <= 0:

        return math.nan

    if math.isclose(
        delta_T1,
        delta_T2,
        rel_tol=1e-9,
        abs_tol=1e-9
    ):

        return (delta_T1 + delta_T2) / 2.0

    return (
        (delta_T1 - delta_T2)
        / math.log(delta_T1 / delta_T2)
    )


# ==========================================
# HEAT EXCHANGER ANALYSIS
# ==========================================

def exchanger_analysis(
    hot_in,
    hot_out,
    cold_in,
    cold_out,
    heat_duty,
    U_design,
    area_reference=1.0,
    F=1.0,
    internal_approach=None
):

    if U_design <= 0:

        raise ValueError(
            "U must be positive."
        )

    if area_reference <= 0:

        raise ValueError(
            "Area must be positive."
        )

    if not 0 < F <= 1:

        raise ValueError(
            "Correction factor F must be between 0 and 1."
        )

    # Countercurrent configuration

    delta_T1 = hot_in - cold_out

    delta_T2 = hot_out - cold_in

    lmtd = calculate_lmtd(
        delta_T1,
        delta_T2
    )

    approaches = [
        delta_T1,
        delta_T2
    ]

    if internal_approach is not None:

        approaches.append(
            internal_approach
        )

    minimum_approach = min(approaches)

    feasible = (
        math.isfinite(lmtd)
        and minimum_approach > 0
    )

    if feasible:

        required_area = (
            heat_duty * 1000.0
            / (U_design * F * lmtd)
        )

        required_U = (
            heat_duty * 1000.0
            / (
                area_reference
                * F
                * lmtd
            )
        )

        UA = (
            heat_duty * 1000.0
            / (F * lmtd)
        )

    else:

        required_area = math.nan

        required_U = math.nan

        UA = math.nan

    return {
        "Q": heat_duty,

        "Delta T1": delta_T1,

        "Delta T2": delta_T2,

        "LMTD": lmtd,

        "Minimum approach": minimum_approach,

        "U design": U_design,

        "Required U": required_U,

        "Required area": required_area,

        "UA": UA,

        "Reference area": area_reference,

        "F": F,

        "Feasible": feasible
    }


# ==========================================
# COMPLETE WATER CIRCUIT SIMULATION
# ==========================================

def simulate_water_circuit(
    results,
    perf,
    mode=ORIGINAL_MODE,
    T_surface=25.0,
    T_depth=5.0,
    flow_surface=180.771459,
    flow_depth=35.356379,
    U_evaporator=1500.0,
    U_condenser=1500.0
):

    if flow_surface <= 0 or flow_depth <= 0:

        raise ValueError(
            "Water flow rates must be positive."
        )

    streams = results.copy()

    streams["Stream"] = (
        streams["Stream"].astype(str)
    )

    streams = streams.set_index("Stream")

    s1 = streams.loc["1"]

    s2 = streams.loc["2"]

    s3 = streams.loc["3"]

    s4 = streams.loc["4"]

    T1 = float(s1["Temperature (C)"])

    T2 = float(s2["Temperature (C)"])

    T3 = float(s3["Temperature (C)"])

    T4 = float(s4["Temperature (C)"])

    Q_evap = float(
        perf["Evaporator heat (kW)"]
    )

    Q_cond = float(
        perf["Condenser heat (kW)"]
    )

    # --------------------------------------
    # SURFACE WATER CIRCUIT
    # --------------------------------------

    # Original mode uses an effective Cp
    # calibrated from the DWSIM reference.

    if mode == ORIGINAL_MODE:

        ref = DWSIM_WATER["evaporator"]

        cp_surface = (
            ref["Q"]
            / (
                ref["mass_flow"]
                * (ref["T_in"] - ref["T_out"])
            )
        )

    else:

        cp_surface = CP_WATER

    T_surface_out = pure_water_outlet(
        T_in=T_surface,
        mass_flow=flow_surface,
        heat_duty=Q_evap,
        heating=False,
        cp=cp_surface
    )

    surface = {
        "T_in": T_surface,

        "T_out": T_surface_out,

        "Mass flow": flow_surface,

        "Cp": cp_surface,

        "VF_in": 0.0,

        "VF_out": 0.0,

        "Composition": "100% H2O",

        "Q_balance": (
            flow_surface
            * cp_surface
            * (T_surface - T_surface_out)
        )
    }

    # --------------------------------------
    # DEPTH WATER CIRCUIT
    # --------------------------------------

    if mode == ORIGINAL_MODE:

        depth = mixture_outlet(
            T_in=T_depth,
            mass_flow=flow_depth,
            heat_duty=Q_cond
        )

        depth["Mass flow"] = flow_depth

        depth["Composition"] = (
            "50% NH3 + 50% H2O (molar)"
        )

    elif mode == CORRECTED_MODE:

        T_depth_out = pure_water_outlet(
            T_in=T_depth,
            mass_flow=flow_depth,
            heat_duty=Q_cond,
            heating=True
        )

        depth = {
            "T_in": T_depth,

            "T_out": T_depth_out,

            "Mass flow": flow_depth,

            "Cp": CP_WATER,

            "VF_in": 0.0,

            "VF_out": 0.0,

            "Composition": "100% H2O",

            "Q_balance": (
                flow_depth
                * CP_WATER
                * (T_depth_out - T_depth)
            )
        }

    else:

        raise ValueError(
            "Unknown simulation mode."
        )

    # --------------------------------------
    # EVAPORATOR INTERNAL PINCH ESTIMATE
    # --------------------------------------

    # Estimate the beginning of vaporization
    # using saturated liquid ammonia enthalpy.

    from thermodynamics import ammonia_properties

    sat_liquid = ammonia_properties(
        T1,
        0.0
    )

    h_sat_liquid = sat_liquid[
        "Enthalpy_kJ_kg"
    ]

    h4 = float(
        s4["Enthalpy (kJ/kg)"]
    )

    mass_NH3 = float(
        s1["Mass flow (kg/s)"]
    )

    Q_preheat = max(
        0.0,
        mass_NH3 * (h_sat_liquid - h4)
    )

    Q_preheat = min(
        Q_preheat,
        Q_evap
    )

    Q_vaporization = Q_evap - Q_preheat

    T_water_at_bubble = (
        T_surface
        - Q_vaporization
        / (flow_surface * cp_surface)
    )

    evaporation_pinch = (
        T_water_at_bubble - T1
    )

    # --------------------------------------
    # HEAT EXCHANGERS
    # --------------------------------------

    evaporator = exchanger_analysis(
        hot_in=T_surface,

        hot_out=T_surface_out,

        cold_in=T4,

        cold_out=T1,

        heat_duty=Q_evap,

        U_design=U_evaporator,

        internal_approach=evaporation_pinch
    )

    evaporator["Q preheat"] = Q_preheat

    evaporator["Q vaporization"] = (
        Q_vaporization
    )

    evaporator["Water bubble temperature"] = (
        T_water_at_bubble
    )

    evaporator["Internal pinch"] = (
        evaporation_pinch
    )

    condenser = exchanger_analysis(
        hot_in=T2,

        hot_out=T3,

        cold_in=T_depth,

        cold_out=depth["T_out"],

        heat_duty=Q_cond,

        U_design=U_condenser
    )

    # --------------------------------------
    # GLOBAL ENERGY BALANCE
    # --------------------------------------

    net_power = float(
        perf["Net power (kW)"]
    )

    balance_error = (
        surface["Q_balance"]
        - depth["Q_balance"]
        - net_power
    )

    return {
        "mode": mode,

        "surface": surface,

        "depth": depth,

        "evaporator": evaporator,

        "condenser": condenser,

        "Net power": net_power,

        "Energy balance error": balance_error,

        "Feasible": (
            evaporator["Feasible"]
            and condenser["Feasible"]
        ),

        "NH3 temperatures": {
            "1": T1,
            "2": T2,
            "3": T3,
            "4": T4
        }
    }
