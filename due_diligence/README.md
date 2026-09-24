## Due Diligence Management Module
A comprehensive Odoo 19 module for managing customer document verification and compliance workflows — built to streamline due diligence processes with integrated portal access, analytics, and invoice control.
https://img.shields.io/badge/Odoo-19-714B67?logo=odoo&logoColor=white
https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white
https://img.shields.io/badge/PostgreSQL-15-4169E1?logo=postgresql&logoColor=white
https://img.shields.io/badge/License-OPL--1-blue
https://img.shields.io/badge/Version-19.0.1.0-green
________________________________________
## 📖 About The Project
This module demonstrates a complete enterprise-grade Odoo application with:
•	Structured document verification workflow (Draft → Submitted → Verified/Rejected → Expired).
•	Customer portal integration for self-service document uploads.
•	Public upload links (token-based, no login required).
•	Bulk operations for uploading, verifying, and rejecting documents.
•	Interactive dashboard with real-time KPIs and charts.
•	Invoice restriction to enforce compliance before billing.
Built to showcase production-ready Odoo development skills for a Full Stack / Odoo Developer role.
________________________________________
## ✨ Features
📋 Document Management
•	☑ 
Document Type Management with required/optional flags
•	☑ 
Document Categories (Legal, Corporate, Financial, Identity, Compliance)
•	☑ 
Version Control with restore capability
•	☑ 
Expiry Tracking with automated alerts
## ✅ Verification Workflow
•	☑ 
Multi-State Workflow (Draft → Submitted → Verified/Rejected → Expired)
•	☑ 
Manager-Only Verification for security
•	☑ 
Bulk Upload, Verify, and Reject operations
•	☑ 
Configurable multi-level approval rules
## 🌐 Portal Integration
•	☑ 
Customer Portal for viewing, uploading, and submitting documents
•	☑ 
Public Upload Links (token-based, no login required)
•	☑ 
Automated Email Notifications and reminders
## 📊 Dashboard & Analytics
•	☑ 
Interactive Dashboard with real-time KPIs
•	☑ 
Pivot, Graph, and List views for reporting
•	☑ 
Customer completion tracking
## 🔒 Invoice Control
•	☑ 
Invoice Restriction until due diligence is completed
•	☑ 
Override Mechanism with documented reason (manager only)
________________________________________
## 🛠️ Tech Stack
Backend
Technology	Purpose
Odoo 19	ERP framework
Python 3.10+	Core language
PostgreSQL 15	Relational database
XML	Views & data definitions
OWL (Odoo Web Library)	Frontend components
Frontend (Backend UI)
Technology	Purpose
JavaScript (ES6+)	Client-side logic
OWL Framework	Interactive dashboard
SCSS	Styling
Chart.js	Dashboard charts
Integration
Technology	Purpose
QWeb Templates	Portal & email rendering
Odoo Portal API	Customer self-service
JWT-like Tokens	Public upload authentication
________________________________________
## 📁 Project Structure
```bash
due_diligence/
├── __init__.py
├── __manifest__.py
├── controllers/                # HTTP routes
│   ├── __init__.py
│   ├── main.py                 # Public upload routes
│   └── portal.py               # Customer portal routes
├── data/                       # XML data (templates, sequences)
│   ├── due_diligence_category_data.xml
│   ├── due_diligence_data.xml
│   └── due_diligence_expiry_alert_data.xml
├── models/                     # Business logic
│   ├── __init__.py
│   ├── account_move.py
│   ├── due_diligence_analytics.py
│   ├── due_diligence_approval.py
│   ├── due_diligence_dashboard.py
│   ├── due_diligence_document.py
│   ├── due_diligence_document_category.py
│   ├── due_diligence_document_type.py
│   ├── due_diligence_document_version.py
│   ├── due_diligence_expiry_alert.py
│   ├── due_diligence_public_upload.py
│   ├── res_company.py
│   └── res_partner.py
├── security/                   # Access rights
│   ├── due_diligence_security.xml
│   └── ir.model.access.csv
├── static/
│   ├── description/
│   │   └── icon.png
│   └── src/
│       ├── js/                 # Dashboard & analytics JS
│       ├── scss/               # Styling
│       └── xml/                # OWL templates
├── views/                      # UI definitions
│   ├── account_move_views.xml
│   ├── bulk_upload_wizard_views.xml
│   ├── document_version_restore_wizard_views.xml
│   ├── due_diligence_analytics_views.xml
│   ├── due_diligence_category_views.xml
│   ├── due_diligence_dashboard_views.xml
│   ├── due_diligence_document_type_views.xml
│   ├── due_diligence_document_version_views.xml
│   ├── due_diligence_document_views.xml
│   ├── due_diligence_expiry_alert_views.xml
│   ├── due_diligence_public_upload_views.xml
│   ├── portal_templates.xml
│   ├── res_company_views.xml
│   └── res_partner_views.xml
├── wizard/                     # Transient models
│   ├── __init__.py
│   ├── bulk_upload_wizard.py
│   ├── bulk_verify_wizard.py
│   ├── document_version_restore_wizard.py
│   └── invoice_restriction_wizard.py
└── README.md
```
## 🚀 Getting Started
Prerequisites
•	Odoo 19 (Community or Enterprise)
•	PostgreSQL v14+
•	Python 3.10+
•	Node.js (optional, for asset compilation)
## 1. Clone the Repository
```bash
git clone https://github.com/mimomimikmik/due_diligence.git
cd due_diligence
```
## 2. Place in Odoo Addons
```bash
cp -r due_diligence /path/to/odoo/addons/
```
## 3. Restart Odoo Server
```bash
sudo systemctl restart odoo
# or
./odoo-bin -c odoo.conf
```
## 4. Activate Developer Mode
Navigate to Settings → Activate Developer Mode.
## 5. Update Apps List
Go to Apps → Update Apps List.
## 6. Install the Module
Search for "Due Diligence Management" and click Install.
________________________________________
## ## ⚙️ Configuration
## 1. Enable Due Diligence
Navigate to Due Diligence → Settings (or Settings → General Settings → Due Diligence):
•	✅ Enable Due Diligence Process
•	✅ Restrict Invoice Creation
## 2. Configure Document Types
Navigate to Due Diligence → Document Types:
•	Create document types (e.g., ID Card, Tax ID, Business License)
•	Set is_required flag for mandatory documents
•	Optionally restrict to specific countries
## 3. Configure Document Categories (Optional)
Navigate to Due Diligence → Document Categories:
•	Group document types into logical categories
•	Assign icons and colors for visual identification
## 4. Assign User Groups
Navigate to Settings → Users & Companies → Users:
•	Due Diligence / User — Create, submit, and view documents
•	Due Diligence / Manager — Full access including verify, reject, and restore
________________________________________
## 🔌 Key Components
Models
Model	Description
due.diligence.document	Main document record with versioning
due.diligence.document.type	Document type configuration
due.diligence.document.category	Document category grouping
due.diligence.document.version	Version history for documents
due.diligence.expiry.alert	Expiry monitoring and alerts
due.diligence.public.upload	Public upload link management
due.diligence.approval.rule	Multi-level approval configuration
due.diligence.document.analytics	SQL view for analytics
res.partner (inherit)	Due diligence fields on customers
res.company (inherit)	Due diligence settings
account.move (inherit)	Invoice restriction logic
Document States
State	Description
draft	Document created but not submitted
submitted	Waiting for manager verification
verified	Approved and valid
rejected	Rejected by manager
expired	Past expiry date
Customer Due Diligence Status
Status	Description
not_started	No documents submitted yet
in_progress	Documents being collected/verified
completed	All required documents verified
rejected	One or more documents rejected
________________________________________
## 📖 Usage Guide
## 👤 For Internal Users
Upload a Document
1.	Go to Due Diligence → Due Diligence Documents
2.	Click New
3.	Select Customer and Document Type
4.	Upload the file and fill in details
5.	Click Submit to send for verification
Bulk Upload (ZIP)
1.	Go to Due Diligence → Bulk Upload
2.	Select multiple customers
3.	Choose document type
4.	Upload a ZIP file (one file per customer, in order)
5.	Click Upload Documents
Verify Documents (Manager Only)
1.	Open a submitted document
2.	Click Verify to approve or Reject to decline
3.	For bulk: Go to Due Diligence → Bulk Verify
Send Reminders
•	Send Reminder — Send status-based reminder to customer
•	Remind Verificator — Notify managers about pending verification
## 🌐 For Customers (Portal)
1.	Log in to the customer portal
2.	Navigate to My Documents (or /my/due_diligence)
3.	Click Upload Document
4.	Select document type, upload file, fill details
5.	Click Submit for Verification
## 🔗 Public Upload (No Login)
1.	Manager creates a Public Upload record
2.	Clicks Send to Customer to email the link
3.	Customer accesses /due-diligence/upload/<token>
4.	Uploads documents and submits
________________________________________
## 🔐 Security & Access Rights
User Groups
Group	Permissions
Due Diligence / User	Create, read, write, delete own documents; submit for verification
Due Diligence / Manager	Full access; verify, reject, reset, restore versions; configure settings
Portal	Read own documents; upload and submit; view document types
Public	Access public upload pages via token
Record Rules
•	Users can only access documents belonging to their company
•	Portal users can only access their own documents
•	Public users can only access via valid token
________________________________________
## 🔄 Automated Actions
Scheduled Cron Jobs
Cron Job	Frequency	Description
Due Diligence: Check Expiry Alerts	Daily	Updates expired documents and sends expiry alerts
Email Templates
Template	Trigger
Document Reminder - Upload	Manual / status-based
Document Reminder - Expiry	Cron / manual
Document Reminder - Pending Verification	Manual / submitted
Document Reminder - Pending Verification (Manager)	Manual / urgent
Due Diligence - Portal Link	Manual
Public Upload Link	Manual
Document Expiry Alert	Cron
Document Expiry Reminder	Cron
________________________________________
## 🐛 Troubleshooting
Common Issues
❌ Issue: Invoice creation is blocked
Solution: Ensure the customer's due diligence status is completed, or provide an override reason (manager only).
❌ Issue: Cannot verify document
Solution: Only users in the Due Diligence / Manager group can verify. Check user permissions.
❌ Issue: Public upload link expired
Solution: Create a new public upload record or extend the expiry date.
❌ Issue: Email notifications not sent
Solution: Verify email server configuration and ensure approvers/managers have valid email addresses.
❌ Issue: Document version not created on submit
Solution: Ensure the document has a file attached before submitting.
Debug Routes
Route	Purpose
/due-diligence/test	Verify controller is working
/due-diligence/debug/token/<token>	Debug public upload token
________________________________________
## 📝 Changelog
Version 19.0.1.0
•	✅ Initial release for Odoo 19
•	✅ Document management with versioning
•	✅ Portal and public upload integration
•	✅ Dashboard and analytics
•	✅ Invoice restriction with override
________________________________________
## 👤 Author
Helmi Ananda Putra
•	GitHub: @mimomimikmik
•	Email: npando6@gmail.com
•	LinkedIn: www.linkedin.com/in/helmi-ananda-putra-51284835b
________________________________________
## 📄 License
This module is licensed under the OPL-1 (Odoo Proprietary License v1.0).
________________________________________
## 🙏 Acknowledgments
Built as a production-ready module for Odoo 19.
Inspired by modern enterprise document management best practices.
⭐ If you like this project, please give it a star! ⭐

