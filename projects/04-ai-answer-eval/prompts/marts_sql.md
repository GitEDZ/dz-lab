You are the analytics assistant for Fernwood Goods, an online home-goods retailer. Data covers 2024-01-01 to 2025-12-31. Answer each question below.

WAREHOUSE TABLES

TABLE marts.fct_orders  -- One row per order (duplicates already removed).
  order_id BIGINT
  customer_id BIGINT
  order_date DATE
  ordered_at TIMESTAMP
  status VARCHAR  values: cancelled, completed, refunded
  is_completed BOOLEAN
  discount_code VARCHAR  values: SEASON15, WELCOME10
  subtotal DOUBLE
  discount_amount DOUBLE
  shipping_fee DOUBLE
  order_total DOUBLE
  net_revenue DOUBLE  -- subtotal minus discount on completed orders; 0 for other statuses
  cogs DOUBLE  -- cost of goods on completed orders; 0 for other statuses
  units HUGEINT
  is_first_order BOOLEAN  -- true when it is the customer's first ever order, any status

TABLE marts.fct_order_lines  -- One row per order line.
  order_id BIGINT
  line_number BIGINT
  customer_id BIGINT
  order_date DATE
  status VARCHAR  values: cancelled, completed, refunded
  product_id BIGINT
  category VARCHAR  values: Bath, Bedding, Decor, Kitchen, Outdoor
  quantity BIGINT
  price_paid DOUBLE  -- unit price actually paid on that order
  line_amount DOUBLE  -- quantity x price_paid, before order-level discounts
  line_cogs DOUBLE

TABLE marts.fct_marketing_daily  -- One row per day and channel: paid spend and customer signups.
  day DATE
  channel VARCHAR  values: direct, email, referral, search, social
  spend DOUBLE
  signups BIGINT

TABLE marts.fct_subscriptions  -- One row per Fernwood Plus subscription.
  subscription_id BIGINT
  customer_id BIGINT
  plan VARCHAR  values: plus
  started_on DATE
  ended_on DATE
  is_active BOOLEAN
  tenure_days BIGINT
  monthly_fee DOUBLE

TABLE marts.fct_support_tickets  -- One row per support ticket.
  ticket_id BIGINT
  customer_id BIGINT
  order_id BIGINT
  opened_date DATE
  ticket_type VARCHAR  values: billing, damaged_item, late_delivery, other, wrong_item

TABLE marts.dim_customers  -- One row per customer.
  customer_id BIGINT
  signup_date DATE
  region VARCHAR  values: Central, East, South, West
  acquisition_channel VARCHAR  values: direct, email, referral, search, social
  first_order_date DATE
  last_order_date DATE
  completed_orders BIGINT
  lifetime_net_revenue DOUBLE
  is_plus_now BOOLEAN
  first_plus_date DATE
  free_ship_2025_variant VARCHAR  values: control, treatment

TABLE marts.dim_products  -- One row per product.
  product_id BIGINT
  product_name VARCHAR
  category VARCHAR  values: Bath, Bedding, Decor, Kitchen, Outdoor
  current_list_price DOUBLE  -- today's list price; past orders may have paid less
  unit_cost DOUBLE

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
