from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List
from sqlalchemy import Column, Integer, String, ForeignKey, create_engine, DateTime
from sqlalchemy.orm import relationship, sessionmaker, declarative_base, Session
import datetime

DATABASE_URL = "sqlite:///./movie_booking.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ---------------------- MODELS ----------------------
class Movie(Base):
    __tablename__ = "movies"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, unique=True, index=True)
    duration = Column(Integer)  # in minutes
    shows = relationship("Show", back_populates="movie")

class Theater(Base):
    __tablename__ = "theaters"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    location = Column(String)
    halls = relationship("Hall", back_populates="theater")

class Hall(Base):
    __tablename__ = "halls"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    capacity = Column(Integer)
    theater_id = Column(Integer, ForeignKey("theaters.id"))
    theater = relationship("Theater", back_populates="halls")
    shows = relationship("Show", back_populates="hall")

class Show(Base):
    __tablename__ = "shows"
    id = Column(Integer, primary_key=True, index=True)
    movie_id = Column(Integer, ForeignKey("movies.id"))
    hall_id = Column(Integer, ForeignKey("halls.id"))
    start_time = Column(DateTime, default=datetime.datetime.utcnow)
    booked_seats = Column(Integer, default=0)
    movie = relationship("Movie", back_populates="shows")
    hall = relationship("Hall", back_populates="shows")
    bookings = relationship("Booking", back_populates="show")

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    show_id = Column(Integer, ForeignKey("shows.id"))
    customer_name = Column(String)
    seats = Column(Integer)
    show = relationship("Show", back_populates="bookings")

Base.metadata.create_all(bind=engine)

# ---------------------- SCHEMAS ----------------------
class MovieCreate(BaseModel):
    title: str
    duration: int

class TheaterCreate(BaseModel):
    name: str
    location: str

class HallCreate(BaseModel):
    name: str
    capacity: int
    theater_id: int

class ShowCreate(BaseModel):
    movie_id: int
    hall_id: int
    start_time: datetime.datetime

class BookingCreate(BaseModel):
    show_id: int
    customer_name: str
    seats: int

# ---------------------- FASTAPI APP ----------------------
app = FastAPI(title="Movie Booking API")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------------- ROUTES ----------------------
@app.post("/movies/")
def create_movie(movie: MovieCreate, db: Session = Depends(get_db)):
    db_movie = Movie(title=movie.title, duration=movie.duration)
    db.add(db_movie)
    db.commit()
    db.refresh(db_movie)
    return db_movie

@app.get("/movies/")
def list_movies(db: Session = Depends(get_db)):
    return db.query(Movie).all()

@app.post("/theaters/")
def create_theater(theater: TheaterCreate, db: Session = Depends(get_db)):
    db_theater = Theater(name=theater.name, location=theater.location)
    db.add(db_theater)
    db.commit()
    db.refresh(db_theater)
    return db_theater

@app.get("/theaters/")
def list_theaters(db: Session = Depends(get_db)):
    return db.query(Theater).all()

@app.post("/halls/")
def create_hall(hall: HallCreate, db: Session = Depends(get_db)):
    theater = db.query(Theater).filter(Theater.id == hall.theater_id).first()
    if not theater:
        raise HTTPException(status_code=404, detail="Theater not found")
    db_hall = Hall(name=hall.name, capacity=hall.capacity, theater_id=hall.theater_id)
    db.add(db_hall)
    db.commit()
    db.refresh(db_hall)
    return db_hall

@app.get("/halls/")
def list_halls(db: Session = Depends(get_db)):
    return db.query(Hall).all()

@app.post("/shows/")
def create_show(show: ShowCreate, db: Session = Depends(get_db)):
    movie = db.query(Movie).filter(Movie.id == show.movie_id).first()
    hall = db.query(Hall).filter(Hall.id == show.hall_id).first()
    if not movie or not hall:
        raise HTTPException(status_code=404, detail="Movie or Hall not found")
    db_show = Show(movie_id=show.movie_id, hall_id=show.hall_id, start_time=show.start_time)
    db.add(db_show)
    db.commit()
    db.refresh(db_show)
    return db_show

@app.get("/shows/")
def list_shows(db: Session = Depends(get_db)):
    shows = db.query(Show).all()
    return [
        {
            "id": s.id,
            "movie": s.movie.title,
            "hall": s.hall.name,
            "theater": s.hall.theater.name,
            "start_time": s.start_time,
            "available_seats": s.hall.capacity - s.booked_seats
        }
        for s in shows
    ]

@app.post("/bookings/")
def create_booking(booking: BookingCreate, db: Session = Depends(get_db)):
    show = db.query(Show).filter(Show.id == booking.show_id).first()
    if not show:
        raise HTTPException(status_code=404, detail="Show not found")
    if show.booked_seats + booking.seats > show.hall.capacity:
        raise HTTPException(status_code=400, detail="Not enough seats available")
    db_booking = Booking(show_id=booking.show_id, customer_name=booking.customer_name, seats=booking.seats)
    show.booked_seats += booking.seats
    db.add(db_booking)
    db.commit()
    db.refresh(db_booking)
    return {"message": "Booking successful", "booking_id": db_booking.id}
