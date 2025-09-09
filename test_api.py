import streamlit as st
import pandas as pd
import json
import folium
import requests
import plotly.express as px
import plotly.graph_objects as go
from streamlit_folium import st_folium
from datetime import datetime, timedelta
import time
import numpy as np
import os
from xml.etree import ElementTree as ET

# Import your API functions
def fetch_usgs_earthquakes(limit=100):
    """
    Fetch latest earthquake data from USGS API.
    """
    try:
        url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
        response = requests.get(url, timeout=10).json()
        disasters = []
        for feature in response.get("features", [])[:limit]:
            props = feature.get("properties", {})
            geo = feature.get("geometry", {})
            disasters.append({
                "title": props.get("title", "Unknown Event"),
                "type": "earthquake",
                "magnitude": props.get("mag", "N/A"),
                "latitude": geo["coordinates"][1] if geo.get("coordinates") else None,
                "longitude": geo["coordinates"][0] if geo.get("coordinates") else None,
                "date": pd.to_datetime(props.get("time", 0), unit="ms").strftime("%Y-%m-%d") if props.get("time") else "Unknown",
                "time": pd.to_datetime(props.get("time", 0), unit="ms").strftime("%Y-%m-%d %H:%M:%S") if props.get("time") else "Unknown",
                "depth": geo["coordinates"][2] if geo.get("coordinates") and len(geo["coordinates"]) > 2 else "N/A",
                "source": "USGS"
            })
        return disasters
    except Exception as e:
        st.sidebar.error(f"Error fetching USGS data: {str(e)}")
        return []

def fetch_reliefweb_disasters(limit=50):
    """
    Fetch general disaster data from ReliefWeb API.
    """
    try:
        url = f"https://api.reliefweb.int/v1/disasters?appname=disaster-dashboard&limit={limit}"
        response = requests.get(url, timeout=15).json()
        disasters = []
        for item in response.get("data", []):
            fields = item.get("fields", {})
            disasters.append({
                "title": fields.get("name", "Unknown Event"),
                "type": fields.get("type", ["Unknown"])[0] if isinstance(fields.get("type"), list) and fields.get("type") else "Unknown",
                "magnitude": "N/A",
                "latitude": None,
                "longitude": None,
                "date": fields.get("date", {}).get("created", "Unknown"),
                "time": fields.get("date", {}).get("created", "Unknown"),
                "source": "ReliefWeb"
            })
        return disasters
    except Exception as e:
        st.sidebar.error(f"Error fetching ReliefWeb data: {str(e)}")
        return []

def fetch_gdacs_alerts(limit=50):
    """
    Fetch disaster alerts from GDACS (Global Disaster Alert and Coordination System).
    """
    try:
        url = "https://www.gdacs.org/xml/rss.xml"  # RSS feed
        response = requests.get(url, timeout=15)
        root = ET.fromstring(response.content)

        disasters = []
        for item in root.findall(".//item")[:limit]:
            title = item.find("title").text if item.find("title") is not None else "Unknown"
            pub_date = item.find("pubDate").text if item.find("pubDate") is not None else "Unknown"
            description = item.find("description").text if item.find("description") is not None else "Unknown"
            
            # Try to extract disaster type from description
            disaster_type = "alert"
            if "earthquake" in description.lower():
                disaster_type = "earthquake"
            elif "flood" in description.lower():
                disaster_type = "flood"
            elif "cyclone" in description.lower() or "hurricane" in description.lower():
                disaster_type = "cyclone"
            elif "drought" in description.lower():
                disaster_type = "drought"
            elif "wildfire" in description.lower():
                disaster_type = "wildfire"
            elif "tsunami" in description.lower():
                disaster_type = "tsunami"

            disasters.append({
                "title": title,
                "type": disaster_type,
                "magnitude": "N/A",
                "latitude": None,
                "longitude": None,
                "date": pub_date,
                "time": pub_date,
                "source": "GDACS"
            })
        return disasters
    except Exception as e:
        st.sidebar.error(f"Error fetching GDACS data: {str(e)}")
        return []

def get_disaster_data(sources=None, limit=50):
    """
    Master function to fetch data from selected sources.
    :param sources: List of sources e.g. ["usgs", "reliefweb", "gdacs"]
    :param limit: Number of records to fetch per source
    """
    if sources is None:
        sources = ["usgs", "reliefweb", "gdacs"]

    all_data = []

    if "usgs" in sources:
        with st.spinner("🌋 Fetching USGS earthquake data..."):
            all_data.extend(fetch_usgs_earthquakes(limit))

    if "reliefweb" in sources:
        with st.spinner("🆘 Fetching ReliefWeb disaster data..."):
            all_data.extend(fetch_reliefweb_disasters(limit))

    if "gdacs" in sources:
        with st.spinner("🚨 Fetching GDACS alerts..."):
            all_data.extend(fetch_gdacs_alerts(limit))

    return all_data

# Custom CSS for styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
        background: linear-gradient(135deg, #1E88E5, #0D47A1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: bold;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    .sub-header {
        font-size: 1.8rem;
        color: #0D47A1;
        border-bottom: 3px solid #64B5F6;
        padding-bottom: 0.3rem;
        margin-top: 1.5rem;
        background: linear-gradient(135deg, #0D47A1, #1E88E5);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: bold;
    }
    .metric-card {
        background: linear-gradient(135deg, #E3F2FD, #BBDEFB);
        padding: 1.5rem;
        border-radius: 1rem;
        box-shadow: 0 6px 12px rgba(0, 0, 0, 0.15);
        margin-bottom: 1.5rem;
        text-align: center;
        border: 1px solid #90CAF9;
        transition: transform 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
    }
    .warning-box {
        background: linear-gradient(135deg, #FFEBEE, #FFCDD2);
        padding: 1.2rem;
        border-radius: 1rem;
        border-left: 6px solid #F44336;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 8px rgba(244, 67, 54, 0.2);
        font-weight: bold;
    }
    .info-box {
        background: linear-gradient(135deg, #E8F5E9, #C8E6C9);
        padding: 1.2rem;
        border-radius: 1rem;
        border-left: 6px solid #4CAF50;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 8px rgba(76, 175, 80, 0.2);
    }
    .stButton>button {
        background: linear-gradient(135deg, #1E88E5, #0D47A1);
        color: white;
        border-radius: 0.8rem;
        border: none;
        padding: 0.7rem 1.5rem;
        font-weight: bold;
        box-shadow: 0 4px 8px rgba(30, 136, 229, 0.3);
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background: linear-gradient(135deg, #0D47A1, #1E88E5);
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(30, 136, 229, 0.4);
    }
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #f0f2f6 0%, #e6e9ef 100%);
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background: linear-gradient(135deg, #E3F2FD, #BBDEFB);
        border-radius: 8px 8px 0 0;
        padding: 10px 16px;
        border: 1px solid #90CAF9;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #1E88E5, #0D47A1);
        color: white;
    }
    .footer {
        text-align: center;
        padding: 1.5rem;
        margin-top: 2rem;
        background: linear-gradient(135deg, #E3F2FD, #BBDEFB);
        border-radius: 1rem;
        box-shadow: 0 -4px 8px rgba(0, 0, 0, 0.1);
    }
</style>
""", unsafe_allow_html=True)

# Function to get latitude and longitude from a location name
def get_coordinates(location):
    url = f"https://nominatim.openstreetmap.org/search?q={location}&format=json"
    headers = {'User-Agent': 'DisasterDashboard/1.0 (contact@example.com)'}
    try:
        response = requests.get(url, headers=headers, timeout=10).json()
        if response:
            return float(response[0]["lat"]), float(response[0]["lon"])
        return None, None
    except:
        return None, None

# Get user location via IP (approximate)
def get_user_location():
    try:
        response = requests.get("https://ipinfo.io/json", timeout=5).json()
        lat, lon = map(float, response["loc"].split(","))
        city = response.get("city", "Unknown")
        country = response.get("country", "Unknown")
        return lat, lon, city, country
    except:
        return None, None, "Unknown", "Unknown"

# Title with custom styling
st.markdown('<h1 class="main-header">🌍 Real-Time Disaster Data Dashboard</h1>', unsafe_allow_html=True)

# Sidebar Filters with improved UI
st.sidebar.header("🔍 Filter Options")

# Data source selection
st.sidebar.subheader("Data Sources")
usgs_data = st.sidebar.checkbox("USGS Earthquakes", value=True)
reliefweb_data = st.sidebar.checkbox("ReliefWeb Disasters", value=True)
gdacs_data = st.sidebar.checkbox("GDACS Alerts", value=True)

sources = []
if usgs_data:
    sources.append("usgs")
if reliefweb_data:
    sources.append("reliefweb")
if gdacs_data:
    sources.append("gdacs")

# Disaster type filter
st.sidebar.subheader("Disaster Types")
disaster_types = st.sidebar.multiselect(
    "Select Disaster Types", 
    ["earthquake", "flood", "cyclone", "drought", "wildfire", "tsunami", "alert", "Unknown"],
    default=["earthquake", "flood", "cyclone", "drought", "wildfire", "tsunami", "alert"],
    help="Choose which disaster types to display"
)

# Date filter
st.sidebar.subheader("Date Range")
date_range = st.sidebar.date_input(
    "Select Date Range", 
    [datetime.now() - timedelta(days=7), datetime.now()],
    help="Filter disasters by date range"
)
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = None, None

# Magnitude filter
st.sidebar.subheader("Magnitude")
mag_range = st.sidebar.slider(
    "Magnitude Range", 
    min_value=0.0, 
    max_value=10.0, 
    value=(0.0, 10.0),
    help="Filter by disaster magnitude"
)

# Fetch data from APIs
disaster_data = []
if sources:
    disaster_data = get_disaster_data(sources=sources, limit=50)

# Load local disaster data if available
try:
    with open("disaster_data.json", "r") as f:
        local_data = json.load(f)
        disaster_data.extend(local_data)
except FileNotFoundError:
    st.sidebar.warning("⚠️ Local disaster data file not found!")

# Fetch missing coordinates with progress
if st.sidebar.checkbox("Geocode missing locations", value=True) and disaster_data:
    progress_bar = st.sidebar.progress(0)
    status_text = st.sidebar.empty()
    
    events_needing_geocoding = [i for i, event in enumerate(disaster_data) if not event.get("latitude") or not event.get("longitude")]
    
    for idx, event_idx in enumerate(events_needing_geocoding):
        event = disaster_data[event_idx]
        status_text.text(f"Geocoding {idx+1}/{len(events_needing_geocoding)}: {event.get('title', 'Unknown')}")
        lat, lon = get_coordinates(event.get("location", event.get("title", "")))
        if lat and lon:
            event["latitude"] = lat
            event["longitude"] = lon
        progress_bar.progress((idx + 1) / len(events_needing_geocoding))
        time.sleep(0.1)  # Be respectful to the geocoding service
    
    progress_bar.empty()
    status_text.empty()

# Save updated data
if disaster_data:
    with open("updated_disaster_data.json", "w") as f:
        json.dump(disaster_data, f, indent=4)

# Apply Filters
filtered_data = [
    event for event in disaster_data
    if event.get("type", "Unknown") in disaster_types and 
    (start_date is None or (event.get("date", "") and pd.to_datetime(event.get("date", ""), errors='coerce') >= pd.to_datetime(start_date))) and
    (end_date is None or (event.get("date", "") and pd.to_datetime(event.get("date", ""), errors='coerce') <= pd.to_datetime(end_date))) and
    (event.get("magnitude") == "N/A" or 
     (isinstance(event.get("magnitude"), (float, int)) and 
      mag_range[0] <= event["magnitude"] <= mag_range[1]))
]

# Notification for high-magnitude disasters
high_mag = [event for event in filtered_data if event.get("magnitude") != "N/A" and isinstance(event.get("magnitude"), (float, int)) and event["magnitude"] >= 5]
if high_mag:
    st.markdown(f'<div class="warning-box">🚨 Alert: {len(high_mag)} high-magnitude disasters (≥5.0) detected!</div>', unsafe_allow_html=True)

# Get user location for personalized experience
user_lat, user_lon, user_city, user_country = get_user_location()
if user_lat and user_lon:
    st.sidebar.success(f"📍 Your location: {user_city}, {user_country}")

# Summary metrics with cards
st.markdown('<div class="sub-header">📊 Dashboard Summary</div>', unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.metric("Total Disasters", len(filtered_data), help="Total number of disasters in the selected filters")
    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    magnitudes = [event.get("magnitude") for event in filtered_data if event.get("magnitude") != "N/A" and isinstance(event.get("magnitude"), (float, int))]
    if magnitudes:
        avg_mag = sum(magnitudes)/len(magnitudes)
        st.metric("Average Magnitude", f"{avg_mag:.2f}", help="Average magnitude of all disasters")
    else:
        st.metric("Average Magnitude", "N/A")
    st.markdown('</div>', unsafe_allow_html=True)

with col3:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    st.metric("High Magnitude Events", len(high_mag), help="Number of disasters with magnitude ≥ 5.0")
    st.markdown('</div>', unsafe_allow_html=True)

with col4:
    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
    unique_types = len(set(event.get("type", "Unknown") for event in filtered_data))
    st.metric("Disaster Types", unique_types, help="Number of different disaster types")
    st.markdown('</div>', unsafe_allow_html=True)

# Data source breakdown
if filtered_data:
    source_counts = {}
    for event in filtered_data:
        source = event.get("source", "Unknown")
        source_counts[source] = source_counts.get(source, 0) + 1
    
    st.markdown("**Data Sources:** " + ", ".join([f"{k}: {v}" for k, v in source_counts.items()]))

# Display Data Table with improved UI
st.markdown('<div class="sub-header">📋 Disaster Data</div>', unsafe_allow_html=True)

if filtered_data:
    df = pd.DataFrame(filtered_data)
    
    # Add a search box
    search_query = st.text_input("🔍 Search events...", "")
    if search_query:
        df = df[df.apply(lambda row: row.astype(str).str.contains(search_query, case=False).any(), axis=1)]
    
    # Show the dataframe with improved styling
    st.dataframe(
        df.style.highlight_max(axis=0, color='#FFEBEE')
              .highlight_min(axis=0, color='#E8F5E9'),
        use_container_width=True,
        height=300
    )

    # Download button
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Data as CSV", 
        data=csv, 
        file_name="filtered_disasters.csv", 
        mime="text/csv",
        help="Download the filtered disaster data as a CSV file"
    )
else:
    st.markdown('<div class="info-box">⚠️ No disasters match the selected filters.</div>', unsafe_allow_html=True)

# Charts section
if filtered_data:
    st.markdown('<div class="sub-header">📈 Data Visualization</div>', unsafe_allow_html=True)
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Magnitude Analysis", "Timeline", "Geographic Distribution", "3D Visualization"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            # Bar Chart for Frequency
            df_counts = pd.DataFrame(pd.Series([event.get("type", "Unknown") for event in filtered_data]).value_counts(), columns=["Count"])
            df_counts.reset_index(inplace=True)
            df_counts.columns = ["Disaster Type", "Count"]
            fig_bar = px.bar(
                df_counts, 
                x="Disaster Type", 
                y="Count", 
                color="Disaster Type", 
                title="Disaster Occurrences by Type",
                color_discrete_sequence=px.colors.qualitative.Bold
            )
            fig_bar.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                height=400
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        
        with col2:
            # Pie Chart
            fig_pie = px.pie(
                df_counts, 
                values="Count", 
                names="Disaster Type", 
                title="Disaster Distribution",
                color_discrete_sequence=px.colors.qualitative.Bold,
                hole=0.3
            )
            fig_pie.update_layout(height=400)
            st.plotly_chart(fig_pie, use_container_width=True)
    
    with tab2:
        col1, col2 = st.columns(2)
        
        with col1:
            # Magnitude distribution histogram
            mag_values = [event.get("magnitude") for event in filtered_data if event.get("magnitude") != "N/A" and isinstance(event.get("magnitude"), (float, int))]
            if mag_values:
                fig_hist = px.histogram(
                    x=mag_values, 
                    nbins=20,
                    title="Magnitude Distribution",
                    labels={"x": "Magnitude", "y": "Frequency"},
                    color_discrete_sequence=['#1E88E5']
                )
                fig_hist.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    height=400
                )
                st.plotly_chart(fig_hist, use_container_width=True)
            else:
                st.info("No magnitude data available for histogram.")
        
        with col2:
            # Box plot of magnitudes by type
            mag_type_data = []
            for event in filtered_data:
                if event.get("magnitude") != "N/A" and isinstance(event.get("magnitude"), (float, int)):
                    mag_type_data.append({
                        "Type": event.get("type", "Unknown"),
                        "Magnitude": event.get("magnitude")
                    })
            
            if mag_type_data:
                df_mag_type = pd.DataFrame(mag_type_data)
                fig_box = px.box(
                    df_mag_type, 
                    x="Type", 
                    y="Magnitude", 
                    color="Type",
                    title="Magnitude Distribution by Disaster Type",
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
                fig_box.update_layout(
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    height=400
                )
                st.plotly_chart(fig_box, use_container_width=True)
            else:
                st.info("No magnitude data available for box plot.")
    
    with tab3:
        # Timeline chart - FIXED: Handle negative magnitude values
        timeline_data = []
        for event in filtered_data:
            if 'time' in event and event['time'] != 'Unknown':
                try:
                    event_time = pd.to_datetime(event['time'], errors='coerce')
                    if pd.notna(event_time):
                        magnitude = event.get('magnitude', 0)
                        # Ensure magnitude is non-negative for size parameter
                        if isinstance(magnitude, (int, float)) and magnitude < 0:
                            magnitude = 0
                        timeline_data.append({
                            'Disaster': event.get('title', 'Unknown'),
                            'Type': event.get('type', 'Unknown'),
                            'Time': event_time,
                            'Magnitude': magnitude
                        })
                except:
                    continue
        
        if timeline_data:
            timeline_df = pd.DataFrame(timeline_data)
            timeline_df = timeline_df.sort_values('Time')
            
            # Create a custom size array that ensures all values are non-negative
            size_values = timeline_df['Magnitude'].apply(lambda x: max(x, 0) if isinstance(x, (int, float)) else 0)
            
            fig_timeline = px.scatter(
                timeline_df,
                x='Time',
                y='Magnitude',
                color='Type',
                size=size_values,  # Use the corrected size values
                hover_name='Disaster',
                title='Disaster Timeline',
                color_discrete_sequence=px.colors.qualitative.Bold
            )
            fig_timeline.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                height=500
            )
            st.plotly_chart(fig_timeline, use_container_width=True)
            
            # Add a line chart showing cumulative disasters over time
            timeline_df['Cumulative'] = range(1, len(timeline_df) + 1)
            fig_cumulative = px.line(
                timeline_df,
                x='Time',
                y='Cumulative',
                title='Cumulative Disasters Over Time',
                color_discrete_sequence=['#FF6B6B']
            )
            fig_cumulative.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                height=300
            )
            st.plotly_chart(fig_cumulative, use_container_width=True)
        else:
            st.info("No timeline data available.")
    
    with tab4:
        # Heatmap of disaster density
        lats = [event.get("latitude") for event in filtered_data if event.get("latitude")]
        lons = [event.get("longitude") for event in filtered_data if event.get("longitude")]
        
        if lats and lons:
            fig_density = px.density_mapbox(
                lat=lats,
                lon=lons,
                radius=10,
                zoom=1,
                height=600,
                title="Disaster Density Heatmap",
                mapbox_style="stamen-terrain"
            )
            st.plotly_chart(fig_density, use_container_width=True)
        else:
            st.info("No location data available for heatmap.")
    
    with tab5:
        # 3D scatter plot of disasters
        mag_values = [event.get("magnitude") for event in filtered_data if event.get("magnitude") != "N/A" and isinstance(event.get("magnitude"), (float, int))]
        lats = [event.get("latitude") for event in filtered_data if event.get("latitude")]
        lons = [event.get("longitude") for event in filtered_data if event.get("longitude")]
        types = [event.get("type", "Unknown") for event in filtered_data]
        
        if mag_values and lats and lons and len(mag_values) == len(lats) == len(lons) == len(types):
            fig_3d = px.scatter_3d(
                x=lons,
                y=lats,
                z=mag_values,
                color=types,
                title="3D Disaster Visualization (Longitude, Latitude, Magnitude)",
                labels={"x": "Longitude", "y": "Latitude", "z": "Magnitude"},
                height=600
            )
            st.plotly_chart(fig_3d, use_container_width=True)
        else:
            st.info("Insufficient data for 3D visualization.")

# Map Display with improved UI - FIXED
st.markdown('<div class="sub-header">🗺️ Interactive Map</div>', unsafe_allow_html=True)

# Check if we have valid data for the map
map_data = [event for event in filtered_data if event.get("latitude") is not None and event.get("longitude") is not None]

if map_data:
    # Calculate center of map based on available data
    avg_lat = sum(event["latitude"] for event in map_data) / len(map_data)
    avg_lon = sum(event["longitude"] for event in map_data) / len(map_data)
    
    # Create a base map
    m = folium.Map(location=[avg_lat, avg_lon], zoom_start=2, tiles='CartoDB positron')
    
    # Define disaster colors
    disaster_colors = {
        "earthquake": "red",
        "flood": "blue",
        "cyclone": "green",
        "drought": "orange",
        "wildfire": "purple",
        "tsunami": "darkblue",
        "alert": "gray",
        "unknown": "gray"
    }
    
    # Add markers for each disaster
    for event in map_data:
        event_type = event.get("type", "unknown").lower()
        marker_color = disaster_colors.get(event_type, "gray")
        
        # Create custom icon based on disaster type
        icon_type = "exclamation-triangle" if event_type == "earthquake" else "fire" if event_type == "wildfire" else "tint" if event_type == "flood" else "cloud" if event_type == "cyclone" else "sun" if event_type == "drought" else "water" if event_type == "tsunami" else "info-sign"
        
        # Create popup content
        popup_content = f"""
        <div style="min-width: 200px;">
            <h4 style="color: {marker_color}; margin-bottom: 5px;">{event.get('title', 'Unknown')}</h4>
            <p><strong>Type:</strong> {event.get('type', 'Unknown')}</p>
            <p><strong>Magnitude:</strong> {event.get('magnitude', 'N/A')}</p>
            <p><strong>Date:</strong> {event.get('date', 'Unknown')}</p>
            <p><strong>Source:</strong> {event.get('source', 'Unknown')}</p>
        </div>
        """
        
        folium.Marker(
            location=[event["latitude"], event["longitude"]],
            popup=folium.Popup(popup_content, max_width=300),
            icon=folium.Icon(color=marker_color, icon=icon_type, prefix='fa')
        ).add_to(m)
    
    # Show user location
    if user_lat and user_lon:
        folium.Marker(
            location=[user_lat, user_lon],
            popup="📍 Your approximate location",
            icon=folium.Icon(color="cadetblue", icon="user", prefix='fa')
        ).add_to(m)
        
        # Add a circle to show approximate accuracy
        folium.Circle(
            location=[user_lat, user_lon],
            radius=50000,  # 50km radius
            color="#3186cc",
            fill=True,
            fillColor="#3186cc"
        ).add_to(m)

    # Display the map
    st_folium(m, width=800, height=500)
else:
    st.markdown('<div class="info-box">🌍 No map data available. Check if your data contains valid latitude and longitude values.</div>', unsafe_allow_html=True)

# Add a footer
if os.path.exists("updated_disaster_data.json"):
    last_modified = os.path.getmtime("updated_disaster_data.json")
    last_updated_time = datetime.fromtimestamp(last_modified).strftime("%Y-%m-%d %H:%M:%S")
else:
    last_updated_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

st.markdown(f"""
<div class="footer">
    <p>Disaster Data Dashboard • Data sources: USGS, ReliefWeb, GDACS • 
    <a href="https://github.com/yourusername/disaster-dashboard" target="_blank">GitHub Repository</a></p>
    <p>Data last updated: {last_updated_time}</p>
</div>
""", unsafe_allow_html=True)

# Add auto-refresh option
if st.sidebar.checkbox("Auto-refresh data (every 5 minutes)", value=False):
    st.sidebar.write("Next refresh:", (datetime.now() + timedelta(minutes=5)).strftime("%H:%M:%S"))
    time.sleep(300)
    st.experimental_rerun()

# Add a fun fact or tip
st.sidebar.markdown("---")
fun_facts = [
    "Did you know? The largest recorded earthquake was in Chile in 1960, with a magnitude of 9.5.",
    "Tip: Use the heatmap to identify disaster-prone areas around the world.",
    "Fun fact: About 500,000 detectable earthquakes occur each year, but only about 100,000 can be felt.",
    "GDACS provides real-time alerts about disasters worldwide for humanitarian response.",
    "ReliefWeb is a humanitarian information service provided by the United Nations."
]
st.sidebar.info(np.random.choice(fun_facts))