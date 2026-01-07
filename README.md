# Personal Finance API Documentation

Welcome to the Personal Finance API. This API allows users to track their income, expenses, and overall financial balances across multiple currencies.

The core feature is a secure, two-party consent system for handling payments between users. This ensures that no user's balance can be affected without their explicit approval, providing a safe and reliable transaction environment.

## Key Features

- **User Authentication:** Secure user registration and login using JWT (JSON Web Tokens).
    
- **Dynamic Balances:** Automatically calculates and displays a user's total balance for each currency based on their financial activities.
    
- **Secure Income Management:** A robust "send-then-approve" workflow for user-to-user payments. Transactions remain `pending` until the recipient either `approves` or `rejects` them.
    
- **Expense & External Income Tracking:** Simple endpoints for logging personal expenses and income from external sources.
    

## Authentication

Authentication is handled via JWT. To access protected endpoints, you must first obtain an access token and include it in the `Authorization` header of your requests as a Bearer token.

### 1. Register New User

Creates a new user account. A `UserProfile` is automatically created for the new user.

- **Endpoint:** `POST /register/`
    
- **Authentication:** None
    
- **Request Body:**
    
    ```json
    {
        "username": "newuser",
        "email": "newuser@example.com",
        "password": "a-strong-password"
    }
    ```
    
- **Success Response (201 Created):**
    
    ```json
    {
        "username": "newuser",
        "email": "newuser@example.com"
    }
    ```
    

### 2. Login (Get JWT Tokens)

Authenticates a user and provides `access` and `refresh` tokens.

- **Endpoint:** `POST /api/token/`
    
- **Authentication:** None
    
- **Request Body:**
    
    ```json
    {
        "username": "newuser",
        "password": "a-strong-password"
    }
    ```
    
- **Success Response (200 OK):**
    
    ```json
    {
        "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    }
    ```
    

---

## User Profile

### 1. Get User Profile & Balances

Retrieves the authenticated user's profile details and a dynamically calculated summary of their financial balances. The balance is calculated as: `(approved received income + external income) - (approved sent income + expenses)`.

- **Endpoint:** `GET /profile/`
    
- **Authentication:** Bearer Token required
    
- **Success Response (200 OK):**
    
    ```json
    {
        "user": {
            "id": 1,
            "username": "testuser",
            "email": "test@example.com"
        },
        "balances": {
            "USD": "550.00",
            "EUR": "-50.00"
        }
    }
    ```
    

---

## Income Management (Send/Approve System)

This system manages peer-to-peer payments. A transaction only affects user balances after it is explicitly approved by the recipient.

### Workflow:

1. **Initiation:** A user (the "sender") creates a payment request for another user (the "recipient"). A new `Income` object is created with a `pending` status.
    
2. **Recipient Action:** The recipient can view the pending request and choose to either **approve** or **reject** it.
    
3. **Cancellation (Optional):** The sender can cancel a payment request as long as it is still `pending`.
    
4. **Completion:** If approved, the status changes to `approved`, and the balances of both users are updated. If rejected, the status changes to `rejected`, and no balances are affected.
    

### Endpoints

#### 1. Send Payment Request

Creates a new payment request and sets its status to `pending`.

- **Endpoint:** `POST /income/send/`
    
- **Authentication:** Bearer Token required
    
- **Request Body:**
    
    ```json
    {
        "recipient_username": "receiverUser",
        "amount": "150.00",
        "currency": "USD",
        "description": "Payment for project work"
    }
    ```
    
- **Success Response (201 Created):**
    
    ```json
    {
        "id": 5,
        "sender": "senderUser",
        "recipient": "receiverUser",
        "created_at": "2024-06-18T16:05:00.123Z",
        "processed_at": null,
        "amount": "150.00",
        "currency": "USD",
        "description": "Payment for project work",
        "status": "pending"
    }
    ```
    

#### 2. Approve a Payment

Allows the **recipient** of a payment request to approve it.

- **Endpoint:** `POST /income/<int:pk>/approve/`
    
- **Authentication:** Bearer Token required (must be the recipient)
    
- **Request Body:** Empty
    
- **Success Response (200 OK):**
    
    ```json
    {
        "success": "Payment approved."
    }
    ```
    
- **Error Response (400 Bad Request):** If the payment is not pending.
    
    ```json
    {
        "error": "This payment is already 'approved'."
    }
    ```
    

#### 3. Reject a Payment

Allows the **recipient** of a payment request to reject it.

- **Endpoint:** `POST /income/<int:pk>/reject/`
    
- **Authentication:** Bearer Token required (must be the recipient)
    
- **Request Body:** Empty
    
- **Success Response (200 OK):**
    
    ```json
    {
        "success": "Payment rejected."
    }
    ```
    

#### 4. Cancel a Payment Request

Allows the **sender** to cancel (delete) a payment request that is still `pending`.

- **Endpoint:** `DELETE /income/<int:pk>/`
    
- **Authentication:** Bearer Token required (must be the sender)
    
- **Success Response (204 No Content):** An empty response indicates successful deletion.
    
- **Error Response (403 Forbidden):** If the user is not the sender or the payment is not pending.
    

#### 5. List Income Transactions

Lists all income transactions (sent and received, regardless of status) for the authenticated user.

- **Endpoint:** `GET /income/`
    
- **Authentication:** Bearer Token required
    
- **Success Response (200 OK):**
    
    ```json
    [
        {
            "id": 5,
            "sender": "senderUser",
            "recipient": "receiverUser",
            "status": "pending",
            // ... other fields
        },
        {
            "id": 4,
            "sender": "anotherUser",
            "recipient": "receiverUser",
            "status": "approved",
            // ... other fields
        }
    ]
    ```
    

---

## Expenses & External Incomes

These endpoints are for managing transactions that only involve the user and an external entity.

### 1. List/Create Expenses

- **Endpoint:** `GET /expenses/` (List), `POST /expenses/` (Create)
    
- **Authentication:** Bearer Token required
    
- **POST Request Body:**
    
    ```json
    {
        "name": "Office Supplies",
        "price": "75.50",
        "currency": "USD"
    }
    ```
    

### 2. List/Create External Incomes

- **Endpoint:** `GET /external-incomes/` (List), `POST /external-incomes/` (Create)
    
- **Authentication:** Bearer Token required
    
- **POST Request Body:**
    
    ```json
    {
        "source": "Client ABC",
        "amount": "1200.00",
        "currency": "USD"
    }
    ```
