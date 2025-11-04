import streamlit as st
import requests
import socket
import re
import csv
from io import StringIO
import folium
from streamlit_folium import st_folium
import logging

# -----------------------------
# Configuration & Setup
# -----------------------------
st.set_page_config(
    page_title="IP Geolocator",
    page_icon="🌍",
    layout="centered",
    initial_sidebar_state="expanded"
)

logging.basicConfig(level=logging.INFO)

# Cache results for 1 hour
@st.cache_data(ttl=3600, show_spinner="Fetching geolocation data...")
def get_geolocation(ip):
    if not is_valid_ip(ip.strip()):
        return {"error": "Invalid IP or hostname."}

    url = f"https://ipinfo.io/{ip.strip()}/json"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        loc = data.get("loc", "0,0")
        lat, lon = loc.split(",") if "," in loc else ("0", "0")

        return {
            "ip": data.get("ip", "N/A"),
            "city": data.get("city", "N/A"),
            "region": data.get("region", "N/A"),
            "country": data.get("country", "N/A"),
            "loc": loc,
            "lat": float(lat),
            "lon": float(lon),
            "org": data.get("org", "N/A"),
            "postal": data.get("postal", "N/A"),
            "timezone": data.get("timezone", "N/A"),
        }
    except Exception as e:
        logging.error(f"Error for {ip}: {e}")
        return {"error": str(e)}


def is_valid_ip(ip):
    ip = ip.strip()
    # IPv4
    ipv4 = r'^(\d{1,3}\.){3}\d{1,3}$'
    if re.match(ipv4, ip):
        return all(0 <= int(x) <= 255 for x in ip.split('.'))
    # IPv6 (basic)
    ipv6 = r'^([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$'
    if re.match(ipv6, ip):
        return True
    # Hostname
    try:
        socket.gethostbyname(ip)
        return True
    except:
        return False


# -----------------------------
# Sidebar: Info & API
# -----------------------------
with st.sidebar:
    st.header("🌍 IP Geolocator")
    st.markdown("""
    **Open-source tool** to lookup geolocation of IP addresses or hostnames.
    
    Powered by [ipinfo.io](https://ipinfo.io) (free tier).
    """)
    st.info("**API Endpoint** (for devs):\n"
            "`GET /?ip=8.8.8.8` → JSON response")

    st.markdown("---")
    st.markdown("### How to Use")
    st.markdown("""
    1. Enter one or more IPs (comma-separated)
    2. Click **Lookup**
    3. View map & export CSV
    """)

    st.markdown("---")
    st.caption("Made with ❤️ using Streamlit • Open Source (MIT)")

# -----------------------------
# Main App
# -----------------------------
st.title("🌐 IP Geolocation Lookup")
st.markdown("Enter IP addresses or hostnames (comma-separated) to get location data.")

# Get user's public IP (fallback for local dev)
@st.cache_data(ttl=300)
def get_user_ip():
    try:
        return requests.get("https://api.ipify.org").text
    except:
        return "8.8.8.8"  # fallback

user_ip = get_user_ip()

col1, col2 = st.columns([3, 1])
with col1:
    ip_input = st.text_input(
        "Enter IP(s) or hostname(s)",
        placeholder="e.g., 8.8.8.8, google.com, 2001:4860:4860::8888",
        help="Separate multiple entries with commas"
    )
with col2:
    st.markdown("<br>", unsafe_allow_html=True)  # spacing
    if st.button("🧭 Use My IP", use_container_width=True):
        ip_input = user_ip

if st.button("🔍 Lookup", type="primary", use_container_width=True):
    if not ip_input.strip():
        st.error("Please enter at least one IP address or hostname.")
    else:
        ips = [ip.strip() for ip in ip_input.split(",") if ip.strip()]
        results = []
        errors = []

        with st.spinner(f"Looking up {len(ips)} address(es)..."):
            for ip in ips:
                result = get_geolocation(ip)
                if "error" in result:
                    errors.append(f"**{ip}**: {result['error']}")
                else:
                    results.append(result)

        # -----------------------------
        # Display Results
        # -----------------------------
        if results:
            st.success(f"Found data for {len(results)} address(es)")

            # Data Table
            df = __import__('pandas').DataFrame(results)
            st.dataframe(df.drop(columns=["lat", "lon"]), use_container_width=True)

            # Map (first valid location)
            valid_locs = [r for r in results if r["lat"] != 0 and r["lon"] != 0]
            if valid_locs:
                first = valid_locs[0]
                m = folium.Map(location=[first["lat"], first["lon"]], zoom_start=10)
                for r in valid_locs:
                    folium.Marker(
                        [r["lat"], r["lon"]],
                        popup=f"<b>{r['ip']}</b><br>{r['city']}, {r['country']}",
                        tooltip=r["ip"]
                    ).add_to(m)
                st_folium(m, width=700, height=400)

            # CSV Export
            output = StringIO()
            writer = csv.DictWriter(output, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
            csv_data = output.getvalue()

            st.download_button(
                label="📥 Download Results as CSV",
                data=csv_data,
                file_name=f"geolocation_{__import__('time').strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

        if errors:
            st.error("Some lookups failed:")
            for err in errors:
                st.markdown(f"- {err}")

# -----------------------------
# Footer
# -----------------------------
st.markdown("---")
st.caption(
    "⚡ Built with [Streamlit](https://streamlit.io) • "
    "Data from [ipinfo.io](https://ipinfo.io) • "
    "Open Source: [GitHub Repo](https://github.com/yourusername/ip-geolocator-streamlit)"
)
