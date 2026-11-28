# Rasuwa Flood Response – UNICEF WASH Dashboard

Streamlit app showing **people reached by each WASH activity (column N of the 5W sheet), by Palika**
(Gosaikunda, Uttargaya, Kalika, Aamachhodingmo).

- Opens with the built-in Rasuwa 5W data (data/rasuwa_5w.xlsx). Upload a newer 5W `.xlsx` in the sidebar to refresh.
- Repeated entries (same Palika, ward, activity, description, date and numbers) are left out automatically.
- Tabs: Activities × Palika · Palika progress · One activity · Who was reached · Data check · Data

Run locally: `pip install -r requirements.txt && streamlit run app.py`

Deploy: share.streamlit.io → Create app → pick this repo → main file `app.py`.
