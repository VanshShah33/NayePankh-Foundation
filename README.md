# 🌟 NayePankh Foundation Volunteer Management System

A comprehensive Volunteer Management System developed for **NayePankh Foundation** to streamline volunteer registration, event management, attendance tracking, certificate generation, and administrative operations.

---

## 📖 About The Project

NayePankh Foundation Volunteer Management System is a full-stack web application designed to digitize NGO operations and improve volunteer engagement.

The platform allows volunteers to register online, participate in events, track attendance, download certificates, and interact with the NGO through a centralized portal. Administrators can efficiently manage volunteers, events, attendance records, reports, and certificates through an advanced dashboard.

---

## 🚀 Features

### 👥 Volunteer Management

* Volunteer Registration Form
* Volunteer Profile Management
* Unique Volunteer ID Generation
* Skills & Interests Tracking
* Availability Management
* Resume Upload
* Emergency Contact Information
* Volunteer Status Management

### 🔐 Authentication & Authorization

* Secure User Registration
* Login & Logout
* Password Encryption
* Email Verification
* Password Reset
* Session Management
* Role-Based Access Control

#### Roles

##### Super Admin

* Manage entire platform
* Manage NGO admins
* View analytics
* Generate reports

##### NGO Admin

* Manage volunteers
* Create events
* Track attendance
* Generate certificates

##### Volunteer

* Register for events
* View attendance
* Download certificates
* Update profile

---

## 📅 Event Management

### Event Creation

* Event Title
* Description
* Date & Time
* Location
* Volunteer Capacity
* Category Selection
* Banner Upload

### Event Categories

* Education Drive
* Tree Plantation
* Blood Donation Camp
* Health Camp
* Food Distribution
* Women Empowerment
* Awareness Campaign
* Community Development

### Event Status

* Upcoming
* Ongoing
* Completed
* Cancelled

---

## 📍 Attendance Management

### QR Code Attendance System

Each event automatically generates a unique QR code.

Features:

* QR Check-In
* QR Check-Out
* Attendance Verification
* Time Tracking
* Volunteer Hours Calculation

### Attendance Status

* Present
* Absent
* Half Day

---

## 🏆 Certificate Management

### Automatic Certificate Generation

Certificates are automatically generated for volunteers after successful participation.

Certificate Includes:

* Volunteer Name
* Event Name
* Volunteer Hours
* Certificate ID
* Verification Code
* QR Verification

### Certificate Verification

Public verification system allows anyone to verify certificate authenticity.

---

## 📊 Admin Dashboard

### Dashboard Analytics

* Total Volunteers
* Active Volunteers
* Pending Volunteers
* Total Events
* Event Participation Statistics
* Attendance Reports
* Certificate Reports

### Graphs & Charts

* Monthly Volunteer Growth
* Event Participation Trends
* Attendance Analytics
* Volunteer Activity Reports

---

## 📩 Contact Management

### Contact Form

Visitors can:

* Submit Queries
* Send Feedback
* Request Information

Admin can:

* View Messages
* Reply to Users
* Mark Issues Resolved

---

## 📁 File Management

### Supported Uploads

#### Profile Images

* JPG
* JPEG
* PNG

#### Resume Upload

* PDF
* DOC
* DOCX

Maximum Upload Size: 5MB

---

## 📈 Reports Module

Generate:

### Volunteer Reports

* Active Volunteers
* Inactive Volunteers
* Participation History

### Event Reports

* Event Summary
* Volunteer Participation
* Attendance Records

### Certificate Reports

* Issued Certificates
* Verification Records

### Export Options

* PDF
* Excel
* CSV

---

## 🛠 Tech Stack

### Frontend

* React.js
* Tailwind CSS
* Bootstrap
* JavaScript (ES6+)

### Backend

* Node.js
* Express.js

### Database

* PostgreSQL

### Authentication

* JWT Authentication
* bcrypt Password Hashing

### Storage

* Local Storage / Cloud Storage

### Additional Libraries

* QR Code Generator
* Multer
* Nodemailer
* Chart.js
* React Router
* Axios

---

## 🗄 Database Design

### Users Table

| Field    | Type    |
| -------- | ------- |
| id       | UUID    |
| name     | VARCHAR |
| email    | VARCHAR |
| password | VARCHAR |
| role     | VARCHAR |

### Volunteers Table

| Field        | Type    |
| ------------ | ------- |
| volunteer_id | VARCHAR |
| user_id      | UUID    |
| skills       | TEXT    |
| availability | TEXT    |

### Events Table

| Field       | Type    |
| ----------- | ------- |
| event_id    | VARCHAR |
| title       | VARCHAR |
| description | TEXT    |
| date        | DATE    |
| location    | VARCHAR |

### Attendance Table

| Field         | Type    |
| ------------- | ------- |
| attendance_id | UUID    |
| volunteer_id  | VARCHAR |
| event_id      | VARCHAR |
| status        | VARCHAR |

### Certificates Table

| Field          | Type    |
| -------------- | ------- |
| certificate_id | VARCHAR |
| volunteer_id   | VARCHAR |
| event_id       | VARCHAR |

---

## 📂 Project Structure

```bash
nayepankh-volunteer-system/
│
├── client/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── App.jsx
│
├── server/
│   ├── controllers/
│   ├── routes/
│   ├── middleware/
│   ├── models/
│   ├── config/
│   └── server.js
│
├── uploads/
├── docs/
├── README.md
└── package.json
```

---

## ⚙️ Installation

### Clone Repository

```bash
git clone https://github.com/yourusername/nayepankh-volunteer-system.git
cd nayepankh-volunteer-system
```

### Install Frontend Dependencies

```bash
cd client
npm install
```

### Install Backend Dependencies

```bash
cd ../server
npm install
```

### Configure Environment Variables

Create `.env` file:

```env
PORT=5000

DATABASE_URL=postgresql://postgres:password@localhost:5432/nayepankh_db

JWT_SECRET=your_jwt_secret

EMAIL_USER=your_email@gmail.com
EMAIL_PASS=your_app_password
```

### Run Backend

```bash
npm run dev
```

### Run Frontend

```bash
npm start
```

---

## 🌍 Future Enhancements

* Mobile Application
* WhatsApp Notifications
* SMS Alerts
* AI Volunteer Recommendations
* Donation Management
* Volunteer Ranking System
* Reward Points
* NGO Partner Portal
* Digital ID Cards
* Multi-NGO Support
* GIS Event Mapping
* AI Analytics Dashboard

---

## 🎯 Impact

This platform helps NGOs:

* Reduce manual paperwork
* Improve volunteer management
* Increase transparency
* Generate verified certificates
* Track volunteer contributions
* Improve event organization

---

## 👨‍💻 Developed For

### NayePankh Foundation

**"Empowering Volunteers, Creating Positive Impact in Society."**

---

## 📜 License

This project is developed for educational, social impact, and NGO management purposes.

© 2026 NayePankh Foundation. All Rights Reserved.
