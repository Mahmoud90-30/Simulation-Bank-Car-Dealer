"""Inventory, showroom, sales, and shortage responsibilities."""

class InventorySystem:

    def __init__(self):

        self.showroom_capacity = 5
        self.inventory_capacity = 10

        self.showroom = 4
        self.inventory = 3

        self.total_sold = 0
        self.total_lost_sales = 0
        self.shortage_days = 0
        self.total_holding_cost = 0

        self.daily_records = []

    def receive_cars(self, quantity):

        showroom_added = min(
            quantity,
            self.showroom_capacity - self.showroom
        )

        self.showroom += showroom_added
        remaining = quantity - showroom_added

        inventory_added = min(
            remaining,
            self.inventory_capacity - self.inventory
        )

        self.inventory += inventory_added

        return showroom_added + inventory_added

    def sell_cars(self, demand):

        sold_inventory = min(self.inventory, demand)

        self.inventory -= sold_inventory
        remaining_demand = demand - sold_inventory

        sold_showroom = min(
            self.showroom,
            remaining_demand
        )

        self.showroom -= sold_showroom
        remaining_demand -= sold_showroom

        sold = sold_inventory + sold_showroom
        lost = remaining_demand

        self.total_sold += sold
        self.total_lost_sales += lost

        if lost > 0:
            self.shortage_days += 1

        return sold, lost

    def calculate_holding_cost(self):

        cost = (
            self.inventory + self.showroom
        ) * 1000

        self.total_holding_cost += cost

        return cost

    def record_day(
        self, day, demand, sold, lost, holding_cost
    ):

        record = {
            "Day": day,
            "Demand": demand,
            "Sold": sold,
            "Lost Sales": lost,
            "Ending Showroom": self.showroom,
            "Ending Inventory": self.inventory,
            "Total Ending Stock": (
                self.showroom + self.inventory
            ),
            "Holding Cost": holding_cost
        }

        self.daily_records.append(record)

        return record
