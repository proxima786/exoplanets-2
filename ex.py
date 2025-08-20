import streamlit as st
import pandas as pd
from astropy.io import fits
from astropy.table import Table
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO
import base64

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
    st.write("Please ensure your data follows this sequence of columns: ")
    st.write("Planet name, Host name, Orbital radius, Planet radius/diameter, Stellar radius/Diameter, Spectral type (optional), Effective temperature of star")

    # File uploader widget in Streamlit
    uploaded_file = st.file_uploader("Select your data file", type=["csv", "txt", "fits"])

    if not uploaded_file:
        st.warning("No file selected.")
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
        st.success("TXT file loaded and converted to pandas DataFrame successfully.")
    elif file_extension == "fits":
        hdul = fits.open(uploaded_file)
        data_table = hdul[1].data  # Assuming the data is in the second HDU
        data = pd.DataFrame(np.array(data_table).byteswap().newbyteorder())
        st.success("FITS file loaded and converted to pandas DataFrame successfully.")
    else:
        st.error("Unsupported file format. Please upload a .csv, .txt, or .fits file.")
        return None

    return data

def process_data(data, min_teff, max_teff):
    expected_columns = 7  # Minimum number of expected columns
    if data.shape[1] < expected_columns:
        st.error(f"Error: Expected at least {expected_columns} columns, but got {data.shape[1]}. Please check your data format.")
        return None

    # Convert columns to appropriate numeric types using column indices
    data.iloc[:, 2] = pd.to_numeric(data.iloc[:, 2], errors='coerce')  # Orbital radius
    data.iloc[:, 3] = pd.to_numeric(data.iloc[:, 3], errors='coerce')  # Planet radius/diameter
    data.iloc[:, 4] = pd.to_numeric(data.iloc[:, 4], errors='coerce')  # Stellar radius
    data.iloc[:, 6] = pd.to_numeric(data.iloc[:, 6], errors='coerce')  # Effective temperature of star

    data.replace("--", np.nan, inplace=True)
    data.fillna(0, inplace=True)

    filtered_data = data[(data.iloc[:, 6] >= min_teff) & (data.iloc[:, 6] <= max_teff)].copy()

    filtered_data['st_rad/pl_rade'] = filtered_data.iloc[:, 4] / filtered_data.iloc[:, 3]  # Stellar radius / Planet radius
    filtered_data['pl_orbsmax/st_rad'] = filtered_data.iloc[:, 2] / filtered_data.iloc[:, 4]  # Orbital radius / Stellar radius

    filtered_data = filtered_data[(filtered_data.iloc[:, 3] != 0) & (filtered_data.iloc[:, 4] != 0) & (filtered_data.iloc[:, 2] != 0)]

    if st.checkbox("Would you like to see the processed data?"):
        st.dataframe(filtered_data)

    if st.checkbox("Would you like to check for a specific planet?"):
        planet_name = st.text_input("Please enter the planet name:")
        if planet_name:
            planet_data = filtered_data[filtered_data.iloc[:, 0] == planet_name]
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
            pl_orb_max = st.number_input("Enter orbital radius (in days):", value=0.0)
            D_p = st.number_input("Enter planet radius/diameter:", value=0.0)
            D_s = st.number_input("Enter stellar radius:", value=0.0)
            star_type = st.text_input("Enter spectral type (optional):").strip()
            T_eff = st.number_input("Enter effective temperature of star (in Kelvin):", value=0.0)

            exoplanets.append([pl_name, host_name, pl_orb_max, D_p, D_s, star_type if star_type else None, T_eff])

            if not st.checkbox("Add another planet?"):
                break

        exoplanet_columns = ["pl_name", "host_name", "pl_orbsmax", "pl_rade", "st_rad", "st_spectype", "st_teff"]
        new_planets_df = pd.DataFrame(exoplanets, columns=exoplanet_columns)

        new_planets_df['st_rad/pl_rade'] = new_planets_df['st_rad'] / new_planets_df['pl_rade']
        new_planets_df['pl_orbsmax/st_rad'] = new_planets_df['pl_orbsmax'] / new_planets_df['st_rad']

        new_planets_df['st_teff'] = pd.to_numeric(new_planets_df['st_teff'], errors='coerce')

        valid_new_planets = new_planets_df[(new_planets_df['st_teff'] >= min_teff) & (new_planets_df['st_teff'] <= max_teff)]
        if not valid_new_planets.empty:
            filtered_data = pd.concat([filtered_data, valid_new_planets], ignore_index=True)
            st.success("New planets added and processed.")
            if st.checkbox("Would you like to see the newly added planets?"):
                st.dataframe(valid_new_planets)
        else:
            st.warning("No new planets met the temperature criteria.")
            
    return filtered_data

def plot_data(filtered_data):
    # Ask the user which plot they want to see
    plot_option = st.selectbox("Which plot would you like to see?", ["Stellar-to-Planetary Diameter Ratio (Ds/Dp)", "Orbital Radius-to-Stellar Diameter Ratio"])

    if plot_option == "Stellar-to-Planetary Diameter Ratio (Ds/Dp)":
        fig, ax = plt.subplots(figsize=(10, 6))

        # Plot all exoplanets first
        for index, row in filtered_data.iterrows():
            color = "blue"
            if row.iloc[0] == "Earth":
                color = "green"
            ax.scatter(row.iloc[3], row.iloc[4], color=color, alpha=0.7, label=row.iloc[0] if color == "green" else None)

        # Plot the line through Earth (example)
        earth_row = filtered_data[filtered_data.iloc[:, 0] == "Earth"]
        if not earth_row.empty:
            earth_rade = earth_row.iloc[0, 3]
            earth_rad = earth_row.iloc[0, 4]
            m = earth_rad / earth_rade
            x_values = np.linspace(0, filtered_data.iloc[:, 3].max(), 100)
            y_values = m * x_values
            ax.plot(x_values, y_values, "--", color='green', label='Line through Earth')

        ax.set_xlim(0, 2)
        ax.set_ylim(0, 2)
        ax.set_xlabel("Planet Diameter ($D_p$)")
        ax.set_ylabel("Stellar Diameter ($D_s$)")
        ax.set_title("Plot of $D_s$ vs $D_p$")
        ax.legend()
        ax.grid(True)

        # Save plot to BytesIO and display
        buf = BytesIO()
        plt.savefig(buf, format="png")
        st.image(buf.getvalue(), use_column_width=True)
        
        # Ask if user wants to check specific planets
        while st.checkbox("Would you like to check a specific planet?"):
            planet_name = st.text_input("Enter the planet name to highlight:")
            if planet_name:
                highlighted_planets = filtered_data[filtered_data.iloc[:, 0] == planet_name]
                if not highlighted_planets.empty:
                    fig, ax = plt.subplots(figsize=(10, 6))
                    for index, row in filtered_data.iterrows():
                        color = "blue"
                        if row.iloc[0] == planet_name:
                            color = "red"
                        ax.scatter(row.iloc[3], row.iloc[4], color=color, alpha=0.7, label=row.iloc[0] if color == "red" else None)
                    
                    ax.set_xlim(0, 2)
                    ax.set_ylim(0, 2)
                    ax.set_xlabel("Planet Diameter ($D_p$)")
                    ax.set_ylabel("Stellar Diameter ($D_s$)")
                    ax.set_title("Highlighted Planets Plot")
                    ax.legend()
                    ax.grid(True)

                    buf = BytesIO()
                    plt.savefig(buf, format="png")
                    st.image(buf.getvalue(), use_column_width=True)
                else:
                    st.warning(f"No data found for planet '{planet_name}'.")

    elif plot_option == "Orbital Radius-to-Stellar Diameter Ratio":
        fig, ax = plt.subplots(figsize=(10, 6))

        ax.scatter(filtered_data.iloc[:, 2], filtered_data.iloc[:, 4], color="blue", alpha=0.7)

        ax.set_xlabel("Orbital Radius")
        ax.set_ylabel("Stellar Radius")
        ax.set_title("Orbital Radius vs Stellar Radius")
        ax.grid(True)

        # Save plot to BytesIO and display
        buf = BytesIO()
        plt.savefig(buf, format="png")
        st.image(buf.getvalue(), use_column_width=True)

def main():
    st.title("Exoplanet Data Analysis and Visualization")

    min_teff = st.number_input("Minimum effective temperature (in Kelvin):", value=0.0)
    max_teff = st.number_input("Maximum effective temperature (in Kelvin):", value=10000.0)

    data = input_data()
    if data is not None:
        filtered_data = process_data(data, min_teff, max_teff)
        if filtered_data is not None:
            plot_data(filtered_data)

if __name__ == "__main__":
    main()
