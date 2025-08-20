{
 "cells": [
  {
   "cell_type": "code",
   "execution_count": 1,
   "id": "b84868f5-15e0-46a7-b95f-6794dea65bd6",
   "metadata": {},
   "outputs": [
    {
     "name": "stderr",
     "output_type": "stream",
     "text": [
      "2024-08-17 20:38:16.178 \n",
      "  \u001b[33m\u001b[1mWarning:\u001b[0m to view this Streamlit app on a browser, run it with the following\n",
      "  command:\n",
      "\n",
      "    streamlit run C:\\Users\\jebraan jamil\\AppData\\Local\\Programs\\Python\\Python311\\Lib\\site-packages\\ipykernel_launcher.py [ARGUMENTS]\n"
     ]
    }
   ],
   "source": [
    "import streamlit as st\n",
    "import pandas as pd\n",
    "from astropy.io import fits\n",
    "\n",
    "def load_data(uploaded_file):\n",
    "    # Check file type and read accordingly\n",
    "    if uploaded_file.name.endswith('.csv'):\n",
    "        df = pd.read_csv(uploaded_file)\n",
    "    elif uploaded_file.name.endswith('.txt'):\n",
    "        df = pd.read_csv(uploaded_file, delimiter='\\t')\n",
    "    elif uploaded_file.name.endswith('.fits'):\n",
    "        hdul = fits.open(uploaded_file)\n",
    "        data = hdul[1].data\n",
    "        df = pd.DataFrame(data)\n",
    "    else:\n",
    "        st.error(\"Unsupported file type.\")\n",
    "        return None\n",
    "    return df\n",
    "\n",
    "def display_data(df):\n",
    "    if df is not None:\n",
    "        st.write(\"Data Preview:\")\n",
    "        st.dataframe(df)\n",
    "\n",
    "def main():\n",
    "    st.title(\"Exoplanet Data Upload and Processing\")\n",
    "\n",
    "    uploaded_file = st.file_uploader(\"Choose a file\", type=[\"csv\", \"txt\", \"fits\"])\n",
    "\n",
    "    if uploaded_file is not None:\n",
    "        df = load_data(uploaded_file)\n",
    "\n",
    "        if df is not None:\n",
    "            display_data(df)\n",
    "\n",
    "            # Option to check for specific planet\n",
    "            if st.checkbox(\"Check specific planet details\"):\n",
    "                planet_name = st.text_input(\"Enter the planet name:\")\n",
    "                if st.button(\"Search\"):\n",
    "                    if planet_name:\n",
    "                        result = df[df['Planet name'].str.contains(planet_name, case=False, na=False)]\n",
    "                        if not result.empty:\n",
    "                            st.write(result)\n",
    "                        else:\n",
    "                            st.write(\"Planet not found.\")\n",
    "                    else:\n",
    "                        st.write(\"Please enter a planet name.\")\n",
    "\n",
    "if __name__ == \"__main__\":\n",
    "    main()\n"
   ]
  }
 ],
 "metadata": {
  "kernelspec": {
   "display_name": "Python 3 (ipykernel)",
   "language": "python",
   "name": "python3"
  },
  "language_info": {
   "codemirror_mode": {
    "name": "ipython",
    "version": 3
   },
   "file_extension": ".py",
   "mimetype": "text/x-python",
   "name": "python",
   "nbconvert_exporter": "python",
   "pygments_lexer": "ipython3",
   "version": "3.11.3"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 5
}
