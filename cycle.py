
from thermodynamics import flasher
from equipment import turbine, condenser, pump, evaporator
import pandas as pd


# ==========================================
# SIMULATION DU CYCLE RANKINE
# ==========================================

def simulate_cycle(
    T_hot=20,
    T_cold=10,
    mass_flow=1.0,
    eta_turbine=0.75,
    eta_pump=0.75
):

    # Verification des entrees
    if T_hot <= T_cold:
        raise ValueError(
            "La temperature chaude doit etre "
            "superieure a la temperature froide."
        )

    if mass_flow <= 0:
        raise ValueError("Le debit doit etre positif.")

    if not 0 < eta_turbine <= 1:
        raise ValueError("Rendement turbine invalide.")

    if not 0 < eta_pump <= 1:
        raise ValueError("Rendement pompe invalide.")

    # 1. Courant 1 : vapeur saturee
    state1 = flasher.flash(
        T=T_hot + 273.15,
        VF=1
    )

    # Pression haute
    P_high = state1.P

    # Pression basse de saturation
    cold_state = flasher.flash(
        T=T_cold + 273.15,
        VF=0
    )

    P_low = cold_state.P

    # 2. Turbine
    state2, W_turbine = turbine(
        state1,
        P_low,
        mass_flow,
        eta_turbine
    )

    # 3. Condenseur
    state3, Q_condenser = condenser(
        state2,
        mass_flow
    )

    # 4. Pompe
    state4, W_pump = pump(
        state3,
        P_high,
        mass_flow,
        eta_pump
    )

    # 5. Evaporateur
    state1A, Q_evaporator = evaporator(
        state4,
        mass_flow
    )

    # ======================================
    # INDICATEURS DE PERFORMANCE
    # ======================================

    W_net = W_turbine - W_pump

    efficiency = 100 * W_net / Q_evaporator

    carnot = 100 * (
        1 - (T_cold + 273.15) /
        (T_hot + 273.15)
    )

    energy_error = (
        Q_evaporator
        - Q_condenser
        - W_net
    )

    # ======================================
    # TABLEAU DES COURANTS
    # ======================================

    states = {
        "1": state1,
        "2": state2,
        "3": state3,
        "4": state4,
        "1A": state1A
    }

    rows = []

    for name, state in states.items():

        rows.append({
            "Stream": name,
            "Temperature (C)": state.T - 273.15,
            "Pressure (atm)": state.P / 101325,
            "Mass flow (kg/s)": mass_flow,
            "Vapor fraction": state.VF,
            "Enthalpy (kJ/kg)": state.H_mass() / 1000,
            "Entropy (kJ/kg/K)": state.S_mass() / 1000
        })

    results = pd.DataFrame(rows)

    performance = {
        "Turbine power (kW)": W_turbine,
        "Pump power (kW)": W_pump,
        "Net power (kW)": W_net,
        "Condenser heat (kW)": Q_condenser,
        "Evaporator heat (kW)": Q_evaporator,
        "Thermal efficiency (%)": efficiency,
        "Carnot efficiency (%)": carnot,
        "Energy balance error (kW)": energy_error
    }

    return results, performance


# ==========================================
# TEST DU CYCLE COMPLET
# ==========================================

if __name__ == "__main__":

    results, performance = simulate_cycle()

    print("\n" + "=" * 60)
    print("THERMOCYCLE - RANKINE CYCLE SIMULATION")
    print("=" * 60)

    print("\nSTREAM PROPERTIES\n")

    print(
        results.round(6).to_string(index=False)
    )

    print("\nPERFORMANCE INDICATORS\n")

    for key, value in performance.items():
        print(f"{key}: {value:.6f}")

    print("\n" + "=" * 60)
