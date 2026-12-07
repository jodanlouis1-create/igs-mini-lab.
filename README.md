# California IGS mini-lab
The 10 rows in igs_data.csv are the hypothetical California scores supplied with the assignment. Income-group labels follow its lists. Use Python 3.10+ and run these commands from this folder.

    python -m pip install -r requirements.txt
    python setup_local.py
    python database.py
    python -m uvicorn main:app --port 8000

Choose a private password when prompted. The username is admin. Leave the API running. In a second terminal:

    python -m streamlit run dashboard.py

Open the Streamlit URL, log in and use the filters. Swagger UI is at http://127.0.0.1:8000/docs. Click Authorize and log in before running protected requests. The API URL defaults to localhost and can be changed with IGS_API_URL. Keep credentials and the database out of Git.

    python -m pytest tests -q --junitxml=pytest_report.xml

To import another CSV with the same fields, run python database.py igs_data.csv other.csv. The first occurrence of a tract is kept. Repeated imports skip existing IDs. Run against a fresh database if switching to another edition of the data.
