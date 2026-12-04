# Rasuwa Flood Response – UNICEF WASH Dashboard

Streamlit app showing **people reached by each WASH activity (column N of the 5W sheet), by Palika**
(Gosaikunda, Uttargaya, Kalika, Aamachhodingmo).

- Opens with the built-in Rasuwa 5W data (data/rasuwa_5w.xlsx). Upload a newer 5W `.xlsx` in the sidebar to refresh.
- Repeated entries (same Palika, ward, activity, description, date and numbers) are left out automatically.
- Tabs: Activities × Palika · Palika progress · One activity · Who was reached · Data check · Data

Run locally: `pip install -r requirements.txt && streamlit run app.py`

Deploy: share.streamlit.io → Create app → pick this repo → main file `app.py`.

## Weekly update
- *This week* = new or changed since the last weekly report: the dashboard compares today's 5W with
  `data/rasuwa_5w_last_report.xlsx` (date in `data/last_report_date.txt`), so late entries are included.
  You can switch to "By activity start date" on the page.
- **Weekly WASH Result Update by Palika** reproduces the cluster sheet (water, sanitation, hygiene promotion,
  capacity building × Palika, this week / cumulative / verification) with remarks written from the 5W, and downloads to Excel.
- After sending the weekly update: copy the current 5W to `data/rasuwa_5w_last_report.xlsx` and put the date in
  `data/last_report_date.txt`.

## Counting rules (Dec 2026)
- Water access leaves out buckets/jerrycans (EW4); water-quality testing counts only when E. coli was not found or the site was chlorinated.
- Sanitation = toilets, latrines, handwashing, bathing (ES); environmental cleaning (EN) is reported separately.
- Children = girls + boys from sanitation and hygiene activities, not water-scheme populations.
- WASH supplies = hygiene supplies + household water treatment; buckets are not added.
- Rows with total people reached = 0 are not counted, even if the breakdown is filled.
