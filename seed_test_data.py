from models import Base, Item, PriceHistory
from agent_tools import engine, SessionLocal


Base.metadata.create_all(bind=engine)

with SessionLocal() as session:
    item = Item(
        url="https://example.com/test-jacket",
        site="example",
        name="Test Jacket",
        current_price=80.00,
        status="active",
        check_every_minutes=60
    )

    session.add(item)
    session.flush()

    history_records = [
        PriceHistory(
            item_id=item.id,
            price=100.00,
            in_stock=True
        ),
        PriceHistory(
            item_id=item.id,
            price=100.00,
            in_stock=True
        ),
        PriceHistory(
            item_id=item.id,
            price=80.00,
            in_stock=True
        )
    ]

    session.add_all(history_records)
    session.commit()

    print(f"Created test item with ID {item.id}")