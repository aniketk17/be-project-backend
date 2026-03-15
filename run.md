# Running the Backend Project

This guide provides step-by-step instructions to set up and run the backend project.

## Prerequisites

- Python 3.11.9
- Redis server running on localhost:6379
- MongoDB server running on localhost:27017
- Git (for cloning the repository if needed)

## Installation Steps

1. **Clone the repository** (if not already done):
   ```
   git clone <repository-url>
   cd backend
   ```

2. **Create a virtual environment** (recommended):
   ```
   python -m venv venv
   venv\Scripts\activate  # On Windows
   ```

3. **Install dependencies**:
   ```
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   - The `.env` file is already present with default configurations.
   - If needed, update the values in `.env` for API keys, database connections, etc.

5. **Start required services**:
   - **Redis**: Ensure Redis is running on localhost:6379. For simplicity, run through docker.
   - **MongoDB**: Ensure MongoDB is running on localhost:27017. For simplicity, run through docker.

## Running the Application

1. **Activate the virtual environment** (if not already activated):
   ```
   venv\Scripts\activate
   ```

2. **Run the Flask application**:
   ```
   python main.py
   ```

3. **Access the application**:
   - The app will run on `http://localhost:5000` (default Flask port).
   - Check the console for any startup messages or errors.

## API Documentation

The application uses Swagger UI for API documentation, powered by Flasgger.

- **Access API Docs**: Once the application is running, visit `http://localhost:5000/apidocs` in your browser to view the interactive API documentation.
- **Available Endpoints**:
  - `GET /health`: Health check endpoint.
  - `POST /embed`: Ingest and embed a PDF document from a URL.
  - `POST /embed/upload`: Ingest and embed a PDF document from file upload.
  - `POST /search`: Search ingested content and get structured JSON response.
  - `GET /refresh`: Clear Redis database and reset vector indices (admin endpoint).
  - `POST /chat`: Chat endpoint for markdown-formatted answers based on ingested context.
- You can test the endpoints directly from the Swagger UI interface.

## Additional Notes

- The application uses Hugging Face APIs. Ensure API keys in `.env` are valid.
- For development, debug mode is enabled by default.
- If you encounter port conflicts, modify the host/port in `main.py`.
- To stop the application, press `Ctrl+C` in the terminal.

## Troubleshooting

- If dependencies fail to install, ensure pip is up to date: `pip install --upgrade pip`
- Check that Redis and MongoDB services are running and accessible.
- Verify Python version: `python --version`