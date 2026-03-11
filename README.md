# hospital-management-system

## 1) Install (project root)

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 2) Redis (WSL)

```bash
sudo apt update
sudo apt install -y redis-server
sudo service redis-server start
redis-cli ping
```

```powershell
wsl redis-cli ping
```

## 3) Frontend install

```powershell
cd frontend
npm install
cd ..
```

## 4) Run app (open 4 terminals at project root)

Terminal 1 (backend):

```powershell
.\venv\Scripts\python.exe -m flask --app backend.app run --port 5000
```

Terminal 2 (celery worker):

```powershell
.\venv\Scripts\celery -A backend.app.celery worker --pool=solo --loglevel=info
```

Terminal 3 (celery beat):

```powershell
.\venv\Scripts\celery -A backend.app.celery beat --loglevel=info
```

Terminal 4 (frontend):

```powershell
cd frontend
npm run dev
```

## 5) Optional seed

```powershell
.\venv\Scripts\python.exe backend\scripts\init_db.py
```
