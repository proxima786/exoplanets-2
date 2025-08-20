
import pandas as pd
from astropy.io import fits
from astropy.table import Table
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO
import base64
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
image_path = "img2.jpg"  # Replace with your image file

# Convert the image to base64
base64_image = img_to_base64(image_path)

# Apply the background image
add_background_image(base64_image)

def input_data():
    st.write("Column names should be in format provided by NASA EXOPLANET ARCHIVE, order can be any:")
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
    # Convert relevant columns to numeric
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



    # Add reference planet based on star type
    reference_planet_data = {
        "G type": {
            "pl_name": "Earth",
            "hostname": "sun",
            "pl_orbsmax": 1.0,
            "pl_rade": 1.0,
            "st_rad": 1.0,
            "st_spectype": "G2V",
            "st_teff": 5780
        },
        "K type": {
            "pl_name": "Kepler-442 b",
            "hostname": "Kepler-442",
            "pl_orbsmax": 0.409,
            "pl_rade": 1.34,
            "st_rad": 0.6,
            "st_spectype": "K",
            "st_teff": 4402
        },
        "M type": {
            "pl_name": "Teegarden Star b",
            "hostname": "Teegarden star",
            "pl_orbsmax": 0.0259,
            "pl_rade": 1.05,
            "st_rad": 0.12,
            "st_spectype": "M",
            "st_teff": 3400
        }
    }

    if star_type in reference_planet_data:
        ref_planet = reference_planet_data[star_type]
        ref_df = pd.DataFrame([ref_planet])
        filtered_data = pd.concat([filtered_data, ref_df], ignore_index=True)
    else:
        ref_df = None

    # Ensure non-zero values
    filtered_data = filtered_data[(filtered_data['pl_rade'] != 0) & (filtered_data['st_rad'] != 0) & (filtered_data['pl_orbsmax'] != 0)]

    return filtered_data

def plot_data(filtered_data, star_type):
    st.write("Select the plot option:")
    plot_option = st.selectbox("Which plot would you like to see?", ["", "Stellar-to-Planetary Diameter Ratio"])

    if plot_option == "Stellar-to-Planetary Diameter Ratio":
        try:
            fig, ax = plt.subplots(figsize=(10, 6))

            # Plot all exoplanets in blue
            ax.scatter(filtered_data['pl_rade'], filtered_data['st_rad'], color='blue', alpha=0.5, label='All Exoplanets', edgecolors='w', s=80)

            # Plot the reference points
            if star_type == "G type":
                # Plot Earth in green with distinct marker
                earth_data = filtered_data[filtered_data['pl_name'] == "Earth"]
                if not earth_data.empty:
                    ax.scatter(earth_data['pl_rade'], earth_data['st_rad'], color='green', label='Earth', edgecolors='k', s=100)
                    
            elif star_type == "K type":
                # Define Kepler-442 b data
                kepler_442_b = {
                    "pl_name": "Kepler-442 b",
                    "pl_rade": 1.34,
                    "st_rad": 0.6
                }
                ax.scatter(kepler_442_b['pl_rade'], kepler_442_b['st_rad'], color='purple', label='Kepler-442 b', edgecolors='k', s=100)
                
            elif star_type == "M type":
                # Define Teegarden Star b data
                teegarden_star_b = {
                    "pl_name": "Teegarden Star b",
                    "pl_rade": 1.05,
                    "st_rad": 0.12
                }
                ax.scatter(teegarden_star_b['pl_rade'], teegarden_star_b['st_rad'], color='orange', label='Teegarden Star b', edgecolors='k', s=100)

            # Plot a line passing through the reference point
            if star_type == "G type":
                if not earth_data.empty:
                    x_val = earth_data['pl_rade'].values[0]
                    y_val = earth_data['st_rad'].values[0]
                    m = y_val / x_val  # Slope of the line
                    x_values = np.linspace(0, filtered_data['pl_rade'].max(), 100)
                    y_values = m * x_values
                    ax.plot(x_values, y_values, "--", color='green', label=f'Line: y = {m:.2f}x')
                    
            elif star_type == "K type":
                x_val1 = kepler_442_b["pl_rade"]
                y_val1 = kepler_442_b["st_rad"]
                m1 = y_val1 / x_val1  # Slope of the line
                x_values1 = np.linspace(0, filtered_data['pl_rade'].max(), 100)
                y_values1 = m1 * x_values1
                ax.plot(x_values1, y_values1, "--", color='green', label=f'Line: y = {m1:.2f}x')

            elif star_type == "M type":
                x_val2 = teegarden_star_b["pl_rade"]
                y_val2 = teegarden_star_b["st_rad"]
                m2 = y_val2 / x_val2  # Slope of the line
                x_values2 = np.linspace(0, filtered_data['pl_rade'].max(), 100)
                y_values2 = m2 * x_values2
                ax.plot(x_values2, y_values2, "--", color='green', label=f'Line: y = {m2:.2f}x')

            # Plot planets near or on the line in red
            tolerance = 0.1  # Tolerance for being "near" the line
            if star_type == "G type":
                near_line = filtered_data[(np.abs(filtered_data['st_rad'] - m * filtered_data['pl_rade']) < tolerance) & (filtered_data['pl_name'] != "Earth")]
                ax.scatter(near_line['pl_rade'], near_line['st_rad'], color='red', label='Near Line', edgecolors='k', s=100)
                
            elif star_type == "K type":
                near_line = filtered_data[(np.abs(filtered_data['st_rad'] - m1 * filtered_data['pl_rade']) < tolerance) & (filtered_data['pl_name'] != "Kepler-442 b")]
                ax.scatter(near_line['pl_rade'], near_line['st_rad'], color='red', label='Near Line', edgecolors='k', s=100)
                
            elif star_type == "M type":
                near_line = filtered_data[(np.abs(filtered_data['st_rad'] - m2 * filtered_data['pl_rade']) < tolerance) & (filtered_data['pl_name'] != "Teegarden Star b")]
                ax.scatter(near_line['pl_rade'], near_line['st_rad'], color='red', label='Near Line', edgecolors='k', s=100)

            ax.set_xlabel('Planetary Diameter')
            ax.set_ylabel('Stellar Diameter')
            ax.set_title('Stellar-to-Planetary Diameter Ratio')
            ax.set_xlim(0, 2)
            ax.set_ylim(0, 2)
            ax.legend()
            st.pyplot(fig)
        except Exception as e:
            st.error(f"Error in plotting: {e}")


def main():
    st.title("EARTH-Exoplanet Assessment for Relative Terrestial Habitability")

    # Get data
    data = input_data()
    if data is not None:
        star_type = st.selectbox("Select star type", ["", "G type", "K type", "M type", "ALL"])
        filtered_data = process_data(data, star_type)
        plot_data(filtered_data, star_type)

if __name__ == "__main__":
    main()