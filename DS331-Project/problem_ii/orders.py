"""Order, lead-time, and replenishment responsibilities."""

from problem_ii.distributions import generate_lead_time_sample

class OrderManager:

    def __init__(self, lead_time_rng=None):

        self.orders = []
        self.completed_orders = []

        self.total_orders = 0
        self.total_cars_ordered = 0
        self.total_ordering_cost = 0

        self.lead_times = []

        self.lead_time_rng = lead_time_rng

        self.place_initial_order()

    def place_initial_order(self):

        order = {
            "quantity": 5,
            "arrival_day": 3,
            "placed_day": 0,
            "lead_time": 2,
            "initial": True
        }

        self.orders.append(order)
        # FIX (review): the supplied initial order has a fixed 2-day delay,
        # so it is excluded from the experimental mean of the random lead-time law.

        self.total_orders += 1
        self.total_cars_ordered += 5
        self.total_ordering_cost += 20000

    def receive_orders(self, current_day, inventory_system):

        received = []

        for order in self.orders[:]:

            if order["arrival_day"] <= current_day:

                stored = inventory_system.receive_cars(
                    order["quantity"]
                )

                order["cars_stored"] = stored
                order["cars_not_stored"] = (
                    order["quantity"] - stored
                )

                received.append(order.copy())
                self.completed_orders.append(order.copy())

                self.orders.remove(order)

        return received

    def place_order(self, current_day, inventory_system):

        current_stock = (
            inventory_system.inventory +
            inventory_system.showroom
        )

        pending_cars = sum(
            order["quantity"] for order in self.orders
        )

        maximum_stock = (
            inventory_system.inventory_capacity +
            inventory_system.showroom_capacity
        )

        quantity = (
            maximum_stock - current_stock - pending_cars
        )

        if quantity <= 0:
            return None

        lead_time, rand_num = generate_lead_time_sample(
            self.lead_time_rng
        )

        order = {
            "quantity": quantity,
            "arrival_day": current_day + lead_time + 1,
            "placed_day": current_day,
            "lead_time": lead_time,
            "rand_lead_time": round(rand_num, 6),
            "initial": False
        }

        self.orders.append(order)

        self.total_orders += 1
        self.total_cars_ordered += quantity
        self.total_ordering_cost += 20000

        self.lead_times.append(lead_time)

        return order.copy()

    def get_pending_orders(self):
        return [order.copy() for order in self.orders]
