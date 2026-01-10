# 📖 Family Budget API Documentation
## Overview

**Base URL**: `http://<your-domain>/api`  
**Authentication**: All endpoints (except Register/Login) require a **Bearer Token** in the header.  
**Header Format**: `Authorization: Bearer <access_token>`

---

## 🔐 Authentication

### 1. Register User

Create a new account.

- **Mode A (Join)**: Provide `family_code` to join an existing family.
    
- **Mode B (Create)**: Provide `family_name` to start a new family (you become the **Provider**).
    
- **Endpoint**: `POST /register/`
    
- **Auth Required**: No
    

**Request Body (Join Family):**

JSON

```json
{
  "username": "john_doe",
  "password": "securePassword123",
  "family_code": "AB12"
}
```

**Request Body (Create Family):**

JSON

```json
{
  "username": "jane_doe",
  "password": "securePassword123",
  "family_name": "The Smiths"
}
```

**Response (201 Created):**

JSON

```json
{
  "id": 1,
  "username": "jane_doe",
  "message": "User registered successfully.",
  "family_name": "The Smiths",
  "family_join_code": "A1B2",
  "role": "Provider"
}
```

### 2. Login (Get Token)

Obtain access and refresh tokens.

- **Endpoint**: `POST /token/`
    
- **Auth Required**: No
    

**Request Body:**

JSON

```json
{
  "username": "jane_doe",
  "password": "securePassword123"
}
```

**Response (200 OK):**

JSON

```json
{
  "refresh": "eyJ0eX...",
  "access": "eyJ0eX...",
  "groups": ["providers"]  // Empty array [] if normal member
}
```

### 3. Get Family Usernames

Get a list of other members in the family (useful for dropdowns when sending money).

- **Endpoint**: `GET /auth/usernames/`
    
- **Response (200 OK):**
    

JSON

```json
{
  "status": "success",
  "usernames": ["john_doe", "kid_1"],
  "count": 2
}
```

---

## 💸 Expenses

### 1. List & Create Expenses

- **Endpoint**: `GET /expenses/` | `POST /expenses/`
    

**Query Parameters (GET):**  
| Parameter | Type | Description |  
| :--- | :--- | :--- |  
| `startDate` | Date (YYYY-MM-DD) | Filter start date |  
| `endDate` | Date (YYYY-MM-DD) | Filter end date |  
| `category` | String | Filter by exact category name |  
| `search` | String | Case-insensitive search on expense name/type |

**Request Body (POST):**

JSON

```json
{
  "date": "2023-10-25",
  "category": "بقالة", 
  "type": "Milk and Eggs",
  "quantity": "2",
  "unit": "cartons",
  "price": "5000",
  "currency": "SYP"
}
```

**Response (200 OK / 201 Created):**

JSON

```json
[
  {
    "id": 10,
    "user": "jane_doe",
    "date": "2023-10-25",
    "category": "بقالة",
    "type": "Milk and Eggs",
    "quantity": "2.00",
    "unit": "cartons",
    "price": "5000.00",
    "currency": "SYP"
  }
]
```

### 2. Expense Detail

Read, Update, or Delete a specific expense.

- **Endpoint**: `GET` | `PUT` | `DELETE` `/expenses/<id>/`
    

---

## 💰 Income & Transfers

### 1. Receive Payment (Internal)

Record money received from another family member.

- **Endpoint**: `POST /income/receive/`
    

**Request Body:**

JSON

```json
{
  "sender_username": "john_doe",
  "amount": "150.00",
  "currency": "USD"
}
```

### 2. Add External Income

Record income from outside (Salary, etc.).

- **Endpoint**: `POST /income/external/`
    

**Request Body:**

JSON

```json
{
  "source": "Salary Oct",
  "amount": "2000.00",
  "currency": "USD",
  "date": "2023-10-01",
  "is_initial_balance": false
}
```

### 3. Unified Income List

View both Internal transfers and External income in one timeline.

- **Endpoint**: `GET /income/list/`
    

**Response (200 OK):**

JSON

```json
[
  {
    "id": 5,
    "type": "external",
    "sender": null,
    "recipient": "jane_doe",
    "source": "Salary",
    "date": "2023-10-01",
    "amount": "2000.00",
    "currency": "USD"
  },
  {
    "id": 8,
    "type": "internal",
    "sender": "john_doe",
    "recipient": "jane_doe",
    "source": null,
    "date": "2023-10-05",
    "amount": "50.00",
    "currency": "USD"
  }
]
```

---

## 📊 Analytics & Stats

### 1. User Balance

Get current calculated balance per currency.

- **Endpoint**: `GET /balance/`
    

**Response (200 OK):**

JSON

```json
{
  "username": "jane_doe",
  "balances": {
    "USD": 250.00,
    "SYP": -5000.00
  }
}
```

### 2. Statistics

Get detailed spending reports.

- **Endpoint**: `GET /statistics/`
    

**Query Parameters:**  
| Parameter | Required | Description |  
| :--- | :--- | :--- |  
| `startDate` | Yes | YYYY-MM-DD |  
| `endDate` | Yes | YYYY-MM-DD |  
| `username` | No | (Provider Only) View stats of another user |

**Response (200 OK):**  
Returns an object keyed by currency code.

JSON

```json
{
  "USD": {
    "total_expense": 100.00,
    "total_income": 500.00,
    "category_percentages": {
      "groceries": 60.5,
      "transport": 39.5
    }
  },
  "SYP": {
    "total_expense": 0,
    "total_income": 0,
    "category_percentages": {}
  }
}
```

---

## 👨‍👩‍👧‍👦 Family Management (Provider Only)

### 1. View Family Code

Available to all members.

- **Endpoint**: `GET /family/code/`
    

### 2. List Family Members

- **Endpoint**: `GET /family/members/`
    
- **Permission**: Provider only.
    

**Response (200 OK):**

JSON

```json
[
  {
    "id": 2,
    "username": "john_doe",
    "email": "john@example.com",
    "is_provider": false,
    "balance_overview": { "USD": 50.0 }
  }
]
```

### 3. Manage Roles

Promote or demote a user.

- **Endpoint**: `PATCH /family/members/<user_id>/role/`
    
- **Permission**: Provider only.
    

**Request Body:**

JSON

```json
{
  "action": "promote" // or "demote"
}
```

### 4. View User Expenses

See specific expenses of a family member.

- **Endpoint**: `GET /provider/users/<user_id>/expenses/`
    
- **Permission**: Provider only.
    
- **Query Params**: Same as standard Expense List (`startDate`, `endDate`, `category`, `search`).
    

---

## ⚠️ Common Status Codes

|Code|Meaning|Description|
|---|---|---|
|`200`|OK|Request succeeded.|
|`201`|Created|Resource created successfully.|
|`204`|No Content|Resource deleted successfully.|
|`400`|Bad Request|Validation error (check response body for details).|
|`401`|Unauthorized|Token missing or expired.|
|`403`|Forbidden|You do not have permission (e.g., Member trying to access Provider view).|
|`404`|Not Found|Resource or Endpoint does not exist.|