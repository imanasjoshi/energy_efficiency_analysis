# Energy Efficiency Analysis of Industrial Machines
# End-to-end: simulate dataset, analyze, build predictive maintenance signals, and export an Excel dashboard with charts.

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import os

np.random.seed(42)

# ----------------------
# 1) Simulate dataset
# ----------------------
start_date = datetime(2024, 1, 1)
days = 210  # ~7 months of data
timestamps = [start_date + timedelta(days=i) for i in range(days)]

machine_types = ["Motor", "Pump", "Compressor", "Turbine"]
machines_per_type = 12  # total 48 machines
machine_ids = []
machine_meta = []
for mtype in machine_types:
    for i in range(1, machines_per_type + 1):
        mid = f"{mtype[:2].upper()}-{i:02d}"
        machine_ids.append(mid)
        machine_meta.append({"machine_id": mid, "type": mtype})

meta_df = pd.DataFrame(machine_meta)

rows = []
for ts in timestamps:
    for m in machine_ids:
        mtype = meta_df.loc[meta_df.machine_id == m, "type"].iloc[0]
        load_pct = np.clip(np.random.normal(75, 15), 20, 110)
        
        # Base RPMs by machine type
        base_rpm = {"Motor": 1750, "Pump": 1450, "Compressor": 3600, "Turbine": 7200}[mtype]
        rpm = np.clip(np.random.normal(base_rpm * (load_pct/100), base_rpm*0.05), base_rpm*0.5, base_rpm*1.2)
        
        # Torque (Nm) scaled with load and type
        base_torque = {"Motor": 40, "Pump": 55, "Compressor": 25, "Turbine": 10}[mtype]
        torque = np.clip(np.random.normal(base_torque * (load_pct/100), base_torque*0.15), base_torque*0.4, base_torque*1.6)
        
        # Temperature (°C) baseline + noise + effect of load
        base_temp = {"Motor": 55, "Pump": 50, "Compressor": 70, "Turbine": 450}[mtype]
        temp = np.random.normal(base_temp + 0.12*(load_pct-70), 3.0)
        
        # Vibration (mm/s) baseline + effect of imbalance/age
        base_vib = {"Motor": 2.8, "Pump": 3.2, "Compressor": 4.0, "Turbine": 5.5}[mtype]
        vib = np.abs(np.random.normal(base_vib + 0.02*(load_pct-70), 0.6))
        
        # Mechanical output power (kW) from RPM and torque: P[kW] = τ(Nm)*ω(rad/s)/1000
        omega = (2*np.pi*rpm)/60.0
        mech_kw = (torque * omega)/1000.0
        
        # Electrical/Fuel input power (kW), worsens with temp & vibration
        # Start from mech_kw divided by nominal efficiency, then add losses.
        nominal_eff = {"Motor": 0.90, "Pump": 0.82, "Compressor": 0.78, "Turbine": 0.88}[mtype]
        loss_factor = 1.0 + 0.003*(temp - base_temp) + 0.025*(vib - base_vib) + np.random.normal(0, 0.01)
        input_kw = np.clip(mech_kw / (nominal_eff * (1 - 0.06)) * loss_factor, 0.5, None)  # guard lower bound
        
        # Downtime minutes influenced by high temp/vibration (rare but possible)
        downtime = 0
        if temp > (base_temp + 15) or vib > (base_vib + 2):
            downtime = max(0, int(np.random.exponential(30) - 10))
        # Occasional scheduled maintenance days
        if np.random.rand() < 0.01:
            downtime += int(np.random.uniform(30, 240))
        
        rows.append({
            "date": ts.date(),
            "machine_id": m,
            "type": mtype,
            "load_pct": round(load_pct, 1),
            "rpm": round(rpm, 1),
            "torque_Nm": round(torque, 2),
            "temperature_C": round(temp, 1),
            "vibration_mm_s": round(vib, 2),
            "mech_output_kW": round(mech_kw, 2),
            "input_power_kW": round(input_kw, 2),
            "downtime_min": downtime
        })

df = pd.DataFrame(rows)

# ----------------------
# 2) Compute KPIs
# ----------------------
# Efficiency (η) = mechanical output / input power (clamped 0..1)
df["efficiency"] = (df["mech_output_kW"] / df["input_power_kW"]).clip(0, 1.0)

# Production rate (proxy units/hr) from rpm & torque (arbitrary scaling for realism)
df["prod_units_hr"] = np.clip(0.006 * df["rpm"] + 0.09 * df["torque_Nm"] + np.random.normal(0, 0.8, len(df)), 0.1, None)

# Specific power consumption (kW per unit output per hour)
df["spc_kW_per_unit"] = df["input_power_kW"] / df["prod_units_hr"]

# ----------------------
# 3) Cleaning (basic demo)
# ----------------------
# Remove absurd outliers by IQR on key columns
def iqr_filter(x, k=3.0):
    q1, q3 = x.quantile([0.25, 0.75])
    iqr = q3 - q1
    lo, hi = q1 - k*iqr, q3 + k*iqr
    return x.between(lo, hi)

mask = (iqr_filter(df["temperature_C"]) & 
        iqr_filter(df["vibration_mm_s"]) & 
        iqr_filter(df["input_power_kW"]) &
        iqr_filter(df["efficiency"]) &
        iqr_filter(df["spc_kW_per_unit"]))

clean_df = df[mask].copy()

# ----------------------
# 4) Summary / Pivots
# ----------------------
type_summary = clean_df.groupby("type").agg(
    avg_efficiency=("efficiency", "mean"),
    median_efficiency=("efficiency", "median"),
    avg_spc=("spc_kW_per_unit", "mean"),
    avg_input_kW=("input_power_kW", "mean"),
    total_downtime_min=("downtime_min", "sum")
).reset_index()

# Benchmark = top quartile efficiency per type
benchmarks = clean_df.groupby("type")["efficiency"].quantile(0.75).rename("eff_benchmark").reset_index()
type_bench = pd.merge(type_summary, benchmarks, on="type", how="left")

# Potential savings if brought to benchmark (using mean output power as proxy)
savings_rows = []
for m, g in clean_df.groupby(["machine_id", "type"]):
    g = g.copy()
    bench = benchmarks.loc[benchmarks["type"] == m[1], "eff_benchmark"].values[0]
    out_kw = g["mech_output_kW"].mean()
    eff = g["efficiency"].mean()
    # savings for same output: output*(1/eff - 1/bench)
    savings_kw = max(0, out_kw*(1.0/eff - 1.0/bench))
    savings_rows.append({
        "machine_id": m[0],
        "type": m[1],
        "current_efficiency": eff,
        "benchmark_efficiency": bench,
        "avg_mech_output_kW": out_kw,
        "potential_input_kW_savings": savings_kw
    })
savings_df = pd.DataFrame(savings_rows).sort_values("potential_input_kW_savings", ascending=False)

# ----------------------
# 5) Predictive Maintenance: efficiency trend & threshold crossing
# ----------------------
from sklearn.linear_model import LinearRegression

threshold = 0.72
pred_rows = []
for mid, g in clean_df.groupby("machine_id"):
    g = g.sort_values("date")
    g = g.tail(90)  # recent 90 days
    if len(g) < 20:
        continue
    # Map date -> day index
    g = g.copy()
    g["day_idx"] = (pd.to_datetime(g["date"]) - pd.to_datetime(g["date"]).min()).dt.days
    X = g[["day_idx"]].values
    y = g["efficiency"].values
    # Fit linear regression
    model = LinearRegression().fit(X, y)
    slope = model.coef_[0]
    intercept = model.intercept_
    # Predict next 60 days and find first drop below threshold
    future_days = np.arange(g["day_idx"].max()+1, g["day_idx"].max()+61)
    y_pred = model.predict(future_days.reshape(-1, 1))
    cross_idxs = np.where(y_pred < threshold)[0]
    pred_date = None
    days_to_cross = None
    if len(cross_idxs) > 0:
        first_idx = cross_idxs[0]
        last_date = pd.to_datetime(g["date"]).max()
        pred_date = (last_date + timedelta(days=int(first_idx+1))).date()
        days_to_cross = int(first_idx+1)
    pred_rows.append({
        "machine_id": mid,
        "current_eff_mean_90d": float(np.mean(y)),
        "trend_slope_per_day": float(slope),
        "predicted_days_to_cross_threshold": days_to_cross,
        "predicted_date_below_threshold": pred_date
    })

predict_df = pd.DataFrame(pred_rows).sort_values(["predicted_days_to_cross_threshold", "current_eff_mean_90d"], ascending=[True, True])


# ----------------------
# 6) Charts (Matplotlib, one chart per figure, default colors)
# ----------------------
charts_dir = "/mnt/data/energy_efficiency_charts"
os.makedirs(charts_dir, exist_ok=True)

# Chart 1: Efficiency distribution by machine type
plt.figure()
clean_df.boxplot(column="efficiency", by="type")
plt.title("Efficiency Distribution by Machine Type")
plt.suptitle("")
plt.xlabel("Machine Type")
plt.ylabel("Efficiency (η)")
chart1_path = os.path.join(charts_dir, "efficiency_by_type.png")
plt.tight_layout()
plt.savefig(chart1_path, dpi=160)
plt.close()

# Chart 2: Avg efficiency over time (7-day rolling) for worst 4 machines by avg efficiency
worst4 = clean_df.groupby("machine_id")["efficiency"].mean().nsmallest(4).index.tolist()
plt.figure()
for mid in worst4:
    g = clean_df[clean_df["machine_id"] == mid].sort_values("date")
    eff_roll = g.set_index(pd.to_datetime(g["date"]))["efficiency"].rolling(7).mean()
    plt.plot(eff_roll.index, eff_roll.values, label=mid)
plt.title("7-Day Rolling Efficiency – Worst 4 Machines")
plt.xlabel("Date")
plt.ylabel("Efficiency (η)")
plt.legend()
chart2_path = os.path.join(charts_dir, "rolling_eff_worst4.png")
plt.tight_layout()
plt.savefig(chart2_path, dpi=160)
plt.close()

# Chart 3: Temperature vs Vibration scatter
plt.figure()
plt.scatter(clean_df["temperature_C"].sample(800, random_state=42), clean_df["vibration_mm_s"].sample(800, random_state=42), alpha=0.5)
plt.title("Temperature vs Vibration")
plt.xlabel("Temperature (°C)")
plt.ylabel("Vibration (mm/s)")
chart3_path = os.path.join(charts_dir, "temp_vs_vibration.png")
plt.tight_layout()
plt.savefig(chart3_path, dpi=160)
plt.close()

# Chart 4: Type-level summary bar of average SPC
spc_means = type_summary.set_index("type")["avg_spc"]
plt.figure()
spc_means.plot(kind="bar")
plt.title("Average Specific Power Consumption (by Type)")
plt.xlabel("Machine Type")
plt.ylabel("kW per unit output")
chart4_path = os.path.join(charts_dir, "avg_spc_by_type.png")
plt.tight_layout()
plt.savefig(chart4_path, dpi=160)
plt.close()

# ----------------------
# 7) Export files: CSV dataset + Excel Dashboard
# ----------------------
csv_path = "/mnt/data/industrial_machines_dataset.csv"
df.to_csv(csv_path, index=False)

excel_path = "/mnt/data/Energy_Efficiency_Analysis_Dashboard.xlsx"
with pd.ExcelWriter(excel_path, engine="xlsxwriter") as writer:
    # Raw/Clean sheets
    df.to_excel(writer, sheet_name="RawData", index=False)
    clean_df.to_excel(writer, sheet_name="CleanData", index=False)
    
    # Pivots/Summaries
    type_bench.to_excel(writer, sheet_name="TypeSummary", index=False)
    savings_df.to_excel(writer, sheet_name="SavingsOpportunities", index=False)
    predict_df.to_excel(writer, sheet_name="PredictiveMaintenance", index=False)
    
    # Insert charts as images
    workbook  = writer.book
    # Create a simple cover sheet
    cover = workbook.add_worksheet("Dashboard")
    cover.write("A1", "Energy Efficiency Dashboard (Industrial Machines)")
    cover.write("A3", "Key Views:")
    cover.write("A4", "1) Efficiency distribution by type")
    cover.write("A5", "2) 7-day rolling efficiency of worst 4 machines")
    cover.write("A6", "3) Temperature vs Vibration")
    cover.write("A7", "4) Average SPC by type")
    
    # Insert images
    cover.insert_image("B9", chart1_path, {"x_scale": 0.8, "y_scale": 0.8})
    cover.insert_image("B28", chart2_path, {"x_scale": 0.8, "y_scale": 0.8})
    cover.insert_image("N9", chart3_path, {"x_scale": 0.8, "y_scale": 0.8})
    cover.insert_image("N28", chart4_path, {"x_scale": 0.8, "y_scale": 0.8})
    
    # Top savings table (first 15)
    top_save = savings_df[["machine_id", "type", "current_efficiency", "benchmark_efficiency", "potential_input_kW_savings"]].head(15).copy()
    # Write to a temp sheet then create an Excel table view on Dashboard
    top_save_sheet = "TopSavings"
    top_save.to_excel(writer, sheet_name=top_save_sheet, index=False)
    # Add a header on Dashboard
    cover.write("A9", "Top 15 Potential Savings (kW) if machines reach benchmark efficiency")
    # Insert as a range (Excel can't 'view' another sheet inline; we keep it separate)
    
# ----------------------
# 8) Display selected outputs to user
# ----------------------
from caas_jupyter_tools import display_dataframe_to_user

display_dataframe_to_user("Type-level Summary (Efficiency, SPC, Downtime)", type_bench.round(3))
display_dataframe_to_user("Top Savings Opportunities (kW)", savings_df.head(20).round(3))
display_dataframe_to_user("Predictive Maintenance: Threshold Crossing", predict_df.head(20))


print("CSV dataset saved to:", csv_path)
print("Excel dashboard saved to:", excel_path)
print("Chart images:")
print(chart1_path)
print(chart2_path)
print(chart3_path)
print(chart4_path)
