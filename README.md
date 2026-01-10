Here is a comprehensive README file based on the code provided. It covers the application's architecture, features, installation, and API usage.

***

# Family Budget Tracker API

A robust Django-based REST API designed to help families manage their finances collaboratively. This application allows users to track expenses, manage multiple currencies, handle internal transfers between family members, and monitor external income sources, all within a secure, role-based environment.

## 🚀 Key Features

### 👨‍👩‍👧‍👦 Family Management
*   **Dual Registration Modes**:
    *   **Create Family**: Users can start a new family group upon registration. The creator is automatically assigned the **Provider** (Admin) role.
    *   **Join Family**: Users can join an existing family using a unique **Join Code**.
*   **Family Code**: View and share the unique 4-character hex code to invite new members.
*   **Member Management**: View all family members and their statuses.

### 🛡️ Role-Based Access Control (RBAC)
*   **Providers (Admins)**:
    *   Can view expense histories of other family members.
    *   Can promote or demote other members to/from the Provider role.
    *   Safety checks prevent a family from being left without a provider.
*   **Members**:
    *   Can manage their own expenses and incomes.
    *   Can view their own statistics and balances.

### 💰 Financial Tracking
*   **Multi-Currency Support**: Seamlessly handle balances and transactions in different currencies (e.g., USD, SYP) simultaneously.
*   **Expenses**:
    *   Detailed logging with categories (Groceries, Transport, Bills, etc.).
    *   Track quantity, units, and precise pricing.
    *   Advanced search and filtering by date range, category, or text.
*   **Income**:
    *   **External Income**: Log income from outside sources (Salary, Gifts, Initial Balance).
    *   **Internal Transfers**: Send and receive money between family members.

### 📊 Analytics & Balances
*   **Real-time Balance**: Automatically calculated based on total income (internal + external) minus total expenses per currency.
*   **Statistics**:
    *   Date-range filtered reports.
    *   Spending breakdown by category percentages.
    *   Total income vs. total expense per currency.

---

## 🛠️ Tech Stack
*   **Framework**: Django & Django REST Framework (DRF)
*   **Authentication**: JWT (JSON Web Tokens) via `rest_framework_simplejwt`
*   **Database**: SQLite (Default) / Compatible with PostgreSQL/MySQL

---

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| POST | `/api/register/` | Register a new user (requires `family_name` to create or `family_code` to join). |
| POST | `/api/token/` | Login and obtain JWT access/refresh tokens. |
| POST | `/api/token/refresh/` | Refresh access token. |

### Family & Members
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| GET | `/api/family/code/` | Retrieve the family name and join code. |
| GET | `/api/family/members/` | List all family members (Provider only). |
| PATCH | `/api/family/members/<id>/role/` | Promote/Demote a member (Provider only). |
| GET | `/api/auth/usernames/` | Get a list of usernames in the family (for transfers). |

### Expenses
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| GET/POST | `/api/expenses/` | List or Create expenses. Supports filters: `startDate`, `endDate`, `category`, `search`. |
| GET/PUT/DEL| `/api/expenses/<id>/` | Retrieve, update, or delete a specific expense. |

### Income
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| POST | `/api/income/receive/` | Record an internal payment received from another family member. |
| POST | `/api/income/external/` | Record external income (e.g., Salary). |
| GET | `/api/income/list/` | Get a unified list of all incomes (Internal & External). |
| GET | `/api/income/history/` | Get history of internal transfers (Sent & Received). |
| GET/PUT/DEL| `/api/income/external/<id>/` | Manage specific external income records. |

### Statistics & Provider Tools
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| GET | `/api/balance/` | Get current user balance for all currencies. |
| GET | `/api/statistics/` | Get financial stats. Providers can query other users via `username` param. |
| GET | `/api/provider/all-user-profiles/` | List detailed profiles of family members (Provider only). |
| GET | `/api/provider/users/<id>/expenses/` | View specific user expenses (Provider only). |

---

## 📦 Installation & Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd <project_directory>
    ```

2.  **Create a virtual environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies:**
    *(Note: Ensure you have `django`, `djangorestframework`, and `djangorestframework-simplejwt` installed)*
    ```bash
    pip install django djangorestframework djangorestframework-simplejwt
    ```

4.  **Run Migrations:**
    ```bash
    python manage.py migrate
    ```

5.  **Run the Server:**
    ```bash
    python manage.py runserver
    ```

---

## 📝 Usage Examples

### Registration (Creating a Family)
**POST** `/api/register/`
```json
{
    "username": "dad_account",
    "password": "securepassword",
    "family_name": "The Smiths"
}
```
*Response includes the new `family_join_code`.*

### Registration (Joining a Family)
**POST** `/api/register/`
```json
{
    "username": "son_account",
    "password": "securepassword",
    "family_code": "A1B2"
}
```

### Adding an Expense
**POST** `/api/expenses/`
```json
{
    "date": "2023-10-27",
    "category": "بقالة",
    "type": "Milk and Eggs",
    "quantity": "1",
    "price": "25.50",
    "currency": "USD"
}
```

---

Is there anything else you would like to know about the code or specific API functionality?
