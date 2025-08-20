import pandas as pd
from astropy.io import fits
from astropy.table import Table
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO
import base64
from matplotlib.lines import Line2D
import streamlit as st

# Set Matplotlib backend for Streamlit
import matplotlib
matplotlib.use('Agg')

# Function to add background image using CSS
st.set_page_config(layout="wide")
def add_background_image(image_base64):
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: url("data:image/jpeg;base64,{image_base64}");
            background-size: cover;
            background-repeat: no-repeat;
            background-position: center;
        }}

        /* Custom checkbox style */
        div[data-testid="stCheckbox"] > div:first-child {{
            background-color: transparent;
        }}
        div[data-testid="stCheckbox"] > div:first-child:hover {{
            background-color: rgba(255, 255, 255, 0.2);
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

# Function to convert image to base64
def img_to_base64(img_path):
    with open(img_path, "rb") as img_file:
        img_bytes = img_file.read()
        img_base64 = base64.b64encode(img_bytes).decode()  # Encode image to base64
    return img_base64

# Path to the local image
image_path = "img.jpg"  # Replace with your image file

# Convert the image to base64
base64_image = img_to_base64(image_path)

# Apply the background image
add_background_image(base64_image)

def input_data():
    st.write("Column names should be in format provided by NASA EXOPLANET ARCHIVE:")
    st.write("pl_name, hostname, pl_orbsmax, pl_rade, st_rad, st_spectype, st_teff")
    st.write("Except st_spectype, others are required parameters. Do not forget to constrain the temperature!")

    # File uploader widget in Streamlit
    uploaded_file = st.file_uploader("Select your data file", type=["csv", "txt", "fits"])

    if not uploaded_file:
        return None

    # Determine the file extension
    file_extension = uploaded_file.name.split('.')[-1].lower()

    # Load the data based on file type and convert to pandas DataFrame
    if file_extension == "csv":
        data = pd.read_csv(uploaded_file)
        st.success("CSV file loaded successfully.")
    elif file_extension == "txt":
        data_table = Table.read(uploaded_file, format="ascii")
        data = data_table.to_pandas()
        st.success("TXT file loaded.")
    elif file_extension == "fits":
        hdul = fits.open(uploaded_file)
        data_table = hdul[1].data  # Assuming the data is in the second HDU
        data = pd.DataFrame(np.array(data_table).byteswap().newbyteorder())
        st.success("FITS file loaded.")
    else:
        st.error("Unsupported file format. Please upload a .csv, .txt, or .fits file.")
        return None

    # Ensure the required columns are present, even if the order is different
    required_columns = ["pl_name", "hostname", "pl_orbsmax", "pl_rade", "st_rad", "st_teff"]
    missing_columns = [col for col in required_columns if col not in data.columns]

    if missing_columns:
        st.error(f"Error: Missing required columns: {', '.join(missing_columns)}")
        return None

    return data

def process_data(data, star_type):
    # Convert relevant columns to numeric, allowing for any column order
    data["pl_orbsmax"] = pd.to_numeric(data["pl_orbsmax"], errors='coerce')  # Orbital radius
    data["pl_rade"] = pd.to_numeric(data["pl_rade"], errors='coerce')  # Planet radius/diameter
    data["st_rad"] = pd.to_numeric(data["st_rad"], errors='coerce')  # Stellar radius
    data["st_teff"] = pd.to_numeric(data["st_teff"], errors='coerce')  # Effective temperature of star

    # Clean and filter the data
    data.replace("--", np.nan, inplace=True)
    data.fillna(0, inplace=True)

    # Define temperature ranges based on star type
    temp_ranges = {
        "G type": (5000, 6000),
        "K type": (3500, 5000),
        "M type": (0, 3500),
        "ALL": (None, None)  # No temperature restriction
    }

    min_teff, max_teff = temp_ranges.get(star_type, (None, None))

    if min_teff is not None and max_teff is not None:
        filtered_data = data[(data["st_teff"] >= min_teff) & (data["st_teff"] <= max_teff)].copy()
    else:
        filtered_data = data.copy()

    # Check if temperature range includes 5780 K (Earth's temperature)
    if (min_teff is None or min_teff <= 5780 <= max_teff) or star_type == "ALL":
        # Define Earth data
        earth_data = {
            "pl_name": "Earth",
            "hostname": "sun",
            "pl_orbsmax": 1.0,
            "pl_rade": 1.0,
            "st_rad": 1.0,
            "st_spectype": "G2V",
            "st_teff": 5780
        }

        # Create a DataFrame for Earth
        earth_df = pd.DataFrame([earth_data])

        # Append Earth data to the existing dataset
        filtered_data = pd.concat([filtered_data, earth_df], ignore_index=True)

    # Calculate derived metrics
    filtered_data['st_rad/pl_rade'] = filtered_data['st_rad'] / filtered_data['pl_rade'] * 109.7522  # Stellar radius / Planet radius
    filtered_data['pl_orbsmax/st_rad'] = filtered_data['pl_orbsmax'] / filtered_data['st_rad'] * 107.1428  # Orbital radius / Stellar radius

    # Ensure non-zero values
    filtered_data = filtered_data[(filtered_data['pl_rade'] != 0) & (filtered_data['st_rad'] != 0) & (filtered_data['pl_orbsmax'] != 0)]

    if st.checkbox("Would you like to see the processed data?"):
        st.dataframe(filtered_data)

    if st.checkbox("Would you like to check for a specific planet in the data?"):
        planet_name = st.text_input("Please enter the planet name:")
        if planet_name:
            planet_data = filtered_data[filtered_data["pl_name"] == planet_name]
            if not planet_data.empty:
                st.write("Details for the specified planet:")
                st.dataframe(planet_data)
            else:
                st.warning(f"No data found for planet '{planet_name}'.")

    if st.checkbox("Would you like to add additional planets?"):
        exoplanets = []
        while True:
            pl_name = st.text_input("Enter planet name:").strip()
            host_name = st.text_input("Enter host name:").strip()
            pl_orb_max = st.number_input("Enter orbital radius (in AU):", value=0.0)
            D_p = st.number_input("Enter planet radius/diameter:", value=0.0)
            D_s = st.number_input("Enter stellar radius:", value=0.0)
            star_type = st.text_input("Enter spectral type (optional):").strip()
            T_eff = st.number_input("Enter effective temperature of star (in Kelvin):", value=0.0)

            exoplanets.append([pl_name, host_name, pl_orb_max, D_p, D_s, star_type if star_type else None, T_eff])

            if not st.checkbox("Add another planet?"):
                break

        # Create a DataFrame for the new planets
        exoplanet_columns = ["pl_name", "hostname", "pl_orbsmax", "pl_rade", "st_rad", "st_spectype", "st_teff"]
        new_planets_df = pd.DataFrame(exoplanets, columns=exoplanet_columns)

        # Calculate new metrics for the added planets
        new_planets_df['st_rad/pl_rade'] = new_planets_df['st_rad'] / new_planets_df['pl_rade'] * 109.7522
        new_planets_df['pl_orbsmax/st_rad'] = new_planets_df['pl_orbsmax'] / new_planets_df['st_rad'] * 107.1428

        new_planets_df['st_teff'] = pd.to_numeric(new_planets_df['st_teff'], errors='coerce')

        # Filter valid planets based on temperature range
        valid_new_planets = new_planets_df[(new_planets_df['st_teff'] >= min_teff) & (new_planets_df['st_teff'] <= max_teff)]
        if not valid_new_planets.empty:
            filtered_data = pd.concat([filtered_data, valid_new_planets], ignore_index=True)

    return filtered_data

def plot_data(filtered_data):
    # Ask the user which plot they want to see
    plot_option = st.selectbox("Which plot would you like to see?", [
        "", 
        "Stellar-to-Planetary Diameter Ratio (Ds/Dp)", 
        "Orbital Radius-to-Stellar Diameter Ratio"
    ])

    if plot_option == "Stellar-to-Planetary Diameter Ratio (Ds/Dp)":
        try:
            fig, ax = plt.subplots(figsize=(10, 6))

            # Plot all exoplanets in blue
            ax.scatter(filtered_data['pl_rade'], filtered_data['st_rad'], color='blue', label='All Exoplanets', alpha=0.6, edgecolors='w', s=80)

            # Plot Earth in green with distinct marker
            earth_data = filtered_data[filtered_data['pl_name'] == "Earth"]
            if not earth_data.empty:
                ax.scatter(earth_data['pl_rade'], earth_data['st_rad'], color='green', label='Earth', edgecolors='k', s=100)

            # Plot a straight line
            if not earth_data.empty:
                earth_row = earth_data.iloc[0]
                x_val = earth_row["pl_rade"]
                y_val = earth_row["st_rad"]
                m = y_val / x_val  # Slope of the line
                x_values = np.linspace(0, filtered_data['pl_rade'].max(), 100)
                y_values = m * x_values
                ax.plot(x_values, y_values, "--", color='green', label=f'Line: y = {m:.2f}x')

            ax.set_xlabel('Planet Radius')
            ax.set_ylabel('Stellar Radius')
            ax.set_title('Stellar Radius to Planet Radius Ratio')
            ax.set_xlim(0, 2)
            ax.set_ylim(0, 2)
            ax.legend()

            # Save plot to a BytesIO object and then encode it
            buf = BytesIO()
            plt.savefig(buf, format="png")
            buf.seek(0)
            img_base64 = base64.b64encode(buf.getvalue()).decode()
            buf.close()

            st.image(f"data:image/png;base64,{img_base64}", use_column_width=True)

        except Exception as e:
            st.error(f"Error plotting data: {e}")

    elif plot_option == "Orbital Radius-to-Stellar Diameter Ratio":
        try:
            fig, ax = plt.subplots(figsize=(10, 6))

            # Plot all exoplanets in blue
            ax.scatter(filtered_data['st_rad'], filtered_data['pl_orbsmax'], color='blue', label='All Exoplanets', alpha=0.6, edgecolors='w', s=80)

            # Plot Earth in green with distinct marker
            earth_data = filtered_data[filtered_data['pl_name'] == "Earth"]
            if not earth_data.empty:
                ax.scatter(earth_data['st_rad'], earth_data['pl_orbsmax'], color='green', label='Earth', edgecolors='k', s=100)

            # Plot a straight line
            if not earth_data.empty:
                earth_row = earth_data.iloc[0]
                x_val = earth_row["st_rad"]
                y_val = earth_row["pl_orbsmax"]
                m = y_val / x_val  # Slope of the line
                x_values = np.linspace(0, filtered_data['st_rad'].max(), 100)
                y_values = m * x_values
                ax.plot(x_values, y_values, "--", color='green', label=f'Line: y = {m:.2f}x')

            ax.set_xlabel('Stellar Radius')
            ax.set_ylabel('Orbital Radius')
            ax.set_title('Orbital Radius to Stellar Radius Ratio')
            ax.set_xlim(0, 2)
            ax.set_ylim(0, 2)
            ax.legend()

            # Save plot to a BytesIO object and then encode it
            buf = BytesIO()
            plt.savefig(buf, format="png")
            buf.seek(0)
            img_base64 = base64.b64encode(buf.getvalue()).decode()
            buf.close()

            st.image(f"data:image/png;base64,{img_base64}", use_column_width=True)

        except Exception as e:
            st.error(f"Error plotting data: {e}")


def main():
    st.title("Exoplanet Data Processing")

    # Input and process data
    data = input_data()
    if data is not None:
        star_type = st.selectbox("Select star type", ["ALL", "G type", "K type", "M type"])
        processed_data = process_data(data, star_type)

        if not processed_data.empty:
            plot_data(processed_data)

if __name__ == "__main__":
    main()
