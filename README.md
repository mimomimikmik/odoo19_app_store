# Odoo 19 App Store

A collection of custom Odoo 19 modules developed for **Due Diligence** management, **Project & Task Access Restriction**, and **Task Stage Movement Restriction**.

---

## 📦 Module List

| No | Module Name | Version | Category | Short Description |
|----|-------------|---------|----------|-------------------|
| 1 | `due_diligence` | 19.0.1.0 | Sales | Customer document verification & compliance workflow management |
| 2 | `project_task_access` | 19.0.1.0 | Project | Restrict project & task visibility based on user permissions |
| 3 | `task_stage_restriction` | 19.0.1.0 | Project | Restrict task stage movement based on user settings |

---

## 🗂️ Repository Structure
```bash
odoo19_app_store/
├── due_diligence/
├── project_task_access/
├── task_stage_restriction/
└── README.md
```

1️⃣ Module: due_diligence
📋 Description
A comprehensive module for managing customer document verification, monitoring due diligence status, and controlling invoice creation through a structured compliance workflow.
✨ Key Features
•	Document Type Management – Manage required document types
•	Document Verification – Document verification by managers
•	Due Diligence Tracking – Per-customer status tracking
•	Invoice Approval Control – Block invoices if due diligence is not completed
•	Dashboard Monitoring 📊 – Interactive dashboard with KPIs & charts
•	Version Control – Document version management (upload, restore, history)
•	Portal Integration 🌐 – Customers can upload documents via the portal
•	Analytics & Reporting 📈 – Pivot, graph, and analytics views
•	Public Upload Link – No-login upload link for customers
•	Expiry Alert – Automatic notifications for documents nearing expiry
•	Bulk Upload/Verify/Reject – Bulk operations for efficiency
•	Approval Workflow – Multi-level approval rules
📁 Folder Structure
```bash
due_diligence/
├── init.py
├── manifest.py
├── controllers/
│   ├── main.py              # Public upload & debug routes
│   ├── portal.py            # Portal customer routes
│   └── init.py
├── data/
│   ├── due_diligence_category_data.xml
│   ├── due_diligence_data.xml   # Mail templates, sequences, menu
│   └── due_diligence_expiry_alert_data.xml
├── models/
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
│   ├── res_partner.py
│   └── init.py
├── security/
│   ├── due_diligence_security.xml
│   └── ir.model.access.csv
├── static/
│   ├── description/icon.png
│   └── src/
│       ├── js/              # Dashboard, analytics, drag-drop
│       ├── scss/            # Styling
│       └── xml/             # OWL templates
├── views/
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
└── wizard/
    ├── bulk_upload_wizard.py
    ├── bulk_verify_wizard.py
    ├── document_version_restore_wizard.py
    ├── invoice_restriction_wizard.py
    └── init.py
```


🔧 Dependencies
```bash
['account', 'mail', 'web', 'portal', 'website', 'base']
```

🚀 Installation Guide
1.	Copy the due_diligence folder into your Odoo addons directory
2.	Restart the Odoo service
3.	Enable Developer Mode
4.	Open Apps → Update Apps List
5.	Search for Due Diligence Management → Install
⚙️ Configuration
1.	Open Due Diligence → Settings
2.	Enable Enable Due Diligence Process
3.	Configure Restrict Invoice Creation as needed
4.	Manage the required Document Types
🔐 Security Groups
•	due_diligence.group_due_diligence_user – Regular user
•	due_diligence.group_due_diligence_manager – Manager (verification)
🌐 Routes
Route	Method	Auth	Description
/due-diligence/test	GET	public	Test route
/due-diligence/upload/<token>	GET	public	Public upload page
/due-diligence/upload/<token>/submit	POST	public	Submit upload
/my/due_diligence	GET	user	Portal list
/my/due_diligence/<id>	GET	user	Portal detail
/my/due_diligence/upload	POST	user	Portal upload
/my/due_diligence/submit/<id>	GET	user	Submit document
/my/due_diligence/download/<id>	GET	user	Download document
📧 Mail Templates
•	mail_template_document_reminder – Upload reminder
•	mail_template_document_expiry_reminder – Expiry reminder
•	mail_template_document_pending_verification – Pending verification
•	mail_template_document_pending_verification_manager – URGENT pending
•	mail_template_portal_link – Portal link
•	mail_template_public_upload_link – Public upload link
•	mail_template_expiry_alert – Expiry alert
•	mail_template_expiry_reminder – Expiry reminder
⏰ Cron Jobs
•	ir_cron_check_expiry_alerts – Check expiry alerts (daily)
________________________________________
2️⃣ Module: project_task_access
📋 Description
A module to restrict project and task visibility based on user configuration. Users can only view projects/tasks to which they have been explicitly granted access.
✨ Key Features
•	Global User Flag – Toggle view_limited_projects_tasks on the user
•	Project-level Access – access_limited_users field on the project
•	Task-level Access – access_limited_users field on the task
•	Custom Record Rules – Disables the default project rules & replaces them
•	Automatic Filtering – Projects/tasks without restricted users = visible to everyone
📁 Folder Structure
```bash
project_task_access/
├── init.py
├── manifest.py
├── models/
│   ├── project_project.py    # access_limited_users on project
│   ├── project_task.py       # access_limited_users on task
│   ├── res_users.py          # view_limited_projects_tasks
│   └── init.py
├── security/
│   └── project_task_access_security.xml
├── static/description/icon.png
└── views/
    ├── project_views.xml
    ├── res_users_views.xml
    ├── task_views.xml
```

🔧 Dependencies
```bash
['project', 'base', 'mail']
```

🚀 Installation Guide
1.	Copy the project_task_access folder into addons
2.	Restart Odoo & Update Apps List
3.	Install User Restrictions for Projects and Tasks
⚙️ Configuration
1.	Open Settings → Users & Companies → Users
2.	Select a user → Preferences tab
3.	Enable View Limited Projects and Tasks
4.	Open a project/task → select Access Limited Users
🔐 How It Works
•	The old record rules (project & task) are disabled (active=False)
•	New record rules are added with the following domain:


```bash
['|', ('access_limited_users', '=', False), ('access_limited_users', 'in', [user.id])]
```

•	Meaning: projects/tasks without restricted users → visible to everyone; with restricted users → only visible to the listed users
________________________________________
3️⃣ Module: task_stage_restriction
📋 Description
A module to restrict task stage movement (kanban drag & drop or form) based on global user settings or task-specific settings.
✨ Key Features
•	Global User Restriction – restrict_task_stage flag on the user
•	Task-specific Restriction – restrict_stage_movement flag on the task
•	Allowed Movers – List of users allowed to move the task
•	Computed Status – stage_restricted & stage_restriction_reason
•	Override write() & stage_move() – Validation when the stage changes
•	Independent from the visibility module – Can be used separately
📁 Folder Structure
```bash
task_stage_restriction/
├── init.py
├── manifest.py
├── models/
│   ├── project_task.py            # Stage fields & validation
│   ├── res_users.py               # restrict_task_stage
│   ├── task_stage_restriction.py  # Helper model
│   └── init.py
├── static/description/icon.png
└── views/
    ├── project_task_views.xml
    ├── project_task_views_old1.xml
    ├── res_users_views.xml
    └── task_views.xml
```

🔧 Dependencies
```bash
['project', 'base', 'mail']
```

## 🚀 Installation Guide
1.	Copy the task_stage_restriction folder into addons
2.	Restart Odoo & Update Apps List
3.	Install Task Stage Restriction
## ⚙️ Configuration
## A. Global Restriction (per user)
1.	Open Settings → Users → Preferences
2.	Enable 🌍 Global Stage Restriction → Restrict Task Stage
3.	That user will not be able to move any task (except admin)
## B. Task-specific Restriction
1.	Open the task form → 🔒 Access and Restriction tab
2.	Enable Restrict Stage Movement
3.	Select Allowed Stage Movers (users who are permitted)
4.	If left empty → all users will be blocked
## 🔐 Validation Rules
Condition	Result
Admin (base.group_system)	✅ Can move
Task restrict_stage_movement=True, user in allowed_stage_movers	✅ Can move
Task restrict_stage_movement=True, user NOT in the list	❌ Blocked
Task restrict_stage_movement=True, list is empty	❌ Blocked (everyone)
User restrict_task_stage=True	❌ Blocked (global)
________________________________________
## 🛠️ System Requirements
•	Odoo 19.0 (Community or Enterprise)
•	Python 3.10+
•	PostgreSQL 14+
•	Built-in modules: base, mail, project, account, portal, website
________________________________________
## 📦 How to Install All Modules
1.	Clone / copy all folders into the addons directory:
```bash
cp -r odoo19_app_store/* /path/to/odoo/addons/
```

2.  Set permissions (optional):
```bash
chown -R odoo:odoo /path/to/odoo/addons/
```
3.  Restart the Odoo service:
```bash
sudo systemctl restart odoo
```
4.  Enable Developer Mode in Odoo
5.  Update Apps List:
```bash
Open Apps → click Update Apps List
```
6.  Install the modules one by one:
```bash
a. Search for Due Diligence Management → Install
b. Search for User Restrictions for Projects and Tasks → Install
c. Search for Task Stage Restriction → Install
```

________________________________________
## 🧪 Testing
Due Diligence
1.	Open Due Diligence → Dashboard for monitoring
2.	Create a customer → Due Diligence tab → Start Process
3.	Upload documents via portal or backend
4.	Manager verifies/rejects documents
5.	Try to create an invoice → it will be blocked if not yet complete
Project Task Access
6.	Open a user → enable View Limited Projects and Tasks
7.	Create a project/task → set Access Limited Users
8.	Log in as another user → check visibility
Task Stage Restriction
9.	Open a user → enable Restrict Task Stage
10.	Log in as that user → try to drag a task on the kanban
11.	A UserError should appear
________________________________________
## 👨‍💻 Author
Helmi Ananda Putra
________________________________________
## 📄 License
• due_diligence → OPL-1
• project_task_access → LGPL-3
• task_stage_restriction → LGPL-3
________________________________________
## 📝 Changelog
v19.0.1.0
• ✨ Initial release for Odoo 19
• ✅ Due Diligence with dashboard, portal, public upload
• ✅ Project Task Access restriction
• ✅ Task Stage Restriction (global & per-task)
________________________________________
## 🤝 Contributing
To contribute, please open an issue or submit a pull request in this repository.
________________________________________
## 📞 Support
For questions or assistance, please contact the author or open an issue in the repository.
```bash
---

**Note:** The README.md above has been fully translated into English. All Indonesian words have been converted — including section headers, descriptions, configuration steps, testing instructions, changelog, contributing, and support sections. The markdown code fences have also been fixed (previously they were opened with ` ```bash ` but the final closing fence was moved outside the block).
```