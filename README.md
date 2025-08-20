# ⚙️ Energy Efficiency Analysis of Industrial Machines

👉 Webpage Link :- https://dynamic-croissant-dced67.netlify.app/

This project simulates and analyzes the performance of industrial machines (motors, pumps, compressors, turbines) to identify energy efficiency gaps, potential savings, and predictive maintenance opportunities.  

The goal is to demonstrate how **Python (data analysis, visualization)** and **Excel (dashboards, pivots, what-if analysis)** can be combined to deliver actionable insights for energy management.

---

## 📊 Problem Statement
Factories operate large industrial machines whose energy consumption depends on:
- Load variations
- Maintenance conditions
- Machine age & operating parameters

Inefficient operation leads to higher costs, downtime, and carbon emissions.  
We aim to **analyze efficiency, specific fuel/power consumption, downtime, and predict future failures**.

---

## 🗂️ Dataset
A synthetic dataset of **48 machines over 210 days** was generated with the following parameters:
- Machine ID, Machine Type (Motor, Pump, Compressor, Turbine)
- RPM, Torque, Load
- Temperature (°C), Vibration (mm/s)
- Input Power (kW), Mechanical Output Power (kW)
- Efficiency, Specific Power Consumption (SPC)
- Downtime minutes

👉 [Download Dataset (CSV)](industrial_machines_dataset.csv)

---

## 🛠️ Tools & Technologies
- **Python**: Pandas, NumPy, Matplotlib (data cleaning, analysis, visualization)  
- **Excel**: PivotTables, Charts, What-If Analysis, Dashboards  
- **HTML/CSS**: Project documentation and results showcase  

---

## 🔍 Analysis Performed
1. **Data Cleaning**: Removed outliers (IQR-based) from temp, vibration, efficiency.  
2. **Efficiency Analysis**: η = Output Power / Input Power.  
3. **SPC Calculation**: Specific Power Consumption = kW / Unit Output.  
4. **Downtime Study**: Condition-influenced downtime patterns.  
5. **Savings Potential**: Compared actual efficiency vs. type benchmark (75th percentile).  
6. **Predictive Maintenance**: Regression to forecast when efficiency drops below 0.72.  

---

## 📈 Key Outcomes
- **Efficiency by Machine Type** (benchmarking motors, pumps, compressors, turbines)  
- **Rolling Efficiency Tracking** (machines trending towards poor performance)  
- **Temp vs Vibration Analysis** (correlation with failures)  
- **Savings Opportunities** (machines with highest kW reduction potential)  
- **Maintenance Alerts** (machines predicted to cross efficiency threshold in 60 days)  

---

## 📊 Dashboards & Visuals
- **Excel Dashboard** → Interactive multi-sheet analysis  
- **Charts**:  
  - Efficiency by Type  
  - Rolling Efficiency (worst performers)  
  - Temperature vs Vibration  
  - Average SPC by Type  

👉 [Download Excel Dashboard](Energy_Efficiency_Analysis_Dashboard.xlsx)

👉 [View Project Webpage](https://dynamic-croissant-dced67.netlify.app/)

---

👤 Author

Manas Joshi
Mechanical Engineering, NIT Hamirpur
📧 [joshi.manas2003@gmail.com@example.com]
🔗 LinkedIn
