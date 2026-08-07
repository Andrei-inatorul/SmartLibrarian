## SMART LIBRARIAN

Smart Librarian is a full-stack application with a FastAPI backend and a React/Vite frontend.

## Installation steps

### Prerequisites

- Python 3.10 or newer
- Node.js and npm
- SQL Server access
- ODBC Driver 18 for SQL Server
- An OpenAI API key

### 1) Clone the repository

```bash
git clone <repository-url>
cd SmartLibrarian
```

### 2) Backend setup

Install the Python dependencies:

```bash
cd backend
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a `.env` file in `backend/` with the required values for your environment. At minimum, configure the database and authentication settings used by the app.

Example:

```env
JWT_SECRET=your-secret-key
OPENAI_API_KEY=your-openai-api-key
DB_SERVER=your-sql-server-host
DB_NAME=your-database-name
DB_USER=your-database-user
DB_PASSWORD=your-database-password
```

Run the backend:

```bash
python -m uvicorn main:app --reload
```

By default, the API is available at `http://127.0.0.1:8000`.

### 3) Frontend setup

In a new terminal, install the frontend dependencies and start the app:

```bash
cd frontend/smart_librarian
npm install
npx vite
```

If the frontend needs to talk to the backend on a different URL, add a `.env` file in `frontend/smart_librarian/` and set:

```env
VITE_API_URL=http://localhost:8000
```

### 4) Open the application

- Backend: `http://127.0.0.1:8000`
- Frontend: the Vite dev server URL shown in the terminal, usually `http://localhost:5173`

## Notes

- Make sure SQL Server and the required ODBC driver are installed before starting the backend.
- If you change any environment variables, restart the backend and frontend dev servers.
