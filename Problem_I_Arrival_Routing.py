import random


class Customer:
    def __init__(self, customer_id, arrival_time, service_type, service_time):
        self.customer_id = customer_id
        self.arrival_time = arrival_time
        self.service_type = service_type
        self.service_time = service_time
        self.assigned_channel = None
        self.start_service_time = None
        self.end_service_time = None
        self.waiting_time = 0

    def __str__(self):
        return (
            f"ID: {self.customer_id} | Arrival: {self.arrival_time} | "
            f"Type: {self.service_type} | Service Time: {self.service_time} | "
            f"Channel: {self.assigned_channel}"
        )


class ArrivalRoutingSystem:
    def __init__(self, seed=None):
        if seed is not None:
            random.seed(seed)
        self.current_clock = 0
        self.total_customers = 0

    def get_interarrival_time(self):
        r = random.random()
        if r < 0.15:
            return 0
        elif r < 0.40:
            return 1
        elif r < 0.65:
            return 2
        else:
            return 3

    def get_service_type(self):
        r = random.random()
        if r < 0.30:
            return "Account"
        return "Cash"

    def get_teller_service_time(self):
        r = random.random()
        if r < 0.20:
            return 2
        elif r < 0.50:
            return 3
        else:
            return 4

    def get_cs_service_time(self):
        r = random.random()
        if r < 0.20:
            return 4
        elif r < 0.70:
            return 6
        else:
            return 8

    def generate_next_arrival(self):
        self.total_customers += 1
        if self.total_customers == 1:
            interarrival = 0
        else:
            interarrival = self.get_interarrival_time()

        self.current_clock += interarrival
        s_type = self.get_service_type()

        if s_type == "Account":
            s_time = self.get_cs_service_time()
        else:
            s_time = self.get_teller_service_time()

        return Customer(self.total_customers, self.current_clock, s_type, s_time)

    def assign_channel(self, customer, drive_in_queue_size, drive_in_busy=True):
        if customer.service_type == "Account":
            customer.assigned_channel = "Customer_Service"
        else:
            if not drive_in_busy or drive_in_queue_size < 2:
                customer.assigned_channel = "Drive_In_Teller"
            else:
                customer.assigned_channel = "Inside_Teller"

        return customer.assigned_channel


if __name__ == "__main__":
    sim_arrivals = ArrivalRoutingSystem(seed=42)
    sample_queue_states = [(False, 0), (True, 0), (True, 1), (True, 2), (True, 2),
                           (True, 1), (False, 0), (True, 2), (True, 0), (True, 2)]

    for busy_flag, q_len in sample_queue_states:
        cust = sim_arrivals.generate_next_arrival()
        sim_arrivals.assign_channel(cust, drive_in_queue_size=q_len, drive_in_busy=busy_flag)
        print(cust)
