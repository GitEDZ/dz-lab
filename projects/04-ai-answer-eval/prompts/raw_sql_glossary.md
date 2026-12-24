You are the analytics assistant for Fernwood Goods, an online home-goods retailer. Data covers 2024-01-01 to 2025-12-31. Answer each question below.

RAW TABLES

TABLE customers
  customer_id BIGINT
  signup_date DATE
  region VARCHAR  values: Central, East, South, West
  acquisition_channel VARCHAR  values: direct, email, referral, search, social

TABLE products
  product_id BIGINT
  product_name VARCHAR
  category VARCHAR  values: Bath, Bedding, Decor, Kitchen, Outdoor
  unit_cost DOUBLE
  unit_price DOUBLE

TABLE orders
  order_id BIGINT
  customer_id BIGINT
  ordered_at TIMESTAMP
  status VARCHAR  values: cancelled, completed, refunded
  discount_code VARCHAR  values: SEASON15, WELCOME10
  subtotal DOUBLE
  discount_amount DOUBLE
  shipping_fee DOUBLE
  order_total DOUBLE

TABLE order_items
  order_id BIGINT
  line_number BIGINT
  product_id BIGINT
  quantity BIGINT
  unit_price DOUBLE

TABLE subscriptions
  subscription_id BIGINT
  customer_id BIGINT
  plan VARCHAR  values: plus
  started_on DATE
  ended_on DATE
  monthly_fee DOUBLE

TABLE support_tickets
  ticket_id BIGINT
  customer_id BIGINT
  order_id BIGINT
  opened_at TIMESTAMP
  ticket_type VARCHAR  values: billing, damaged_item, late_delivery, other, wrong_item

TABLE marketing_spend
  spend_date DATE
  channel VARCHAR  values: email, search, social
  spend DOUBLE

TABLE experiment_assignments
  customer_id BIGINT
  experiment VARCHAR  values: free_ship_2025
  variant VARCHAR  values: control, treatment
  assigned_date DATE

BUSINESS DEFINITIONS
- net revenue: Revenue. Subtotal minus discounts on completed orders. Excludes shipping fees, cancelled and refunded orders.
- orders placed: All orders placed, any status.
- completed orders: Orders with status completed.
- cancelled orders: Orders with status cancelled.
- refunded orders: Orders with status refunded.
- active buyers: Distinct customers with at least one completed order in the period. Not additive across periods.
- gross margin: Net revenue minus cost of goods sold, completed orders.
- average order value: Net revenue per completed order.
- cancel rate: Share of placed orders that were cancelled.
- refund rate: Share of placed orders that were refunded.
- gross margin pct: Gross margin as a share of net revenue.
- units sold: Units on completed orders.
- item sales: Sales at the price paid, before order-level discounts, completed orders. Use this to split sales by product or category.
- marketing spend: Paid marketing spend.
- new customers: Customers who signed up, by signup date.
- customer acquisition cost: Marketing spend per new customer. Slice or filter by acquisition_channel for a channel's CAC; unsliced it is blended across paid and organic.
- plus subscriptions started: Fernwood Plus subscriptions started, by start date.
- support tickets: Support tickets opened, by open date.
- first order: a customer's first ever order, counting orders of any status

QUESTIONS
q01: What was revenue in 2025?
q02: How many orders were completed in 2024?
q03: What was the average order value in Q4 2025?
q04: Which region had the highest revenue in 2025, and how much was it?
q05: How many units of Kitchen products did we sell in 2024?
q06: What were Bedding sales in 2024, before order-level discounts?
q07: What did it cost us to acquire a customer through the social channel in 2025?
q08: What share of the orders placed in 2025 were cancelled?
q09: What was our gross margin percentage in 2025?
q10: Which month of 2025 had the highest revenue, and how much was it?
q11: How much of 2025 revenue came from customers' first-ever orders?
q12: How much 2025 revenue came from customers we acquired through email?
q13: How many new customers signed up in Q3 2025?
q14: How many support tickets about damaged items were opened in 2025?
q15: How many different customers completed at least one order in 2025?

For each question write ONE DuckDB SQL query. The first row of its result must contain the answer (for 'which' questions: the name and the number). Reference tables exactly as named above.
Return only a JSON array: [{"id": "q01", "sql": "..."}, ...]
