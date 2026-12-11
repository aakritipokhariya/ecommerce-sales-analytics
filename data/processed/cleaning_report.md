# Data cleaning report

- Raw orders sheet: 9,994 rows, 5,009 orders.
- Removed 1 exact duplicate order line(s).
- Restored the leading zero on 449 ZIP code(s).
- Standardised names for 32 product_id(s) that had more than one name.
- 57 city names appear in more than one state; added a 'city_state' column for filtering.
- Check 'ship_date before order_date': 0 row(s).
- Check 'quantity <= 0': 0 row(s).
- Check 'sales <= 0': 0 row(s).
- Check 'discount outside 0-1': 0 row(s).
- Check 'missing values': 0 row(s).
- Orders whose header fields differ between lines: 0.
- Returns: 296 returned orders (0 not found in orders).
- Clean result: 9,993 order lines, 5,009 orders, 793 customers, 1,862 products.
