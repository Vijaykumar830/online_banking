# Online Banking System

A comprehensive Django-based online banking application with user management, transaction processing, loan management, and an AI-powered chatbot.

## Features

### User Features
- **User Registration & Authentication**: Secure user registration and login system
- **Account Management**: 
  - Multiple account types (Savings, Current, Fixed Deposit)
  - Account balance tracking
  - Profile management
- **Transaction Operations**:
  - Deposit money
  - Withdraw money
  - Transfer funds between accounts
  - View transaction history
- **Loan Management**:
  - Apply for loans
  - Track loan repayment
  - Calculate interest and total repayment
- **Interactive Chatbot**: AI-powered chatbot for banking assistance and general queries

### Admin Features
- **Admin Dashboard**: Comprehensive overview of bank operations
- **User Management**: View and manage all users
- **Transaction Overview**: Monitor all transactions across the system
- **Bank Balance Tracking**: Track total bank balance

## Technology Stack

- **Backend**: Django 4.2.11
- **Database**: SQLite3 (development)
- **Frontend**: HTML, CSS, Bootstrap 5
- **Python Libraries**:
  - `django-widget-tweaks` - Enhanced form rendering
  - `python-dateutil` - Date calculations for loans
  - Machine Learning models for chatbot (optional)

## Project Structure

```
online_banking-1/
├── accounts/              # User management app
│   ├── models.py         # UserProfile, Bank, Loan, Ledger models
│   ├── views.py          # Authentication and profile views
│   ├── forms.py          # User registration and profile forms
│   └── templates/        # User-facing templates
├── transactions/          # Transaction processing app
│   ├── models.py         # Transaction model
│   ├── views.py          # Deposit, withdraw, transfer views
│   └── templates/        # Transaction templates
├── chatbot/              # Chatbot functionality
│   ├── views.py          # Chatbot logic and responses
│   └── templates/        # Chatbot interface
├── admin_panel/          # Admin dashboard
│   ├── views.py          # Admin views and analytics
│   └── templates/        # Admin templates
├── online_banking/       # Main project settings
│   ├── settings.py       # Django configuration
│   └── urls.py           # URL routing
└── manage.py             # Django management script
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd online_banking-1
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install django==4.2.11
   pip install django-widget-tweaks
   pip install python-dateutil
   ```

   Or create a `requirements.txt` file:
   ```
   Django==4.2.11
   django-widget-tweaks
   python-dateutil
   ```
   
   Then install:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Create a superuser** (for admin access)
   ```bash
   python manage.py createsuperuser
   ```

6. **Run the development server**
   ```bash
   python manage.py runserver
   ```

7. **Access the application**
   - Main application: http://127.0.0.1:8000/
   - Admin panel: http://127.0.0.1:8000/admin/
   - Admin dashboard: http://127.0.0.1:8000/admin_panel/

## Usage

### For Users

1. **Register a new account**
   - Navigate to the registration page
   - Fill in your details (username, email, password, address, phone number)
   - Select an account type
   - An account number will be automatically generated

2. **Login**
   - Use your credentials to log in
   - You'll be redirected to your profile page

3. **Perform Transactions**
   - **Deposit**: Add money to your account
   - **Withdraw**: Remove money from your account
   - **Transfer**: Send money to another account using account number
   - **View History**: Check all your past transactions

4. **Use the Chatbot**
   - Navigate to the Chatbot page
   - Ask questions about banking or general queries
   - The chatbot can also solve math problems

### For Administrators

1. **Access Admin Panel**
   - Login with superuser credentials
   - Navigate to `/admin_panel/` for the admin dashboard

2. **Manage Users**
   - View all registered users
   - Monitor user balances and accounts

3. **Monitor Transactions**
   - View all transactions across the system
   - Track bank balance and operations

## Models

### UserProfile
- Stores user account information
- Tracks account balance
- Supports multiple account types

### Transaction
- Records all financial transactions
- Types: Credit, Debit, Transfer, Received, Loan
- Maintains transaction history

### Loan
- Manages loan applications
- Calculates interest and repayment schedules
- Tracks loan status

### Bank
- Tracks total bank balance
- Aggregates all user balances

### Ledger
- Maintains balance after each transaction
- Provides audit trail

## Security Features

- CSRF protection enabled
- Password validation
- Session management
- Login required decorators for protected views
- Secure authentication system

## Development Notes

- The project uses SQLite3 for development. For production, consider using PostgreSQL or MySQL.
- Update `SECRET_KEY` in `settings.py` before deploying to production.
- Set `DEBUG = False` in production.
- Configure proper `ALLOWED_HOSTS` for production deployment.

## Future Enhancements

- Email notifications for transactions
- Two-factor authentication
- Mobile app integration
- Advanced reporting and analytics
- Payment gateway integration
- Enhanced chatbot with NLP capabilities

## License

This project is for educational purposes.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions, please open an issue in the repository.

