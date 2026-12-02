# Code extracted from the original redacted notebook for review.
# Grazioso Salvare Rescue-Dog Dashboard | Reynold Demesmin
from jupyter_dash import JupyterDash
import base64
import pandas as pd
import plotly.express as px
import dash_leaflet as dl
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output
from CRUD_Python_Module import AnimalShelter
JupyterDash.infer_jupyter_proxy_config()

USERNAME = "REDACTED_SET_LOCALLY"
PASSWORD = "REDACTED_SET_LOCALLY"
shelter = AnimalShelter(USERNAME, PASSWORD)

FILTER_QUERIES = {
    "water": {"animal_type": "Dog", "sex_upon_outcome": "Intact Female",
              "breed": {"$in": ["Labrador Retriever Mix", "Chesapeake Bay Retriever", "Newfoundland"]},
              "age_upon_outcome_in_weeks": {"$gte": 26, "$lte": 156}},
    "mountain": {"animal_type": "Dog", "sex_upon_outcome": "Intact Male",
                 "breed": {"$in": ["German Shepherd", "Alaskan Malamute", "Old English Sheepdog", "Siberian Husky", "Rottweiler"]},
                 "age_upon_outcome_in_weeks": {"$gte": 26, "$lte": 156}},
    "disaster": {"animal_type": "Dog", "sex_upon_outcome": "Intact Male",
                 "breed": {"$in": ["Doberman Pinscher", "German Shepherd", "Golden Retriever", "Bloodhound", "Rottweiler"]},
                 "age_upon_outcome_in_weeks": {"$gte": 20, "$lte": 300}},
    "reset": {}
}

def records_for(filter_type="reset"):
    records = shelter.read(FILTER_QUERIES.get(filter_type, {}))
    for record in records: record.pop("_id", None)
    return records

initial_records = records_for()
if not initial_records:
    raise RuntimeError("No AAC records returned. Verify MongoDB, aacuser credentials, and the data import.")
columns = [{"name": c.replace("_", " ").title(), "id": c, "selectable": True}
           for c in pd.DataFrame(initial_records).columns]
with open("Grazioso_Salvare_Logo.png", "rb") as image_file:
    logo = base64.b64encode(image_file.read()).decode()

app = JupyterDash("GraziosoSalvareDashboard")
app.layout = html.Div(style={"fontFamily": "Arial", "backgroundColor": "#f5f7fa", "padding": "18px"}, children=[
    html.Div(style={"display": "flex", "alignItems": "center", "gap": "20px"}, children=[
        html.A(html.Img(src=f"data:image/png;base64,{logo}", style={"height": "70px"}), href="https://www.snhu.edu", target="_blank"),
        html.Div([html.H1("Grazioso Salvare Rescue-Dog Dashboard", style={"color": "#8b0015", "marginBottom": "4px"}),
                  html.H3("Created by Reynold Demesmin | CS 340 Project Two", style={"marginTop": 0})])
    ]),
    html.Hr(),
    html.Label("Rescue specialization", style={"fontWeight": "bold"}),
    dcc.RadioItems(id="filter-type", value="reset", inline=True,
        options=[{"label": " Water Rescue", "value": "water"},
                 {"label": " Mountain or Wilderness Rescue", "value": "mountain"},
                 {"label": " Disaster or Individual Tracking", "value": "disaster"},
                 {"label": " Reset", "value": "reset"}],
        labelStyle={"marginRight": "24px", "padding": "10px 0"}),
    html.Div(id="record-count", style={"fontWeight": "bold", "color": "#374151", "marginBottom": "8px"}),
    dash_table.DataTable(id="datatable-id", columns=columns, data=initial_records,
        row_selectable="single", selected_rows=[0], selected_columns=[],
        page_action="native", page_size=5, sort_action="native", sort_mode="multi", filter_action="native",
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#8b0015", "color": "white", "fontWeight": "bold"},
        style_cell={"textAlign": "left", "minWidth": "120px", "maxWidth": "220px", "whiteSpace": "normal", "padding": "8px"}),
    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px", "marginTop": "18px"}, children=[
        dcc.Graph(id="breed-chart"), html.Div(id="map-id")
    ])
])

@app.callback(Output("datatable-id", "data"), Output("datatable-id", "selected_rows"),
              Output("record-count", "children"), Input("filter-type", "value"))
def update_dashboard(filter_type):
    records = records_for(filter_type)
    return records, ([0] if records else []), f"{len(records):,} matching animal records"

@app.callback(Output("breed-chart", "figure"), Input("datatable-id", "derived_virtual_data"))
def update_chart(view_data):
    dff = pd.DataFrame(view_data or [])
    if dff.empty or "breed" not in dff: return px.bar(title="No matching animals")
    counts = dff["breed"].value_counts().head(10).rename_axis("breed").reset_index(name="count")
    return px.bar(counts, x="count", y="breed", orientation="h", title="Top Breeds in Current Results",
                  color="count", color_continuous_scale=["#f8c8d0", "#8b0015"]).update_layout(yaxis={"categoryorder": "total ascending"})

@app.callback(Output("map-id", "children"), Input("datatable-id", "derived_virtual_data"),
              Input("datatable-id", "derived_virtual_selected_rows"))
def update_map(view_data, selected_rows):
    dff = pd.DataFrame(view_data or [])
    needed = {"location_lat", "location_long", "breed", "name"}
    if dff.empty or not needed.issubset(dff.columns): return html.P("No matching animal is available to map.")
    row = selected_rows[0] if selected_rows and selected_rows[0] < len(dff) else 0
    animal = dff.iloc[row]
    lat, lon = float(animal.location_lat), float(animal.location_long)
    name = "Unknown" if pd.isna(animal["name"]) else str(animal["name"])
    return dl.Map(center=[lat, lon], zoom=11, style={"height": "280px", "width": "100%"}, children=[
        dl.TileLayer(), dl.Marker(position=[lat, lon], children=[dl.Tooltip(str(animal.breed)),
        dl.Popup([html.H4(name), html.P(str(animal.breed))])])])

app.run_server(mode="inline", host="0.0.0.0", port=8050, debug=False, height=900)

