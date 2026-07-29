from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from models import Item, PriceHistory
from pathlib import Path

print("Database location:", Path("prices.db").resolve())

DATABASE_URL = "sqlite:///./prices.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


def list_tracked_items():
    trackedItems = []

    with SessionLocal() as session:

        stmt = (
            select(Item)
            .where(Item.status != "error")
        )

        items = session.execute(stmt).scalars().all()

        for item in items:
            itemDict = {
                "id": item.id,
                "name": item.name,
                "url": item.url,
                "site": item.site,
                "current_price": float(item.current_price),
                "status": item.status
            }

            trackedItems.append(itemDict)

        return trackedItems


def get_price_history(item_id: int):
    with SessionLocal() as session:

        stmt = (
            select(PriceHistory)
            .where(PriceHistory.item_id == item_id)
            .order_by(PriceHistory.seen_at.asc(),PriceHistory.id.asc())
        )

        items = session.execute(stmt).scalars().all()
        item = session.get(Item, item_id)

        if not item:
            return {
                "error": f"Item with ID {item_id} not found."
            }

        idDict = {
            "id": item_id,
            "name": item.name,
        }

        history = []

        for itemVersion in items:
            historyDict = {
                "price": float(itemVersion.price),
                "in_stock": itemVersion.in_stock,
                "seen_at": itemVersion.seen_at.isoformat(),
            }

            history.append(historyDict)

        finalDict = {
            "item": idDict,
            "history": history
        }

        return finalDict


# comparison = overall, distinct, previous
# returns old, new price
def calculate_price_change(item_id: int, comparison: str):
    if comparison.lower() not in ["overall", "distinct", "previous"]:
        return {
            "error": (
                f"Invalid comparison type: {comparison}. "
                "Must be one of 'overall', 'distinct', or 'previous'."
            )
        }

    with SessionLocal() as session:
        #overall
        if comparison.lower() == "overall":
            stmt = (
                select(PriceHistory)
                .where(PriceHistory.item_id == item_id)
                .order_by(PriceHistory.seen_at.asc(),PriceHistory.id.asc())
            )

            itemHistory = session.execute(stmt).scalars().all()

            if not itemHistory:
                return {
                    "error": (
                        f"No price history found for item with ID {item_id}."
                    )
                }

            if len(itemHistory) < 2:
                return {
                    "error": (
                        "Not enough price history data to calculate "
                        f"overall change for item with ID {item_id}."
                    )
                }

            return {
                "old_price": float(itemHistory[0].price),
                "new_price": float(itemHistory[-1].price)
            }
        
        #distinct

        elif comparison.lower() == "distinct":
            stmt = (
                select(PriceHistory)
                .where(PriceHistory.item_id == item_id)
                .order_by(PriceHistory.seen_at.desc(), PriceHistory.id.desc())
            )
            itemHistory = session.execute(stmt).scalars().all()
            if not itemHistory:
                return {
                    "error": (
                        f"No price history found for item with ID {item_id}."
                   )
                 }
            
            if len(itemHistory) < 2:
                return {
                    "error": (
                        "Not enough price history data to calculate "
                        f"distinct change for item with ID {item_id}."
                    )
                }
            mostRecent = None
            secondMostRecent = None

            for item in itemHistory:
                if item.price is None:
                    continue

                if mostRecent is None:
                    mostRecent = item.price

                elif item.price != mostRecent:
                    secondMostRecent = item.price
                    break

            if mostRecent is None:
                return {
                    "error": f"No valid prices found for item with ID {item_id}."
                }

            if secondMostRecent is None:
                return {
                    "error": f"Item with ID {item_id} has no previous distinct price."
                }

            return {
                "old_price": float(secondMostRecent),
                "new_price": float(mostRecent)
            }
        
        #previous

        elif comparison.lower() == "previous":
            stmt = (
                select(PriceHistory)
                .where(PriceHistory.item_id == item_id)
                .order_by(PriceHistory.seen_at.desc(), PriceHistory.id.desc())
            )
            itemHistory = session.execute(stmt).scalars().all()

            if len(itemHistory) < 2:
                return {
                    "error": (
                        "Not enough price history data to calculate "
                        f"previous change for item with ID {item_id}."
                    )
                }


            return {
                "old_price": float(itemHistory[1].price),
                "new_price": float(itemHistory[0].price)
            }
        

if __name__ == "__main__":
    print(list_tracked_items())
    print(get_price_history(1))
    print(calculate_price_change(1, "overall"))
    print(calculate_price_change(1, "distinct"))
    print(calculate_price_change(1, "previous"))                
                    