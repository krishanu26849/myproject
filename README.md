
# Equipment Visualizer 

Welcome to Equipment Visualizer — a friendly desktop + web app to explore and manage equipment datasets with style.  
This project combines a Django backend, a React front-end, and a lightweight desktop launcher for quick demos.

---

🌟 Highlights

- **Full-stack**: Django REST API + React UI (web) + optional desktop launcher.  
- **Sample data**: `sample_equipment_data.csv` included for quick trials.  
- **Ready to run**: simple setup instructions for both backend and frontend.

---

 Quick Start — Run Locally

1. Python backend (Django)

   - Create a virtual environment and install dependencies:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   - Apply migrations and start the server:

   ```powershell
   python manage.py migrate
   python manage.py runserver
   ```

   - The backend will run at `http://127.0.0.1:8000/` by default.

2. Web front-end (React)

   - Open a second terminal and run:

   ```powershell
   cd front-end
   npm install
   npm start
   ```

   - The web UI will open at `http://localhost:3000/` (or a nearby port).

3. Desktop quick-run (optional)

   - To try the desktop launcher: run

   ```powershell
   python desktop_app.py
   ```

---

🗂️ Project Structure (high level)

- `manage.py`, Django app modules — backend API and admin.  
- `front-end/` and `equipment-visualizer-web/` — React front-end projects.  
- `desktop_app.py` — small launcher for a desktop view/demo.  
- `sample_equipment_data.csv` — sample dataset to import or inspect.

---

🎯 Features

- List, filter, and inspect equipment records.  
- REST endpoints for programmatic access.  
- Developer-friendly: tests, migrations, and serializers included.

---

📥 Importing Sample Data

You can import the sample CSV manually or build a simple management command to load it into the database. Example quick import (Python shell):

```python
import csv
from main.models import Equipment

with open('sample_equipment_data.csv', newline='') as f:
    reader = csv.DictReader(f)
    for row in reader:
        Equipment.objects.create(**{k: v for k, v in row.items() if v != ''})
```

---

🧪 Tests

Run Django tests:

```powershell
python manage.py test
```

---

🤝 Contributing

Contributions are welcome! Please open issues or pull requests. A small contribution guide:

1. Fork the repo and create a feature branch.  
2. Add tests for new behaviour.  
3. Submit a PR with a clear description of changes.

---

💡 Tips & Notes

- If `requirements.txt` is missing, create one with your environment's packages (e.g., `pip freeze > requirements.txt`).  
- Adjust ports or environment variables as needed for your setup.  
- Use the included Django admin (`/admin`) to quickly inspect and modify records.

---

📜 License

Specify your license here (e.g., MIT). If undecided, add a `LICENSE` file.

---

