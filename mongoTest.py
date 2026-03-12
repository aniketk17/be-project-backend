from pymongo import MongoClient
from urllib.parse import quote_plus
from faker import Faker
import random

# Setup MongoDB connection (adjust your credentials and database)
username = "tejas"
password = "Tejas@123"
escaped_username = quote_plus(username)
escaped_password = quote_plus(password)

# MongoDB URI and Client
mongo_uri = f"mongodb+srv://{escaped_username}:{escaped_password}@cluster0.pcxhy.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
client = MongoClient(mongo_uri)

# Select Database and Collection
db = client['your_database']
collection = db['your_collection']

# Faker instance to generate random data
fake = Faker()

# Function to generate random data
def generate_random_data():
    return {
        "name": fake.name(),
        "address": fake.address(),
        "email": fake.email(),
        "age": random.randint(18, 80),
        "company": fake.company(),
        "job": fake.job(),
        "created_at": fake.date_time_this_year(),
    }

# Function to insert random data into MongoDB
def insert_random_data(n=10):
    for _ in range(n):
        data = generate_random_data()
        result = collection.insert_one(data)
        print(f"Inserted document with _id: {result.inserted_id}")

# Run test by inserting random data (e.g., 10 documents)
insert_random_data(10)

print("Test completed. Random data inserted into MongoDB.")
