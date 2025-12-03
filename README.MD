## 📝 Subscription Service Optimization Documentation

This document explains the design and optimization choices made in the `SubscriptionRepository` class for a subscription management service built with SQLAlchemy and raw SQL overrides.

-----

## 1\. Schema and Index Optimization

The database schema is optimized to support the most frequent read and write operations efficiently.

### A. Subscription Table (`user_subscriptions`)

The core optimization is a composite index on the `user_subscriptions` table:

| Index Name | Columns | Purpose |
| :--- | :--- | :--- |
| `idx_user_status_started` | `user_id`, `status`, `started_at` | Speeds up the critical operation of finding the **active subscription** for a user (`_get_active_subscription`). |
| `status` index (separate) | `status` | Speeds up listing all **active subscriptions** across the platform (`get_active_subscriptions`). |

**Explanation:**

  * **`_get_active_subscription(user_id)`:** This function needs to find the row where `user_id = :id` and `status = 'active'`, ordered by `started_at DESC`, and limited to 1. The `idx_user_status_started` index is a **covering index** for this query's `WHERE` and `ORDER BY` clauses, allowing the database to often fetch the result without touching the main table data (Index Only Scan), resulting in $O(\log n)$ performance.

-----

## 2\. Query Optimization (Raw SQL Overrides)

Per the constraints, raw SQL is used for specific read/write operations that benefit significantly from explicit indexing or avoiding unnecessary ORM overhead.

### A. Atomic State Changes (`purchase_subscription` and `upgrade_subscription`)

  * **Operation:** When a new subscription is purchased or an upgrade occurs, **two database writes** must happen:
    1.  Cancel/update the existing active subscription.
    2.  Insert the new active subscription.
  * **Optimization:** Both functions rely on **explicit `db.session.commit()`** and **`db.session.rollback()`** within a `try/except SQLAlchemyError` block to ensure **atomicity**. If the second `INSERT` fails, the first `UPDATE` is automatically rolled back, guaranteeing the user is always left in a valid, consistent state (either the old subscription is active, or the new one is active).
  * **Raw SQL Usage:** The `UPDATE` and `INSERT` statements are performed using `db.session.execute(text(...))`. This is preferred over ORM manipulation followed by `db.session.flush()` because it:
      * **Bypasses the overhead** of loading ORM instances (e.g., loading all active subscriptions for a user just to cancel them).
      * Allows the `UPDATE` to be executed as a single, optimized set-based operation directly on the table.

### B. Efficient Retrieval of Single Active Subscription (`_get_active_subscription`)

```sql
SELECT id
FROM user_subscriptions
WHERE user_id = :user_id AND status = 'active'
ORDER BY started_at DESC
LIMIT 1
```

  * **Optimization:** This function uses the `idx_user_status_started` composite index.
  * **Pattern (Query-by-ID):** The function first executes the raw SQL query to retrieve **only the `id`** of the single most recent active subscription. It then uses `db.session.query(Subscription).get(row.id)` to fetch the full ORM instance.
  * **Why Raw SQL + ORM Fetch?** This pattern ensures:
    1.  The fast **ID retrieval** is optimized by the covering index.
    2.  The result returned is a fully functional **ORM object**, preserving the benefits of relationships and model methods for the calling code.

### C. Paginated List Queries (e.g., `get_active_subscriptions`)

```sql
SELECT id FROM user_subscriptions
WHERE status = 'active'
  AND (ended_at IS NULL OR ended_at > :now)
ORDER BY started_at DESC
LIMIT :limit OFFSET :offset
```

  * **Optimization:** This uses the same **Query-by-ID** pattern as above.
  * **The Problem:** Traditional ORM pagination (`.query(...).limit(L).offset(O).all()`) can be inefficient because the database often has to scan and sort a large number of rows to find the correct offset, even if the `LIMIT` is small.
  * **The Solution:**
    1.  The raw SQL is executed to retrieve only the `id`s for the current page. The `WHERE` and `ORDER BY` clauses are supported by the `status` index, making the ID retrieval fast.
    2.  The ORM is then used (`.filter(Subscription.id.in_(ids))`) to fetch the full ORM objects.
  * **Benefit:** The expensive `LIMIT/OFFSET` operation only works on the small, indexed `id` and `status` columns, avoiding a full table scan of potentially wide rows for every page.

-----

## 3\. Recommended Further Indexing

While the implementation addresses the constraints, the following composite index is recommended for the generic listing methods:

| Index Name | Columns | Purpose |
| :--- | :--- | :--- |
| `idx_started_desc` | `started_at DESC` | Speeds up `list_subscriptions` and other history queries that sort by `started_at` for pagination efficiency. |

-----

## 4\. Setup and Submission Guide

### ⚙️ Setup Instructions

#### A. Using Docker (Recommended)

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/olaseyo/clue-subscription-service
    cd clue-subscription-service
    ```
2.  **Build and Run:**.
    ```bash
    docker-compose up --build -d
    ```
3.  **Run Tests:** (Assuming tests are run inside the application container).
    ```bash
    docker-compose exec {clue-subscriptions-api} python -m pytest tests/
    ```
   
## OpenAPI Specification
The OpenAPI Specification documentation can be found at http://localhost:8000/doc/swagger-ui

## API Endpoints 
| URL      | Description | Remark  |
|----------|-------------|---------|
| http://localhost:8000/user/create | This endpoint creates a staff account with admin role in order to create products(subscription plans on the platform) | No JWT required
| http://localhost:8000/user/login  | This endpoint logs in a staff account with admin role to obtain a JWT used to create products | No JWT required 
| http://localhost:8000/customer/create | This endpoint creates a customer that potentially purchases, upgrades or cancels a subscription plan | No JWT required  
| http://localhost:8000/customer/login | This endpoint logs in a customer in order to obtain a JWT to make customer based request | No JWT required
| http://localhost:8000/product/create | This endpoint is used by a staff account with an "admin" role to create products(subscription plans) | JWT required
| http://localhost:8000/product/list | This endpoint returns a list of subscription plans available for purchase | No JWT required
| http://localhost:8000/subscription/purchase | This endpoint is used by a customer to purchase a subscription plan | JWT required
| http://localhost:8000/subscription/upgrade | This endpoint is used by a customer to upgrade to a new subscription plan | JWT required
| http://localhost:8000/subscription/cancel | This endpoint is used to cancel a customer's active subscription plan | JWT required
| http://localhost:8000/subscription/active/all | Returns all active subscriptions | No JWT required
| http://localhost:8000/subscription/list | Returns a list of subscriptions in descending order of its start_at column | No JWT required
| http://localhost:8000/subscription/customer/history | Returns the subscription history of a customer | JWT required