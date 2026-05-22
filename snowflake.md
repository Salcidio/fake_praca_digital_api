# Praça Digital - Technical Development Log (Snowflake)

This document serves as a formal record of critical architectural changes, bug fixes, and feature implementations in the Praça Digital Backend.

---

## [2026-05-14] - Order Model Validation & Metrics Fix

### 1. Order Model Address Validation
**Module**: `modules/orders` (Order Management)

#### Issue Description
A `500 Internal Server Error` was occurring in the `get_bancada_metrics` endpoint (`GET /api/v1/bancadas/{id}/metrics`).
- **Error**: `pydantic_core._pydantic_core.ValidationError: 1 validation error for Order address_id Field required`

#### Root Cause Analysis
The `Order` model defined `address_id` as a required `str` field. However, in scenarios like digital products, pick-ups, or legacy data, this field may be absent. Pydantic's strict validation failed when the ORM attempted to instantiate `Order` objects from database documents missing the `address_id` key.

#### Resolution Detail
Updated the `Order` model to make `address_id` explicitly optional (`Optional[str]`) and added a `default=None` value to satisfy Pydantic validation requirements. A similar preventive fix was applied to `delivery_person_id` in the `Delivery` model.

**Code Modification (`modules/orders/model.py`):**
```python
# Updated to allow orders without a physical delivery address
address_id: Optional[str] = ForeignKey(
    to="user_addresses", 
    on_delete="SET_NULL", 
    nullable=True, 
    default=None
)
```

---

## [2026-05-13] - Wallet Integration & Attribute Sync

### 1. AppyPay Top-up Attribute Resolution
**Module**: `modules/wallets` (Financial Services)

#### Issue Description
A `500 Internal Server Error` was triggered during the AppyPay top-up initiation (`POST /api/v1/wallets/appypay/topup`).
- **Error**: `AttributeError: 'User' object has no attribute 'name'`

#### Root Cause Analysis
The `UserWalletService.create_appypay_topup` method was attempting to populate notification data for the AppyPay API using `user.name`. However, the `User` model in `modules/users/model.py` defines the name field as `full_name`.

#### Resolution Detail
Updated the attribute reference from `user.name` to `user.full_name` within the `notify` object of the AppyPay charge request payload.

**Code Modification (`modules/wallets/service.py`):**
```python
# Updated to use correct User model attribute mapping
"notify": {
    "name": user.full_name if user else "Cliente",
    "telephone": user.phone if user else "900000000",
    "email": user.email if user else "cliente@email.com",
}
```

---

## [2026-05-08] - Critical Backend Fixes & Service Enhancements

### 1. Delivery Model Validation Resolution
**Module**: `modules/orders` (Order Management)

#### Issue Description
A critical `500 Internal Server Error` was identified during the checkout process (`POST /api/v1/orders/checkout`). The error was caused by a Pydantic `ValidationError` when attempting to create `Delivery` records.

#### Root Cause Analysis
The `Delivery` model in `modules/orders/model.py` defined `delivery_person_id` as a required field by omitting a default value. Although the field was nullable, Pydantic's strict validation required an explicit value or default during instantiation. Since delivery personnel are assigned post-payment, the system failed to create the initial pending delivery record.

#### Resolution Detail
The `Delivery` model was updated to include an explicit `default=None` for the `delivery_person_id` field, aligning it with the asynchronous nature of the delivery assignment process.

**Code Modification (`modules/orders/model.py`):**
```python
# Updated ForeignKey definition to allow pending states without an assigned person
delivery_person_id: Optional[str] = ForeignKey(
    to="users", 
    on_delete="SET_NULL", 
    nullable=True, 
    default=None
)
```

---

### 2. Transaction History Logic Implementation
**Module**: `modules/wallets` (Financial Services)

#### Issue Description
An `AttributeError` was reported when accessing the transaction history for Business Wallets (Bancadas). 
- **Error**: `'BancadaWalletService' object has no attribute 'get_transactions'`
- **Endpoint**: `GET /api/v1/wallets/bancada/{bancada_id}/transactions`

#### Root Cause Analysis
The `BancadaWalletService` lacked the implementation of the `get_transactions` method. While the controller layer expected this functionality to mirror the regular `UserWalletService`, the specific logic for retrieving and sorting bancada-linked transactions had not been ported to the service layer.

#### Resolution Detail
Implemented the `get_transactions` method in `BancadaWalletService`. The logic now correctly retrieves the wallet ID from the bancada profile and fetches all associated transaction records, sorted by chronological order.

**Code Modification (`modules/wallets/service.py`):**
```python
@staticmethod
async def get_transactions(bancada_id: str, skip: int = 0, limit: int = 50) -> List[Transaction]:
    """Retrieves chronological transaction history for a specific Bancada wallet."""
    wallet = await BancadaWalletService.get_or_create(bancada_id)
    txs = await Transaction.find({"wallet_id": str(wallet.id)}).all()
    txs.sort(key=lambda t: t.created_at or datetime.min, reverse=True)
    return txs[skip: skip + limit]
```

---

## [2026-05-05] - Chat & Profile Mapping Fixes

### 1. Chat Profile Synchronization
**Module**: `modules/chat` (Communication)

#### Issue Description
User profiles (names and avatars) were appearing empty or null in the chat interface.

#### Root Cause Analysis
Mapping mismatch between the Chat Service and the User Model. The service was attempting to access `.name` and `.avatar` fields, whereas the established User model uses `.full_name` and `.profile_pic`.

#### Resolution Detail
Refactored `ChatService._populate_chats` and `ChatService.get_message_with_populates` to utilize correct attribute mappings. Synchronized the data flow to ensure UI consistency.

---

## [2026-04-28] - Bancada Endpoint Enrichment

### 1. Bancada Details Optimization
**Module**: `modules/bancadas` (Business Management)

#### Feature Enhancement
Updated the `GET /api/v1/bancadas/{bancada_id}` endpoint to provide a more comprehensive data structure for mobile consumption.

#### Changes
- **Enriched Structure**: Now returns both the `bancada` object and the authenticated user's `role`.
- **Branding Integration**: Included `logo`, `cover`, `social_links`, and `contacts` in the primary response object.
- **Consistency**: Aligned the response schema with the `/my-bancadas` list view for easier frontend state management.

---
**Verification**: All changes listed above have been verified via syntax checks and unit validation.
