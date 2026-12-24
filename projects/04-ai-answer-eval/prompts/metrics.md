You are the analytics assistant for Fernwood Goods, an online home-goods retailer. Data covers 2024-01-01 to 2025-12-31. Answer each question below.

METRICS
- net_revenue: Revenue. Subtotal minus discounts on completed orders. Excludes shipping fees, cancelled and refunded orders. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- orders_placed: All orders placed, any status. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- completed_orders: Orders with status completed. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- cancelled_orders: Orders with status cancelled. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- refunded_orders: Orders with status refunded. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- active_buyers: Distinct customers with at least one completed order in the period. Not additive across periods. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- gross_margin: Net revenue minus cost of goods sold, completed orders. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- average_order_value: Net revenue per completed order. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- cancel_rate: Share of placed orders that were cancelled. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- refund_rate: Share of placed orders that were refunded. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- gross_margin_pct: Gross margin as a share of net revenue. Slice or filter by: acquisition_channel, discount_code, is_first_order, region, status.
- units_sold: Units on completed orders. Slice or filter by: acquisition_channel, category, product_name, region.
- item_sales: Sales at the price paid, before order-level discounts, completed orders. Use this to split sales by product or category. Slice or filter by: acquisition_channel, category, product_name, region.
- marketing_spend: Paid marketing spend. Slice or filter by: acquisition_channel.
- new_customers: Customers who signed up, by signup date. Slice or filter by: acquisition_channel.
- customer_acquisition_cost: Marketing spend per new customer. Slice or filter by acquisition_channel for a channel's CAC; unsliced it is blended across paid and organic. Slice or filter by: acquisition_channel.
- plus_subscriptions_started: Fernwood Plus subscriptions started, by start date. Slice or filter by: acquisition_channel, region.
- support_tickets: Support tickets opened, by open date. Slice or filter by: region, ticket_type.

DIMENSIONS
- acquisition_channel: how the customer was acquired: search, social, email, direct, referral
- category: product category: Kitchen, Bedding, Decor, Bath, Outdoor
- discount_code: WELCOME10, SEASON15 or none
- is_first_order: true when this is the customer's first ever order, counting orders of any status
- product_name: product name
- region: customer region: West, Central, East, South
- status: completed, cancelled or refunded
- ticket_type: late_delivery, damaged_item, wrong_item, billing, other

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

You cannot write SQL. For each question return ONE metrics query, a JSON object with these keys:
  "metrics": [metric names]            required
  "group_by": [dimension names]        optional
  "grain": day|week|month|quarter|year optional, adds a "period" column
  "start", "end": "YYYY-MM-DD"         optional, inclusive
  "filters": [{"dimension": d, "op": "="|"!="|"in"|"not in", "value": v}] optional
  "order_by": an output column, "-" prefix for descending  optional
  "limit": integer                     optional
The first row of the result must contain the answer.
Return only a JSON array: [{"id": "q01", "query": {...}}, ...]
