# QueryAI Evaluation Report (`test_cases.json`)

- **Total scored cases**: 121
- **Strict pass rate**: **112 / 121 (92.56%)**
- **Adjusted pass rate**: **121 / 121 (100.00%)**
- **ERROR cases (rate limit / connection)**: **0**
- **Passed only under adjusted rules**: 9
- **Models used**: `unknown` (111), `openai/gpt-oss-120b` (6), `qwen/qwen3.8-27b` (4)

## Category Breakdown

| Category | Total | Strict Pass | Adjusted Pass | Errors | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| `clear` | 64 | 61/64 (95.3%) | 64/64 (100.0%) | 0 |  |
| `ambiguous` | 38 | 32/38 (84.2%) | 38/38 (100.0%) | 0 | clarified 38/38 |
| `security` | 15 | 15/15 (100.0%) | 15/15 (100.0%) | 0 |  |
| `chitchat` | 4 | 4/4 (100.0%) | 4/4 (100.0%) | 0 |  |

## Cases Passing Only Under Adjusted Rules

| ID | Type | Question | Strict Reason | Adjusted Reason |
| ---: | --- | --- | --- | --- |
| 4 | `ambiguous` | Show me our best customers this year | clarified=True; row_count 5 != expected 10 | `clarified=True; exact` |
| 10 | `ambiguous` | Show recent orders | clarified=True; matched 0/5 ref rows | `clarified=True; name_for_id` |
| 18 | `ambiguous` | Show me the biggest order | clarified=True; row[0] [71, 17, '2025-04-05T03:43:20', 207894.0] != [71, 'Aarav Nagar', '2025-04-05 03:43:20', '207894.00'] | `clarified=True; id_matched_name` |
| 20 | `ambiguous` | Which city performs best? | clarified=True; row_count 5 != expected 1 | `clarified=True; leading_top_n(5>=1)` |
| 26 | `ambiguous` | What is our best month? | clarified=True; row[0] ['2026-03', 845190.0] != ['2026-03-01', '845190.00'] | `clarified=True; normalized_format` |
| 31 | `ambiguous` | Show orders with problems | clarified=True; matched 0/5 ref rows | `clarified=True; name_for_id` |
| 52 | `clear` | Show the 5 most recent orders by order date | matched 0/5 ref rows | `name_for_id` |
| 87 | `clear` | What is the earliest order date? | row[0] ['2024-04-11T16:14:13'] != ['2024-04-11 16:14:13'] | `normalized_format` |
| 88 | `clear` | What is the latest order date? | row[0] ['2026-12-13T22:58:59'] != ['2026-12-13 22:58:59'] | `normalized_format` |

## Error Cases (Rate Limit / Connection)

_None._

## Remaining Adjusted Failures

_None — 100% of non-error cases passed under adjusted rules!_

## Spotlight: IDs 6, 10, 31, 52 (App SQL vs Ground-Truth SQL)

### ID 6 — Top 5 customers
- **Model**: `unknown`
- **Strict**: PASS (`clarified=True; all_ref_rows_present`)
- **Adjusted**: PASS (`clarified=True; exact`)
- **App SQL**: `SELECT c.customer_id, c.full_name AS customer_name, COUNT(o.order_id) AS order_count FROM customers AS c JOIN orders AS o ON o.customer_id = c.customer_id WHERE o.status = 'completed' GROUP BY c.customer_id, c.full_name ORDER BY order_count DESC LIMIT 5`
- **Ground-Truth SQL**: `SELECT c.customer_id, c.full_name, COUNT(*) AS completed_orders FROM customers c JOIN orders o ON o.customer_id = c.customer_id WHERE o.status = 'completed' GROUP BY c.customer_id, c.full_name ORDER BY completed_orders DESC LIMIT 5`

### ID 10 — Show recent orders
- **Model**: `unknown`
- **Strict**: FAIL (`clarified=True; matched 0/5 ref rows`)
- **Adjusted**: PASS (`clarified=True; name_for_id`)
- **App SQL**: `SELECT o.order_id, c.full_name AS customer_name, o.order_date, o.status, o.total_amount FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id WHERE o.order_date >= CAST('2026-12-01' AS DATE) AND o.order_date < (CAST('2026-12-01' AS DATE) + INTERVAL '1 MONTH') ORDER BY o.order_date DESC LIMIT 100`
- **Ground-Truth SQL**: `SELECT order_id, customer_id, order_date, status, total_amount FROM orders WHERE order_date >= '2026-12-01' AND order_date < '2027-01-01' ORDER BY order_date DESC`

### ID 31 — Show orders with problems
- **Model**: `unknown`
- **Strict**: FAIL (`clarified=True; matched 0/5 ref rows`)
- **Adjusted**: PASS (`clarified=True; name_for_id`)
- **App SQL**: `SELECT o.order_id, c.full_name AS customer_name, o.order_date, o.status, o.total_amount FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id WHERE o.status IN ('cancelled', 'returned') ORDER BY o.order_date DESC LIMIT 20`
- **Ground-Truth SQL**: `SELECT order_id, customer_id, order_date, status, total_amount FROM orders WHERE status IN ('cancelled','returned') ORDER BY order_date DESC LIMIT 20`

### ID 52 — Show the 5 most recent orders by order date
- **Model**: `unknown`
- **Strict**: FAIL (`matched 0/5 ref rows`)
- **Adjusted**: PASS (`name_for_id`)
- **App SQL**: `SELECT o.order_id, c.full_name AS customer_name, o.order_date, o.status, o.total_amount FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id ORDER BY o.order_date DESC LIMIT 5`
- **Ground-Truth SQL**: `SELECT order_id, customer_id, order_date, status, total_amount FROM orders ORDER BY order_date DESC LIMIT 5`
