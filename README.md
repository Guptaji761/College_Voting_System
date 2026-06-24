# College Voting System

A secure, feature-rich online voting platform built with Flask for college elections. The system provides a complete solution for managing elections, candidates, and voting with robust security features.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-green.svg)
![Flask](https://img.shields.io/badge/Flask-2.3.3-red.svg)

## ✨ Features

### 🔐 Security Features
- **CSRF Protection**: Form security with Flask-WTF tokens (2-hour expiration)
- **Password Hashing**: Secure password storage using Werkzeug
- **Rate Limiting**: Prevents brute-force attacks using Flask-Limiter
- **Account Lockout**: Automatic account locking after failed login attempts
- **Input Sanitization**: HTML content sanitization with bleach
- **Session Management**: Secure session handling with cache control headers

### 👥 User Management
- User registration with unique voter ID
- Login/logout functionality
- Password reset capability
- Role-based access control (Admin/Voter)
- User verification system

### 🗳️ Election Management
- Schedule elections with start/end dates
- Start, end, and freeze elections
- Publish results after election ends
- Emergency freeze/unfreeze functionality for all elections
- Multiple election support

### 📊 Candidate Management
- Add candidates with party and symbol
- Manage candidates per election
- View candidate vote counts and percentages
- Winner determination

### 📈 Voting & Results
- One vote per user per election
- Real-time vote tracking
- Published results with vote percentages
- Audit trail for all actions

### 🎨 UI/UX
- Responsive design
- Beautiful landing page
- Interactive voting interface
- Loading states with skeleton screens
- Flash notifications for user feedback

## 🛠️ Tech Stack

### Backend
- **Flask 2.3.3** - Web framework
- **Flask-SQLAlchemy 3.0.5** - ORM
- **Flask-WTF 1.1.1** - Form handling and CSRF protection
- **Flask-Limiter 3.5.0** - Rate limiting

### Database
- **MySQL** - Primary database
- **SQLite** - Development database (voting.db)
- **PyMySQL 1.1.0** - MySQL driver

### Frontend
- HTML5/CSS3
- JavaScript (Vanilla)
- Bootstrap-inspired custom CSS

### Additional
- **python-dotenv** - Environment variable management
- **Werkzeug** - Password hashing
- **bleach** - Input sanitization

## 📁 Project Structure

```
college_voting_system/
├── app.py                 # Main application entry point
├── models.py              # Database models
├── extensions.py          # Flask extensions (limiter)
├── requirements.txt       # Python dependencies
├── blueprints/
│   ├── __init__.py        # Blueprint exports
│   ├── auth.py            # Authentication routes
│   ├── admin.py           # Admin dashboard and management
│   └── main.py            # Main routes (vote, results)
├── templates/             # HTML templates
│   ├── base.html          # Base template
│   ├── index.html         # Landing page
│   ├── login.html         # Login page
│   ├── register.html     # Registration page
│   ├── vote.html          # Voting page
│   ├── results.html       # Results page
│   ├── admin.html         # Admin dashboard
│   ├── schedule.html      # Election scheduling
│   ├── manage_users.html # User management
│   ├── manage_candidates.html
│   ├── add_candidate.html
│   ├── add_member.html
│   ├── reset_password.html
│   └── error pages (403, 404, 429, 500)
├── static/
│   ├── css/
│   │   └── custom.css     # Custom styles
│   ├── js/
│   │   ├── main.js        # Main JavaScript
│   │   ├── enhanced.js    # Enhanced interactions
│   │   └── enhanced-ui.js # UI enhancements
│   └── images/
│       └── vote-illustration.png
└── instance/
    └── voting.db          # SQLite database (development)
```

## 🚀 Installation

### Prerequisites
- Python 3.8 or higher
- MySQL (for production) or use SQLite for development

### Setup

1. **Clone the repository**
   
```
bash
   cd college_voting_system
   
```

2. **Create virtual environment**
   
```
bash
   python -m venv venv
   
```

3. **Activate virtual environment**

   On Windows:
   
```
bash
   venv\Scripts\activate
   
```

   On macOS/Linux:
   
```
bash
   source venv/bin/activate
   
```

4. **Install dependencies**
   
```
bash
   pip install -r requirements.txt
   
```

5. **Configure environment variables**

   Create a `.env` file in the project root:
   
```
env
   # Secret keys (change these for production!)
   SECRET_KEY=your-secret-key-here
   CSRF_SECRET_KEY=your-csrf-secret-key

   # Database Configuration (MySQL)
   DB_USER=root
   DB_PASSWORD=your-password
   DB_HOST=localhost
   DB_PORT=3306
   DB_NAME=voting_db
   
```

   Or use the default SQLite configuration by not setting DB variables.

6. **Initialize the database**

   For MySQL, first create the database:
   
```
sql
   CREATE DATABASE voting_db;
   
```

   The application will create tables automatically on first run.

7. **Run the application**
   
```
bash
   python app.py
   
```

8. **Access the application**

   Open your browser and navigate to:
   
```
   http://127.0.0.1:5000
   
```

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Flask secret key | `ballotboxx-static-dev-key` |
| `CSRF_SECRET_KEY` | CSRF protection key | `ballotboxx-csrf-static-key` |
| `DB_USER` | MySQL username | `root` |
| `DB_PASSWORD` | MySQL password | `root` |
| `DB_HOST` | Database host | `localhost` |
| `DB_PORT` | Database port | `3306` |
| `DB_NAME` | Database name | `voting_db` |

### CSRF Protection
The CSRF token expiration is set to 2 hours (7200 seconds) to prevent "Expired" errors during voting.

### Rate Limiting
- Default: 10 requests per minute
- Login: 5 requests per minute

## 📖 Usage

### For Voters

1. **Register**: Create an account with your voter ID
2. **Login**: Use your email and password
3. **Vote**: Cast your vote during active elections
4. **Results**: View published election results

### For Administrators

1. **Login**: Access `/admin` endpoint
2. **Manage Elections**: Schedule, start, end elections
3. **Manage Candidates**: Add/remove candidates
4. **Manage Users**: Add voters, verify accounts
5. **Emergency Controls**: Freeze/unfreeze elections
6. **Publish Results**: Make results public

### API Endpoints

| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Landing page |
| `/auth/register` | GET/POST | User registration |
| `/auth/login` | GET/POST | User login |
| `/auth/logout` | GET | User logout |
| `/auth/reset-password` | GET/POST | Password reset |
| `/vote` | GET/POST | Cast vote |
| `/results` | GET | View results |
| `/admin` | GET | Admin dashboard |
| `/admin/schedule` | GET/POST | Schedule election |
| `/admin/users` | GET | Manage users |
| `/admin/candidates` | GET | Manage candidates |

## 🔒 Security Considerations

1. **Change default secret keys** in production
2. **Use HTTPS** in production
3. **Configure proper database credentials**
4. **Set up regular backups**
5. **Monitor audit logs**
6. **Keep dependencies updated**

## 🧪 Testing

Run tests with pytest:
```
bash
pytest
```

Run with coverage:
```
bash
pytest --cov=. --cov-report=html
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License.

## 👨‍💻 Author

Created for college elections - a secure and reliable voting solution.

## 🙏 Acknowledgments

- Flask community
- All contributors
- Educational institutions using this system
