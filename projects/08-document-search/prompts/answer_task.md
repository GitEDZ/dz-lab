You are the help-desk assistant for Fernwood Goods. Answer each customer question using ONLY the passages listed under it. Keep each answer to one or two sentences and name the single passage id you relied on. If the passages do not contain the answer, the answer must be exactly "NOT_FOUND" and the source must be null. Do not use outside knowledge.

Return only a JSON array: [{"id": "s01", "answer": "...", "source": "returns.1"}, ...]

QUESTION s01: How many days do I have to return an item after delivery?
PASSAGES:
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.
  [returns.3] Returns and refunds: Once we receive your return, the refund goes back to your original payment method. It usually appears within 5 to 7 business days.
  [shipping.3] Shipping and delivery: We deliver to all 50 US states, including PO boxes. We do not ship internationally at this time.

QUESTION d01: I slept on the duvet cover for a week and don't like it. Can I send it back?
PASSAGES:
  [returns.2] Returns and refunds: For hygiene reasons, bedding, pillows and towels that have been used or washed cannot be returned unless they arrived defective.
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.
  [returns.3] Returns and refunds: Once we receive your return, the refund goes back to your original payment method. It usually appears within 5 to 7 business days.

QUESTION s02: How long does a refund take to reach my original payment method?
PASSAGES:
  [payments.3] Payment methods and gift cards: You can split one order across a gift card and one credit card. Two credit cards on the same order are not supported.
  [returns.3] Returns and refunds: Once we receive your return, the refund goes back to your original payment method. It usually appears within 5 to 7 business days.
  [payments.2] Payment methods and gift cards: Fernwood gift cards never expire and have no fees. They can be used across several orders until the balance runs out.

QUESTION s03: How much does standard shipping cost?
PASSAGES:
  [shipping.1] Shipping and delivery: Standard shipping costs $6.99 per order. Orders of $75 or more after discounts ship free.
  [order_changes.3] Changing or cancelling an order: We cannot add items to an order that has already been placed. Place a second order instead; if both ship together we refund the extra shipping fee.
  [plus.1] Fernwood Plus membership: Fernwood Plus costs $9 per month. Members get free shipping on every order, with no minimum spend.

QUESTION d02: When will my parcel get here?
PASSAGES:
  [shipping.3] Shipping and delivery: We deliver to all 50 US states, including PO boxes. We do not ship internationally at this time.
  [shipping.2] Shipping and delivery: Most orders arrive in 3 to 6 business days. You will get a tracking link by email as soon as the parcel leaves our warehouse.
  [shipping.1] Shipping and delivery: Standard shipping costs $6.99 per order. Orders of $75 or more after discounts ship free.

QUESTION d03: Can you send a package to my sister in Canada?
PASSAGES:
  [order_changes.2] Changing or cancelling an order: To change the delivery address, contact support before the order ships. Once a tracking number exists the address is locked.
  [shipping.1] Shipping and delivery: Standard shipping costs $6.99 per order. Orders of $75 or more after discounts ship free.
  [shipping.3] Shipping and delivery: We deliver to all 50 US states, including PO boxes. We do not ship internationally at this time.

QUESTION s04: What does Fernwood Plus cost per month?
PASSAGES:
  [plus.1] Fernwood Plus membership: Fernwood Plus costs $9 per month. Members get free shipping on every order, with no minimum spend.
  [plus.3] Fernwood Plus membership: Plus members get access to seasonal sales 48 hours before everyone else.
  [plus.2] Fernwood Plus membership: You can cancel Plus at any time from your account settings. Your benefits continue until the end of the current billing month and you will not be charged again.

QUESTION d04: If I quit the membership today, do I lose the perks immediately?
PASSAGES:
  [plus.2] Fernwood Plus membership: You can cancel Plus at any time from your account settings. Your benefits continue until the end of the current billing month and you will not be charged again.
  [order_changes.1] Changing or cancelling an order: You can cancel an order for a full refund within 2 hours of placing it. After that it has usually been packed and can no longer be stopped.
  [plus.3] Fernwood Plus membership: Plus members get access to seasonal sales 48 hours before everyone else.

QUESTION d05: Do subscribers get to shop promotions early?
PASSAGES:
  [plus.3] Fernwood Plus membership: Plus members get access to seasonal sales 48 hours before everyone else.
  [plus.1] Fernwood Plus membership: Fernwood Plus costs $9 per month. Members get free shipping on every order, with no minimum spend.
  [plus.2] Fernwood Plus membership: You can cancel Plus at any time from your account settings. Your benefits continue until the end of the current billing month and you will not be charged again.

QUESTION s05: How long after placing an order can I cancel it?
PASSAGES:
  [order_changes.1] Changing or cancelling an order: You can cancel an order for a full refund within 2 hours of placing it. After that it has usually been packed and can no longer be stopped.
  [plus.2] Fernwood Plus membership: You can cancel Plus at any time from your account settings. Your benefits continue until the end of the current billing month and you will not be charged again.
  [shipping.1] Shipping and delivery: Standard shipping costs $6.99 per order. Orders of $75 or more after discounts ship free.

QUESTION d06: I typed the wrong house number. Can it still be fixed?
PASSAGES:
  [order_changes.2] Changing or cancelling an order: To change the delivery address, contact support before the order ships. Once a tracking number exists the address is locked.
  [shipping.1] Shipping and delivery: Standard shipping costs $6.99 per order. Orders of $75 or more after discounts ship free.
  [account.2] Your account and privacy: Changing the email address on your account requires clicking a verification link sent to the new address.

QUESTION d07: I forgot a lamp. Can you put it in the box with what I just bought?
PASSAGES:
  [order_changes.3] Changing or cancelling an order: We cannot add items to an order that has already been placed. Place a second order instead; if both ship together we refund the extra shipping fee.
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.
  [damaged.2] Damaged, defective or wrong items: For damaged items that cost under $40 you do not need to send anything back. Keep or recycle the item.

QUESTION s06: My item arrived broken. How many days do I have to tell you?
PASSAGES:
  [damaged.2] Damaged, defective or wrong items: For damaged items that cost under $40 you do not need to send anything back. Keep or recycle the item.
  [damaged.1] Damaged, defective or wrong items: If something arrives broken or faulty, tell us within 14 days of delivery and include a photo. We will send a replacement or refund you, whichever you prefer.
  [damaged.3] Damaged, defective or wrong items: If we sent the wrong product, we email a prepaid label so the return costs you nothing, and we ship the correct item right away.

QUESTION d08: A cheap vase showed up cracked. Do I have to mail it to you?
PASSAGES:
  [damaged.3] Damaged, defective or wrong items: If we sent the wrong product, we email a prepaid label so the return costs you nothing, and we ship the correct item right away.
  [damaged.1] Damaged, defective or wrong items: If something arrives broken or faulty, tell us within 14 days of delivery and include a photo. We will send a replacement or refund you, whichever you prefer.
  [damaged.2] Damaged, defective or wrong items: For damaged items that cost under $40 you do not need to send anything back. Keep or recycle the item.

QUESTION d09: You shipped me a rug instead of a mirror. Who pays the postage to fix this?
PASSAGES:
  [damaged.3] Damaged, defective or wrong items: If we sent the wrong product, we email a prepaid label so the return costs you nothing, and we ship the correct item right away.
  [damaged.2] Damaged, defective or wrong items: For damaged items that cost under $40 you do not need to send anything back. Keep or recycle the item.
  [damaged.1] Damaged, defective or wrong items: If something arrives broken or faulty, tell us within 14 days of delivery and include a photo. We will send a replacement or refund you, whichever you prefer.

QUESTION s07: At what temperature do I bake a cast iron pan to season it?
PASSAGES:
  [cast_iron.2] Caring for cast iron cookware: Never put cast iron in the dishwasher and do not leave it to soak. Wash by hand with hot water, then dry it on the stove straight away.
  [cast_iron.1] Caring for cast iron cookware: Before first use, rub a thin layer of cooking oil over the whole pan and bake it upside down at 450 degrees Fahrenheit for one hour. This builds the non-stick seasoning.
  [cast_iron.3] Caring for cast iron cookware: If rust spots appear, scrub them off with steel wool, rinse, dry and season the pan again.

QUESTION d10: Is it okay to leave my skillet in the sink overnight?
PASSAGES:
  [cast_iron.2] Caring for cast iron cookware: Never put cast iron in the dishwasher and do not leave it to soak. Wash by hand with hot water, then dry it on the stove straight away.
  [cast_iron.3] Caring for cast iron cookware: If rust spots appear, scrub them off with steel wool, rinse, dry and season the pan again.
  [cast_iron.1] Caring for cast iron cookware: Before first use, rub a thin layer of cooking oil over the whole pan and bake it upside down at 450 degrees Fahrenheit for one hour. This builds the non-stick seasoning.

QUESTION s08: How do I remove rust spots from the pan?
PASSAGES:
  [cast_iron.3] Caring for cast iron cookware: If rust spots appear, scrub them off with steel wool, rinse, dry and season the pan again.
  [cast_iron.2] Caring for cast iron cookware: Never put cast iron in the dishwasher and do not leave it to soak. Wash by hand with hot water, then dry it on the stove straight away.
  [cast_iron.1] Caring for cast iron cookware: Before first use, rub a thin layer of cooking oil over the whole pan and bake it upside down at 450 degrees Fahrenheit for one hour. This builds the non-stick seasoning.

QUESTION s09: What water temperature should I machine wash linen sheets in?
PASSAGES:
  [bedding_care.1] Caring for linen and bedding: Machine wash linen sheets in cold water on a gentle cycle and tumble dry on low. Do not use bleach or fabric softener.
  [bedding_care.2] Caring for linen and bedding: Linen feels crisp at first and gets softer with every wash. Wrinkles are normal for the fabric.
  [damaged.3] Damaged, defective or wrong items: If we sent the wrong product, we email a prepaid label so the return costs you nothing, and we ship the correct item right away.

QUESTION d11: The new sheets feel scratchy and stiff. Is something wrong with them?
PASSAGES:
  [bedding_care.2] Caring for linen and bedding: Linen feels crisp at first and gets softer with every wash. Wrinkles are normal for the fabric.
  [bedding_care.1] Caring for linen and bedding: Machine wash linen sheets in cold water on a gentle cycle and tumble dry on low. Do not use bleach or fabric softener.
  [account.2] Your account and privacy: Changing the email address on your account requires clicking a verification link sent to the new address.

QUESTION d12: How often should I launder a feather cushion for my bed?
PASSAGES:
  [returns.2] Returns and refunds: For hygiene reasons, bedding, pillows and towels that have been used or washed cannot be returned unless they arrived defective.
  [bedding_care.3] Caring for linen and bedding: Fluff down pillows daily and air them outside twice a year. Wash them no more than once every six months.
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.

QUESTION s10: What promo code gives new customers 10 percent off the first order?
PASSAGES:
  [discounts.1] Promo codes and discounts: New customers get 10 percent off their first order with the code WELCOME10.
  [discounts.2] Promo codes and discounts: The code SEASON15 gives 15 percent off during November and December.
  [discounts.3] Promo codes and discounts: Only one promo code can be used per order. Codes cannot be applied to gift cards.

QUESTION d13: Is there a holiday coupon?
PASSAGES:
  [plus.3] Fernwood Plus membership: Plus members get access to seasonal sales 48 hours before everyone else.
  [discounts.3] Promo codes and discounts: Only one promo code can be used per order. Codes cannot be applied to gift cards.
  [discounts.2] Promo codes and discounts: The code SEASON15 gives 15 percent off during November and December.

QUESTION d14: Can I stack two coupons at checkout?
PASSAGES:
  [discounts.3] Promo codes and discounts: Only one promo code can be used per order. Codes cannot be applied to gift cards.
  [discounts.2] Promo codes and discounts: The code SEASON15 gives 15 percent off during November and December.
  [discounts.1] Promo codes and discounts: New customers get 10 percent off their first order with the code WELCOME10.

QUESTION s11: Do you accept checks or cash on delivery?
PASSAGES:
  [payments.1] Payment methods and gift cards: We accept Visa, Mastercard, American Express and Discover, plus Apple Pay and Google Pay. We do not accept checks or cash on delivery.
  [returns.3] Returns and refunds: Once we receive your return, the refund goes back to your original payment method. It usually appears within 5 to 7 business days.
  [payments.2] Payment methods and gift cards: Fernwood gift cards never expire and have no fees. They can be used across several orders until the balance runs out.

QUESTION s12: Do Fernwood gift cards expire?
PASSAGES:
  [payments.2] Payment methods and gift cards: Fernwood gift cards never expire and have no fees. They can be used across several orders until the balance runs out.
  [payments.3] Payment methods and gift cards: You can split one order across a gift card and one credit card. Two credit cards on the same order are not supported.
  [discounts.3] Promo codes and discounts: Only one promo code can be used per order. Codes cannot be applied to gift cards.

QUESTION d15: Can my roommate and I each put half on our own Visa?
PASSAGES:
  [payments.3] Payment methods and gift cards: You can split one order across a gift card and one credit card. Two credit cards on the same order are not supported.
  [payments.2] Payment methods and gift cards: Fernwood gift cards never expire and have no fees. They can be used across several orders until the balance runs out.
  [payments.1] Payment methods and gift cards: We accept Visa, Mastercard, American Express and Discover, plus Apple Pay and Google Pay. We do not accept checks or cash on delivery.

QUESTION d16: The blanket I bought last week is now cheaper on your site. Can I get money back?
PASSAGES:
  [price_adjust.1] Price adjustments: If we lower the price of something you bought within the last 14 days, contact us and we will refund the difference.
  [price_adjust.2] Price adjustments: We do not match the prices of other retailers.
  [price_adjust.3] Price adjustments: Price adjustments do not apply to clearance items or to purchases made with a promo code.

QUESTION d17: Another store sells the same kettle for less. Will you beat it?
PASSAGES:
  [price_adjust.1] Price adjustments: If we lower the price of something you bought within the last 14 days, contact us and we will refund the difference.
  [price_adjust.2] Price adjustments: We do not match the prices of other retailers.
  [price_adjust.3] Price adjustments: Price adjustments do not apply to clearance items or to purchases made with a promo code.

QUESTION s13: Do price adjustments apply to clearance items?
PASSAGES:
  [price_adjust.3] Price adjustments: Price adjustments do not apply to clearance items or to purchases made with a promo code.
  [price_adjust.2] Price adjustments: We do not match the prices of other retailers.
  [price_adjust.1] Price adjustments: If we lower the price of something you bought within the last 14 days, contact us and we will refund the difference.

QUESTION s14: What warranty does Fernwood cookware carry?
PASSAGES:
  [warranty.1] Product warranties: All Fernwood cookware carries a lifetime warranty against defects in materials and workmanship.
  [warranty.2] Product warranties: Lamps and other electrical items are covered for 2 years. Textiles such as sheets, towels and rugs are covered for 1 year.
  [warranty.3] Product warranties: Warranty claims need proof of purchase, such as your order number. Normal wear, misuse and accidental damage are not covered.

QUESTION d18: My bedside light stopped working after 18 months. Am I covered?
PASSAGES:
  [warranty.1] Product warranties: All Fernwood cookware carries a lifetime warranty against defects in materials and workmanship.
  [warranty.2] Product warranties: Lamps and other electrical items are covered for 2 years. Textiles such as sheets, towels and rugs are covered for 1 year.
  [warranty.3] Product warranties: Warranty claims need proof of purchase, such as your order number. Normal wear, misuse and accidental damage are not covered.

QUESTION s15: What do I need to make a warranty claim?
PASSAGES:
  [warranty.3] Product warranties: Warranty claims need proof of purchase, such as your order number. Normal wear, misuse and accidental damage are not covered.
  [price_adjust.3] Price adjustments: Price adjustments do not apply to clearance items or to purchases made with a promo code.
  [warranty.1] Product warranties: All Fernwood cookware carries a lifetime warranty against defects in materials and workmanship.

QUESTION s16: How do I delete my account and personal data?
PASSAGES:
  [account.1] Your account and privacy: To delete your account and personal data, submit a request from the Privacy page. Deletion is completed within 30 days.
  [account.2] Your account and privacy: Changing the email address on your account requires clicking a verification link sent to the new address.
  [account.3] Your account and privacy: You can stop marketing emails at any time with the unsubscribe link in any email. Order and delivery notices will still be sent.

QUESTION s17: How do I change the email address on my account?
PASSAGES:
  [account.2] Your account and privacy: Changing the email address on your account requires clicking a verification link sent to the new address.
  [order_changes.2] Changing or cancelling an order: To change the delivery address, contact support before the order ships. Once a tracking number exists the address is locked.
  [account.3] Your account and privacy: You can stop marketing emails at any time with the unsubscribe link in any email. Order and delivery notices will still be sent.

QUESTION d19: How do I make the newsletters stop?
PASSAGES:
  [account.3] Your account and privacy: You can stop marketing emails at any time with the unsubscribe link in any email. Order and delivery notices will still be sent.
  [payments.2] Payment methods and gift cards: Fernwood gift cards never expire and have no fees. They can be used across several orders until the balance runs out.
  [account.2] Your account and privacy: Changing the email address on your account requires clicking a verification link sent to the new address.

QUESTION u01: What is the weight limit of the hammock?
PASSAGES:
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.
  [returns.2] Returns and refunds: For hygiene reasons, bedding, pillows and towels that have been used or washed cannot be returned unless they arrived defective.
  [returns.3] Returns and refunds: Once we receive your return, the refund goes back to your original payment method. It usually appears within 5 to 7 business days.

QUESTION u02: Do you offer financing or pay-in-four installments?
PASSAGES:
  [payments.1] Payment methods and gift cards: We accept Visa, Mastercard, American Express and Discover, plus Apple Pay and Google Pay. We do not accept checks or cash on delivery.
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.
  [returns.2] Returns and refunds: For hygiene reasons, bedding, pillows and towels that have been used or washed cannot be returned unless they arrived defective.

QUESTION u03: Where is Fernwood's headquarters?
PASSAGES:
  [account.2] Your account and privacy: Changing the email address on your account requires clicking a verification link sent to the new address.
  [order_changes.2] Changing or cancelling an order: To change the delivery address, contact support before the order ships. Once a tracking number exists the address is locked.
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.

QUESTION u04: What thread count are the linen sheets?
PASSAGES:
  [bedding_care.1] Caring for linen and bedding: Machine wash linen sheets in cold water on a gentle cycle and tumble dry on low. Do not use bleach or fabric softener.
  [bedding_care.2] Caring for linen and bedding: Linen feels crisp at first and gets softer with every wash. Wrinkles are normal for the fabric.
  [warranty.2] Product warranties: Lamps and other electrical items are covered for 2 years. Textiles such as sheets, towels and rugs are covered for 1 year.

QUESTION u05: Do you have a showroom I can visit in Denver?
PASSAGES:
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.
  [returns.2] Returns and refunds: For hygiene reasons, bedding, pillows and towels that have been used or washed cannot be returned unless they arrived defective.
  [returns.3] Returns and refunds: Once we receive your return, the refund goes back to your original payment method. It usually appears within 5 to 7 business days.

QUESTION u06: Can you assemble furniture in my home?
PASSAGES:
  [returns.1] Returns and refunds: You can return most items within 30 days of delivery. Items must be unused and in their original packaging. Start a return from the Orders page of your account.
  [returns.2] Returns and refunds: For hygiene reasons, bedding, pillows and towels that have been used or washed cannot be returned unless they arrived defective.
  [returns.3] Returns and refunds: Once we receive your return, the refund goes back to your original payment method. It usually appears within 5 to 7 business days.
