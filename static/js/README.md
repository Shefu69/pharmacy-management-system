Pharmacy Management System

A Python Flask-based Pharmacy Management System designed to manage pharmacy operations through a web-based application.

Project Overview

The Pharmacy Management System helps manage essential pharmacy activities, including medicine inventory, sales, purchases, suppliers, invoices, and reports.

Features
User Login System
Dashboard
Medicine Management
Inventory Management
Sales Management
Purchase Management
Supplier Management
Invoice Generation
Reports
Technologies Used
Backend: Python, Flask
Frontend: HTML, CSS, JavaScript
Database: SQL
Development Environment: Visual Studio Code
Project Structure
text
Pharmacy-Management-System/
│
├── static/
│   ├── css/
│   └── js/
│
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── inventory.html
│   ├── invoice.html
│   ├── login.html
│   ├── medicines.html
│   ├── purchases.html
│   ├── reports.html
│   ├── sales.html
│   └── suppliers.html
│
├── app.py
├── config.py
├── init_db.py
├── requirements.txt
├── schema.sql
├── .gitignore
└── README.md

Installation and Setup
Clone the repository:
bash
git clone YOUR_REPOSITORY_URL

Navigate to the project directory:
bash
cd Pharmacy-Management-System

Create a virtual environment:
bash
python -m venv .venv

Activate the virtual environment.

Windows:

bash
.venv\Scripts\activate

Install the required packages:
bash
pip install -r requirements.txt

Initialize the database (if required):
bash
python init_db.py

Run the application:
bash
python app.py

Open the local URL shown in the terminal in your browser.
Contributors

Add the names of the project contributors here.

License

This project is created for educational purposes.