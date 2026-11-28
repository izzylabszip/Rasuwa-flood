"""Rasuwa Flood Response – UNICEF WASH: People Reached Dashboard (Streamlit)."""
import io
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Rasuwa Flood – UNICEF WASH Nepal", page_icon="💧", layout="wide")

PALIKAS = ["Gosaikunda", "Uttargaya", "Kalika", "Aamachhodingmo"]
PAL_COLORS = {"Gosaikunda": "#2E75B6", "Uttargaya": "#ED7D31", "Kalika": "#70AD47", "Aamachhodingmo": "#7F5FA8"}
GROUP_COLORS = {"Water": "#2E75B6", "Sanitation & Handwashing": "#70AD47", "Environmental Health": "#A5A5A5",
                "Hygiene": "#ED7D31", "Other": "#7F7F7F"}

# The 57 activities in the column N dropdown of the 5W template (same order)
ACTIVITIES = [
    "Emergency water provision - Water trucking", "Emergency water provision - Bottled/jar water",
    "Emergency water provision - Temporary water distribution point", "Emergency water provision - Mobile water treatment/purification",
    "Community water storage - Tank", "Community water storage - Bladder", "Community water storage - Reservoir / communal storage",
    "Household water treatment - Chlorination products", "Household water treatment - Filter / purifier",
    "Household water storage - Jerrycan", "Household water storage - Bucket / container with lid",
    "Household water storage - Other household water container", "Water treatment - System/source chlorination",
    "Water treatment - Tank chlorination", "Water treatment - Communal treatment",
    "Water-quality monitoring - Routine water-quality testing", "Water-quality monitoring - Free residual chlorine monitoring",
    "Water-quality monitoring - Microbiological testing", "Water supply system/source - New construction",
    "Water supply system/source - Repair", "Water supply system/source - Rehabilitation", "Water supply system/source - Reconstruction",
    "Water supply system/source - Extension / upgrade", "Water supply system/source - Solarization",
    "Water system operation & maintenance support", "Recharge pond construction / rehabilitation", "Rainwater harvesting system",
    "Groundwater recharge", "Water source / catchment protection", "Emergency sanitation - Temporary toilet",
    "Emergency sanitation - Portable toilet", "Emergency sanitation - Communal latrine", "Sanitation facility - New construction",
    "Sanitation facility - Repair / rehabilitation", "Sanitation facility - Reconstruction / upgrade",
    "Handwashing facility - Installation / rehabilitation", "Bathing facility - Installation / rehabilitation",
    "Desludging / faecal sludge management", "Solid waste collection and removal", "Solid waste disposal support",
    "Drainage cleaning / repair", "Environmental cleaning / disinfection", "Community clean-up / debris removal",
    "Vector control - Environmental management", "Vector control - Spraying / larval control",
    "Hygiene supplies - Standard hygiene kit", "Hygiene supplies - MHM / dignity kit",
    "Hygiene supplies - Household cleaning/hygiene package", "Hygiene supplies - Other essential hygiene items",
    "Hygiene promotion - General hygiene", "Hygiene promotion - Handwashing",
    "Hygiene promotion - Water safety / household water treatment", "Hygiene promotion - Cholera prevention",
    "Hygiene promotion - Food hygiene", "Hygiene promotion - MHM",
    "WASH communication materials - Production / distribution", "Other WASH activity - specify",
]


def group_of(a: str) -> str:
    p = str(a).split(" - ")[0]
    if p in ("Emergency sanitation", "Sanitation facility", "Handwashing facility", "Bathing facility") or p.startswith("Desludging"):
        return "Sanitation & Handwashing"
    if p.startswith(("Solid waste", "Drainage", "Environmental", "Community clean", "Vector")):
        return "Environmental Health"
    if p.startswith(("Hygiene", "WASH communication")):
        return "Hygiene"
    if p.startswith("Other WASH") or a not in ACTIVITIES:
        return "Other"
    return "Water"


# --------------------------------------------------------------------------- data loading
COLS = {  # our name -> words that identify the column header in the 5W sheet
    "palika": ["MUNICIPALITY"], "ward": ["WARD"], "location": ["TYPE SPECIFIC LOCATION"],
    "activity": ["ACTIVITY"], "description": ["ACTIVITY DESCRIPTION"],
    "hh_reached": ["HOUSEHOLDS REACHED"], "people_targeted": ["PEOPLE TARGETED"],
    "people": ["TOTAL NUMBER OF BENEFICIARIES REACHED"],
    "girls": ["GIRLS"], "boys": ["BOYS"], "women": ["WOMEN (18"], "men": ["MEN  (18", "MEN (18"],
    "pwd": ["PEOPLE WITH DISABILITIES"], "status": ["ACTIVITY STATUS"], "start": ["ACTIVITY START DATE"],
}


def _find_cols(header):
    h = [str(x).strip().upper() if x is not None else "" for x in header]
    out = {}
    for key, keys in COLS.items():
        for i, name in enumerate(h):
            if key == "activity" and name != "ACTIVITY":
                continue
            if key == "men" and name.startswith("WOMEN"):
                continue
            if any(name.startswith(k.upper()) for k in keys):
                out[key] = i
                break
    return out


@st.cache_data(show_spinner="Reading the 5W sheet…")
def load(file_bytes: bytes) -> pd.DataFrame:
    xl = pd.ExcelFile(io.BytesIO(file_bytes))
    sheet = next((s for s in xl.sheet_names if "5W" in s.upper()), xl.sheet_names[0])
    raw = pd.read_excel(xl, sheet_name=sheet, header=None)
    hdr_row = next(i for i in range(min(30, len(raw)))
                   if {"MUNICIPALITY", "ACTIVITY"} <= {str(x).strip().upper() for x in raw.iloc[i]})
    idx = _find_cols(raw.iloc[hdr_row].tolist())
    body = raw.iloc[hdr_row + 1:]
    df = pd.DataFrame({k: body.iloc[:, i].values for k, i in idx.items()})
    df["sheet_row"] = body.index + 1  # Excel row number
    df = df[df["palika"].notna() & (df["palika"].astype(str).str.strip() != "")].copy()
    df["palika"] = (df["palika"].astype(str).str.replace("Gaunpalika", "", regex=False)
                    .str.replace("Rural Municipality", "", regex=False).str.strip())
    df["activity"] = df["activity"].fillna("(activity not selected)").astype(str).str.strip()
    df["group"] = df["activity"].map(group_of)
    for c in ["hh_reached", "people_targeted", "people", "girls", "boys", "women", "men", "pwd"]:
        if c not in df:
            df[c] = 0
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    df["status"] = df.get("status", pd.Series("", index=df.index)).fillna("Not set").astype(str).str.strip()
    df["ward"] = df.get("ward", pd.Series("", index=df.index)).apply(
        lambda v: "?" if isinstance(v, pd.Timestamp) else ("" if pd.isna(v) else str(v)))
    df["start"] = pd.to_datetime(df.get("start"), errors="coerce", dayfirst=True)
    for c in ["description", "location"]:
        df[c] = df.get(c, pd.Series("", index=df.index)).fillna("").astype(str).str.strip()

    # --- repeated entries: same Palika, ward, activity, description, numbers and start date
    key = ["palika", "ward", "activity", "people", "hh_reached", "girls", "boys", "women", "men"]
    df["_desc"] = df["description"].str.lower().str.replace(r"\s+", " ", regex=True)
    df["_start"] = df["start"].astype(str)
    dup = df.duplicated(key + ["_desc", "_start"], keep="first") & (df["people"] > 0)
    # same numbers but a different named site = a real separate activity, keep it
    loc_norm = df["location"].str.lower().str.replace(r"[^a-z]", "", regex=True)
    first_loc = df.groupby(key + ["_desc", "_start"])["location"].transform(
        lambda s: s.str.lower().str.replace(r"[^a-z]", "", regex=True).iloc[0])
    different_site = (loc_norm != "") & (first_loc != "") & (loc_norm != first_loc)
    df["repeat"] = dup & ~different_site
    first_row = df.groupby(key + ["_desc", "_start"])["sheet_row"].transform("first")
    df["repeat_of"] = first_row.where(df["repeat"])

    # --- data quality notes
    br = df[["girls", "boys", "women", "men"]].sum(axis=1)
    notes = []
    for i, r in df.iterrows():
        n = []
        if r["repeat"]:
            n.append(f"Repeated entry – same as row {int(r['repeat_of'])}")
        if r["people"] == 0 and br[i] > 0:
            n.append("Total people reached is blank but the breakdown is filled")
        if r["people"] > 0 and r["girls"] + r["boys"] > 0 and r["women"] + r["men"] == r["people"]:
            n.append("Women + Men already equal the total, so girls/boys are counted twice")
        elif r["people"] > 0 and br[i] > r["people"]:
            n.append("Girls + Boys + Women + Men is more than the total")
        if r["ward"] == "?":
            n.append("Ward number became a date")
        if r["activity"] == "(activity not selected)":
            n.append("Activity not selected")
        notes.append("; ".join(n))
    df["issue"] = notes
    return df.drop(columns=["_desc", "_start"])


def fmt(n) -> str:
    return f"{int(round(n)):,}"


# --------------------------------------------------------------------------- styling
st.markdown("""
<style>
  .block-container {padding-top: 1.6rem;}
  .kpi {background:#F3F7FC;border:1px solid #DCE6F2;border-radius:12px;padding:14px 16px;height:100%;}
  .kpi .l {font-size:.78rem;color:#1B7A8C;font-weight:700;text-transform:uppercase;letter-spacing:.03em;}
  .kpi .v {font-size:2.0rem;font-weight:800;color:#1F3864;line-height:1.15;margin-top:4px;}
  .kpi .s {font-size:.78rem;color:#6b7280;margin-top:2px;}
  .story {background:#FFFBEA;border-left:5px solid #F2B705;border-radius:8px;padding:12px 16px;font-size:1.02rem;}
  .pal {border-radius:12px;padding:14px;color:white;min-height:235px;}
  .pal h4 {margin:0 0 4px 0;color:white;font-size:1.1rem;padding:0;}
  .pal .big {font-size:1.7rem;font-weight:800;}
  .pal .sm {font-size:.82rem;opacity:.95;}
</style>""", unsafe_allow_html=True)


def kpi(col, label, value, sub=""):
    col.markdown(f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>',
                 unsafe_allow_html=True)


# --------------------------------------------------------------------------- sidebar
st.sidebar.title("💧 Rasuwa WASH")
st.sidebar.caption("UNICEF WASH Nepal · Rasuwa Flood Response")
up = st.sidebar.file_uploader("Upload a newer 5W Excel file (optional)", type=["xlsx"],
                              help="The app reads the 5W_Data_Entry sheet. Your file is only used in this session.")
default = Path(__file__).parent / "data" / "rasuwa_5w.xlsx"
if up is not None:
    data_bytes, source = up.getvalue(), up.name
elif default.exists():
    data_bytes, source = default.read_bytes(), "Rasuwa - UNICEF_WASH_NEPAL_5Ws_Data_Entry (built in)"
else:
    st.title("Rasuwa Flood Response – UNICEF WASH Nepal")
    st.info("⬅️ Upload the latest 5W Data Entry Excel file in the sidebar to see the dashboard. Your file stays private to your session; nothing is stored online.")
    st.stop()

try:
    df_all = load(data_bytes)
except Exception as e:  # noqa: BLE001
    st.error(f"Could not read this file as a 5W sheet ({e}). Please upload the 5W Data Entry workbook.")
    st.stop()

st.sidebar.caption(f"Data: **{source}** · {len(df_all)} entries")
st.sidebar.divider()
sel_pal = st.sidebar.multiselect("Palika", PALIKAS, default=PALIKAS)
statuses = sorted(df_all["status"].unique())
sel_status = st.sidebar.multiselect("Activity status", statuses, default=statuses)
drop_rep = st.sidebar.toggle("Leave out repeated entries", value=True,
                             help="Entries typed in twice (same Palika, ward, activity, description, date and numbers).")
show_empty = st.sidebar.toggle("Show activities with nobody reached yet", value=False)

df = df_all[df_all["palika"].isin(sel_pal) & df_all["status"].isin(sel_status)]
if drop_rep:
    df = df[~df["repeat"]]
n_rep = int(df_all["repeat"].sum())

# --------------------------------------------------------------------------- core numbers
mat = df.pivot_table(index="activity", columns="palika", values="people", aggfunc="sum", fill_value=0)
mat = mat.reindex(columns=[p for p in PALIKAS if p in sel_pal], fill_value=0)
if show_empty:
    mat = mat.reindex(sorted(set(mat.index) | set(ACTIVITIES), key=lambda a: (ACTIVITIES.index(a) if a in ACTIVITIES else 999)),
                      fill_value=0)
mat["Total"] = mat.sum(axis=1)
total_reach = mat["Total"].sum()
unique_est = mat.drop(columns="Total").max(axis=0).sum() if len(mat) else 0
hh = df["hh_reached"].sum()
acts_done = int((mat["Total"] > 0).sum())
top_act = mat["Total"].idxmax() if total_reach else "–"
pal_tot = mat.drop(columns="Total").sum().sort_values(ascending=False)

# --------------------------------------------------------------------------- header
st.title("Rasuwa Flood Response – UNICEF WASH Nepal")
st.caption("People reached by each WASH activity, by Palika · source: 5W Data Entry sheet")

kc = st.columns(4)
kpi(kc[0], "People reached", fmt(total_reach), "all activities added together")
kpi(kc[1], "Different people (at least)", fmt(unique_est), "biggest activity in each Palika")
kpi(kc[2], "Households reached", fmt(hh), "as reported")
kpi(kc[3], "Activities delivered", f"{acts_done} / {len(ACTIVITIES)}", "of the dropdown activities")

st.write("")
if total_reach:
    lead = pal_tot.index[0]
    st.markdown(
        f'<div class="story">📌 So far the WASH response has delivered <b>{acts_done} types of activity</b> across '
        f'<b>{len(sel_pal)} Palikas</b>, reaching at least <b>{fmt(unique_est)} different people</b>. '
        f'<b>{lead}</b> has the most activity reach ({fmt(pal_tot.iloc[0])}). '
        f'The activity reaching the most people is <b>{top_act}</b> ({fmt(mat.loc[top_act, "Total"])} people).</div>',
        unsafe_allow_html=True)

with st.expander("ℹ️ Why are there two people numbers?"):
    st.write("One distribution is often reported as several activities – for example a hygiene kit, a bucket and a jerrycan "
             "given to the same families. **People reached** adds every activity, so some people are counted more than once. "
             "**Different people (at least)** takes the biggest single activity in each Palika, which is a safe minimum.")

tabs = st.tabs(["📊 Activities × Palika", "🏘️ Palika progress", "🔎 One activity", "👧 Who was reached", "⚠️ Data check", "📋 Data"])

# --------------------------------------------------------------------------- tab 1
with tabs[0]:
    st.subheader("People reached by activity and Palika")
    show = mat[mat["Total"] > 0] if not show_empty else mat
    show = show.sort_values("Total", ascending=False) if not show_empty else show
    tbl = show.copy()
    tbl.insert(0, "Group", [group_of(a) for a in tbl.index])
    tbl.index.name = "Activity"
    tot_row = pd.DataFrame([["", *tbl.drop(columns="Group").sum().tolist()]], columns=tbl.columns, index=["TOTAL (sum of activities)"])
    tbl = pd.concat([tbl, tot_row])
    num_cols = [c for c in tbl.columns if c != "Group"]
    st.dataframe(
        tbl.style.format({c: lambda v: "–" if v == 0 else f"{v:,.0f}" for c in num_cols})
        .background_gradient(cmap="Blues", axis=None, subset=pd.IndexSlice[tbl.index[:-1], num_cols[:-1]])
        .set_properties(subset=["Total"], **{"font-weight": "bold"}),
        use_container_width=True, height=min(38 * (len(tbl) + 1), 720))
    st.download_button("⬇️ Download this table (CSV)", tbl.to_csv().encode(), "people_reached_by_activity_palika.csv")

    long = show.drop(columns="Total").reset_index().melt(id_vars="activity", var_name="Palika", value_name="People")
    long = long[long["People"] > 0]
    order = show[show["Total"] > 0].sort_values("Total").index.tolist()
    fig = px.bar(long, y="activity", x="People", color="Palika", orientation="h", color_discrete_map=PAL_COLORS,
                 category_orders={"activity": order[::-1], "Palika": PALIKAS})
    fig.update_layout(height=max(380, 30 * len(order) + 120), yaxis_title=None, xaxis_title="People reached",
                      legend=dict(orientation="h", y=1.04, x=0), margin=dict(l=10, r=10, t=30, b=10), bargap=0.25)
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------------------------------- tab 2
with tabs[1]:
    st.subheader("Progress in each Palika")
    cols = st.columns(len(sel_pal) or 1)
    for c, p in zip(cols, [p for p in PALIKAS if p in sel_pal]):
        d = df[df["palika"] == p]
        a = mat[p] if p in mat else pd.Series(dtype=float)
        top = a.idxmax() if a.sum() else "–"
        c.markdown(
            f'<div class="pal" style="background:{PAL_COLORS[p]}"><h4>{p}</h4>'
            f'<div class="big">{fmt(a.max() if len(a) else 0)}</div><div class="sm">different people (at least)</div><hr style="margin:8px 0;border-color:#ffffff55">'
            f'<div class="sm">👥 {fmt(a.sum())} activity reach<br>🏠 {fmt(d["hh_reached"].sum())} households<br>'
            f'✅ {int((a > 0).sum())} activities · {len(d)} entries<br>⭐ Top: {top}</div></div>', unsafe_allow_html=True)
    st.write("")
    g = df.groupby(["palika", "group"], as_index=False)["people"].sum()
    fig = px.bar(g, x="palika", y="people", color="group", color_discrete_map=GROUP_COLORS,
                 category_orders={"palika": PALIKAS}, labels={"palika": "", "people": "People reached", "group": "Activity group"},
                 title="People reached by Palika and type of activity")
    fig.update_layout(height=420, margin=dict(t=60, b=10))
    st.plotly_chart(fig, use_container_width=True)

    stc = df.groupby(["palika", "status"]).size().reset_index(name="Entries")
    fig2 = px.bar(stc, y="palika", x="Entries", color="status", orientation="h", category_orders={"palika": PALIKAS},
                  color_discrete_map={"Completed": "#2CA02C", "Ongoing": "#F2B705", "Planned": "#9CA3AF"},
                  title="Status of activities (number of entries)", labels={"palika": ""})
    fig2.update_layout(height=280, margin=dict(t=60, b=10))
    st.plotly_chart(fig2, use_container_width=True)


# --------------------------------------------------------------------------- tab 3
with tabs[2]:
    st.subheader("Look at one activity")
    acts = mat[mat["Total"] > 0].sort_values("Total", ascending=False).index.tolist()
    if acts:
        a = st.selectbox("Activity", acts)
        d = df[df["activity"] == a]
        c1, c2, c3 = st.columns(3)
        kpi(c1, "People reached", fmt(d["people"].sum()))
        kpi(c2, "Households reached", fmt(d["hh_reached"].sum()))
        kpi(c3, "Entries", fmt(len(d)), "rows in the 5W sheet")
        st.write("")
        w = d.groupby(["palika", "ward"], as_index=False)["people"].sum()
        w["Ward"] = "Ward " + w["ward"]
        fig = px.bar(w, x="palika", y="people", color="Ward", text="people", category_orders={"palika": PALIKAS},
                     labels={"palika": "", "people": "People reached"}, title=f"{a} – by Palika and ward")
        fig.update_traces(texttemplate="%{text:,}")
        fig.update_layout(height=420, margin=dict(t=60, b=10))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No people reached for the current filters.")

# --------------------------------------------------------------------------- tab 4
with tabs[3]:
    st.subheader("Who was reached")
    b = df.groupby("palika")[["girls", "boys", "women", "men", "pwd"]].sum().reindex([p for p in PALIKAS if p in sel_pal])
    b.columns = ["Girls (<18)", "Boys (<18)", "Women (18+)", "Men (18+)", "People with disabilities"]
    bl = b.drop(columns="People with disabilities").reset_index().melt(id_vars="palika", var_name="Group", value_name="People")
    fig = px.bar(bl, x="palika", y="People", color="Group", barmode="group",
                 color_discrete_sequence=["#F28E2B", "#4E79A7", "#E15759", "#59A14F"], labels={"palika": ""})
    fig.update_layout(height=400, margin=dict(t=30, b=10))
    st.plotly_chart(fig, use_container_width=True)
    b.loc["Total"] = b.sum()
    st.dataframe(b.style.format("{:,.0f}"), use_container_width=True)
    n_double = int(df["issue"].str.contains("counted twice").sum())
    if n_double:
        st.warning(f"In {n_double} entries Women + Men already equal the total, so girls and boys are counted twice here. "
                   "Treat this breakdown as a rough guide; the people-reached totals are not affected.")

# --------------------------------------------------------------------------- tab 5
with tabs[4]:
    st.subheader("Entries to check in the 5W sheet")
    st.write(f"**{n_rep} repeated entries** found" + (" – they are left out of all numbers." if drop_rep else " – currently **included** (see sidebar)."))
    iss = df_all[df_all["issue"] != ""].sort_values(["repeat", "sheet_row"], ascending=[False, True])
    iss = iss[["sheet_row", "palika", "ward", "activity", "people", "issue"]]
    iss.columns = ["Excel row", "Palika", "Ward", "Activity", "People reached", "What looks wrong"]
    st.dataframe(iss, use_container_width=True, hide_index=True, height=min(38 * (len(iss) + 1), 600))

# --------------------------------------------------------------------------- tab 6
with tabs[5]:
    st.subheader("Entries used (only the columns that matter)")
    out = df[["sheet_row", "palika", "ward", "activity", "status", "hh_reached", "people", "girls", "boys", "women", "men", "pwd"]].copy()
    out.columns = ["Excel row", "Palika", "Ward", "Activity", "Status", "Households", "People reached", "Girls", "Boys", "Women", "Men", "PWD"]
    st.dataframe(out, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download (CSV)", out.to_csv(index=False).encode(), "rasuwa_wash_entries.csv")

st.caption("Built from the UNICEF WASH 5W Data Entry template · upload a new file in the sidebar any time to refresh.")
