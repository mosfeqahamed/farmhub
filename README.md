🐄 FarmHub - Dairy Farm Management System
FarmHub is a comprehensive, API-driven platform designed to streamline dairy farm operations. It provides a robust backend system with role-based access control for SuperAdmins, Agents, and Farmers, allowing for efficient management of farms, livestock, and daily activities.

✨ Features
Multi-Tiered User Roles: Pre-configured roles for SuperAdmin, Agent, and Farmer, each with specific permissions and access levels.

Secure Authentication: Token-based authentication system for secure API access.

Comprehensive Farm Management: Full CRUD functionality for farms, farmers, and cows.

Activity & Production Tracking: Log and monitor crucial data like milk production, health checks, vaccinations, and breeding activities.

Powerful Dashboard: At-a-glance statistics for a quick overview of the farm's performance, tailored to each user's scope.

Advanced Filtering & Reporting: Endpoints to query and generate summaries for milk production, activities, and livestock data.

Scalable & Well-Organized: Built with Django Rest Framework, ensuring a clean, maintainable, and scalable codebase.

🛠️ Tech Stack
Backend: Django, Django Rest Framework

Database: SQLite3 (for development), compatible with PostgreSQL, MySQL.

Authentication: DRF Token Authentication

📂 Project Structure
The backend is organized into two main Django apps: farmhub for core project settings and farms for the application's primary logic.

farmhub-project/
├── farmhub/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── farms/
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── permissions.py
│   ├── serializers.py
│   ├── urls.py
│   └── views.py
├── .gitignore
├── db.sqlite3
├── manage.py
└── requirements.txt

🚀 Getting Started
Follow these instructions to get a copy of the project up and running on your local machine for development and testing purposes.

Prerequisites
Python 3.8+

pip and venv

Installation
Clone the repository:

git clone https://github.com/your-username/farmhub.git
cd farmhub

Create and activate a virtual environment:

# For Windows
python -m venv venv
.\venv\Scripts\activate

# For macOS/Linux
python3 -m venv venv
source venv/bin/activate

Install the required dependencies:

pip install -r requirements.txt

(Note: You will need to create a requirements.txt file by running pip freeze > requirements.txt in your project environment.)

Apply database migrations:

python manage.py migrate

Create a superuser to access the system:

python manage.py createsuperuser

Follow the prompts to create your admin account. Remember to set the role to superadmin in the admin panel or programmatically after creation if your CustomUser model requires it.

Run the development server:

python manage.py runserver

The API will be available at http://127.0.0.1:8000/.

📖 API Documentation
The API is the core of FarmHub. Below is a detailed breakdown of all available endpoints.

<details>
<summary><strong>Click to expand API Documentation</strong></summary>

General Information
Base URL: /api/

Authentication: Include the token in the Authorization header: Authorization: Token <your_auth_token>

🔐 Authentication & Users
Endpoint

Method

Description

Permissions

/api/auth/login/

POST

Authenticate and receive a token.

Public

/api/auth/logout/

POST

Log out and invalidate the token.

Authenticated

/api/auth/profile/

GET

Get the current user's profile.

Authenticated

/api/auth/register/user/

POST

Register any type of user.

SuperAdmin

/api/auth/register/agent/

POST

Register a new agent.

SuperAdmin

/api/auth/register/farmer/

POST

Register a new farmer and assign to a farm.

SuperAdmin, Agent

📈 Dashboard
Endpoint

Method

Description

Permissions

/api/dashboard/stats/

GET

Get aggregated stats scoped by user role.

Authenticated

🏡 Farms
Endpoint

Method

Description

/api/farms/

GET, POST

List all accessible farms or create a new one.

/api/farms/{id}/

GET, PUT, DELETE

Retrieve, update, or delete a specific farm.

/api/farms/{id}/milk_summary/

GET

Get a daily milk production summary for the farm.

🧑‍🌾 Farmers
Endpoint

Method

Description

/api/farmers/

GET, POST

List accessible farmers or create a new one.

/api/farmers/{id}/

GET, PUT, DELETE

Retrieve, update, or delete a specific farmer.

/api/farmers/{id}/cows/

GET

List all cows belonging to a specific farmer.

🐄 Cows
Endpoint

Method

Description

/api/cows/

GET, POST

List accessible cows or create a new one.

/api/cows/{id}/

GET, PUT, DELETE

Retrieve, update, or delete a specific cow.

/api/cows/{id}/milk_history/

GET

Get the milk production history for a cow.

📝 Activities
Endpoint

Method

Description

/api/activities/

GET, POST

List activities or log a new one.

/api/activities/{id}/

GET, PUT, DELETE

Retrieve, update, or delete an activity.

/api/activities/upcoming/

GET

Get a list of upcoming scheduled activities.

🥛 Milk Records
Endpoint

Method

Description

/api/milk-records/

GET, POST

List milk records or create a new one.

/api/milk-records/{id}/

GET, PUT, DELETE

Retrieve, update, or delete a milk record.

/api/milk-records/summary/

GET

Get a daily summary of milk production.

</details>

💡 Usage
After starting the server, use an API client like Postman or Insomnia to interact with the endpoints.

First, hit the /api/auth/login/ endpoint with your superuser credentials to get an authentication token.

Use this token in the Authorization header for all other requests.

As a SuperAdmin, you can start by creating Agents via /api/auth/register/agent/.

Agents can then create farms and register farmers for those farms.

Farmers can then add their cows and start logging milk records and activities.

🤝 Contributing
Contributions are what make the open-source community such an amazing place to learn, inspire, and create. Any contributions you make are greatly appreciated.

Fork the Project

Create your Feature Branch (git checkout -b feature/AmazingFeature)

Commit your Changes (git commit -m 'Add some AmazingFeature')

Push to the Branch (git push origin feature/AmazingFeature)

Open a Pull Request

