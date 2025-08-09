# app/config.py

MYSQL_CONFIG = {
    "host": "localhost",        # Change if MySQL is remote
    "user": "root",             # Your MySQL username
    "password": "",# Your MySQL password
    "database": "artgram",# Your DB name
    "port": 3306
}

JWT_SECRET = "bhanuartgram200216vmk"  # Change this to a secure random string
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_MINUTES = 600  # Token validity in minutes
