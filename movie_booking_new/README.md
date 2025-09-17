# Movie Booking API

## Features
- Register movies, theaters, halls, shows
- Book tickets for shows
- Check available seats

## Run locally
```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload
```
Visit: http://127.0.0.1:8000/docs

## Deploy to Heroku
- Includes Procfile and runtime.txt
- Push to Heroku Git and scale web dyno
