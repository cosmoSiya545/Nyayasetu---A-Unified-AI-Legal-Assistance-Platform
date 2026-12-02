# NyayaSetu — Legal Information Platform

A full-stack web application that helps people in India understand their rights across four
everyday legal domains — **Tenant / Rental**, **Consumer Rights**, **Harassment (incl. POSH)**,
and **RTI (Right to Information)**. Users can ask plain-language questions and receive structured,
cited answers, browse step-by-step government-portal guidance, and upload a document to see a
simplified, plain-English rewrite side by side with the original.

After downloading and unzipping

Suppose they extracted the project to:

C:\Users\USERNAME\Desktop\legal-information-platform

Open PowerShell and go to the project:

cd C:\Users\USERNAME\Desktop\legal-information-platform
2. Start PostgreSQL

Make sure Docker Desktop is installed and running.

Then:

docker compose up -d

Check that the database container is running:

docker compose ps

It should show the PostgreSQL container as running.

3. Setup the Backend

Open a new PowerShell terminal.

Go to the backend:

cd C:\Users\USERNAME\Desktop\legal-information-platform\backend

Create the Python virtual environment:

python -m venv venv

Activate it:

.\venv\Scripts\Activate.ps1

Install the dependencies:

pip install -r requirements.txt

Create the environment file:

Copy-Item .env.example .env

Then initialize the database and demo data:

python seed.py

After that, start FastAPI:

uvicorn app.main:app --reload --port 8000

The backend should now be available at:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

Keep this terminal running.

4. Setup the Frontend

Open another new PowerShell terminal.

Go to the frontend:

cd C:\Users\USERNAME\Desktop\legal-information-platform\frontend

Install the frontend dependencies:

npm install

Create the environment file:

Copy-Item .env.example .env

Start the website:

npm run dev

You should get something similar to:

Local: http://localhost:5173/

Open:

http://localhost:5173/

🎉 The website should now be running.
