"""Standalone Dash dashboard. Start with python enhanced/dashboard.py."""
import math
from collections import Counter
from dash import Dash, Input, Output, dcc, html, dash_table
import dash_leaflet as dl
import plotly.graph_objects as go
from CRUD_Python_Module import AnimalShelter, DatabaseUnavailable
from filters import rescue_query

FIELDS = ["animal_id", "name", "animal_type", "breed", "sex_upon_outcome",
          "age_upon_outcome_in_weeks", "outcome_type", "location_lat", "location_long"]


def coordinates(record):
    try:
        raw_lat, raw_lon = record.get("location_lat"), record.get("location_long")
        if isinstance(raw_lat, bool) or isinstance(raw_lon, bool):
            return None
        lat, lon = float(raw_lat), float(raw_lon)
    except (ValueError, TypeError, OverflowError):
        return None
    if not math.isfinite(lat) or not math.isfinite(lon) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return [lat, lon]


def dashboard_data(shelter, selection):
    try:
        query = rescue_query(selection)
        summary = shelter.rescue_summary(selection)
        projection = dict.fromkeys(FIELDS, 1)
        projection["_id"] = 0
        records = shelter.read(query, projection)
        if sum(group["count"] for group in summary) != len(records):
            return [], [], "The totals changed while loading. Refresh to retrieve current results."
        if not records:
            return [], [], "No animals match this selection."
        return records, summary, f"{len(records):,} matching animal records"
    except ValueError:
        return [], [], "Select a listed rescue specialization."
    except DatabaseUnavailable:
        return [], [], "Database request failed. Check the connection and account permissions."


def create_app(shelter):
    app = Dash(__name__)
    app.layout = html.Div(style={"fontFamily": "Arial", "padding": "24px"}, children=[
        html.H1("Grazioso Salvare Rescue Dashboard"),
        html.P("Reynold Demesmin | CS 499 database enhancement"),
        dcc.RadioItems(id="selection", value="reset", inline=True, options=[
            {"label": label, "value": value} for label, value in [
                ("All animals", "reset"), ("Water rescue", "water"),
                ("Mountain rescue", "mountain"), ("Disaster rescue", "disaster")]]),
        html.Button("Refresh results", id="refresh", n_clicks=0),
        html.P(id="status", role="status"),
        html.H2("Animal and outcome summary"),
        html.P("Summary uses the rescue selection above. Table filters apply to the animal table and breed chart."),
        dash_table.DataTable(id="summary", columns=[
            {"name": name, "id": key} for name, key in [
                ("Animal type", "animal_type"), ("Outcome", "outcome_type"), ("Count", "count")]]),
        html.H2("Matching animals"),
        dash_table.DataTable(id="animals", columns=[
            {"name": f.replace("_", " ").title(), "id": f} for f in FIELDS],
            page_size=10, sort_action="native", filter_action="native",
            row_selectable="single", selected_rows=[], style_table={"overflowX": "auto"}),
        dcc.Graph(id="breeds"), html.Div(id="map")
    ])

    @app.callback(Output("animals", "data"), Output("summary", "data"),
                  Output("status", "children"), Output("animals", "selected_rows"),
                  Input("selection", "value"), Input("refresh", "n_clicks"))
    def refresh(selection, _clicks):
        records, summary, status = dashboard_data(shelter, selection)
        return records, summary, status, []

    @app.callback(Output("breeds", "figure"), Input("animals", "derived_virtual_data"))
    def chart(records):
        counts = Counter(str(row.get("breed") or "Unknown") for row in (records or []))
        top = counts.most_common(10)
        return go.Figure(go.Bar(x=[x[1] for x in top], y=[x[0] for x in top],
                               orientation="h")).update_layout(title="Top breeds in table results")

    @app.callback(Output("map", "children"), Input("animals", "derived_virtual_data"),
                  Input("animals", "derived_virtual_selected_rows"))
    def animal_map(records, selected):
        if not records:
            return html.P("No matching animal is available to map.")
        index = selected[0] if selected else 0
        if not isinstance(index, int) or index < 0 or index >= len(records):
            return html.P("Select an animal to view its location.")
        animal = records[index]
        point = coordinates(animal)
        if point is None:
            return html.P("This animal has no valid location.")
        return dl.Map(center=point, zoom=11, style={"height": "300px"}, children=[
            dl.TileLayer(), dl.Marker(position=point, children=[
                dl.Tooltip(str(animal.get("breed") or "Unknown")),
                dl.Popup(str(animal.get("name") or "Unknown"))])])
    return app


if __name__ == "__main__":
    try:
        shelter = AnimalShelter.from_environment()
    except (ValueError, TypeError):
        raise SystemExit("Set the MongoDB connection environment variables listed in README.md.") from None
    try:
        create_app(shelter).run(host="127.0.0.1", port=8050, debug=False)
    finally:
        shelter.close()
