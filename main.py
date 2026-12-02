
from fastapi import FastAPI, Path, Query, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

from user_jwt import createToken, validateToken
from bd.database import Session, engine, Base
from models.movie import Movie as MovieModel


app = FastAPI(
    title='Aprendiendo FastAPI',
    description='Una api en los primeros pasos',
    version='0.0.1'
)


# Configuracion CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


Base.metadata.create_all(bind=engine)


# Conexion a la base de datos
def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()


# Modelo de peliculas
class Movie(BaseModel):
    id: Optional[int] = None
    title: str = Field(
        default='Titulo de la pelicula',
        min_length=5,
        max_length=60
    )
    overview: str = Field(
        default='Descripcion de la pelicula',
        min_length=15,
        max_length=60
    )
    year: int = Field(default=2023)
    rating: float = Field(default=1, ge=1, le=10)
    category: str = Field(
        default='Categoria',
        min_length=3,
        max_length=15
    )


# Modelo de usuario
class User(BaseModel):
    username: str
    password: str


# Validacion JWT
class BearerJWT(HTTPBearer):

    def __init__(self):
        super(BearerJWT, self).__init__()

    async def __call__(self, request: Request):
        credentials: HTTPAuthorizationCredentials = await super(
            BearerJWT, self
        ).__call__(request)

        if credentials:
            if credentials.scheme != 'Bearer':
                raise HTTPException(
                    status_code=403,
                    detail='Esquema de autenticacion no valido'
                )

            if not self.verify_jwt(credentials.credentials):
                raise HTTPException(
                    status_code=403,
                    detail='Token no valido o expirado'
                )

            return credentials.credentials

        raise HTTPException(
            status_code=403,
            detail='Credenciales no validas'
        )

    def verify_jwt(self, jwt_token: str) -> bool:
        try:
            validateToken(jwt_token)
            return True
        except Exception:
            return False


# Cargar peliculas iniciales si la tabla esta vacia
def cargar_peliculas_iniciales():
    db = Session()

    try:
        if db.query(MovieModel).count() == 0:

            peliculas = [
                MovieModel(
                    id=1,
                    title='El Padrino',
                    overview='El Padrino es una pelicula de crimen y drama',
                    year=1972,
                    rating=9.2,
                    category='Crimen'
                ),
                MovieModel(
                    id=2,
                    title='Titanic',
                    overview='Una historia de amor a bordo del Titanic',
                    year=1997,
                    rating=8.0,
                    category='Romance'
                ),
                MovieModel(
                    id=3,
                    title='Avatar',
                    overview='Una aventura en el planeta Pandora',
                    year=2009,
                    rating=7.9,
                    category='Aventura'
                )
            ]

            db.add_all(peliculas)
            db.commit()

    finally:
        db.close()


cargar_peliculas_iniciales()


# Pagina principal
@app.get('/', tags=['Inicio'])
def home():
    return HTMLResponse("""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1.0">
        <title>Aprendiendo FastAPI</title>

        <style>
            body {
                background-color: #0f172a;
                color: white;
                font-family: Arial, sans-serif;
                text-align: center;
                padding: 80px 20px;
            }

            h1 {
                color: #38bdf8;
                font-size: 45px;
            }

            p {
                color: #cbd5e1;
                font-size: 18px;
            }

            a {
                display: inline-block;
                background-color: #0284c7;
                color: white;
                padding: 15px 25px;
                margin: 10px;
                border-radius: 8px;
                text-decoration: none;
            }

            a:hover {
                background-color: #0369a1;
            }
        </style>
    </head>

    <body>
        <h1>Aprendiendo FastAPI</h1>

        <h2>API de Peliculas con Pydantic</h2>

        <p>
            Proyecto de servicios web utilizando
            Python, FastAPI y Pydantic.
        </p>

        <a href="/movies">Ver peliculas</a>
        <a href="/docs">Swagger UI</a>
    </body>
    </html>
    """)


# Inicio de sesion
@app.post('/login', tags=['Autenticacion'])
def login(user: User):
    token = createToken({"username": user.username})

    return JSONResponse(
        content={
            'token': token
        }
    )


# Consultar todas las peliculas
@app.get(
    '/movies',
    tags=['Movies'],
    dependencies=[Depends(BearerJWT())]
)
def get_movies(db: Session = Depends(get_db)):

    movies = db.query(MovieModel).all()

    return [
        {
            "id": movie.id,
            "title": movie.title,
            "overview": movie.overview,
            "year": movie.year,
            "rating": movie.rating,
            "category": movie.category
        }
        for movie in movies
    ]


# Consultar pelicula por ID
@app.get(
    '/movies/{id}',
    tags=['Movies'],
    dependencies=[Depends(BearerJWT())]
)
def get_movie(
    id: int = Path(ge=1, le=100),
    db: Session = Depends(get_db)
):

    movie = db.query(MovieModel).filter(
        MovieModel.id == id
    ).first()

    if movie:
        return {
            "id": movie.id,
            "title": movie.title,
            "overview": movie.overview,
            "year": movie.year,
            "rating": movie.rating,
            "category": movie.category
        }

    return []


# Consultar peliculas por categoria
@app.get(
    '/movies/',
    tags=['Movies'],
    dependencies=[Depends(BearerJWT())]
)
def get_movies_by_category(
    category: str = Query(min_length=3, max_length=15),
    db: Session = Depends(get_db)
):

    movies = db.query(MovieModel).filter(
        MovieModel.category == category
    ).all()

    return [
        {
            "id": movie.id,
            "title": movie.title,
            "overview": movie.overview,
            "year": movie.year,
            "rating": movie.rating,
            "category": movie.category
        }
        for movie in movies
    ]


# Registrar una pelicula
@app.post(
    '/movies',
    tags=['Movies'],
    status_code=201,
    dependencies=[Depends(BearerJWT())]
)
def create_movie(
    movie: Movie,
    db: Session = Depends(get_db)
):

    new_movie = MovieModel(
        title=movie.title,
        overview=movie.overview,
        year=movie.year,
        rating=movie.rating,
        category=movie.category
    )

    db.add(new_movie)
    db.commit()
    db.refresh(new_movie)

    return JSONResponse(
        status_code=201,
        content={
            'message': 'Se ha cargado una nueva pelicula',
            'movie': {
                'id': new_movie.id,
                'title': new_movie.title,
                'overview': new_movie.overview,
                'year': new_movie.year,
                'rating': new_movie.rating,
                'category': new_movie.category
            }
        }
    )


# Actualizar una pelicula
@app.put(
    '/movies/{id}',
    tags=['Movies'],
    dependencies=[Depends(BearerJWT())]
)
def update_movie(
    id: int,
    movie: Movie,
    db: Session = Depends(get_db)
):

    existing_movie = db.query(MovieModel).filter(
        MovieModel.id == id
    ).first()

    if existing_movie:

        existing_movie.title = movie.title
        existing_movie.overview = movie.overview
        existing_movie.year = movie.year
        existing_movie.rating = movie.rating
        existing_movie.category = movie.category

        db.commit()
        db.refresh(existing_movie)

        return JSONResponse(
            content={
                'message': 'Se ha modificado la pelicula'
            }
        )

    raise HTTPException(
        status_code=404,
        detail='Pelicula no encontrada'
    )


# Eliminar una pelicula
@app.delete(
    '/movies/{id}',
    tags=['Movies'],
    dependencies=[Depends(BearerJWT())]
)
def delete_movie(
    id: int,
    db: Session = Depends(get_db)
):

    movie = db.query(MovieModel).filter(
        MovieModel.id == id
    ).first()

    if movie:

        db.delete(movie)
        db.commit()

        return JSONResponse(
            content={
                'message': 'Se ha eliminado la pelicula'
            }
        )

    raise HTTPException(
        status_code=404,
        detail='Pelicula no encontrada'
    )
