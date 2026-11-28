# Rasuwa Flood Response – UNICEF WASH Dashboard

Streamlit app showing **people reached by each WASH activity (column N of the 5W sheet), by Palika**
(Gosaikunda, Uttargaya, Kalika, Aamachhodingmo).

- Upload the latest 5W Data Entry `.xlsx` in the sidebar – the app reads the `5W_Data_Entry` sheet.
- Repeated entries (same Palika, ward, activity, description, date and numbers) are left out automatically.
- Tabs: Activities × Palika · Palika progress · One activity · Who was reached · Data check · Data

Run locally: `pip install -r requirements.txt && streamlit run app.py`

Deploy: share.streamlit.io → Create app → pick this repo → main file `app.py`.
