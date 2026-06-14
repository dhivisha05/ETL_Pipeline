"""
realtime/data_generator.py
───────────────────────────
Simulates a live stream of order events arriving in real time.
Each call to generate_live_orders() returns a fresh DataFrame of n orders
with randomized values — mimicking a payment/checkout event stream.
"""

import random
import uuid
import pandas as pd
from datetime import datetime
from faker import Faker

fake = Faker()

PAYMENT_METHODS = ['Credit Card', 'Debit Card', 'UPI', 'Net Banking', 'COD']
ORDER_STATUSES  = ['completed', 'pending', 'failed']
DEVICES         = ['mobile', 'desktop', 'tablet']

def generate_live_orders(user_ids: list, product_ids: list, n: int = 15) -> pd.DataFrame:
    """
    Generates n live order records.

    Parameters:
        user_ids    — list of user_ids pulled from the CSV (for realistic joins)
        product_ids — list of product_ids (1000–1099)
        n           — number of records to generate per call

    Returns:
        DataFrame with columns:
        order_id, user_id, product_id, quantity, unit_price,
        total_amount, payment_method, order_status, device_type,
        is_fraud_flag, created_at
    """
    records = []
    for _ in range(n):
        qty        = random.randint(1, 5)
        unit_price = round(random.uniform(100, 10000), 2)
        discount   = round(random.uniform(0.0, 0.5), 2)
        total      = round(qty * unit_price * (1 - discount), 2)

        records.append({
            'order_id':       str(uuid.uuid4()),
            'user_id':        random.choice(user_ids),
            'product_id':     random.choice(product_ids),
            'quantity':       qty,
            'unit_price':     unit_price,
            'discount':       discount,
            'total_amount':   total,
            'payment_method': random.choice(PAYMENT_METHODS),
            'order_status':   random.choices(ORDER_STATUSES, weights=[75, 20, 5])[0],
            'device_type':    random.choice(DEVICES),
            'is_fraud_flag':  random.choices([0, 1], weights=[97, 3])[0],
            'created_at':     datetime.now(),
        })

    return pd.DataFrame(records)
